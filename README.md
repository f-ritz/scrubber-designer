# Scrubber Designer

**Windows desktop app for gas absorption and stripping calculations** — C# / .NET / WPF.

Supports absorber-only, stripper-only, and combined absorber–stripper trains (lean solvent regeneration) for dilute and moderately concentrated systems, with industrial presets for H₂S/CO₂ amine treating and textbook water-scrubbing cases.

## Stack

| Layer | Project |
|-------|---------|
| UI | `ScrubberDesigner.App` — WPF, Windows 11–style shell |
| Domain | `ScrubberDesigner.Domain` — pure calculation engine (no UI) |
| Tests | `ScrubberDesigner.Tests` — xUnit validation cases |

## Requirements

- [.NET 10 SDK](https://dotnet.microsoft.com/download) (or matching runtime for published EXE)
- Windows 10/11

## Run from source

```powershell
dotnet run --project src/ScrubberDesigner.App
```

## Tests

```powershell
dotnet test
```

## Standalone EXE

```powershell
.\build_exe.ps1
```

Output: `dist\ScrubberDesigner.exe`

### App icon

Put your icon at:

```
assets\icon.ico
```

Then rebuild. Same path as other projects in this folder.

## Features

- **Kremser** absorption/stripping factors (dilute)
- **Stage-by-stage** material balances (higher concentration)
- **NTU/HTU** packed design & rating (Colburn)
- **Cascade** solvent circulation, lean/rich loadings, energy estimates
- **Hydraulics** helpers (flood diameter, ΔP)
- Design and rating modes
- Henry’s law + Raoult/Antoine thermo; amine effective Henry for screening
- Built-in presets and component library

## Architecture

Domain engine is fully decoupled from WPF so it can be unit-tested and reused.

Legacy Python prototype (if present) lives under `legacy/python/` and is not required.

## Engineering notes

Amine cases use *effective* Henry constants — not full electrolyte VLE. Hydraulics are preliminary Eckert-style estimates. Validate critical designs with plant data or specialized simulators.

## License

MIT
