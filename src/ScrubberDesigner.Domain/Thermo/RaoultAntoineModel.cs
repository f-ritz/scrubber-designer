using ScrubberDesigner.Domain.Models;

namespace ScrubberDesigner.Domain.Thermo;

public sealed class RaoultAntoineModel : ThermoModelBase
{
    public RaoultAntoineModel(ComponentLibrary library) : base(library) { }
    public override string Name => "raoult_antoine";

    public static double AntoinePsatPa(Component comp, double temperatureK)
    {
        if (comp.AntoineA is null || comp.AntoineB is null || comp.AntoineC is null)
            throw new InvalidOperationException($"Antoine coefficients missing for '{comp.Id}'.");
        var tC = temperatureK - 273.15;
        var denom = tC + comp.AntoineC.Value;
        if (Math.Abs(denom) < 1e-12)
            throw new InvalidOperationException($"Antoine denominator near zero for '{comp.Id}'.");
        var log10PBar = comp.AntoineA.Value - comp.AntoineB.Value / denom;
        return Math.Pow(10, log10PBar) * 1e5;
    }

    public override double EquilibriumSlope(string soluteId, string solventId, double temperatureK, double pressurePa, double xSolute = 0)
    {
        if (pressurePa <= 0) throw new ArgumentException("Pressure must be positive.");
        return AntoinePsatPa(Library.Get(soluteId), temperatureK) / pressurePa;
    }
}
