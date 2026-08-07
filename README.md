# Scrubber Designer

**Production-quality Windows desktop application for rigorous gas absorption and stripping calculations.**

Supports absorber-only, stripper-only, and combined absorber–stripper systems (including lean solvent regeneration) for dilute and moderately concentrated systems. General-purpose for arbitrary gases and solvents, with high-quality presets for industrial acid-gas treating (especially H₂S and CO₂).

![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)
![License MIT](https://img.shields.io/badge/license-MIT-green)

---

## Features

### Calculation engine
- **Kremser** analytical absorption/stripping factor methods (dilute systems)
- **Stage-by-stage** material balances (higher concentration / variable total flows)
- **NTU/HTU** packed-column design & rating (Colburn N_OG / N_OL)
- **Absorber + stripper cascade** with solvent circulation, rich/lean loadings, and basic energy balances
- **Hydraulics helpers**: flood diameter, pressure drop, packing height from HETP/HTU
- **Design mode** (stages, solvent rate, packing height for recovery targets) and **rating mode** (performance for fixed equipment)

### Thermodynamics
- Pluggable equilibrium models:
  - Henry’s law with temperature-dependent constants (primary for acid gases)
  - Ideal Raoult’s law + Antoine vapor pressure
  - Wilson and NRTL activity coefficients
- Built-in library: H₂S, CO₂, SO₂, NH₃, light hydrocarbons, air/N₂/H₂, water, MEA/DEA/MDEA
- User custom components and property overrides

### UI
- Professional PySide6 engineering workspace
- Project & preset manager, component manager, calculation workspace, results/plots, sensitivity studies, report export
- SI unit system (US customary conversion helpers included)
- Project files as JSON; export CSV / Excel / text reports

---

## Architecture

Strict layered design (domain has **zero** UI dependencies):

```
src/scrubber_designer/
  presentation/     # PySide6 UI
  application/      # Validation, units, orchestration, projects, export
  domain/           # Pure calculation engine
    models/         # Stream, Component, Absorber, Stripper, Cascade, Results
    thermo/         # ThermoModel interface + Henry, Raoult, Wilson, NRTL
    calculations/   # Kremser, stage-by-stage, NTU/HTU, cascade, hydraulics
  data/             # components.json, Henry overrides, presets
```

**Key domain objects:** `Stream`, `Component`, `PropertyPackage` / `ThermoModel`, `Absorber`, `Stripper`, `AbsorberStripperCascade`.

The calculation engine can be used headlessly:

```python
from scrubber_designer.application.orchestration import CalculationService

svc = CalculationService()
data = svc.load_preset_as_objects("refinery_h2s_amine")
validation, results = svc.run_cascade(data["cascade"])
print(results.overall_solute_recovery, results.reboiler_duty_w)
```

---

## Requirements

- Windows 10/11 (UI); calculation engine is OS-independent
- Python **3.11+**
- Dependencies: `numpy`, `matplotlib`, `PySide6`, `openpyxl`

---

## Install & run

```bash
# From repository root
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"

# Launch GUI
python -m scrubber_designer
# or
scrubber-designer
```

### Run tests

```bash
pytest -q
# with coverage:
pytest --cov=scrubber_designer --cov-report=term-missing
```

All validation cases are documented in [`docs/VALIDATION_CASES.md`](docs/VALIDATION_CASES.md).

### Package as Windows executable (optional)

```bash
pip install pyinstaller
pyinstaller --noconfirm packaging/scrubber_designer.spec
# Output: dist/ScrubberDesigner/ or single-file as configured
```

---

## Built-in presets

| ID | Name | Type |
|----|------|------|
| `refinery_h2s_amine` | Refinery fuel gas H₂S MDEA absorber–stripper | Cascade |
| `co2_h2s_removal` | Generic CO₂/H₂S DEA removal | Cascade |
| `water_scrubbing` | NH₃/air water scrubber (packed NTU/HTU) | Absorber |
| `concentrated_so2` | Moderately concentrated SO₂–water (stage-by-stage) | Absorber |
| `generic_co2_amine` | CO₂–MEA post-combustion capture | Absorber |

Each preset documents **assumptions**, **correlations**, **operating ranges**, and **references** (visible in the Project & Presets tab).

Example project files: [`examples/`](examples/).

---

## How to extend

### Add a component

1. **UI:** Components & Properties → *Add Custom Component*
2. **Library JSON:** edit `src/scrubber_designer/data/components.json`
3. **Code:**

```python
from scrubber_designer.domain.models.component import Component
comp = Component(
    id="MYGAS", name="My Gas", formula="X", mw=30.0,
    henry_href_pa=1e8, henry_tref_k=298.15, henry_dh_j_mol=-15000,
    tags=["solute", "custom"], custom=True,
)
library.add(comp, overwrite=True)
```

### Add Henry solvent overrides

Edit `src/scrubber_designer/data/henrys_overrides.json`:

```json
"CO2|MYAMINE": {
  "henry_href_pa": 1.0e5,
  "henry_tref_k": 313.15,
  "henry_dh_j_mol": -40000
}
```

### Add a thermo model

1. Subclass `ThermoModel` in `domain/thermo/`
2. Implement `equilibrium_slope(solute_id, solvent_id, T, P, x)`
3. Register in `PropertyPackage.build_model()`

### Add a preset

Add a JSON file under `src/scrubber_designer/data/presets/` with fields:
`id`, `name`, `description`, `system_type`, `assumptions`, `correlations`, `operating_ranges`, `property_package`, and `absorber` / `stripper` / `cascade`.

### Future extensions (hooks already separated)

- Full rate-based mass transfer models (new method beside Kremser/NTU)
- Electrolyte chemistry packages (replace effective Henry for amines)
- CoolProp / REFPROP property backends behind `ThermoModel`

---

## Unit conventions (internal)

| Quantity | Internal SI |
|----------|-------------|
| Temperature | K |
| Pressure | Pa |
| Molar flow | kmol/h |
| Length | m |
| Power | W |
| Composition | mole fraction |

UI displays temperature in °C and pressure in kPa by default.

---

## Important engineering notes

- **Amine cases use effective Henry constants** representing enhanced chemical solubility at lean/moderate loadings. They are **not** full electrolyte VLE (Kent–Eisenberg, Deshmukh–Mather, etc.) and are intended for screening, teaching, and preliminary design.
- **Hydraulics** (flood diameter, ΔP) are simplified Eckert-style estimates — confirm with packing vendor tools for detailed design.
- **Always** review warnings (A < 1, near-minimum solvent, high recovery) and validate critical designs against plant data or specialized process simulators.

---

## License

MIT — see [LICENSE](LICENSE).
