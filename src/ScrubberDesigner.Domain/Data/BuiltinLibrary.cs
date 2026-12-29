using ScrubberDesigner.Domain.Models;
using ScrubberDesigner.Domain.Thermo;

namespace ScrubberDesigner.Domain.Data;

public static class BuiltinLibrary
{
    public static ComponentLibrary CreateComponents()
    {
        var lib = new ComponentLibrary();
        void Add(Component c) => lib.Add(c, true);

        Add(new Component { Id = "H2S", Name = "Hydrogen sulfide", Formula = "H2S", Mw = 34.081, Tc = 373.4, Pc = 8963000, Omega = 0.09, AntoineA = 4.52887, AntoineB = 958.587, AntoineC = 0.539, HenryHrefPa = 5.50e7, HenryTrefK = 298.15, HenryDhJMol = -18000, HeatOfAbsorptionJMol = -38000, DensityLiquidKgM3 = 993, Source = "Van Ness Table 13.2; NIST Antoine", Tags = { "acid_gas", "solute" } });
        Add(new Component { Id = "CO2", Name = "Carbon dioxide", Formula = "CO2", Mw = 44.01, Tc = 304.13, Pc = 7377300, Omega = 0.224, AntoineA = 6.81228, AntoineB = 1301.679, AntoineC = -3.494, HenryHrefPa = 1.67e8, HenryTrefK = 298.15, HenryDhJMol = -19900, HeatOfAbsorptionJMol = -60000, Source = "Van Ness Table 13.2", Tags = { "acid_gas", "solute" } });
        Add(new Component { Id = "SO2", Name = "Sulfur dioxide", Formula = "SO2", Mw = 64.066, HenryHrefPa = 4e6, HenryTrefK = 298.15, HenryDhJMol = -26000, HeatOfAbsorptionJMol = -50000, Tags = { "acid_gas", "solute" } });
        Add(new Component { Id = "NH3", Name = "Ammonia", Formula = "NH3", Mw = 17.031, AntoineA = 4.86886, AntoineB = 1113.928, AntoineC = -10.409, HenryHrefPa = 1.6e5, HenryTrefK = 298.15, HenryDhJMol = -34000, HeatOfAbsorptionJMol = -35000, Tags = { "solute" } });
        Add(new Component { Id = "N2", Name = "Nitrogen", Formula = "N2", Mw = 28.014, HenryHrefPa = 8.6e9, Tags = { "carrier" } });
        Add(new Component { Id = "O2", Name = "Oxygen", Formula = "O2", Mw = 31.999, HenryHrefPa = 4.3e9, Tags = { "carrier" } });
        Add(new Component { Id = "H2", Name = "Hydrogen", Formula = "H2", Mw = 2.016, HenryHrefPa = 7.1e9, Tags = { "carrier" } });
        Add(new Component { Id = "CH4", Name = "Methane", Formula = "CH4", Mw = 16.043, HenryHrefPa = 4e9, Tags = { "hydrocarbon" } });
        Add(new Component { Id = "C2H6", Name = "Ethane", Formula = "C2H6", Mw = 30.07, Tags = { "hydrocarbon" } });
        Add(new Component { Id = "C3H8", Name = "Propane", Formula = "C3H8", Mw = 44.097, Tags = { "hydrocarbon" } });
        Add(new Component { Id = "AIR", Name = "Dry air", Formula = "Air", Mw = 28.96, HenryHrefPa = 7.5e9, Tags = { "carrier" } });
        Add(new Component { Id = "H2O", Name = "Water", Formula = "H2O", Mw = 18.015, AntoineA = 5.1962, AntoineB = 1730.63, AntoineC = 233.426, DensityLiquidKgM3 = 997, Tags = { "solvent", "water" } });
        Add(new Component { Id = "MEA", Name = "Monoethanolamine", Formula = "C2H7NO", Mw = 61.08, DensityLiquidKgM3 = 1010, HeatOfAbsorptionJMol = -85000, Tags = { "solvent", "amine" } });
        Add(new Component { Id = "DEA", Name = "Diethanolamine", Formula = "C4H11NO2", Mw = 105.14, DensityLiquidKgM3 = 1090, HeatOfAbsorptionJMol = -70000, Tags = { "solvent", "amine" } });
        Add(new Component { Id = "MDEA", Name = "Methyl diethanolamine", Formula = "C5H13NO2", Mw = 119.16, DensityLiquidKgM3 = 1040, HeatOfAbsorptionJMol = -55000, Tags = { "solvent", "amine" } });
        return lib;
    }

    public static Dictionary<(string, string), HenryParams> HenryOverrides() => new()
    {
        [("H2S", "H2O")] = new() { HrefPa = 5.50e7, TrefK = 298.15, DhJMol = -18000 },
        [("CO2", "H2O")] = new() { HrefPa = 1.67e8, TrefK = 298.15, DhJMol = -19900 },
        [("SO2", "H2O")] = new() { HrefPa = 4e6, TrefK = 298.15, DhJMol = -26000 },
        [("NH3", "H2O")] = new() { HrefPa = 1.6e5, TrefK = 298.15, DhJMol = -34000 },
        // Effective amine constants (screening, not full electrolyte VLE)
        [("H2S", "MDEA")] = new() { HrefPa = 5000, TrefK = 313.15, DhJMol = -40000 },
        [("CO2", "MDEA")] = new() { HrefPa = 8e4, TrefK = 313.15, DhJMol = -50000 },
        [("H2S", "DEA")] = new() { HrefPa = 3000, TrefK = 313.15, DhJMol = -45000 },
        [("CO2", "DEA")] = new() { HrefPa = 1.5e4, TrefK = 313.15, DhJMol = -70000 },
        [("H2S", "MEA")] = new() { HrefPa = 2000, TrefK = 313.15, DhJMol = -50000 },
        [("CO2", "MEA")] = new() { HrefPa = 8000, TrefK = 313.15, DhJMol = -85000 },
    };

    public static IThermoModel CreateDefaultThermo(ComponentLibrary? library = null)
    {
        library ??= CreateComponents();
        return new HenrysLawModel(library, HenryOverrides());
    }

    public static IReadOnlyList<PresetInfo> Presets { get; } = new List<PresetInfo>
    {
        new("refinery_h2s_amine", "Refinery fuel gas H₂S amine train",
            "MDEA selective H₂S absorber–stripper for refinery fuel/sour gas.", SystemType.Cascade),
        new("co2_h2s_removal", "Generic CO₂/H₂S DEA removal",
            "Bulk acid-gas removal from natural gas with aqueous DEA.", SystemType.Cascade),
        new("water_scrubbing", "Water scrubbing of NH₃ (packed)",
            "Classic dilute NH₃ absorption into water — NTU/HTU packed design.", SystemType.Absorber),
        new("concentrated_so2", "Moderately concentrated SO₂–water",
            "Stage-by-stage material balance for ~10% SO₂ in air.", SystemType.Absorber),
        new("generic_co2_amine", "CO₂–MEA post-combustion capture",
            "Flue-gas CO₂ absorption into MEA (Kremser design).", SystemType.Absorber),
    };

    public static object LoadPreset(string id, ComponentLibrary lib)
    {
        return id switch
        {
            "refinery_h2s_amine" => BuildRefineryCascade(),
            "co2_h2s_removal" => BuildCo2DeaCascade(),
            "water_scrubbing" => BuildWaterScrubber(),
            "concentrated_so2" => BuildConcentratedSo2(),
            "generic_co2_amine" => BuildCo2Mea(),
            _ => throw new KeyNotFoundException($"Preset '{id}' not found.")
        };
    }

    private static AbsorberStripperCascade BuildRefineryCascade()
    {
        var gas = new ProcessStream
        {
            Name = "refinery_fuel_gas", TemperatureK = 313.15, PressurePa = 1e6, TotalFlowKmolH = 500, Phase = "vapor",
            MoleFractions = new(StringComparer.OrdinalIgnoreCase)
            {
                ["H2S"] = 0.02, ["CO2"] = 0.01, ["H2"] = 0.15, ["CH4"] = 0.40, ["C2H6"] = 0.10, ["C3H8"] = 0.08, ["N2"] = 0.24
            }
        };
        return new AbsorberStripperCascade
        {
            Name = "Refinery H2S MDEA Train",
            LeanLoading = 0.01, RichLoadingMax = 0.40, SourGas = gas,
            Absorber = new Absorber
            {
                Name = "H2S Absorber", Mode = ColumnMode.Design, Method = EquilibriumMethod.Kremser,
                SoluteId = "H2S", SolventId = "MDEA", RecoveryTarget = 0.995, SolventFactor = 1.4,
                TemperatureK = 313.15, PressurePa = 1e6, NStages = 12, TrayEfficiency = 0.5, GasIn = gas.Copy()
            },
            Stripper = new Stripper
            {
                Name = "MDEA Regenerator", Mode = ColumnMode.Design, Method = EquilibriumMethod.Kremser,
                SoluteId = "H2S", SolventId = "MDEA", RecoveryTarget = 0.95, StripFactor = 1.5,
                TemperatureK = 393.15, PressurePa = 2e5, NStages = 10,
                GasIn = new ProcessStream { Name = "steam", TemperatureK = 393.15, PressurePa = 2e5, TotalFlowKmolH = 50, Phase = "vapor", MoleFractions = new(StringComparer.OrdinalIgnoreCase) { ["H2O"] = 1 } }
            }
        };
    }

    private static AbsorberStripperCascade BuildCo2DeaCascade()
    {
        var gas = new ProcessStream
        {
            Name = "natural_gas", TemperatureK = 313.15, PressurePa = 5e6, TotalFlowKmolH = 1000, Phase = "vapor",
            MoleFractions = new(StringComparer.OrdinalIgnoreCase)
            {
                ["CO2"] = 0.05, ["H2S"] = 0.005, ["CH4"] = 0.85, ["C2H6"] = 0.05, ["N2"] = 0.045
            }
        };
        return new AbsorberStripperCascade
        {
            Name = "CO2/H2S DEA Train", LeanLoading = 0.05, RichLoadingMax = 0.40, SourGas = gas,
            Absorber = new Absorber
            {
                Mode = ColumnMode.Design, Method = EquilibriumMethod.Kremser, SoluteId = "CO2", SolventId = "DEA",
                RecoveryTarget = 0.99, SolventFactor = 1.5, TemperatureK = 313.15, PressurePa = 5e6, NStages = 15, GasIn = gas.Copy()
            },
            Stripper = new Stripper
            {
                Mode = ColumnMode.Design, Method = EquilibriumMethod.Kremser, SoluteId = "CO2", SolventId = "DEA",
                RecoveryTarget = 0.90, StripFactor = 1.4, TemperatureK = 393.15, PressurePa = 2e5, NStages = 12,
                GasIn = new ProcessStream { Name = "steam", TemperatureK = 393.15, PressurePa = 2e5, TotalFlowKmolH = 80, Phase = "vapor", MoleFractions = new(StringComparer.OrdinalIgnoreCase) { ["H2O"] = 1 } }
            }
        };
    }

    private static Absorber BuildWaterScrubber() => new()
    {
        Name = "NH3 Water Scrubber", Mode = ColumnMode.Design, Method = EquilibriumMethod.NtuHtu,
        SoluteId = "NH3", SolventId = "H2O", RecoveryTarget = 0.95, SolventFactor = 1.5,
        TemperatureK = 293.15, PressurePa = 101325, IsPacked = true,
        Packing = new PackingSpec { PackingType = PackingType.PallPlastic, HtuOgM = 0.6, HetpM = 0.55, PackingFactorFp = 52 },
        GasIn = new ProcessStream
        {
            Name = "air_NH3", TemperatureK = 293.15, PressurePa = 101325, TotalFlowKmolH = 100, Phase = "vapor",
            MoleFractions = new(StringComparer.OrdinalIgnoreCase) { ["NH3"] = 0.05, ["AIR"] = 0.95 }
        },
        LiquidIn = new ProcessStream
        {
            Name = "water", TemperatureK = 293.15, PressurePa = 101325, TotalFlowKmolH = 200, Phase = "liquid",
            MoleFractions = new(StringComparer.OrdinalIgnoreCase) { ["NH3"] = 0, ["H2O"] = 1 }
        }
    };

    private static Absorber BuildConcentratedSo2() => new()
    {
        Name = "SO2 Absorber (concentrated)", Mode = ColumnMode.Rating, Method = EquilibriumMethod.StageByStage,
        SoluteId = "SO2", SolventId = "H2O", RecoveryTarget = 0.90, NStages = 8, LiquidRateKmolH = 400,
        TemperatureK = 293.15, PressurePa = 101325,
        GasIn = new ProcessStream
        {
            Name = "SO2_air", TemperatureK = 293.15, PressurePa = 101325, TotalFlowKmolH = 100, Phase = "vapor",
            MoleFractions = new(StringComparer.OrdinalIgnoreCase) { ["SO2"] = 0.10, ["AIR"] = 0.90 }
        },
        LiquidIn = new ProcessStream
        {
            Name = "water", TemperatureK = 293.15, PressurePa = 101325, TotalFlowKmolH = 400, Phase = "liquid",
            MoleFractions = new(StringComparer.OrdinalIgnoreCase) { ["SO2"] = 0, ["H2O"] = 1 }
        }
    };

    private static Absorber BuildCo2Mea() => new()
    {
        Name = "CO2 MEA Absorber", Mode = ColumnMode.Design, Method = EquilibriumMethod.Kremser,
        SoluteId = "CO2", SolventId = "MEA", RecoveryTarget = 0.90, SolventFactor = 1.5,
        TemperatureK = 313.15, PressurePa = 110000, IsPacked = true, TrayEfficiency = 0.4,
        Packing = new PackingSpec { PackingType = PackingType.Structured250Y, HtuOgM = 0.45, HetpM = 0.4, PackingFactorFp = 21 },
        GasIn = new ProcessStream
        {
            Name = "flue_gas", TemperatureK = 313.15, PressurePa = 110000, TotalFlowKmolH = 2000, Phase = "vapor",
            MoleFractions = new(StringComparer.OrdinalIgnoreCase) { ["CO2"] = 0.12, ["N2"] = 0.72, ["O2"] = 0.04, ["H2O"] = 0.12 }
        },
        LiquidIn = new ProcessStream
        {
            Name = "lean_MEA", TemperatureK = 313.15, PressurePa = 110000, TotalFlowKmolH = 3000, Phase = "liquid",
            MoleFractions = new(StringComparer.OrdinalIgnoreCase) { ["CO2"] = 0.05, ["MEA"] = 0.95 }
        }
    };
}

public sealed record PresetInfo(string Id, string Name, string Description, SystemType SystemType);

