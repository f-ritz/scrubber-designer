using ScrubberDesigner.Domain.Models;
using ScrubberDesigner.Domain.Thermo;

namespace ScrubberDesigner.Domain.Calculations;

public static class CascadeSolver
{
    public static CascadeResults Solve(AbsorberStripperCascade cascade, IThermoModel thermo, ComponentLibrary lib)
    {
        var outR = new CascadeResults { Success = true };
        var key = cascade.Absorber.SoluteId;
        var solvent = cascade.Absorber.SolventId;
        var gas = cascade.SourGas ?? cascade.Absorber.GasIn;
        var G = gas.TotalFlowKmolH;
        var yIn = gas.MoleFraction(key);
        var rec = cascade.Absorber.RecoveryTarget ?? 0.99;
        var soluteAbs = G * yIn * rec;

        var leanLd = cascade.LeanLoading ?? 0.01;
        var richMax = cascade.RichLoadingMax ?? 0.45;
        var delta = richMax - leanLd;
        if (delta <= 1e-9)
        {
            outR.Success = false;
            outR.Messages.Add("rich_loading_max must exceed lean_loading");
            return outR;
        }

        double Lcirc, richLd;
        if (cascade.SolventCirculationKmolH is not null)
        {
            Lcirc = cascade.SolventCirculationKmolH.Value;
            richLd = leanLd + soluteAbs / Math.Max(Lcirc, 1e-12);
            if (richLd > richMax * 1.05)
                outR.Warnings.Add($"Implied rich loading {richLd:F3} exceeds rich max {richMax}");
        }
        else
        {
            Lcirc = soluteAbs / delta;
            richLd = richMax;
        }

        var xLean = leanLd / (1 + leanLd);
        var LTotal = Lcirc * (1 + leanLd);

        var mAbs = thermo.EquilibriumSlope(key, solvent, cascade.Absorber.TemperatureK, cascade.Absorber.PressurePa, xLean);
        var yOutT = yIn * (1 - rec);
        try
        {
            var lMin = Kremser.LMinAbsorber(G, yIn, yOutT, xLean, mAbs);
            var lNeed = lMin * Math.Max(cascade.Absorber.SolventFactor, 1.05);
            if (LTotal < lNeed)
            {
                outR.Warnings.Add($"Loading-based circulation ({LTotal:G4}) below L_min×factor ({lNeed:G4}); increasing solvent rate.");
                LTotal = lNeed;
                Lcirc = LTotal / (1 + leanLd);
                richLd = leanLd + soluteAbs / Math.Max(Lcirc, 1e-12);
            }
        }
        catch (Exception ex) { outR.Warnings.Add($"L_min check skipped: {ex.Message}"); }

        outR.SolventCirculationKmolH = Lcirc;
        outR.LeanLoading = leanLd;
        outR.RichLoading = richLd;

        var absorber = CloneAbsorber(cascade.Absorber);
        absorber.GasIn = gas.Copy();
        absorber.GasIn.Name = "sour_gas";
        absorber.LiquidIn = new ProcessStream
        {
            Name = "lean_solvent",
            TemperatureK = absorber.TemperatureK,
            PressurePa = absorber.PressurePa,
            TotalFlowKmolH = LTotal,
            Phase = "liquid",
            MoleFractions = new Dictionary<string, double>(StringComparer.OrdinalIgnoreCase)
            {
                [key] = xLean,
                [solvent] = 1 - xLean
            }
        };
        absorber.LiquidRateKmolH = LTotal;
        absorber.SoluteId = key;
        absorber.SolventId = solvent;

        var absRes = ColumnSolver.SolveAbsorber(absorber, thermo, lib);
        outR.Absorber = absRes;

        var xRich = absRes.XOut;
        var LRich = absRes.LiquidOutKmolH > 0 ? absRes.LiquidOutKmolH : LTotal;
        if (xRich < 1) outR.RichLoading = xRich / Math.Max(1 - xRich, 1e-12);

        var stripper = CloneStripper(cascade.Stripper);
        stripper.SoluteId = key;
        stripper.SolventId = solvent;
        stripper.LiquidIn = new ProcessStream
        {
            Name = "rich_solvent",
            TemperatureK = stripper.TemperatureK,
            PressurePa = stripper.PressurePa,
            TotalFlowKmolH = LRich,
            Phase = "liquid",
            MoleFractions = new Dictionary<string, double>(StringComparer.OrdinalIgnoreCase)
            {
                [key] = xRich,
                [solvent] = Math.Max(0, 1 - xRich)
            }
        };
        stripper.OutletLoadingTarget = xLean;
        if (stripper.RecoveryTarget is null && xRich > 0)
            stripper.RecoveryTarget = Math.Clamp(1 - xLean / xRich, 0, 0.999);
        if (stripper.GasIn.MoleFractions.Count == 0)
        {
            stripper.GasIn = new ProcessStream
            {
                Name = "steam",
                TemperatureK = stripper.TemperatureK,
                PressurePa = stripper.PressurePa,
                TotalFlowKmolH = stripper.GasRateKmolH ?? Math.Max(LRich * 0.3, 1),
                Phase = "vapor",
                MoleFractions = new Dictionary<string, double>(StringComparer.OrdinalIgnoreCase) { ["H2O"] = 1 }
            };
        }
        stripper.GasRateKmolH ??= stripper.GasIn.TotalFlowKmolH;

        var strRes = ColumnSolver.SolveStripper(stripper, thermo, lib);
        outR.Stripper = strRes;

        outR.OverallSoluteRecovery = absRes.Recovery;
        outR.SweetGasKmolH = absRes.GasOutKmolH;
        outR.AcidGasToFlareKmolH = (strRes.GasOutKmolH) * strRes.YOut;
        // Sign convention: heat release from system < 0; heat input to system > 0
        outR.HeatOfAbsorptionW = absRes.HeatOfAbsorptionW ?? 0; // typically negative (exothermic)
        outR.ReboilerDutyW = Math.Abs(strRes.ReboilerDutyW ?? 0); // heat added → positive
        var mw = lib.GetOptional(solvent)?.Mw ?? 50;
        var massKgS = LTotal * mw / 3600.0;
        var dT = Math.Max(stripper.TemperatureK - absorber.TemperatureK, 0);
        // Cooler removes heat from lean solvent → heat leaves system → negative
        var coolerMagnitude = massKgS * 3500 * dT * (1 - cascade.HeatExchangerEffectiveness);
        outR.LeanCoolerDutyW = -Math.Abs(coolerMagnitude);
        // Condenser rejects heat → negative
        var condMagnitude = strRes.CondenserDutyW is double cd && cd != 0
            ? Math.Abs(cd)
            : 0.3 * outR.ReboilerDutyW;
        outR.CondenserDutyW = -Math.Abs(condMagnitude);

        if (!absRes.Success) { outR.Success = false; outR.Messages.Add("Absorber calculation failed"); outR.Messages.AddRange(absRes.Messages); }
        if (!strRes.Success) { outR.Success = false; outR.Messages.Add("Stripper calculation failed"); outR.Messages.AddRange(strRes.Messages); }
        outR.Messages.Add($"Cascade: L_circ={Lcirc:G4} kmol/h, lean={outR.LeanLoading:G4}, rich={outR.RichLoading:G4}, recovery={outR.OverallSoluteRecovery:P2}");
        outR.Warnings.AddRange(absRes.Warnings);
        outR.Warnings.AddRange(strRes.Warnings);
        return outR;
    }

    private static Absorber CloneAbsorber(Absorber a) => new()
    {
        Name = a.Name, Mode = a.Mode, Method = a.Method, SoluteId = a.SoluteId, SolventId = a.SolventId,
        GasIn = a.GasIn.Copy(), LiquidIn = a.LiquidIn.Copy(), RecoveryTarget = a.RecoveryTarget,
        OutletMoleFractionTarget = a.OutletMoleFractionTarget, NStages = a.NStages, PackingHeightM = a.PackingHeightM,
        DiameterM = a.DiameterM, LiquidRateKmolH = a.LiquidRateKmolH, SolventFactor = a.SolventFactor,
        TemperatureK = a.TemperatureK, PressurePa = a.PressurePa, IsPacked = a.IsPacked, Packing = a.Packing,
        TrayEfficiency = a.TrayEfficiency, FloodFraction = a.FloodFraction, Notes = a.Notes
    };

    private static Stripper CloneStripper(Stripper s) => new()
    {
        Name = s.Name, Mode = s.Mode, Method = s.Method, SoluteId = s.SoluteId, SolventId = s.SolventId,
        LiquidIn = s.LiquidIn.Copy(), GasIn = s.GasIn.Copy(), RecoveryTarget = s.RecoveryTarget,
        OutletLoadingTarget = s.OutletLoadingTarget, NStages = s.NStages, PackingHeightM = s.PackingHeightM,
        DiameterM = s.DiameterM, GasRateKmolH = s.GasRateKmolH, StripFactor = s.StripFactor,
        TemperatureK = s.TemperatureK, PressurePa = s.PressurePa, IsPacked = s.IsPacked, Packing = s.Packing,
        TrayEfficiency = s.TrayEfficiency, FloodFraction = s.FloodFraction,
        ReboilerDutyOverrideW = s.ReboilerDutyOverrideW, Notes = s.Notes
    };
}
