namespace ScrubberDesigner.Domain.Models;

public sealed class ProcessStream
{
    public string Name { get; set; } = "stream";
    public double TemperatureK { get; set; } = 298.15;
    public double PressurePa { get; set; } = 101325;
    public double TotalFlowKmolH { get; set; } = 100;
    public Dictionary<string, double> MoleFractions { get; set; } = new(StringComparer.OrdinalIgnoreCase);
    public string Phase { get; set; } = "vapor";
    public string Notes { get; set; } = "";

    public double MoleFraction(string componentId, double defaultValue = 0) =>
        MoleFractions.TryGetValue(componentId, out var x) ? x : defaultValue;

    public ProcessStream Copy() => new()
    {
        Name = Name,
        TemperatureK = TemperatureK,
        PressurePa = PressurePa,
        TotalFlowKmolH = TotalFlowKmolH,
        MoleFractions = new Dictionary<string, double>(MoleFractions, StringComparer.OrdinalIgnoreCase),
        Phase = Phase,
        Notes = Notes
    };
}
