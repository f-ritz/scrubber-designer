# Architecture Overview

## Layers

| Layer | Package | Responsibility | Dependencies |
|-------|---------|----------------|--------------|
| Presentation | `presentation` | PySide6 UI, plots, file dialogs | application |
| Application | `application` | Validation, units, orchestration, projects, export, sensitivity | domain, data |
| Domain | `domain` | Pure calculation engine, thermo, models | stdlib + numpy only |
| Data | `data` | JSON component library, presets, loaders | domain models |

The domain layer has **no** Qt, no file-dialog, and no project-format dependencies. It is fully unit-testable and reusable in scripts, notebooks, or services.

## Domain objects

- **Component / ComponentLibrary** — pure-component properties
- **Stream** — T, P, molar flow, mole fractions
- **PropertyPackage / ThermoModel** — pluggable VLE (`equilibrium_slope` → m = dy/dx)
- **Absorber / Stripper** — column specs (design vs rating, method, equipment)
- **AbsorberStripperCascade** — integrated train
- **ColumnResults / CascadeResults** — numerical outputs, profiles, hydraulics

## Calculation flow

```
UI / CLI → CalculationService
              → validate_*
              → solve_absorber / solve_stripper / solve_cascade
                    → ThermoModel.equilibrium_slope
                    → kremser | stage_by_stage | ntu_htu
                    → estimate_hydraulics
              → ColumnResults / CascadeResults
```

## Design vs rating

- **Design:** targets (recovery, y_out / x_out) → N, L or G, packing height
- **Rating:** fixed N or packing height + rates → recovery and outlet compositions

## Extension points

1. New `ThermoModel` subclass + register in `PropertyPackage`
2. New calculation method in `domain/calculations` + dispatch in `column_solver`
3. New preset JSON under `data/presets/`
4. UI tabs bind only through `CalculationService` and domain DTOs
