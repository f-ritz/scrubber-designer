using ScrubberDesigner.Domain.Calculations;
using ScrubberDesigner.Domain.Services;

namespace ScrubberDesigner.Tests;

public class EngineIntegrationTests
{
    [Fact]
    public void NtuDesignRatingRoundTrip()
    {
        var design = NtuHtu.Absorber(100, 160, 0.04, 0, 0.9, "design", 0.95, null, null, 0.5);
        Assert.True(design.Success);
        var rating = NtuHtu.Absorber(100, 160, 0.04, 0, 0.9, "rating", null, null, design.PackingHeightM, 0.5);
        Assert.True(rating.Success);
        Assert.InRange(rating.Recovery, 0.95 - 1e-4, 0.95 + 1e-4);
    }

    [Fact]
    public void StageByStageDiluteNearKremser()
    {
        var sbs = StageByStage.Absorber(100, 150, 0.01, 0, 1, 6);
        var krem = Kremser.Absorber(100, 150, 0.01, 0, 1, 6, mode: "rating");
        Assert.True(sbs.Success && krem.Success);
        Assert.InRange(Math.Abs(sbs.Recovery - krem.Recovery), 0, 0.03);
    }

    [Fact]
    public void PresetsRun()
    {
        var svc = new CalculationService();
        foreach (var p in svc.ListPresets())
        {
            var (type, model, _) = svc.LoadPreset(p.Id);
            if (type == Domain.Models.SystemType.Cascade)
            {
                var r = svc.RunCascade((Domain.Models.AbsorberStripperCascade)model);
                Assert.True(r.Success, p.Id + ": " + string.Join("; ", r.Messages));
            }
            else
            {
                var r = svc.RunAbsorber((Domain.Models.Absorber)model);
                Assert.True(r.Success, p.Id + ": " + string.Join("; ", r.Messages));
            }
        }
    }

    [Fact]
    public void HenryTemperatureEffect_CO2()
    {
        var svc = new CalculationService();
        var h = (Domain.Thermo.HenrysLawModel)svc.Thermo;
        var h25 = h.HenryConstantPa("CO2", "H2O", 298.15);
        var h50 = h.HenryConstantPa("CO2", "H2O", 323.15);
        Assert.True(h50 > h25);
    }

    [Fact]
    public void WaterAntoineNearBoiling()
    {
        var lib = Domain.Data.BuiltinLibrary.CreateComponents();
        var psat = Domain.Thermo.RaoultAntoineModel.AntoinePsatPa(lib.Get("H2O"), 373.15);
        Assert.InRange(Math.Abs(psat - 1.01325e5) / 1.01325e5, 0, 0.05);
    }
}
