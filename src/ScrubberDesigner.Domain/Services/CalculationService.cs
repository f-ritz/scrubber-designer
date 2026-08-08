using ScrubberDesigner.Domain.Calculations;
using ScrubberDesigner.Domain.Data;
using ScrubberDesigner.Domain.Models;
using ScrubberDesigner.Domain.Thermo;

namespace ScrubberDesigner.Domain.Services;

public sealed class CalculationService
{
    public ComponentLibrary Library { get; }
    public IThermoModel Thermo { get; private set; }

    public CalculationService()
    {
        Library = BuiltinLibrary.CreateComponents();
        Thermo = BuiltinLibrary.CreateDefaultThermo(Library);
    }

    public void ReloadThermo() => Thermo = BuiltinLibrary.CreateDefaultThermo(Library);

    public ColumnResults RunAbsorber(Absorber a) => ColumnSolver.SolveAbsorber(a, Thermo, Library);
    public ColumnResults RunStripper(Stripper s) => ColumnSolver.SolveStripper(s, Thermo, Library);
    public CascadeResults RunCascade(AbsorberStripperCascade c) => CascadeSolver.Solve(c, Thermo, Library);

    public IReadOnlyList<PresetInfo> ListPresets() => BuiltinLibrary.Presets;

    public (SystemType Type, object Model, PresetInfo Info) LoadPreset(string id)
    {
        var info = BuiltinLibrary.Presets.FirstOrDefault(p => p.Id == id)
                   ?? throw new KeyNotFoundException(id);
        var model = BuiltinLibrary.LoadPreset(id, Library);
        return (info.SystemType, model, info);
    }
}

public static class ReportFormatter
{
    public static string Format(ColumnResults r, string title = "Column Results")
    {
        var lines = new List<string>
        {
            new string('═', 60),
            title,
            new string('═', 60),
            $"Success: {r.Success}   Method: {r.Method}   Mode: {r.Mode}",
            $"Recovery: {r.Recovery:P2}",
            $"Ideal stages: {r.NStages:G4}    m (eq. slope): {r.MEquilibriumSlope:G6}",
            $"A: {r.AbsorptionFactor}    S: {r.StrippingFactor}",
            $"y in → out: {r.YIn:G6} → {r.YOut:G6}",
            $"x in → out: {r.XIn:G6} → {r.XOut:G6}",
            $"L: {r.LiquidInKmolH:G4} kmol/h    G: {r.GasInKmolH:G4} kmol/h",
        };
        if (r.LMinKmolH is not null) lines.Add($"L_min: {r.LMinKmolH:G4} kmol/h");
        if (r.NtuOg is not null) lines.Add($"N_OG: {r.NtuOg:G4}   H_OG: {r.HtuOgM} m   Z: {r.PackingHeightM} m");
        if (r.Hydraulics is { } h)
            lines.Add($"Diameter: {h.DiameterM:G3} m   Flood: {h.FloodFraction:P0}   ΔP: {h.PressureDropPaPerM:G3} Pa/m");
        if (r.HeatOfAbsorptionW is not null)
            lines.Add($"Q absorption: {r.HeatOfAbsorptionW / 1e3:G4} kW  (negative = heat released)");
        if (r.ReboilerDutyW is not null)
            lines.Add($"Q reboiler: {r.ReboilerDutyW / 1e3:G4} kW  (positive = heat added)");
        if (r.CondenserDutyW is not null)
            lines.Add($"Q condenser: {r.CondenserDutyW / 1e3:G4} kW  (negative = heat released)");
        lines.Add("Energy sign: Q < 0 heat out of process; Q > 0 heat into process.");
        foreach (var m in r.Messages) lines.Add($"• {m}");
        foreach (var w in r.Warnings) lines.Add($"⚠ {w}");
        lines.Add(new string('═', 60));
        return string.Join(Environment.NewLine, lines);
    }

    public static string Format(CascadeResults r, string title = "Cascade Results")
    {
        var lines = new List<string>
        {
            new string('═', 60),
            title,
            new string('═', 60),
            $"Success: {r.Success}",
            $"Overall recovery: {r.OverallSoluteRecovery:P2}",
            $"Solvent circulation: {r.SolventCirculationKmolH:G4} kmol/h",
            $"Lean / rich loading: {r.LeanLoading:G4} / {r.RichLoading:G4}",
            "",
            "Energy (Q < 0 = heat released by process; Q > 0 = heat added to process):",
            $"  Q absorption:  {r.HeatOfAbsorptionW / 1e3:G4} kW",
            $"  Q reboiler:    {r.ReboilerDutyW / 1e3:G4} kW",
            $"  Q lean cooler: {r.LeanCoolerDutyW / 1e3:G4} kW",
            $"  Q condenser:   {r.CondenserDutyW / 1e3:G4} kW",
            "",
            "— Absorber —",
            Format(r.Absorber, "Absorber"),
            "— Stripper —",
            Format(r.Stripper, "Stripper"),
        };
        return string.Join(Environment.NewLine, lines);
    }
}
