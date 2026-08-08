namespace ScrubberDesigner.Domain.Models;

public sealed class PackingSpec
{
    public PackingType PackingType { get; set; } = PackingType.PallMetal;
    public double NominalSizeM { get; set; } = 0.025;
    public double SpecificAreaM2M3 { get; set; } = 200;
    public double VoidFraction { get; set; } = 0.94;
    public double PackingFactorFp { get; set; } = 40;
    public double? HetpM { get; set; }
    public double? HtuOgM { get; set; }
    public double? HtuOlM { get; set; }
}

public sealed class Absorber
{
    public string Name { get; set; } = "Absorber";
    public ColumnMode Mode { get; set; } = ColumnMode.Design;
    public EquilibriumMethod Method { get; set; } = EquilibriumMethod.Kremser;
    public string SoluteId { get; set; } = "H2S";
    public string SolventId { get; set; } = "MDEA";
    public ProcessStream GasIn { get; set; } = new() { Name = "gas_in", Phase = "vapor" };
    public ProcessStream LiquidIn { get; set; } = new() { Name = "lean_solvent", Phase = "liquid" };
    public double? RecoveryTarget { get; set; } = 0.99;
    public double? OutletMoleFractionTarget { get; set; }
    public int? NStages { get; set; }
    public double? PackingHeightM { get; set; }
    public double? DiameterM { get; set; }
    public double? LiquidRateKmolH { get; set; }
    public double SolventFactor { get; set; } = 1.5;
    public double TemperatureK { get; set; } = 313.15;
    public double PressurePa { get; set; } = 1_013_250;
    public bool IsPacked { get; set; }
    public PackingSpec Packing { get; set; } = new();
    public double TrayEfficiency { get; set; } = 0.5;
    public double FloodFraction { get; set; } = 0.7;
    public string Notes { get; set; } = "";
}

public sealed class Stripper
{
    public string Name { get; set; } = "Stripper";
    public ColumnMode Mode { get; set; } = ColumnMode.Design;
    public EquilibriumMethod Method { get; set; } = EquilibriumMethod.Kremser;
    public string SoluteId { get; set; } = "H2S";
    public string SolventId { get; set; } = "MDEA";
    public ProcessStream LiquidIn { get; set; } = new() { Name = "rich_solvent", Phase = "liquid" };
    public ProcessStream GasIn { get; set; } = new() { Name = "stripping_gas", Phase = "vapor" };
    public double? RecoveryTarget { get; set; } = 0.95;
    public double? OutletLoadingTarget { get; set; }
    public int? NStages { get; set; }
    public double? PackingHeightM { get; set; }
    public double? DiameterM { get; set; }
    public double? GasRateKmolH { get; set; }
    public double StripFactor { get; set; } = 1.4;
    public double TemperatureK { get; set; } = 393.15;
    public double PressurePa { get; set; } = 200_000;
    public bool IsPacked { get; set; }
    public PackingSpec Packing { get; set; } = new();
    public double TrayEfficiency { get; set; } = 0.5;
    public double FloodFraction { get; set; } = 0.7;
    public double? ReboilerDutyOverrideW { get; set; }
    public string Notes { get; set; } = "";
}

public sealed class AbsorberStripperCascade
{
    public string Name { get; set; } = "Absorber-Stripper Cascade";
    public ColumnMode Mode { get; set; } = ColumnMode.Design;
    public Absorber Absorber { get; set; } = new();
    public Stripper Stripper { get; set; } = new();
    public double? LeanLoading { get; set; } = 0.01;
    public double? RichLoadingMax { get; set; } = 0.45;
    public double? SolventCirculationKmolH { get; set; }
    public bool IncludeEnergyBalance { get; set; } = true;
    public double HeatExchangerEffectiveness { get; set; } = 0.7;
    public ProcessStream? SourGas { get; set; }
    public string Notes { get; set; } = "";
}
