# Scrubber Designer

Windows x64 desktop application for preliminary gas absorption and stripping calculations. [Get the installer or portable ZIP](https://github.com/f-ritz/scrubber-designer/releases/latest).

## First calculation

1. Open **Design workspace** and click **Calculate** for the included chloroform and water example. Review the report and gas profile.
2. On **Feed**, search by chemical name, formula or CAS number and add each component. Gas and Liquid are component rates in kmol/h. MW is kg/kmol. Check Transfer for solutes. Delete unwanted rows using the row selector and Delete key.
3. Enter a slope (y* / x), a Henry pressure in Pa at the operating temperature, or an equilibrium table. A table overrides Henry pressure, which overrides slope. Use mole fractions and decimal points, e.g. `0,0;0.001,0.002;0.003,0.005`. The offline chemicals catalog supplies identities and molecular weights only.
4. Choose absorber, stripper or absorber + stripper. Set ideal stages and operating conditions in Settings. Recalculate after edits. Save workspace cases as JSON or export a text report.

The original calculator remains available for shortcut sizing, including Kremser and HTU/NTU calculations. Use the workspace for closed recycle. The two project formats are separate.

## Model boundaries

- Single solute equilibrium stages use constant carrier and solvent rates with variable total flows. Multiple solutes are independent dilute approximations limited to 1% combined inlet and outlet fractions. Unresolved stage balances and out-of-range equilibrium solutions are rejected.
- Reactive mode accepts measured apparent equilibrium for one solute in one specified formulation at matching temperature and pressure. Users must verify the data and basis. No electrolyte speciation, reaction rates or validated amine package is supplied. Legacy amine estimates are screening assumptions.
- The fixed loop uses clean stripping gas and a separate user-supplied stripper slope. The solvent rate is conserved. The liquid solute feed is an initial guess. The solver checks returning solute and overall balance within 500 iterations. Sensitivity holds lean loading fixed.
- Tray capacity, efficiency and pressure loss, packing HETP and empirical flooding estimates are preliminary. Check peak traffic and vendor data independently. Loop hydraulics and thermal results cover the absorber.
- Enter signed heat of solution in kJ/mol for each solute (negative for exothermic absorption). A zero disables thermal estimates. The liquid-only energy estimate uses constant heat capacity and does not update equilibrium with temperature. Cooling water uses 4.184 kJ/kg/K.
- Results are for study and screening. Confirm property data, operating range and equipment performance independently before engineering use.

## Verification

Tests in tests/ScrubberDesigner.Tests include Wankat, Separation Process Engineering, 3rd ed., Ch. 12 (D19 stage count, Example 12-2 stripping outlet and Example 12-3 stage bracket), Smith, Van Ness et al., Introduction to Chemical Engineering Thermodynamics, 8th ed., Table 13.2 (CO₂ and H₂S in water), plus numerical checks for packing-height consistency, pinch, table limits and recycle closure. These checks cover specific cases only.

## Build on Windows

Use .NET 10 SDK, Python 3.12 and Inno Setup 6. From the repository root run in PowerShell

```powershell
python -m pip install chemicals==1.3.3
python build_catalog.py
dotnet test tests/ScrubberDesigner.Tests -c Release
./build_exe.ps1
& "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" "/DScrubVersion=$((Get-Content VERSION -Raw).Trim())" setup.iss
```

The Windows release workflow installs the build and runs a desktop smoke test before publishing. Catalog attribution is distributed with the application.

## Textbook examples

Open **Design workspace → Textbook Examples**. Select Wankat Example 12-1, 12-2, 12-3 or Problem 12.D19 to compare the solver and reference answers. **Open editable copy** starts a separate whole-stage rating study. Example 12-3 compares the rounded-up graphical result with the first stage count reaching 92% recovery.
