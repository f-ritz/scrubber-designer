using ScrubberDesigner.Domain.Models;

namespace ScrubberDesigner.Domain.Calculations;

public static class Hydraulics
{
    public static void ApplyPackingDefaults(PackingSpec p)
    {
        var table = new Dictionary<PackingType, (double A, double Void, double Fp)>
        {
            [PackingType.RaschigCeramic] = (190, 0.68, 155),
            [PackingType.RaschigMetal] = (185, 0.92, 60),
            [PackingType.PallMetal] = (200, 0.94, 40),
            [PackingType.PallPlastic] = (180, 0.90, 52),
            [PackingType.BerlSaddle] = (250, 0.68, 110),
            [PackingType.IntaloxSaddle] = (255, 0.77, 60),
            [PackingType.Structured250Y] = (250, 0.97, 21),
            [PackingType.Structured350Y] = (350, 0.95, 33),
        };
        if (table.TryGetValue(p.PackingType, out var t) && Math.Abs(p.PackingFactorFp - 40) < 1e-9)
        {
            p.SpecificAreaM2M3 = t.A;
            p.VoidFraction = t.Void;
            p.PackingFactorFp = t.Fp;
        }
    }

    public static HydraulicResults Estimate(
        double gKmolH, double lKmolH, double mwGas, double mwLiq,
        double tK, double pPa, PackingSpec packing, double floodFraction = 0.7,
        double? packingHeightM = null, double? nStages = null, double? diameterOverrideM = null,
        double rhoL = 1000, double muL = 0.001)
    {
        ApplyPackingDefaults(packing);
        const double R = 8314.462618;
        var rhoG = pPa * mwGas / (R * tK);
        var gMass = gKmolH * mwGas / 3600.0;
        var lMass = lKmolH * mwLiq / 3600.0;

        double FloodU(double lm, double gm)
        {
            if (gm <= 0 || rhoG <= 0 || rhoL <= 0) return 0;
            var X = (lm / gm) * Math.Sqrt(rhoG / rhoL);
            var cs = 0.10 * Math.Exp(-1.15 * Math.Sqrt(Math.Max(X, 0)));
            var fp = Math.Max(packing.PackingFactorFp, 1);
            var fpCorr = Math.Sqrt(40.0 / fp);
            var muCorr = Math.Pow(0.001 / Math.Max(muL, 1e-6), 0.05);
            return Math.Max(cs * fpCorr * muCorr * Math.Sqrt(Math.Max(rhoL - rhoG, 1) / rhoG), 0.05);
        }

        double d;
        if (diameterOverrideM is > 0) d = diameterOverrideM.Value;
        else
        {
            d = 1.0;
            for (var i = 0; i < 20; i++)
            {
                var uFlood = FloodU(lMass, gMass);
                var uOp = floodFraction * uFlood;
                var vDot = gMass / Math.Max(rhoG, 1e-6);
                var areaReq = vDot / Math.Max(uOp, 1e-6);
                var dNew = Math.Sqrt(4 * areaReq / Math.PI);
                if (Math.Abs(dNew - d) < 1e-4) { d = dNew; break; }
                d = 0.5 * d + 0.5 * dNew;
            }
            d = Math.Max(d, 0.3);
        }

        var area = Math.PI * Math.Pow(d / 2, 2);
        var uFloodF = FloodU(lMass, gMass);
        var uOpF = (gMass / Math.Max(rhoG, 1e-6)) / area;
        var ff = uFloodF > 0 ? uOpF / uFloodF : 0;
        var baseDp = 250.0;
        var f = ff / 0.7;
        var dp = baseDp * Math.Pow(f, 2.2) * Math.Sqrt(packing.PackingFactorFp / 40.0);
        var hetp = packing.HetpM ?? packing.HtuOgM ?? Math.Max(0.35, 12 * packing.NominalSizeM);
        var z = packingHeightM ?? (nStages is not null ? nStages.Value * hetp : 0);

        return new HydraulicResults
        {
            DiameterM = d,
            FloodVelocityMs = uFloodF,
            OperatingVelocityMs = uOpF,
            FloodFraction = ff,
            PressureDropPaPerM = dp,
            PackingHeightM = z,
            HetpM = hetp,
            TotalPressureDropPa = dp * z,
            Notes = $"Preliminary Eckert-style estimate; Fp={packing.PackingFactorFp}, ρG={rhoG:G3} kg/m³."
        };
    }
}
