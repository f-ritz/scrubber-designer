using ScrubberDesigner.Domain.Models;

namespace ScrubberDesigner.Domain.Calculations;

/// <summary>Packed-column NTU/HTU (Colburn). Sources: Treybal; Geankoplis.</summary>
public static class NtuHtu
{
    public static double NtuOgColburn(double A, double yIn, double yOut, double xIn, double m)
    {
        var yStar = m * xIn;
        if (yOut <= yStar + 1e-15)
        {
            if (yOut < yStar) throw new InvalidOperationException("y_out below equilibrium with inlet liquid.");
            return double.PositiveInfinity;
        }
        var ratio = (yIn - yStar) / (yOut - yStar);
        if (Math.Abs(A - 1) < 1e-10)
            return (yIn - yOut) / (yOut - yStar);
        var invA = 1 / A;
        var arg = (1 - invA) * ratio + invA;
        if (arg <= 0) throw new InvalidOperationException($"NTU argument non-positive (A={A:G4}).");
        return Math.Log(arg) / (1 - invA);
    }

    public static double YOutFromNtu(double A, double nOg, double yIn, double xIn, double m)
    {
        var yStar = m * xIn;
        if (Math.Abs(A - 1) < 1e-10)
            return (yIn + nOg * yStar) / (nOg + 1);
        var invA = 1 / A;
        var expTerm = Math.Exp(nOg * (1 - invA));
        var ratio = (expTerm - invA) / (1 - invA);
        if (ratio <= 0) return yStar;
        return Math.Max(0, yStar + (yIn - yStar) / ratio);
    }

    public static ColumnResults Absorber(
        double G, double L, double yIn, double xIn, double m,
        string mode = "design",
        double? recoveryTarget = null,
        double? yOutTarget = null,
        double? packingHeightM = null,
        double? htuOgM = null,
        double packingSizeM = 0.025)
    {
        var res = new ColumnResults { Method = "ntu_htu", Mode = mode, Success = true, MEquilibriumSlope = m, GasInKmolH = G, LiquidInKmolH = L, YIn = yIn, XIn = xIn };
        if (G <= 0 || L <= 0 || m <= 0)
        {
            res.Success = false;
            res.Messages.Add("G, L, m must be positive");
            return res;
        }
        var A = L / (m * G);
        res.AbsorptionFactor = A;
        var hOg = htuOgM is > 0 ? htuOgM.Value : Math.Max(0.6, 10 * packingSizeM);
        res.HtuOgM = hOg;
        res.HtuOlM = hOg * A;

        try
        {
            if (mode == "design")
            {
                if (recoveryTarget is not null && yOutTarget is null)
                    yOutTarget = yIn * (1 - recoveryTarget.Value);
                if (yOutTarget is null)
                {
                    res.Success = false;
                    res.Messages.Add("Design requires recovery or y_out target");
                    return res;
                }
                var yOut = Math.Clamp(yOutTarget.Value, 0, yIn);
                var nOg = NtuOgColburn(A, yIn, yOut, xIn, m);
                res.NtuOg = nOg;
                res.NtuOl = nOg / A;
                res.PackingHeightM = hOg * nOg;
                res.YOut = yOut;
                res.Recovery = yIn > 0 ? (yIn - yOut) / yIn : 0;
                res.XOut = xIn + (G / L) * (yIn - yOut);
            }
            else
            {
                if (packingHeightM is not > 0)
                {
                    res.Success = false;
                    res.Messages.Add("Rating requires packing height > 0");
                    return res;
                }
                var nOg = packingHeightM.Value / hOg;
                res.NtuOg = nOg;
                res.NtuOl = nOg / A;
                res.PackingHeightM = packingHeightM;
                res.YOut = YOutFromNtu(A, nOg, yIn, xIn, m);
                res.Recovery = yIn > 0 ? (yIn - res.YOut) / yIn : 0;
                res.XOut = xIn + (G / L) * (yIn - res.YOut);
            }
            res.GasOutKmolH = G;
            res.LiquidOutKmolH = L;
            if (!double.IsFinite(res.PackingHeightM ?? double.NaN)) throw new InvalidOperationException("Infinite packing height");
            res.OperatingLineX = new List<double> { res.XIn, res.XOut };
            res.OperatingLineY = new List<double> { res.YOut, res.YIn };
            var xmax = Math.Max(Math.Max(res.XOut, res.XIn), 1e-9) * 1.1;
            res.EquilibriumLineX = new List<double> { 0, xmax };
            res.EquilibriumLineY = new List<double> { 0, m * xmax };
            res.Messages.Add($"NTU/HTU absorber: N_OG={res.NtuOg:G3}, H_OG={hOg:G3} m, Z={res.PackingHeightM:G3} m, recovery={res.Recovery:P2}");
        }
        catch (Exception ex)
        {
            res.Success = false;
            res.Messages.Add(ex.Message);
        }
        return res;
    }

    public static ColumnResults Stripper(
        double L, double G, double xIn, double yIn, double m,
        string mode = "design",
        double? recoveryTarget = null,
        double? xOutTarget = null,
        double? packingHeightM = null,
        double? htuOlM = null)
    {
        var res = new ColumnResults { Method = "ntu_htu", Mode = mode, Success = true, MEquilibriumSlope = m, GasInKmolH = G, LiquidInKmolH = L, XIn = xIn, YIn = yIn };
        if (G <= 0 || L <= 0 || m <= 0)
        {
            res.Success = false;
            res.Messages.Add("G, L, m must be positive");
            return res;
        }
        var S = m * G / L;
        res.StrippingFactor = S;
        var hOl = htuOlM is > 0 ? htuOlM.Value : 0.5;
        res.HtuOlM = hOl;

        try
        {
            double NtuOl(double s, double xin, double xout, double yin)
            {
                var xStar = yin / m;
                if (Math.Abs(s - 1) < 1e-10) return (xin - xout) / (xout - xStar);
                var ratio = (xin - xStar) / (xout - xStar);
                var inv = 1 / s;
                var arg = (1 - inv) * ratio + inv;
                if (arg <= 0) throw new InvalidOperationException("NTU_OL argument non-positive");
                return Math.Log(arg) / (1 - inv);
            }

            if (mode == "design")
            {
                if (recoveryTarget is not null && xOutTarget is null)
                    xOutTarget = xIn * (1 - recoveryTarget.Value);
                if (xOutTarget is null)
                {
                    res.Success = false;
                    res.Messages.Add("Design requires recovery or x_out target");
                    return res;
                }
                var xOut = Math.Clamp(xOutTarget.Value, 0, xIn);
                var nOl = NtuOl(S, xIn, xOut, yIn);
                res.NtuOl = nOl;
                res.NtuOg = S > 0 ? nOl * S : nOl;
                res.PackingHeightM = hOl * nOl;
                res.XOut = xOut;
                res.Recovery = xIn > 0 ? (xIn - xOut) / xIn : 0;
                res.YOut = yIn + (L / G) * (xIn - xOut);
            }
            else
            {
                if (packingHeightM is not > 0)
                {
                    res.Success = false;
                    res.Messages.Add("Rating requires packing height");
                    return res;
                }
                var nOl = packingHeightM.Value / hOl;
                res.NtuOl = nOl;
                res.PackingHeightM = packingHeightM;
                var xStar = yIn / m;
                double xOut;
                if (Math.Abs(S - 1) < 1e-10)
                    xOut = (xIn + nOl * xStar) / (nOl + 1);
                else
                {
                    var inv = 1 / S;
                    var expTerm = Math.Exp(nOl * (1 - inv));
                    var ratio = (expTerm - inv) / (1 - inv);
                    xOut = xStar + (xIn - xStar) / ratio;
                }
                res.XOut = Math.Max(0, xOut);
                res.Recovery = xIn > 0 ? (xIn - res.XOut) / xIn : 0;
                res.YOut = yIn + (L / G) * (xIn - res.XOut);
                res.NtuOg = S > 0 ? nOl * S : nOl;
            }
            res.GasOutKmolH = G;
            res.LiquidOutKmolH = L;
            if (!(res.PackingHeightM >= 0) || !double.IsFinite(res.PackingHeightM.Value)) throw new InvalidOperationException("Invalid packing height");
            res.Messages.Add($"NTU/HTU stripper: N_OL={res.NtuOl:G3}, Z={res.PackingHeightM:G3} m, recovery={res.Recovery:P2}");
        }
        catch (Exception ex)
        {
            res.Success = false;
            res.Messages.Add(ex.Message);
        }
        return res;
    }
}

