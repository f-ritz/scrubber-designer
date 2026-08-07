# Validation Cases

This document lists automated validation cases for the Scrubber Designer calculation engine.
All cases run under `pytest` as part of the normal build.

## 1. Kremser absorber / stripper (dilute)

| ID | Description | Source | Expected | Tolerance |
|----|-------------|--------|----------|-----------|
| K1 | φ(A=1,N=5) = N/(N+1) | Kremser (1930); Treybal | 5/6 | 1e-12 abs |
| K2 | Rating A=1.5, N=6, pure solvent, m=1, y_in=0.02 | Analytical Kremser | recovery = φ; MB closes | 1e-10 |
| K3 | N design ↔ rating round-trip | Analytical | y_out matches target | 1e-8 |
| K4 | L_min rich-end pinch | Treybal; McCabe & Smith | L_min/G = (y_in−y_out)/(y_in/m−x_in) ≈ 1.26 for sample | 0.01 |
| K5 | Stripper S=0.6 limited recovery; higher S better | Analytical | rec(S>1) > rec(S<1) | qualitative |
| K6 | V_min stripper | Treybal | formula match | 1e-12 |
| K7 | 99.9% recovery edge | Engineering | A>1, finite N | N < 1e5 |
| K8 | Near-minimum solvent → large N | Treybal | N(1.05 Lmin) > N(1.5 Lmin) | qualitative |

**Test module:** `tests/domain/test_kremser.py`

## 2. NTU / HTU packed columns

| ID | Description | Source | Expected | Tolerance |
|----|-------------|--------|----------|-----------|
| N1 | Colburn N_OG at A=1 | Colburn; Treybal | (y_in−y_out)/(y_out−mx_in) | 1e-12 |
| N2 | Colburn closed form A≠1 | Geankoplis | matches manual formula | 1e-10 |
| N3 | Design Z then rate → same recovery | Analytical invert | recovery within 1e-4 | 1e-4 |
| N4 | Stripper N_OL design | Analogous Colburn | recovery = target | 1e-5 |

**Test module:** `tests/domain/test_ntu_htu.py`

## 3. Stage-by-stage (moderately concentrated)

| ID | Description | Source | Expected | Tolerance |
|----|-------------|--------|----------|-----------|
| S1 | y_in=0.10, N=8, L/G=4, m=0.5 | Material balance + eq. stages | MB within 2%; recovery > 0 | 2% MB |
| S2 | Dilute limit ≈ Kremser | Cross-check | \|Δrecovery\| < 0.03 | 0.03 abs |
| S3 | Stripper stage-by-stage | MB | x_out < x_in | qualitative |

**Test module:** `tests/domain/test_stage_by_stage.py`

## 4. Thermodynamics

| ID | Description | Source | Expected | Tolerance |
|----|-------------|--------|----------|-----------|
| T1 | m = H/P | Henry definition | exact | 1e-9 |
| T2 | CO2 H increases with T | van't Hoff, ΔH_sol < 0 | H(50°C) > H(25°C) | qualitative |
| T3 | H2S–MDEA H < H2S–water | Effective amine params | H_amine < H_water | qualitative |
| T4 | Water Psat @ 100°C ≈ 1 atm | NIST Antoine | within 5% | 5% rel |
| T5 | Wilson γ→1 without binaries | Ideal limit | γ≈1 | 1e-9 |

**Test module:** `tests/domain/test_thermo.py`

## 5. Cascade & hydraulics

| ID | Description | Source | Expected | Tolerance |
|----|-------------|--------|----------|-----------|
| C1 | Circulation L = solute/(rich−lean) | Amine MB (GPSA conceptual) | within 5% | 5% |
| C2 | Diameter scales with gas rate | Eckert-style flood | D₂ > D₁ for 4× flow | qualitative |
| C3–C5 | Built-in presets run successfully | Integration | success flags | — |

**Test module:** `tests/domain/test_cascade_and_hydraulics.py`

## 6. Application layer

| ID | Description | Expected |
|----|-------------|----------|
| A1 | Project JSON save/load | Round-trip fields |
| A2 | CSV / report export | Files written |
| A3 | Validation rejects recovery > 1 | not ok |

**Test module:** `tests/application/test_project_export.py`

## Notes on literature fidelity

- **Kremser / Colburn** cases are analytical and must match machine precision.
- **Amine treating** presets use *effective* Henry constants for dilute loadings. They are not a substitute for electrolyte VLE (e.g. Kent–Eisenberg, Deshmukh–Mather) or rate-based models. Use them for screening and education; validate critical designs against plant data or specialized simulators.
- **Hydraulics** are preliminary (order-of-magnitude diameter and ΔP). Confirm with packing vendor methods for detailed design.

## Running

```bash
pip install -e ".[dev]"
pytest -q
```
