using ScrubberDesigner.Domain.Models;
using ScrubberDesigner.Domain.Services;

namespace ScrubberDesigner.Tests;

public class EnergySignTests
{
    [Fact]
    public void AbsorptionDuty_IsNegative_HeatReleased()
    {
        var svc = new CalculationService();
        var abs = new Absorber
        {
            Mode = ColumnMode.Design,
            Method = EquilibriumMethod.Kremser,
            SoluteId = "H2S",
            SolventId = "MDEA",
            RecoveryTarget = 0.95,
            SolventFactor = 1.5,
            TemperatureK = 313.15,
            PressurePa = 1e6,
            GasIn = new ProcessStream
            {
                TotalFlowKmolH = 100,
                MoleFractions = new(StringComparer.OrdinalIgnoreCase) { ["H2S"] = 0.02, ["CH4"] = 0.98 }
            },
            LiquidIn = new ProcessStream
            {
                TotalFlowKmolH = 50,
                Phase = "liquid",
                MoleFractions = new(StringComparer.OrdinalIgnoreCase) { ["H2S"] = 0, ["MDEA"] = 1 }
            }
        };
        var r = svc.RunAbsorber(abs);
        Assert.True(r.Success);
        Assert.NotNull(r.HeatOfAbsorptionW);
        Assert.True(r.HeatOfAbsorptionW < 0, "Exothermic absorption must report Q < 0 (heat out of system)");
    }

    [Fact]
    public void Cascade_ReboilerPositive_CoolerNegative()
    {
        var svc = new CalculationService();
        var (_, model, _) = svc.LoadPreset("refinery_h2s_amine");
        var r = svc.RunCascade((AbsorberStripperCascade)model);
        Assert.True(r.Success);
        Assert.True(r.HeatOfAbsorptionW < 0, "Absorption heat release should be negative");
        Assert.True(r.ReboilerDutyW > 0, "Reboiler heat input should be positive");
        Assert.True(r.LeanCoolerDutyW < 0, "Cooler heat rejection should be negative");
        Assert.True(r.CondenserDutyW < 0, "Condenser heat rejection should be negative");
    }
}
