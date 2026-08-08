namespace ScrubberDesigner.Domain.Models;

/// <summary>Pure-component properties. Internal units: K, Pa, kg/kmol.</summary>
public sealed class Component
{
    public string Id { get; set; } = "";
    public string Name { get; set; } = "";
    public string Formula { get; set; } = "";
    public double Mw { get; set; }
    public double? Tc { get; set; }
    public double? Pc { get; set; }
    public double? Omega { get; set; }
    /// <summary>log10(Psat bar) = A - B/(T_C + C)</summary>
    public double? AntoineA { get; set; }
    public double? AntoineB { get; set; }
    public double? AntoineC { get; set; }
    public double? HenryHrefPa { get; set; }
    public double HenryTrefK { get; set; } = 298.15;
    public double? HenryDhJMol { get; set; }
    public double? HeatOfAbsorptionJMol { get; set; }
    public double? DensityLiquidKgM3 { get; set; }
    public string Source { get; set; } = "";
    public List<string> Tags { get; set; } = new();
    public bool Custom { get; set; }
}

public sealed class ComponentLibrary
{
    private readonly Dictionary<string, Component> _byId = new(StringComparer.OrdinalIgnoreCase);

    public ComponentLibrary() { }

    public ComponentLibrary(IEnumerable<Component> components)
    {
        foreach (var c in components) Add(c, overwrite: true);
    }

    public void Add(Component c, bool overwrite = false)
    {
        if (!overwrite && _byId.ContainsKey(c.Id))
            throw new InvalidOperationException($"Component '{c.Id}' already exists.");
        _byId[c.Id] = c;
    }

    public Component Get(string id) =>
        _byId.TryGetValue(id, out var c) ? c : throw new KeyNotFoundException($"Unknown component '{id}'.");

    public Component? GetOptional(string id) =>
        _byId.TryGetValue(id, out var c) ? c : null;

    public IReadOnlyList<Component> List() =>
        _byId.Values.OrderBy(c => c.Id, StringComparer.OrdinalIgnoreCase).ToList();

    public int Count => _byId.Count;
    public bool Contains(string id) => _byId.ContainsKey(id);
}
