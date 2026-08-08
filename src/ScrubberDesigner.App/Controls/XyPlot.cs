using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Shapes;

namespace ScrubberDesigner.App.Controls;

/// <summary>Lightweight multi-series XY plot for operating / equilibrium lines.</summary>
public sealed class XyPlot : Canvas
{
    public sealed class Series
    {
        public required IReadOnlyList<double> X { get; init; }
        public required IReadOnlyList<double> Y { get; init; }
        public string Label { get; init; } = "";
        public Brush Stroke { get; init; } = Brushes.SteelBlue;
        public double Thickness { get; init; } = 2;
        public DoubleCollection? DashArray { get; init; }
    }

    private readonly List<Series> _series = new();
    private string _xLabel = "x";
    private string _yLabel = "y";
    private string _title = "";

    public XyPlot()
    {
        Background = Brushes.White;
        ClipToBounds = true;
        MinHeight = 220;
        SizeChanged += (_, _) => Redraw();
    }

    public void SetData(IEnumerable<Series> series, string title = "", string xLabel = "x", string yLabel = "y")
    {
        _series.Clear();
        _series.AddRange(series);
        _title = title;
        _xLabel = xLabel;
        _yLabel = yLabel;
        Redraw();
    }

    public void ClearPlot()
    {
        _series.Clear();
        Children.Clear();
    }

    private void Redraw()
    {
        Children.Clear();
        if (ActualWidth < 40 || ActualHeight < 40) return;

        const double padL = 52, padR = 16, padT = 28, padB = 40;
        var plotW = ActualWidth - padL - padR;
        var plotH = ActualHeight - padT - padB;
        if (plotW < 20 || plotH < 20) return;

        double xmin = 0, xmax = 1, ymin = 0, ymax = 1;
        var any = false;
        foreach (var s in _series)
        {
            for (var i = 0; i < Math.Min(s.X.Count, s.Y.Count); i++)
            {
                if (!any) { xmin = xmax = s.X[i]; ymin = ymax = s.Y[i]; any = true; }
                else
                {
                    xmin = Math.Min(xmin, s.X[i]); xmax = Math.Max(xmax, s.X[i]);
                    ymin = Math.Min(ymin, s.Y[i]); ymax = Math.Max(ymax, s.Y[i]);
                }
            }
        }
        if (!any) return;
        if (Math.Abs(xmax - xmin) < 1e-15) { xmin -= 0.5; xmax += 0.5; }
        if (Math.Abs(ymax - ymin) < 1e-15) { ymin -= 0.5; ymax += 0.5; }
        var dx = xmax - xmin; var dy = ymax - ymin;
        xmin -= 0.05 * dx; xmax += 0.05 * dx;
        ymin -= 0.05 * dy; ymax += 0.05 * dy;

        // Frame
        Children.Add(new Rectangle
        {
            Width = plotW, Height = plotH,
            Stroke = new SolidColorBrush(Color.FromRgb(0xE5, 0xE5, 0xE5)),
            Fill = Brushes.White,
            StrokeThickness = 1
        });
        SetLeft(Children[^1], padL);
        SetTop(Children[^1], padT);

        // Grid
        for (var g = 0; g <= 4; g++)
        {
            var gy = padT + plotH * g / 4;
            var gx = padL + plotW * g / 4;
            Children.Add(new Line
            {
                X1 = padL, X2 = padL + plotW, Y1 = gy, Y2 = gy,
                Stroke = new SolidColorBrush(Color.FromRgb(0xF0, 0xF0, 0xF0)), StrokeThickness = 1
            });
            Children.Add(new Line
            {
                X1 = gx, X2 = gx, Y1 = padT, Y2 = padT + plotH,
                Stroke = new SolidColorBrush(Color.FromRgb(0xF0, 0xF0, 0xF0)), StrokeThickness = 1
            });
        }

        Point Map(double x, double y) => new(
            padL + (x - xmin) / (xmax - xmin) * plotW,
            padT + (1 - (y - ymin) / (ymax - ymin)) * plotH);

        foreach (var s in _series)
        {
            var n = Math.Min(s.X.Count, s.Y.Count);
            if (n < 2) continue;
            var geo = new StreamGeometry();
            using (var ctx = geo.Open())
            {
                var p0 = Map(s.X[0], s.Y[0]);
                ctx.BeginFigure(p0, false, false);
                for (var i = 1; i < n; i++)
                    ctx.LineTo(Map(s.X[i], s.Y[i]), true, false);
            }
            geo.Freeze();
            Children.Add(new Path
            {
                Data = geo,
                Stroke = s.Stroke,
                StrokeThickness = s.Thickness,
                StrokeDashArray = s.DashArray,
                StrokeLineJoin = PenLineJoin.Round
            });
        }

        // Labels
        void AddText(string text, double x, double y, double size = 11, FontWeight? w = null, Brush? brush = null)
        {
            var tb = new TextBlock
            {
                Text = text, FontSize = size, FontWeight = w ?? FontWeights.Normal,
                Foreground = brush ?? new SolidColorBrush(Color.FromRgb(0x5C, 0x5C, 0x5C))
            };
            Children.Add(tb);
            SetLeft(tb, x);
            SetTop(tb, y);
        }

        if (!string.IsNullOrEmpty(_title))
            AddText(_title, padL, 6, 13, FontWeights.SemiBold, new SolidColorBrush(Color.FromRgb(0x1A, 0x1A, 0x1A)));
        AddText(_xLabel, padL + plotW / 2 - 10, ActualHeight - 22, 11);
        AddText(_yLabel, 8, padT + plotH / 2 - 8, 11);

        // Axis extents
        AddText(xmin.ToString("G3"), padL, padT + plotH + 6, 10);
        AddText(xmax.ToString("G3"), padL + plotW - 28, padT + plotH + 6, 10);
        AddText(ymax.ToString("G3"), 8, padT - 2, 10);
        AddText(ymin.ToString("G3"), 8, padT + plotH - 12, 10);

        // Legend
        double lx = padL + 8, ly = padT + 8;
        foreach (var s in _series.Where(s => !string.IsNullOrEmpty(s.Label)))
        {
            Children.Add(new Line { X1 = lx, X2 = lx + 18, Y1 = ly + 7, Y2 = ly + 7, Stroke = s.Stroke, StrokeThickness = 2, StrokeDashArray = s.DashArray });
            AddText(s.Label, lx + 22, ly, 11);
            ly += 16;
        }
    }
}
