using System.Globalization;
using System.IO;
using System.Text.Json;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using Microsoft.Win32;
using ScrubberDesigner.App.Controls;
using ScrubberDesigner.Domain.Data;
using ScrubberDesigner.Domain.Models;
using ScrubberDesigner.Domain.Services;

namespace ScrubberDesigner.App;

public partial class MainWindow : Window
{
    private readonly CalculationService _svc = new();
    private ColumnResults? _lastColumn;
    private CascadeResults? _lastCascade;
    private readonly JsonSerializerOptions _jsonOpts = new() { WriteIndented = true };

    public MainWindow()
    {
        InitializeComponent();
        if(Environment.GetCommandLineArgs().Contains("--smoke")) Loaded += (_,_) => { new Studio().Test(); RunCalculation(); Environment.Exit(_lastColumn?.Success==true?0:1); };
        InputBindings.Add(new KeyBinding(new RelayCommand(RunCalculation), new KeyGesture(Key.F5)));

        foreach (var c in _svc.Library.List())
        {
            CmbSolute.Items.Add(c.Id);
            CmbSolvent.Items.Add(c.Id);
        }
        CmbSolute.Text = "H2S";
        CmbSolvent.Text = "MDEA";

        LstPresets.ItemsSource = _svc.ListPresets();
        GridComponents.ItemsSource = _svc.Library.List();

        TrySetIcon();
        UpdateModePanels();
        DesignTarget_Changed(this, new RoutedEventArgs());
        ShowPage(PageWorkspace);
        PageTitle.Text = "Design workspace";
        PageSubtitle.Text = "Set inlet gas and clean-gas target — solvent rate and equipment size are calculated for you.";
    }

    private void TrySetIcon()
    {
        try
        {
            var candidates = new[]
            {
                Path.Combine(AppContext.BaseDirectory, "Assets", "icon.ico"),
                Path.Combine(AppContext.BaseDirectory, "icon.ico"),
                Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "..", "..", "..", "..", "..", "assets", "icon.ico")),
            };
            foreach (var p in candidates)
            {
                if (File.Exists(p))
                {
                    Icon = System.Windows.Media.Imaging.BitmapFrame.Create(new Uri(p));
                    break;
                }
            }
        }
        catch { /* optional */ }
    }

    private void Nav_Checked(object sender, RoutedEventArgs e)
    {
        if (!IsLoaded) return;
        if (Equals(sender, NavWorkspace)) { PageTitle.Text = "Design workspace"; PageSubtitle.Text = "Set inlet gas and clean-gas target — solvent rate and equipment size are calculated for you."; ShowPage(PageWorkspace); }
        else if (Equals(sender, NavPresets)) { PageTitle.Text = "Presets"; PageSubtitle.Text = "Load ready-to-run industrial and textbook cases."; ShowPage(PagePresets); }
        else if (Equals(sender, NavComponents)) { PageTitle.Text = "Components"; PageSubtitle.Text = "Built-in pure-component library and Henry data."; ShowPage(PageComponents); }
        else if (Equals(sender, NavResults)) { PageTitle.Text = "Results"; PageSubtitle.Text = "Key metrics, McCabe–Thiele-style plot, and full report."; ShowPage(PageResults); }
        else if (Equals(sender, NavAbout)) { PageTitle.Text = "About"; PageSubtitle.Text = "Architecture and engineering notes."; ShowPage(PageAbout); }
    }

    private void ShowPage(UIElement page)
    {
        PageWorkspace.Visibility = Visibility.Collapsed;
        PagePresets.Visibility = Visibility.Collapsed;
        PageComponents.Visibility = Visibility.Collapsed;
        PageResults.Visibility = Visibility.Collapsed;
        PageAbout.Visibility = Visibility.Collapsed;
        page.Visibility = Visibility.Visible;
    }

    private void CmbSystemType_SelectionChanged(object sender, SelectionChangedEventArgs e)
    {
        if (CascadeCard is null) return;
        var tag = (CmbSystemType.SelectedItem as ComboBoxItem)?.Tag?.ToString();
        CascadeCard.Visibility = tag == "Cascade" ? Visibility.Visible : Visibility.Collapsed;
    }

    private void CmbMode_SelectionChanged(object sender, SelectionChangedEventArgs e)
    {
        if (!IsLoaded) return;
        UpdateModePanels();
    }

    private void DesignTarget_Changed(object sender, RoutedEventArgs e)
    {
        if (TxtRecovery is null || TxtYOut is null) return;
        var useRecovery = RbTargetRecovery?.IsChecked != false;
        TxtRecovery.IsEnabled = useRecovery;
        TxtYOut.IsEnabled = !useRecovery;
        if (PanelRecovery is not null) PanelRecovery.Opacity = useRecovery ? 1 : 0.55;
        if (PanelYOut is not null) PanelYOut.Opacity = useRecovery ? 0.55 : 1;
    }

    private void UpdateModePanels()
    {
        if (PanelRatingLiquid is null || CmbMode is null) return;
        var mode = (CmbMode.SelectedItem as ComboBoxItem)?.Tag?.ToString() ?? "Design";
        var isRating = mode == "Rating";
        PanelRatingLiquid.Visibility = isRating ? Visibility.Visible : Visibility.Collapsed;
        // Design always auto-sizes solvent from L_min × factor unless rating
        if (ChkUseMinFactor is not null)
            ChkUseMinFactor.IsChecked = !isRating;
    }

    private void LstPresets_SelectionChanged(object sender, SelectionChangedEventArgs e)
    {
        if (LstPresets.SelectedItem is not PresetInfo p) return;
        PresetTitle.Text = p.Name;
        PresetBody.Text = $"{p.Description}\n\nSystem type: {p.SystemType}\nPreset id: {p.Id}\n\n" +
                          "Assumptions and correlations are documented in the domain preset builders. " +
                          "Amine cases use effective Henry constants for screening.";
    }

    private void BtnLoadPreset_Click(object sender, RoutedEventArgs e)
    {
        if (LstPresets.SelectedItem is not PresetInfo p)
        {
            MessageBox.Show(this, "Select a preset first.", "Presets", MessageBoxButton.OK, MessageBoxImage.Information);
            return;
        }
        try
        {
            var (type, model, info) = _svc.LoadPreset(p.Id);
            ApplyPresetToForm(type, model);
            StatusText.Text = $"Loaded: {info.Name}";
            NavWorkspace.IsChecked = true;
            RunCalculation();
        }
        catch (Exception ex)
        {
            MessageBox.Show(this, ex.Message, "Preset error", MessageBoxButton.OK, MessageBoxImage.Error);
        }
    }

    private void ApplyPresetToForm(SystemType type, object model)
    {
        SelectComboByTag(CmbSystemType, type.ToString());
        if (type == SystemType.Cascade && model is AbsorberStripperCascade cas)
        {
            ApplyAbsorberFields(cas.Absorber);
            TxtLean.Text = (cas.LeanLoading ?? 0.01).ToString(CultureInfo.InvariantCulture);
            TxtRichMax.Text = (cas.RichLoadingMax ?? 0.45).ToString(CultureInfo.InvariantCulture);
            TxtStripT.Text = (cas.Stripper.TemperatureK - 273.15).ToString("G5", CultureInfo.InvariantCulture);
        }
        else if (model is Absorber abs)
        {
            ApplyAbsorberFields(abs);
        }
        else if (model is Stripper str)
        {
            SelectComboByTag(CmbSystemType, "Stripper");
            SelectComboByTag(CmbMode, str.Mode.ToString());
            SelectComboByTag(CmbMethod, str.Method.ToString());
            CmbSolute.Text = str.SoluteId;
            CmbSolvent.Text = str.SolventId;
            TxtTempC.Text = (str.TemperatureK - 273.15).ToString("G5", CultureInfo.InvariantCulture);
            TxtPressureKPa.Text = (str.PressurePa / 1000).ToString("G6", CultureInfo.InvariantCulture);
            TxtGasFlow.Text = (str.GasRateKmolH ?? str.GasIn.TotalFlowKmolH).ToString("G6", CultureInfo.InvariantCulture);
            TxtYIn.Text = str.GasIn.MoleFraction(str.SoluteId).ToString("G6", CultureInfo.InvariantCulture);
            TxtLiqFlow.Text = str.LiquidIn.TotalFlowKmolH.ToString("G6", CultureInfo.InvariantCulture);
            TxtXIn.Text = str.LiquidIn.MoleFraction(str.SoluteId).ToString("G6", CultureInfo.InvariantCulture);
            TxtRecovery.Text = (str.RecoveryTarget ?? 0.95).ToString(CultureInfo.InvariantCulture);
            TxtStages.Text = (str.NStages ?? 0).ToString(CultureInfo.InvariantCulture);
            TxtFactor.Text = str.StripFactor.ToString(CultureInfo.InvariantCulture);
        }
    }

    private void ApplyAbsorberFields(Absorber a)
    {
        SelectComboByTag(CmbMode, a.Mode.ToString());
        SelectComboByTag(CmbMethod, a.Method.ToString());
        CmbSolute.Text = a.SoluteId;
        CmbSolvent.Text = a.SolventId;
        TxtTempC.Text = (a.TemperatureK - 273.15).ToString("G5", CultureInfo.InvariantCulture);
        TxtPressureKPa.Text = (a.PressurePa / 1000).ToString("G6", CultureInfo.InvariantCulture);
        TxtGasFlow.Text = a.GasIn.TotalFlowKmolH.ToString("G6", CultureInfo.InvariantCulture);
        TxtYIn.Text = a.GasIn.MoleFraction(a.SoluteId).ToString("G6", CultureInfo.InvariantCulture);
        TxtLiqFlow.Text = (a.LiquidRateKmolH ?? a.LiquidIn.TotalFlowKmolH).ToString("G6", CultureInfo.InvariantCulture);
        TxtXIn.Text = a.LiquidIn.MoleFraction(a.SoluteId).ToString("G6", CultureInfo.InvariantCulture);
        TxtRecovery.Text = (a.RecoveryTarget ?? 0.95).ToString(CultureInfo.InvariantCulture);
        if (a.OutletMoleFractionTarget is double yot)
            TxtYOut.Text = yot.ToString("G6", CultureInfo.InvariantCulture);
        else if (a.RecoveryTarget is double rec)
            TxtYOut.Text = (a.GasIn.MoleFraction(a.SoluteId) * (1 - rec)).ToString("G6", CultureInfo.InvariantCulture);
        RbTargetRecovery.IsChecked = true;
        TxtStages.Text = (a.NStages ?? 0).ToString(CultureInfo.InvariantCulture);
        TxtFactor.Text = a.SolventFactor.ToString(CultureInfo.InvariantCulture);
        TxtPackHeight.Text = (a.PackingHeightM ?? 0).ToString(CultureInfo.InvariantCulture);
        TxtHtu.Text = (a.Packing.HtuOgM ?? 0.6).ToString(CultureInfo.InvariantCulture);
        TxtTrayEff.Text = a.TrayEfficiency.ToString(CultureInfo.InvariantCulture);
        ChkPacked.IsChecked = a.IsPacked;
        ChkUseMinFactor.IsChecked = a.LiquidRateKmolH is null || a.Mode == ColumnMode.Design;
        UpdateModePanels();
        DesignTarget_Changed(this, new RoutedEventArgs());
    }

    private static void SelectComboByTag(ComboBox cmb, string tag)
    {
        foreach (ComboBoxItem item in cmb.Items)
        {
            if (string.Equals(item.Tag?.ToString(), tag, StringComparison.OrdinalIgnoreCase))
            {
                cmb.SelectedItem = item;
                return;
            }
        }
    }

    private void StudioClick(object sender, RoutedEventArgs e) => new Studio { Owner=this }.Show();
    private void BtnCalculate_Click(object sender, RoutedEventArgs e) => RunCalculation();

    private void RunCalculation()
    {
        try
        {
            var system = (CmbSystemType.SelectedItem as ComboBoxItem)?.Tag?.ToString() ?? "Absorber";
            if (system == "Cascade")
            {
                var cas = BuildCascadeFromForm();
                _lastCascade = _svc.RunCascade(cas);
                _lastColumn = _lastCascade.Absorber;
                DisplayResults(_lastColumn, _lastCascade);
                StatusText.Text = _lastCascade.Success ? "Cascade calculation succeeded." : "Cascade finished with errors.";
            }
            else if (system == "Stripper")
            {
                var str = BuildStripperFromForm();
                _lastColumn = _svc.RunStripper(str);
                _lastCascade = null;
                DisplayResults(_lastColumn, null);
                StatusText.Text = _lastColumn.Success ? "Stripper calculation succeeded." : "Stripper finished with errors.";
            }
            else
            {
                var abs = BuildAbsorberFromForm();
                _lastColumn = _svc.RunAbsorber(abs);
                _lastCascade = null;
                DisplayResults(_lastColumn, null);
                StatusText.Text = _lastColumn.Success ? "Absorber calculation succeeded." : "Absorber finished with errors.";
            }

            NavResults.IsChecked = true;
        }
        catch (Exception ex)
        {
            MessageBox.Show(this, ex.Message, "Calculation error", MessageBoxButton.OK, MessageBoxImage.Error);
            StatusText.Text = "Error";
        }
    }

    private Absorber BuildAbsorberFromForm()
    {
        var solute = CmbSolute.Text.Trim();
        var solvent = CmbSolvent.Text.Trim();
        var mode = Enum.Parse<ColumnMode>((CmbMode.SelectedItem as ComboBoxItem)?.Tag?.ToString() ?? "Design");
        var method = Enum.Parse<EquilibriumMethod>((CmbMethod.SelectedItem as ComboBoxItem)?.Tag?.ToString() ?? "Kremser");
        var y = ParseD(TxtYIn.Text);
        var x = ParseD(TxtXIn.Text);
        var n = (int)Math.Round(ParseD(TxtStages.Text));
        var isDesign = mode == ColumnMode.Design;
        // Design: auto solvent unless rating (or user unchecked hidden flag)
        var useMin = isDesign && ChkUseMinFactor.IsChecked != false;

        double? recovery = null;
        double? yOutTarget = null;
        if (RbTargetYOut?.IsChecked == true)
        {
            yOutTarget = ParseD(TxtYOut.Text);
            if (y > 0) recovery = Math.Clamp(1.0 - yOutTarget.Value / y, 0, 0.999999);
        }
        else
        {
            recovery = ParseD(TxtRecovery.Text);
            yOutTarget = y * (1.0 - recovery.Value);
        }

        return new Absorber
        {
            Mode = mode,
            Method = method,
            SoluteId = solute,
            SolventId = solvent,
            TemperatureK = ParseD(TxtTempC.Text) + 273.15,
            PressurePa = ParseD(TxtPressureKPa.Text) * 1000,
            RecoveryTarget = recovery,
            OutletMoleFractionTarget = yOutTarget,
            NStages = n > 0 ? n : null,
            PackingHeightM = ParseD(TxtPackHeight.Text) > 0 ? ParseD(TxtPackHeight.Text) : null,
            LiquidRateKmolH = useMin ? null : ParseD(TxtLiqFlow.Text),
            SolventFactor = ParseD(TxtFactor.Text),
            IsPacked = ChkPacked.IsChecked == true || method == EquilibriumMethod.NtuHtu,
            TrayEfficiency = ParseD(TxtTrayEff.Text),
            Packing = new PackingSpec { HtuOlM = ParseD(TxtHtu.Text), HtuOgM = ParseD(TxtHtu.Text) },
            GasIn = new ProcessStream
            {
                Name = "gas_in", Phase = "vapor",
                TemperatureK = ParseD(TxtTempC.Text) + 273.15,
                PressurePa = ParseD(TxtPressureKPa.Text) * 1000,
                TotalFlowKmolH = ParseD(TxtGasFlow.Text),
                MoleFractions = new(StringComparer.OrdinalIgnoreCase) { [solute] = y, ["carrier"] = Math.Max(0, 1 - y) }
            },
            LiquidIn = new ProcessStream
            {
                Name = "liquid_in", Phase = "liquid",
                TemperatureK = ParseD(TxtTempC.Text) + 273.15,
                PressurePa = ParseD(TxtPressureKPa.Text) * 1000,
                TotalFlowKmolH = ParseD(TxtLiqFlow.Text),
                MoleFractions = new(StringComparer.OrdinalIgnoreCase) { [solute] = x, [solvent] = Math.Max(0, 1 - x) }
            }
        };
    }

    private Stripper BuildStripperFromForm()
    {
        var a = BuildAbsorberFromForm();
        var useMin = ChkUseMinFactor.IsChecked == true;
        return new Stripper
        {
            Mode = a.Mode,
            Method = a.Method,
            SoluteId = a.SoluteId,
            SolventId = a.SolventId,
            TemperatureK = a.TemperatureK,
            PressurePa = a.PressurePa,
            RecoveryTarget = a.RecoveryTarget,
            NStages = a.NStages,
            PackingHeightM = a.PackingHeightM,
            GasRateKmolH = useMin && a.Mode == ColumnMode.Design ? null : a.GasIn.TotalFlowKmolH,
            StripFactor = a.SolventFactor,
            IsPacked = a.IsPacked,
            TrayEfficiency = a.TrayEfficiency,
            Packing = a.Packing,
            LiquidIn = a.LiquidIn,
            GasIn = a.GasIn
        };
    }

    private AbsorberStripperCascade BuildCascadeFromForm()
    {
        var abs = BuildAbsorberFromForm();
        var stripT = ParseD(TxtStripT.Text) + 273.15;
        return new AbsorberStripperCascade
        {
            Mode = abs.Mode,
            Absorber = abs,
            SourGas = abs.GasIn.Copy(),
            LeanLoading = ParseD(TxtLean.Text),
            RichLoadingMax = ParseD(TxtRichMax.Text),
            Stripper = new Stripper
            {
                Mode = abs.Mode,
                Method = abs.Method,
                SoluteId = abs.SoluteId,
                SolventId = abs.SolventId,
                TemperatureK = stripT,
                PressurePa = 200000,
                RecoveryTarget = 0.95,
                NStages = abs.NStages ?? 10,
                StripFactor = 1.5,
                GasIn = new ProcessStream
                {
                    Name = "steam", Phase = "vapor", TemperatureK = stripT, PressurePa = 200000,
                    TotalFlowKmolH = 50,
                    MoleFractions = new(StringComparer.OrdinalIgnoreCase) { ["H2O"] = 1 }
                }
            }
        };
    }

    private void DisplayResults(ColumnResults col, CascadeResults? cascade)
    {
        MetricsPanel.Children.Clear();
        void Tile(string label, string value)
        {
            var b = new Border { Style = (Style)FindResource("MetricCard") };
            var sp = new StackPanel();
            sp.Children.Add(new TextBlock { Text = label, FontSize = 11, Foreground = (Brush)FindResource("TextSecondaryBrush") });
            sp.Children.Add(new TextBlock { Text = value, FontSize = 18, FontWeight = FontWeights.SemiBold, Margin = new Thickness(0, 4, 0, 0) });
            b.Child = sp;
            MetricsPanel.Children.Add(b);
        }

        if (cascade is not null)
        {
            Tile("Contaminant recovery", cascade.OverallSoluteRecovery.ToString("P2"));
            Tile("Solvent circulation (calc.)", $"{cascade.SolventCirculationKmolH:G4} kmol/h");
            Tile("Lean / rich loading", $"{cascade.LeanLoading:G3} / {cascade.RichLoading:G3}");
            Tile("y_out (clean gas)", col.YOut.ToString("G5"));
            Tile("Ideal stages (abs)", col.NStages.ToString("G3"));
            Tile("Q reboiler (+ = heat in)", $"{cascade.ReboilerDutyW / 1e3:G4} kW");
            Tile("Q absorption (− = heat out)", $"{cascade.HeatOfAbsorptionW / 1e3:G4} kW");
            Tile("Q lean cooler (− = heat out)", $"{cascade.LeanCoolerDutyW / 1e3:G4} kW");
            TxtReport.Text = ReportFormatter.Format(cascade, "Cascade design results");
        }
        else
        {
            Tile("Contaminant recovery", col.Recovery.ToString("P2"));
            Tile("y_in → y_out", $"{col.YIn:G4} → {col.YOut:G5}");
            Tile("Solvent rate L (calc.)", $"{col.LiquidInKmolH:G4} kmol/h");
            if (col.LMinKmolH is double lmin)
                Tile("L_min (pinch)", $"{lmin:G4} kmol/h");
            if(col.NtuOg is null)Tile("Ideal stages N", col.NStages.ToString("G4"));else Tile("Transfer units OG",col.NtuOg.Value.ToString("G4"));
            if (col.Metrics.TryGetValue("n_real_trays", out var nReal))
                Tile("Real trays (est.)", nReal.ToString("G3"));
            Tile("Absorption factor A", $"{col.AbsorptionFactor:G4}");
            Tile("Eq. slope m = y*/x", col.MEquilibriumSlope.ToString("G5"));
            if (col.NtuOg is not null && col.PackingHeightM is double z && z > 0)
                Tile("Packing height Z", $"{z:G4} m");
            if (col.HeatOfAbsorptionW is double qa)
                Tile("Q absorption (− = out)", $"{qa / 1e3:G4} kW");
            if (col.ReboilerDutyW is double qr)
                Tile("Q reboiler (+ = in)", $"{qr / 1e3:G4} kW");
            if (col.Hydraulics is { } h)
            {
                Tile("Column diameter (est.)", $"{h.DiameterM:G3} m");
                Tile("% of flood", h.FloodFraction.ToString("P0"));
            }
            TxtReport.Text = ReportFormatter.Format(col, "Design results");
        }

        var series = new List<XyPlot.Series>();
        if (col.EquilibriumLineX.Count > 0)
            series.Add(new XyPlot.Series
            {
                X = col.EquilibriumLineX, Y = col.EquilibriumLineY, Label = "Equilibrium y* = m x",
                Stroke = new SolidColorBrush(Color.FromRgb(0xC4, 0x2B, 0x1C)),
                Thickness = 1.5,
                DashArray = new DoubleCollection { 4, 3 }
            });
        if (col.OperatingLineX.Count > 0)
            series.Add(new XyPlot.Series
            {
                X = col.OperatingLineX, Y = col.OperatingLineY, Label = "Operating line",
                Stroke = new SolidColorBrush(Color.FromRgb(0x00, 0x78, 0xD4)),
                Thickness = 2.5
            });
        PlotXy.SetData(series, "McCabe–Thiele style (key solute)", "x (liquid)", "y (gas)");
    }

    private void BtnSave_Click(object sender, RoutedEventArgs e)
    {
        var dlg = new SaveFileDialog
        {
            Filter = "JSON project (*.json)|*.json",
            FileName = "scrubber-project.json"
        };
        if (dlg.ShowDialog(this) != true) return;
        try
        {
            var payload = new
            {
                format = "scrubber-designer-project",
                version = 1,
                system = (CmbSystemType.SelectedItem as ComboBoxItem)?.Tag?.ToString(),
                form = new
                {
                    solute = CmbSolute.Text,
                    solvent = CmbSolvent.Text,
                    tempC = TxtTempC.Text,
                    pressureKPa = TxtPressureKPa.Text,
                    gasFlow = TxtGasFlow.Text,
                    yIn = TxtYIn.Text,
                    liqFlow = TxtLiqFlow.Text,
                    xIn = TxtXIn.Text,
                    recovery = TxtRecovery.Text,
                    stages = TxtStages.Text,
                    factor = TxtFactor.Text
                }
            };
            File.WriteAllText(dlg.FileName, JsonSerializer.Serialize(payload, _jsonOpts));
            StatusText.Text = $"Saved {Path.GetFileName(dlg.FileName)}";
        }
        catch (Exception ex)
        {
            MessageBox.Show(this, ex.Message, "Save failed", MessageBoxButton.OK, MessageBoxImage.Error);
        }
    }

    private void BtnOpen_Click(object sender, RoutedEventArgs e)
    {
        var dlg = new OpenFileDialog { Filter = "JSON project (*.json)|*.json|All files (*.*)|*.*" };
        if (dlg.ShowDialog(this) != true) return;
        try
        {
            using var doc = JsonDocument.Parse(File.ReadAllText(dlg.FileName));
            var root = doc.RootElement;
            if (root.TryGetProperty("form", out var form))
            {
                if (form.TryGetProperty("solute", out var v)) CmbSolute.Text = v.GetString() ?? CmbSolute.Text;
                if (form.TryGetProperty("solvent", out var s)) CmbSolvent.Text = s.GetString() ?? CmbSolvent.Text;
                if (form.TryGetProperty("tempC", out var t)) TxtTempC.Text = t.GetString() ?? TxtTempC.Text;
                if (form.TryGetProperty("pressureKPa", out var p)) TxtPressureKPa.Text = p.GetString() ?? TxtPressureKPa.Text;
                if (form.TryGetProperty("gasFlow", out var g)) TxtGasFlow.Text = g.GetString() ?? TxtGasFlow.Text;
                if (form.TryGetProperty("yIn", out var y)) TxtYIn.Text = y.GetString() ?? TxtYIn.Text;
                if (form.TryGetProperty("liqFlow", out var l)) TxtLiqFlow.Text = l.GetString() ?? TxtLiqFlow.Text;
                if (form.TryGetProperty("xIn", out var x)) TxtXIn.Text = x.GetString() ?? TxtXIn.Text;
                if (form.TryGetProperty("recovery", out var r)) TxtRecovery.Text = r.GetString() ?? TxtRecovery.Text;
                if (form.TryGetProperty("stages", out var n)) TxtStages.Text = n.GetString() ?? TxtStages.Text;
                if (form.TryGetProperty("factor", out var f)) TxtFactor.Text = f.GetString() ?? TxtFactor.Text;
            }
            if (root.TryGetProperty("system", out var sys) && sys.GetString() is string st)
                SelectComboByTag(CmbSystemType, st);
            StatusText.Text = $"Opened {Path.GetFileName(dlg.FileName)}";
            NavWorkspace.IsChecked = true;
        }
        catch (Exception ex)
        {
            MessageBox.Show(this, ex.Message, "Open failed", MessageBoxButton.OK, MessageBoxImage.Error);
        }
    }

    private static double ParseD(string? s) =>
        double.TryParse(s?.Trim(), NumberStyles.Float, CultureInfo.InvariantCulture, out var v) ||
        double.TryParse(s?.Trim(), NumberStyles.Float, CultureInfo.CurrentCulture, out v)
            ? v : 0;
}

internal sealed class RelayCommand : ICommand
{
    private readonly Action _execute;
    public RelayCommand(Action execute) => _execute = execute;
    public bool CanExecute(object? parameter) => true;
    public void Execute(object? parameter) => _execute();
#pragma warning disable CS0067
    public event EventHandler? CanExecuteChanged;
#pragma warning restore CS0067
}

