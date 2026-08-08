using ScrubberDesigner.Domain.Calculations;

namespace ScrubberDesigner.Tests;

public class KremserTests
{
    [Fact]
    public void Phi_AEquals1()
    {
        Assert.Equal(5.0 / 6.0, Kremser.Phi(1.0, 5), 12);
        Assert.Equal(0.0, Kremser.Phi(1.0, 0), 12);
    }

    [Fact]
    public void ClassicAbsorberRating()
    {
        var A = Kremser.AbsorptionFactor(150, 100, 1.0);
        Assert.Equal(1.5, A, 12);
        var (rec, yOut, xOut) = Kremser.RecoveryAbsorber(A, 6, 0.02, 0.0, 1.0);
        var phi = Kremser.Phi(1.5, 6);
        Assert.Equal(phi, rec, 10);
        Assert.True(rec > 0.95);
        Assert.Equal(100 * (0.02 - yOut), 150 * (xOut - 0), 8);
    }

    [Fact]
    public void LMinTextbook()
    {
        var Lmin = Kremser.LMinAbsorber(1, 0.05, 0.005, 0, 1.4);
        Assert.InRange(Lmin, 1.25, 1.27);
    }

    [Fact]
    public void DesignRoundTrip()
    {
        var A = Kremser.AbsorptionFactor(180, 100, 0.8);
        var N = Kremser.NStagesAbsorber(A, 0.03, 0.001, 0.001, 0.8);
        var (_, yOut, _) = Kremser.RecoveryAbsorber(A, N, 0.03, 0.001, 0.8);
        Assert.Equal(0.001, yOut, 8);
    }

    [Fact]
    public void NearMinimumSolventNeedsMoreStages()
    {
        var Lmin = Kremser.LMinAbsorber(100, 0.02, 0.001, 0, 1);
        var NNear = Kremser.NStagesAbsorber(Kremser.AbsorptionFactor(1.05 * Lmin, 100, 1), 0.02, 0.001, 0, 1);
        var NFat = Kremser.NStagesAbsorber(Kremser.AbsorptionFactor(1.5 * Lmin, 100, 1), 0.02, 0.001, 0, 1);
        Assert.True(NNear > NFat);
    }
}
