using ScrubberDesigner.Domain.Models;

namespace ScrubberDesigner.Domain.Calculations;

public static class StageByStage
{
    private static (double LOut, double XOut, double GOut, double YOut) SolveStage(
        double lPrev, double xPrev, double gNext, double yNext, double m, double inertG, double inertL)
    {
        double Residual(double x)
        {
            x = Math.Clamp(x, 0, 0.999);
            var y = Math.Min(m * x, 0.999);
            var lOut = inertL / Math.Max(1 - x, 1e-12);
            var gOut = inertG / Math.Max(1 - y, 1e-12);
            return lPrev * xPrev + gNext * yNext - (lOut * x + gOut * y);
        }

        double lo = 0, hi = 0.95;
        var found = false;
        foreach (var ht in new[] { 0.5, 0.8, 0.9, 0.95, 0.99 })
        {
            if (Residual(lo) * Residual(ht) <= 0) { hi = ht; found = true; break; }
        }
        double x;
        if (!found)
        {
            x = xPrev;
            for (var i = 0; i < 40; i++)
            {
                var y = Math.Min(m * x, 0.999);
                var lOut = inertL / Math.Max(1 - x, 1e-12);
                var gOut = inertG / Math.Max(1 - y, 1e-12);
                var xNew = Math.Clamp((lPrev * xPrev + gNext * yNext - gOut * y) / Math.Max(lOut, 1e-12), 0, 0.999);
                if (Math.Abs(xNew - x) < 1e-12) { x = xNew; break; }
                x = 0.5 * x + 0.5 * xNew;
            }
        }
        else
        {
            x = 0.5 * (lo + hi);
            for (var i = 0; i < 80; i++)
            {
                var mid = 0.5 * (lo + hi);
                var rm = Residual(mid);
                if (Math.Abs(rm) < 1e-12 || hi - lo < 1e-14) { x = mid; break; }
                if (Residual(lo) * rm <= 0) hi = mid; else lo = mid;
                x = mid;
            }
        }
        var yf = Math.Min(m * x, 0.999);
        return (inertL / Math.Max(1 - x, 1e-12), x, inertG / Math.Max(1 - yf, 1e-12), yf);
    }

    public static ColumnResults Absorber(double gIn, double lIn, double yIn, double xIn, double m, int n)
    {
        var res = new ColumnResults
        {
            Method = "stage_by_stage", Mode = "rating", Success = true,
            MEquilibriumSlope = m, GasInKmolH = gIn, LiquidInKmolH = lIn,
            YIn = yIn, XIn = xIn, NStages = n, NStagesActual = n
        };
        if (n < 1 || gIn <= 0 || lIn <= 0)
        {
            res.Success = false;
            res.Messages.Add("N>=1 and positive flows required");
            return res;
        }

        var inertG = gIn * (1 - yIn);
        var inertL = lIn * (1 - xIn);
        var y = new double[n + 2];
        var x = new double[n + 1];
        var g = new double[n + 2];
        var l = new double[n + 1];
        y[n + 1] = yIn; g[n + 1] = gIn; x[0] = xIn; l[0] = lIn;
        for (var i = 1; i <= n; i++) y[i] = yIn * 0.1 + (yIn - yIn * 0.1) * i / (n + 1.0);

        for (var iter = 0; iter < 200; iter++)
        {
            var maxDy = 0.0;
            var lPrev = lIn; var xPrev = xIn;
            for (var stage = 1; stage <= n; stage++)
            {
                var yNext = stage < n ? y[stage + 1] : yIn;
                var gNext = inertG / Math.Max(1 - yNext, 1e-12);
                var (lOut, xOut, gOut, yOut) = SolveStage(lPrev, xPrev, gNext, yNext, m, inertG, inertL);
                maxDy = Math.Max(maxDy, Math.Abs(yOut - y[stage]));
                y[stage] = 0.5 * y[stage] + 0.5 * yOut;
                x[stage] = xOut; l[stage] = lOut; g[stage] = gOut;
                lPrev = lOut; xPrev = xOut;
            }
            if (maxDy < 1e-10) break;
            if (iter == 199) { res.Success=false; res.Messages.Add("Stage-by-stage absorber did not fully converge"); }
        }

        res.YOut = y[1]; res.XOut = x[n];
        res.GasOutKmolH = g[1]; res.LiquidOutKmolH = l[n];
        res.Recovery = gIn * yIn > 0 ? Math.Clamp((gIn * yIn - g[1] * y[1]) / (gIn * yIn), 0, 1) : 0;
        res.AbsorptionFactor = m * gIn > 0 ? lIn / (m * gIn) : null;
        res.OperatingLineX = new List<double> { xIn, res.XOut };
        res.OperatingLineY = new List<double> { res.YOut, yIn };
        res.Messages.Add($"Stage-by-stage absorber: N={n}, recovery={res.Recovery:P2}, y_out={res.YOut:G4}");
        return res;
    }

    public static ColumnResults Stripper(double lIn, double gIn, double xIn, double yIn, double m, int n)
    {
        var res = new ColumnResults
        {
            Method = "stage_by_stage", Mode = "rating", Success = true,
            MEquilibriumSlope = m, GasInKmolH = gIn, LiquidInKmolH = lIn,
            XIn = xIn, YIn = yIn, NStages = n, NStagesActual = n
        };
        if (n < 1 || lIn <= 0 || gIn <= 0)
        {
            res.Success = false;
            res.Messages.Add("N>=1 and positive flows required");
            return res;
        }
        var inertL = lIn * (1 - xIn);
        var inertG = gIn * (1 - yIn);
        var x = new double[n + 1];
        var y = new double[n + 2];
        x[0] = xIn; y[n + 1] = yIn;
        for (var i = 1; i <= n; i++) x[i] = xIn * (1 - i / (n + 1.0));

        for (var iter = 0; iter < 200; iter++)
        {
            var maxDx = 0.0;
            var lPrev = lIn; var xPrev = xIn;
            for (var stage = 1; stage <= n; stage++)
            {
                var yNext = stage < n ? y[stage + 1] : yIn;
                var gNext = inertG / Math.Max(1 - yNext, 1e-12);
                var (lOut, xOut, gOut, yOut) = SolveStage(lPrev, xPrev, gNext, yNext, m, inertG, inertL);
                maxDx = Math.Max(maxDx, Math.Abs(xOut - x[stage]));
                x[stage] = 0.5 * x[stage] + 0.5 * xOut;
                y[stage] = yOut;
                lPrev = lOut; xPrev = xOut;
            }
            if (maxDx < 1e-10) break;
            if (iter == 199) { res.Success=false; res.Messages.Add("Stage-by-stage stripper did not fully converge"); }
        }

        res.XOut = x[n]; res.YOut = y[1];
        res.GasOutKmolH = inertG / Math.Max(1 - res.YOut, 1e-12);
        res.LiquidOutKmolH = inertL / Math.Max(1 - res.XOut, 1e-12);
        res.Recovery = lIn * xIn > 0 ? Math.Clamp((lIn * xIn - res.LiquidOutKmolH * res.XOut) / (lIn * xIn), 0, 1) : 0;
        res.StrippingFactor = lIn > 0 ? m * gIn / lIn : null;
        res.Messages.Add($"Stage-by-stage stripper: N={n}, recovery={res.Recovery:P2}, x_out={res.XOut:G4}");
        return res;
    }
}

