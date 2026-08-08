namespace ScrubberDesigner.Domain.Models;

public sealed class StageProfile
{
    public List<double> StageOrZ { get; set; } = new();
    public List<double> Y { get; set; } = new();
    public List<double> X { get; set; } = new();
    public List<double> YEq { get; set; } = new();
}

public sealed class HydraulicResults
{
    public double DiameterM { get; set; }
    public double FloodVelocityMs { get; set; }
    public double OperatingVelocityMs { get; set; }
    public double FloodFraction { get; set; }
    public double PressureDropPaPerM { get; set; }
    public double TotalPressureDropPa { get; set; }
    public double PackingHeightM { get; set; }
    public double? HetpM { get; set; }
    public string Notes { get; set; } = "";
}

public sealed class ColumnResults
{
    public bool Success { get; set; } = true;
    public List<string> Messages { get; set; } = new();
    public List<string> Warnings { get; set; } = new();
    public string Method { get; set; } = "";
    public string Mode { get; set; } = "";
    public double Recovery { get; set; }
    public double NStages { get; set; }
    public int? NStagesActual { get; set; }
    public double? AbsorptionFactor { get; set; }
    public double? StrippingFactor { get; set; }
    public double MEquilibriumSlope { get; set; }
    public double GasInKmolH { get; set; }
    public double GasOutKmolH { get; set; }
    public double LiquidInKmolH { get; set; }
    public double LiquidOutKmolH { get; set; }
    public double? LMinKmolH { get; set; }
    public double? VMinKmolH { get; set; }
    public double YIn { get; set; }
    public double YOut { get; set; }
    public double XIn { get; set; }
    public double XOut { get; set; }
    public double? NtuOg { get; set; }
    public double? NtuOl { get; set; }
    public double? HtuOgM { get; set; }
    public double? HtuOlM { get; set; }
    public double? PackingHeightM { get; set; }
    public double? HeatOfAbsorptionW { get; set; }
    public double? ReboilerDutyW { get; set; }
    public double? CondenserDutyW { get; set; }
    public StageProfile Profile { get; set; } = new();
    public List<double> OperatingLineX { get; set; } = new();
    public List<double> OperatingLineY { get; set; } = new();
    public List<double> EquilibriumLineX { get; set; } = new();
    public List<double> EquilibriumLineY { get; set; } = new();
    public HydraulicResults? Hydraulics { get; set; }
    public Dictionary<string, double> Metrics { get; set; } = new();
}

public sealed class CascadeResults
{
    public bool Success { get; set; } = true;
    public List<string> Messages { get; set; } = new();
    public List<string> Warnings { get; set; } = new();
    public ColumnResults Absorber { get; set; } = new();
    public ColumnResults Stripper { get; set; } = new();
    public double SolventCirculationKmolH { get; set; }
    public double LeanLoading { get; set; }
    public double RichLoading { get; set; }
    public double HeatOfAbsorptionW { get; set; }
    public double ReboilerDutyW { get; set; }
    public double LeanCoolerDutyW { get; set; }
    public double CondenserDutyW { get; set; }
    public double OverallSoluteRecovery { get; set; }
    public double AcidGasToFlareKmolH { get; set; }
    public double SweetGasKmolH { get; set; }
    public Dictionary<string, double> Metrics { get; set; } = new();
}
