using ScrubberDesigner.Domain.Models;

namespace ScrubberDesigner.Domain.Calculations;

/// <summary>
/// Analytical Kremser absorption/stripping factor methods (dilute systems).
/// Sources: Kremser 1930; Treybal; McCabe, Smith &amp; Harriott.
/// </summary>
public static class Kremser
{
    public static double AbsorptionFactor(double L, double G, double m)
    {
        if (G <= 0 || m <= 0) throw new ArgumentException("G and m must be positive.");
        return L / (m * G);
    }

    public static double StrippingFactor(double L, double G, double m)
    {
        if (L <= 0) throw new ArgumentException("L must be positive.");
        return m * G / L;
    }

    public static double Phi(double A, double N)
    {
        if (N < 0) throw new ArgumentException("N must be non-negative.");
        if (Math.Abs(A - 1.0) < 1e-12) return N > 0 ? N / (N + 1.0) : 0;
        if (A <= 0) return 0;
        double aNp1;
        try { aNp1 = Math.Pow(A, N + 1); }
        catch { return A > 1 ? 1 : 0; }
        if (double.IsInfinity(aNp1)) return A > 1 ? 1 : 0;
        var denom = aNp1 - 1;
        if (Math.Abs(denom) < 1e-30) return N / (N + 1);
        return (aNp1 - A) / denom;
    }

    public static (double Recovery, double YOut, double XOut) RecoveryAbsorber(
        double A, double N, double yIn, double xIn, double m)
    {
        var yStar = m * xIn;
        var denom = yIn - yStar;
        if (denom <= 0) return (0, yIn, xIn);
        var phi = Phi(A, N);
        var yOut = Math.Max(0, yIn - phi * denom);
        var lg = A * m;
        var xOut = lg <= 0 ? xIn : xIn + (yIn - yOut) / lg;
        var recovery = yIn > 0 ? (yIn - yOut) / yIn : 0;
        return (recovery, yOut, xOut);
    }

    public static (double Recovery, double XOut, double YOut) RecoveryStripper(
        double S, double N, double xIn, double yIn, double m)
    {
        if (m <= 0) throw new ArgumentException("m must be positive.");
        var xStar = yIn / m;
        var denom = xIn - xStar;
        if (denom <= 0) return (0, xIn, yIn);
        var phi = Phi(S, N);
        var xOut = Math.Max(0, xIn - phi * denom);
        var gl = S / m;
        var yOut = gl <= 0 ? yIn : yIn + (xIn - xOut) / gl;
        var recovery = xIn > 0 ? (xIn - xOut) / xIn : 0;
        return (recovery, xOut, yOut);
    }

    public static double NStagesAbsorber(double A, double yIn, double yOut, double xIn, double m)
    {
        var yStar = m * xIn;
        if (yIn <= yStar) return 0;
        var phi = (yIn - yOut) / (yIn - yStar);
        if (phi >= 1 - 1e-15)
        {
            if (A <= 1 + 1e-12)
                throw new InvalidOperationException("Target recovery requires A > 1 for finite stages near complete absorption.");
            throw new InvalidOperationException("Target reaches or crosses the equilibrium pinch.");
        }
        if (phi <= 0) return 0;
        if (Math.Abs(A - 1) < 1e-12) return phi / (1 - phi);
        var num = A - phi;
        var den = 1 - phi;
        if (den <= 0 || num <= 0)
            throw new InvalidOperationException($"Infeasible Kremser absorber: A={A:G4}, φ={phi:G4}");
        return Math.Max(0, Math.Log(num / den) / Math.Log(A) - 1);
    }

    public static double NStagesStripper(double S, double xIn, double xOut, double yIn, double m)
    {
        var xStar = yIn / m;
        if (xIn <= xStar) return 0;
        var phi = (xIn - xOut) / (xIn - xStar);
        if (phi >= 1 - 1e-15)
        {
            if (S <= 1 + 1e-12)
                throw new InvalidOperationException("Target strip recovery requires S > 1 for finite stages near complete stripping.");
            throw new InvalidOperationException("Target reaches or crosses the equilibrium pinch.");
        }
        if (phi <= 0) return 0;
        if (Math.Abs(S - 1) < 1e-12) return phi / (1 - phi);
        var num = S - phi;
        var den = 1 - phi;
        if (den <= 0 || num <= 0)
            throw new InvalidOperationException($"Infeasible Kremser stripper: S={S:G4}, φ={phi:G4}");
        return Math.Max(0, Math.Log(num / den) / Math.Log(S) - 1);
    }

    /// <summary>Rich-end pinch L_min for infinite stages.</summary>
    public static double LMinAbsorber(double G, double yIn, double yOut, double xIn, double m)
    {
        var xOutMax = yIn / m;
        var dx = xOutMax - xIn;
        if (dx <= 1e-15)
            throw new InvalidOperationException("Cannot compute L_min: liquid already at/above equilibrium with inlet gas.");
        return G * (yIn - yOut) / dx;
    }

    public static double VMinStripper(double L, double xIn, double xOut, double yIn, double m)
    {
        var yOutMax = m * xIn;
        var dy = yOutMax - yIn;
        if (dy <= 1e-15)
            throw new InvalidOperationException("Cannot compute V_min: gas already at/above equilibrium with inlet liquid.");
        return L * (xIn - xOut) / dy;
    }

    public static double SolveAFromPhiN(double phi, double N)
    {
        if (N <= 0) throw new ArgumentException("N must be positive.");
        if (phi <= 0) return 0;
        if (phi >= 1 - 1e-15) throw new InvalidOperationException("φ too close to 1.");
        var phiAt1 = N / (N + 1);
        if (Math.Abs(phi - phiAt1) < 1e-12) return 1;

        double F(double A) => Phi(A, N) - phi;
        double lo = 1e-8, hi = 1e4;
        var flo = F(lo);
        var fhi = F(hi);
        if (flo * fhi > 0)
        {
            foreach (var h in new[] { 10.0, 100, 1000, 1e5, 1e6 })
            {
                hi = h; fhi = F(hi);
                if (flo * fhi <= 0) break;
            }
            if (flo * fhi > 0) throw new InvalidOperationException($"Cannot bracket A for φ={phi}, N={N}");
        }
        for (var i = 0; i < 80; i++)
        {
            var mid = 0.5 * (lo + hi);
            var fm = F(mid);
            if (Math.Abs(fm) < 1e-12 || hi - lo < 1e-10) return mid;
            if (flo * fm <= 0) { hi = mid; fhi = fm; }
            else { lo = mid; flo = fm; }
        }
        return 0.5 * (lo + hi);
    }

    private static void BuildLines(double xIn, double xOut, double yLean, double yRich, double m,
        out List<double> opX, out List<double> opY, out List<double> eqX, out List<double> eqY)
    {
        const int n = 50;
        opX = new List<double>(n);
        opY = new List<double>(n);
        eqX = new List<double>(n);
        eqY = new List<double>(n);
        for (var i = 0; i < n; i++)
        {
            var t = i / (double)(n - 1);
            var x = xIn + (xOut - xIn) * t;
            opX.Add(x);
            opY.Add(Math.Abs(xOut - xIn) < 1e-15
                ? yLean
                : yLean + (yRich - yLean) * (x - xIn) / (xOut - xIn));
            var xmax = Math.Max(Math.Max(xOut, xIn), 1e-9) * 1.1;
            var xe = xmax * t;
            eqX.Add(xe);
            eqY.Add(m * xe);
        }
    }

    public static ColumnResults Absorber(
        double G, double L, double yIn, double xIn, double m,
        double? N = null, double? yOutTarget = null, double? recoveryTarget = null,
        string mode = "rating")
    {
        var res = new ColumnResults { Method = "kremser", Mode = mode, Success = true, MEquilibriumSlope = m, GasInKmolH = G, LiquidInKmolH = L, YIn = yIn, XIn = xIn };
        if (m <= 0 || G <= 0)
        {
            res.Success = false;
            res.Messages.Add("m and G must be positive");
            return res;
        }
        if (recoveryTarget is not null && yOutTarget is null)
            yOutTarget = yIn * (1 - recoveryTarget.Value);

        try
        {
            double yOut, xOut, rec, A;
            if (mode == "design")
            {
                if (yOutTarget is null)
                {
                    res.Success = false;
                    res.Messages.Add("Design mode requires recovery or y_out target");
                    return res;
                }
                yOutTarget = Math.Clamp(yOutTarget.Value, 0, yIn);
                res.LMinKmolH = LMinAbsorber(G, yIn, yOutTarget.Value, xIn, m);

                if (N is not null && L > 0)
                {
                    A = AbsorptionFactor(L, G, m);
                    (rec, yOut, xOut) = RecoveryAbsorber(A, N.Value, yIn, xIn, m);
                    res.NStages = N.Value;
                    res.NStagesActual = (int)Math.Ceiling(N.Value - 1e-12);
                }
                else if (N is not null)
                {
                    var yStar = m * xIn;
                    var phi = (yIn - yStar) > 0 ? (yIn - yOutTarget.Value) / (yIn - yStar) : 0;
                    A = SolveAFromPhiN(phi, N.Value);
                    L = A * m * G;
                    res.LiquidInKmolH = L;
                    (rec, yOut, xOut) = RecoveryAbsorber(A, N.Value, yIn, xIn, m);
                    res.NStages = N.Value;
                    res.NStagesActual = (int)Math.Ceiling(N.Value - 1e-12);
                }
                else
                {
                    if (L <= 0)
                    {
                        res.Success = false;
                        res.Messages.Add("Design requires L or N");
                        return res;
                    }
                    A = AbsorptionFactor(L, G, m);
                    var nCalc = NStagesAbsorber(A, yIn, yOutTarget.Value, xIn, m);
                    res.NStages = nCalc;
                    res.NStagesActual = (int)Math.Ceiling(nCalc - 1e-12);
                    yOut = yOutTarget.Value;
                    var lg = L / G;
                    xOut = lg > 0 ? xIn + (yIn - yOut) / lg : xIn;
                    rec = yIn > 0 ? (yIn - yOut) / yIn : 0;
                }
            }
            else
            {
                if (N is null || L <= 0)
                {
                    res.Success = false;
                    res.Messages.Add("Rating requires N and L > 0");
                    return res;
                }
                A = AbsorptionFactor(L, G, m);
                (rec, yOut, xOut) = RecoveryAbsorber(A, N.Value, yIn, xIn, m);
                res.NStages = N.Value;
                res.NStagesActual = (int)Math.Ceiling(N.Value - 1e-12);
                try { res.LMinKmolH = LMinAbsorber(G, yIn, yIn * 0.01, xIn, m); } catch { /* optional */ }
            }

            res.AbsorptionFactor = A;
            res.Recovery = rec;
            res.YOut = yOut;
            res.XOut = xOut;
            res.GasOutKmolH = G;
            res.LiquidOutKmolH = L;
            res.LiquidInKmolH = L;
            BuildLines(xIn, xOut, yOut, yIn, m, out var ox, out var oy, out var ex, out var ey);
            res.OperatingLineX = ox; res.OperatingLineY = oy;
            res.EquilibriumLineX = ex; res.EquilibriumLineY = ey;
            FillProfile(res, xIn, xOut, yOut, yIn, m);
            res.Messages.Add($"Kremser absorber: A={res.AbsorptionFactor:G4}, N={res.NStages:G3}, recovery={res.Recovery:P2}");
            if (res.AbsorptionFactor < 1)
                res.Warnings.Add("Absorption factor A < 1: recovery limited even with many stages");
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
        double? N = null, double? xOutTarget = null, double? recoveryTarget = null,
        string mode = "rating")
    {
        var res = new ColumnResults { Method = "kremser", Mode = mode, Success = true, MEquilibriumSlope = m, GasInKmolH = G, LiquidInKmolH = L, XIn = xIn, YIn = yIn };
        if (m <= 0 || L <= 0)
        {
            res.Success = false;
            res.Messages.Add("m and L must be positive");
            return res;
        }
        if (recoveryTarget is not null && xOutTarget is null)
            xOutTarget = xIn * (1 - recoveryTarget.Value);

        try
        {
            double xOut, yOut, rec, S;
            if (mode == "design")
            {
                if (xOutTarget is null)
                {
                    res.Success = false;
                    res.Messages.Add("Design requires recovery or x_out target");
                    return res;
                }
                xOutTarget = Math.Clamp(xOutTarget.Value, 0, xIn);
                res.VMinKmolH = VMinStripper(L, xIn, xOutTarget.Value, yIn, m);

                if (N is not null && G > 0)
                {
                    S = StrippingFactor(L, G, m);
                    (rec, xOut, yOut) = RecoveryStripper(S, N.Value, xIn, yIn, m);
                    res.NStages = N.Value;
                    res.NStagesActual = (int)Math.Ceiling(N.Value - 1e-12);
                }
                else if (N is not null)
                {
                    var xStar = yIn / m;
                    var phi = (xIn - xStar) > 0 ? (xIn - xOutTarget.Value) / (xIn - xStar) : 0;
                    S = SolveAFromPhiN(phi, N.Value);
                    G = S * L / m;
                    res.GasInKmolH = G;
                    (rec, xOut, yOut) = RecoveryStripper(S, N.Value, xIn, yIn, m);
                    res.NStages = N.Value;
                    res.NStagesActual = (int)Math.Ceiling(N.Value - 1e-12);
                }
                else
                {
                    if (G <= 0)
                    {
                        res.Success = false;
                        res.Messages.Add("Design requires G or N");
                        return res;
                    }
                    S = StrippingFactor(L, G, m);
                    var nCalc = NStagesStripper(S, xIn, xOutTarget.Value, yIn, m);
                    res.NStages = nCalc;
                    res.NStagesActual = (int)Math.Ceiling(nCalc - 1e-12);
                    xOut = xOutTarget.Value;
                    var gl = G / L;
                    yOut = gl > 0 ? yIn + (xIn - xOut) / gl : yIn;
                    rec = xIn > 0 ? (xIn - xOut) / xIn : 0;
                }
            }
            else
            {
                if (N is null || G <= 0)
                {
                    res.Success = false;
                    res.Messages.Add("Rating requires N and G > 0");
                    return res;
                }
                S = StrippingFactor(L, G, m);
                (rec, xOut, yOut) = RecoveryStripper(S, N.Value, xIn, yIn, m);
                res.NStages = N.Value;
                res.NStagesActual = (int)Math.Ceiling(N.Value - 1e-12);
            }

            res.StrippingFactor = S;
            res.Recovery = rec;
            res.XOut = xOut;
            res.YOut = yOut;
            res.GasOutKmolH = G;
            res.LiquidOutKmolH = L;
            BuildLines(xIn, xOut, yOut, yIn, m, out var ox, out var oy, out var ex, out var ey);
            res.OperatingLineX = ox; res.OperatingLineY = oy;
            res.EquilibriumLineX = ex; res.EquilibriumLineY = ey;
            FillProfile(res, xIn, xOut, yOut, yIn, m);
            res.Messages.Add($"Kremser stripper: S={res.StrippingFactor:G4}, N={res.NStages:G3}, recovery={res.Recovery:P2}");
            if (res.StrippingFactor < 1)
                res.Warnings.Add("Stripping factor S < 1: recovery limited even with many stages");
        }
        catch (Exception ex)
        {
            res.Success = false;
            res.Messages.Add(ex.Message);
        }
        return res;
    }

    private static void FillProfile(ColumnResults res, double xIn, double xOut, double yTop, double yBot, double m)
    {
        var n = Math.Max(2, res.NStagesActual ?? 8);
        for (var i = 0; i <= n; i++)
        {
            var t = i / (double)n;
            res.Profile.StageOrZ.Add(i);
            res.Profile.Y.Add(yTop + (yBot - yTop) * t);
            res.Profile.X.Add(xIn + (xOut - xIn) * t);
            res.Profile.YEq.Add(m * (xIn + (xOut - xIn) * t));
        }
    }
}

