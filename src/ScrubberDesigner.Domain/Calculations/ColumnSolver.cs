using ScrubberDesigner.Domain.Models;
using ScrubberDesigner.Domain.Thermo;

namespace ScrubberDesigner.Domain.Calculations;

public static class ColumnSolver
{
    private static double MwMix(IReadOnlyDictionary<string, double> mf, ComponentLibrary lib, double def = 28)
    {
        double acc = 0, tot = 0;
        foreach (var (id, x) in mf)
        {
            var c = lib.GetOptional(id);
            if (c is null) continue;
            acc += x * c.Mw;
            tot += x;
        }
        return tot <= 0 ? def : acc / tot;
    }

    /// <summary>
    /// Energy convention (process system boundary):
    ///   Q &lt; 0  heat released by the process to surroundings (exothermic absorption, coolers, condensers)
    ///   Q &gt; 0  heat supplied to the process (reboiler, heaters)
    /// HeatOfAbsorptionJMol is stored as ΔH for absorption (negative when exothermic).
    /// </summary>
    private static double HeatOfAbsorptionDutyW(string soluteId, double molesAbsorbedKmolH, ComponentLibrary lib)
    {
        var c = lib.GetOptional(soluteId);
        // Prefer component heat of absorption (J/mol); negative = heat released on absorption
        var dH = c?.HeatOfAbsorptionJMol ?? c?.HenryDhJMol ?? -4e4;
        // Ensure exothermic absorption reports as heat release (negative) even if data stored as magnitude
        if (dH > 0) dH = -dH;
        return molesAbsorbedKmolH * 1000.0 * dH / 3600.0; // W
    }

    public static ColumnResults SolveAbsorber(Absorber a, IThermoModel thermo, ComponentLibrary lib)
    {
        var key = a.SoluteId;
        var G = a.GasIn.TotalFlowKmolH;
        var yIn = a.GasIn.MoleFraction(key);
        var xIn = a.LiquidIn.MoleFraction(key);
        var m = thermo.EquilibriumSlope(key, a.SolventId, a.TemperatureK, a.PressurePa, xIn);
        var mode = a.Mode == ColumnMode.Design ? "design" : "rating";
        var L = a.LiquidRateKmolH ?? a.LiquidIn.TotalFlowKmolH;
        var yOutTarget = a.OutletMoleFractionTarget;
        var recT = a.RecoveryTarget;

        if (a.Mode == ColumnMode.Design)
        {
            if (yOutTarget is null && recT is not null) yOutTarget = yIn * (1 - recT.Value);
            if (a.LiquidRateKmolH is null && yOutTarget is not null)
            {
                try { L = Kremser.LMinAbsorber(G, yIn, yOutTarget.Value, xIn, m) * a.SolventFactor; }
                catch { /* keep L */ }
            }
        }

        ColumnResults res;
        if (a.Method == EquilibriumMethod.StageByStage)
        {
            var n = a.NStages ?? 10;
            if (a.Mode == ColumnMode.Design && yOutTarget is not null)
            {
                res = StageByStage.Absorber(G, L, yIn, xIn, m, 199);
                for (var i = 1; i <= 199; i++)
                {
                    var trial = StageByStage.Absorber(G, L, yIn, xIn, m, i);
                    if (trial.Success && trial.YOut <= yOutTarget.Value + 1e-12) { res = trial; break; }
                }
                if(res.YOut > yOutTarget.Value+1e-12) {res.Success=false;res.Messages.Add("Unmet target");} res.Mode = mode;
            }
            else res = StageByStage.Absorber(G, L, yIn, xIn, m, n);
        }
        else if (a.Method == EquilibriumMethod.NtuHtu || a.IsPacked)
        {
            res = NtuHtu.Absorber(G, L, yIn, xIn, m, mode, recT, yOutTarget, a.PackingHeightM, a.Packing.HtuOgM, a.Packing.NominalSizeM);
        }
        else
        {
            res = Kremser.Absorber(G, L, yIn, xIn, m, a.NStages, yOutTarget, recT, mode);
        }

        // Absorption is exothermic → Q negative (heat leaves the column/system)
        res.HeatOfAbsorptionW = HeatOfAbsorptionDutyW(key, G * yIn * res.Recovery, lib);
        var mwG = MwMix(a.GasIn.MoleFractions, lib, 20);
        var solvent = lib.GetOptional(a.SolventId);
        var mwL = solvent?.Mw ?? 50;
        var rhoL = solvent?.DensityLiquidKgM3 ?? 1000;
        res.Hydraulics = Hydraulics.Estimate(G, res.LiquidInKmolH, mwG, mwL, a.TemperatureK, a.PressurePa, a.Packing, a.FloodFraction, res.PackingHeightM, res.NStages, a.DiameterM, rhoL);
        res.PackingHeightM ??= res.Hydraulics.PackingHeightM;
        if (res.NStages > 0 && a.TrayEfficiency > 0 && !a.IsPacked)
            res.Metrics["n_real_trays"] = res.NStages / a.TrayEfficiency;
        res.Metrics["m"] = m;
        res.Metrics["L_kmol_h"] = res.LiquidInKmolH;
        res.Metrics["G_kmol_h"] = G;
        return res;
    }

    public static ColumnResults SolveStripper(Stripper s, IThermoModel thermo, ComponentLibrary lib)
    {
        var key = s.SoluteId;
        var L = s.LiquidIn.TotalFlowKmolH;
        var xIn = s.LiquidIn.MoleFraction(key);
        var yIn = s.GasIn.MoleFraction(key);
        var G = s.GasRateKmolH ?? s.GasIn.TotalFlowKmolH;
        var m = thermo.EquilibriumSlope(key, s.SolventId, s.TemperatureK, s.PressurePa, xIn);
        var mode = s.Mode == ColumnMode.Design ? "design" : "rating";
        var xOutTarget = s.OutletLoadingTarget;
        var recT = s.RecoveryTarget;

        if (s.Mode == ColumnMode.Design)
        {
            if (xOutTarget is null && recT is not null) xOutTarget = xIn * (1 - recT.Value);
            if (s.GasRateKmolH is null && xOutTarget is not null)
            {
                try { G = Kremser.VMinStripper(L, xIn, xOutTarget.Value, yIn, m) * s.StripFactor; }
                catch { /* keep G */ }
            }
        }

        ColumnResults res;
        if (s.Method == EquilibriumMethod.StageByStage)
        {
            var n = s.NStages ?? 10;
            if (s.Mode == ColumnMode.Design && xOutTarget is not null)
            {
                res = StageByStage.Stripper(L, G, xIn, yIn, m, 199);
                for (var i = 1; i <= 199; i++)
                {
                    var trial = StageByStage.Stripper(L, G, xIn, yIn, m, i);
                    if (trial.Success && trial.XOut <= xOutTarget.Value + 1e-12) { res = trial; break; }
                }
                if(res.XOut > xOutTarget.Value+1e-12) {res.Success=false;res.Messages.Add("Unmet target");} res.Mode = mode;
            }
            else res = StageByStage.Stripper(L, G, xIn, yIn, m, n);
        }
        else if (s.Method == EquilibriumMethod.NtuHtu || s.IsPacked)
        {
            res = NtuHtu.Stripper(L, G, xIn, yIn, m, mode, recT, xOutTarget, s.PackingHeightM, s.Packing.HtuOlM);
        }
        else
        {
            res = Kremser.Stripper(L, G, xIn, yIn, m, s.NStages, xOutTarget, recT, mode);
        }

        // Stripping reverses absorption: heat must be supplied → Q positive
        var molesStripped = L * xIn * res.Recovery;
        var qDesorption = -HeatOfAbsorptionDutyW(key, molesStripped, lib); // flip sign of absorption heat
        if (qDesorption < 0) qDesorption = Math.Abs(qDesorption);
        // Steam generation / stripping vapor latent heat contribution (heat added)
        var steamKgH = G * 18.015;
        var qSteam = Math.Abs(steamKgH * 2.26e6 / 3600.0);
        res.ReboilerDutyW = s.ReboilerDutyOverrideW ?? (qDesorption + 0.5 * qSteam);

        var mwG = MwMix(s.GasIn.MoleFractions, lib, 18);
        var solvent = lib.GetOptional(s.SolventId);
        res.Hydraulics = Hydraulics.Estimate(G, L, mwG, solvent?.Mw ?? 50, s.TemperatureK, s.PressurePa, s.Packing, s.FloodFraction, res.PackingHeightM, res.NStages, s.DiameterM, solvent?.DensityLiquidKgM3 ?? 1000);
        res.PackingHeightM ??= res.Hydraulics.PackingHeightM;
        if (res.NStages > 0 && s.TrayEfficiency > 0 && !s.IsPacked)
            res.Metrics["n_real_trays"] = res.NStages / s.TrayEfficiency;
        res.Metrics["m"] = m;
        return res;
    }
}

