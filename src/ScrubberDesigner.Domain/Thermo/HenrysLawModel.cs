using ScrubberDesigner.Domain.Models;

namespace ScrubberDesigner.Domain.Thermo;

/// <summary>
/// Henry's law: p = H·x, m = H/P.
/// van't Hoff: H(T) = H_ref·exp[−ΔH_sol/R·(1/T_ref − 1/T)]
/// </summary>
public sealed class HenrysLawModel : ThermoModelBase
{
    public const double R = 8.314462618;

    private readonly Dictionary<(string Solute, string Solvent), HenryParams> _overrides;

    public HenrysLawModel(
        ComponentLibrary library,
        IReadOnlyDictionary<(string, string), HenryParams>? solventOverrides = null)
        : base(library)
    {
        _overrides = new Dictionary<(string, string), HenryParams>();
        if (solventOverrides is null) return;
        foreach (var kv in solventOverrides)
            _overrides[(kv.Key.Item1.ToUpperInvariant(), kv.Key.Item2.ToUpperInvariant())] = kv.Value;
    }

    public override string Name => "henry";

    public double HenryConstantPa(string soluteId, string solventId, double temperatureK)
    {
        if (temperatureK <= 0) throw new ArgumentException("Temperature must be positive.");
        var key = (soluteId.ToUpperInvariant(), solventId.ToUpperInvariant());
        if (_overrides.TryGetValue(key, out var ov))
            return FromParams(ov, temperatureK);

        var solute = Library.Get(soluteId);
        if (key.Item2 == "H2O" && solute.HenryHrefPa is double href)
        {
            return FromParams(new HenryParams
            {
                HrefPa = href,
                TrefK = solute.HenryTrefK,
                DhJMol = solute.HenryDhJMol ?? 0
            }, temperatureK);
        }

        throw new InvalidOperationException(
            $"No Henry's law data for solute '{soluteId}' (solvent '{solventId}').");
    }

    public override double EquilibriumSlope(string soluteId, string solventId, double temperatureK, double pressurePa, double xSolute = 0)
    {
        if (pressurePa <= 0) throw new ArgumentException("Pressure must be positive.");
        return HenryConstantPa(soluteId, solventId, temperatureK) / pressurePa;
    }

    private static double FromParams(HenryParams p, double tK)
    {
        if (Math.Abs(p.DhJMol) < 1e-12) return p.HrefPa;
        // H increases with T for typical gases when ΔH_sol < 0 (exothermic)
        return p.HrefPa * Math.Exp(-p.DhJMol / R * (1.0 / p.TrefK - 1.0 / tK));
    }
}

public sealed class HenryParams
{
    public double HrefPa { get; set; }
    public double TrefK { get; set; } = 298.15;
    public double DhJMol { get; set; }
}

