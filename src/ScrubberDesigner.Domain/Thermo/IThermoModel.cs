using ScrubberDesigner.Domain.Models;

namespace ScrubberDesigner.Domain.Thermo;

public interface IThermoModel
{
    string Name { get; }
    double EquilibriumSlope(string soluteId, string solventId, double temperatureK, double pressurePa, double xSolute = 0);
    double YEquilibrium(double x, string soluteId, string solventId, double temperatureK, double pressurePa);
}

public abstract class ThermoModelBase : IThermoModel
{
    protected ThermoModelBase(ComponentLibrary library) => Library = library;
    public abstract string Name { get; }
    protected ComponentLibrary Library { get; }

    public abstract double EquilibriumSlope(string soluteId, string solventId, double temperatureK, double pressurePa, double xSolute = 0);

    public virtual double YEquilibrium(double x, string soluteId, string solventId, double temperatureK, double pressurePa) =>
        EquilibriumSlope(soluteId, solventId, temperatureK, pressurePa, x) * x;
}
