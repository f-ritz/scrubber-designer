"""Calculation workspace panels for absorber / stripper / cascade."""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QSpinBox,
    QVBoxLayout,
    QWidget,
    QCheckBox,
)

from scrubber_designer.domain.models.column import (
    Absorber,
    Stripper,
    ColumnMode,
    EquilibriumMethod,
    PackingType,
)
from scrubber_designer.domain.models.cascade import AbsorberStripperCascade
from scrubber_designer.domain.models.stream import Stream


def _dspin(minv: float, maxv: float, val: float, decimals: int = 4, step: float = 0.1) -> QDoubleSpinBox:
    w = QDoubleSpinBox()
    w.setRange(minv, maxv)
    w.setDecimals(decimals)
    w.setSingleStep(step)
    w.setValue(val)
    w.setMaximumWidth(160)
    return w


class AbsorberPanel(QWidget):
    """Inputs for absorber calculation."""

    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._build()

    def _build(self) -> None:
        root = QVBoxLayout(self)

        mode_box = QGroupBox("Mode & Method")
        mf = QFormLayout(mode_box)
        self.mode = QComboBox()
        self.mode.addItems(["design", "rating"])
        self.method = QComboBox()
        self.method.addItems(["kremser", "stage_by_stage", "ntu_htu"])
        self.solute = QComboBox()
        self.solute.addItems(["H2S", "CO2", "SO2", "NH3"])
        self.solute.setEditable(True)
        self.solvent = QComboBox()
        self.solvent.addItems(["MDEA", "DEA", "MEA", "H2O"])
        self.solvent.setEditable(True)
        mf.addRow("Mode", self.mode)
        mf.addRow("Method", self.method)
        mf.addRow("Solute", self.solute)
        mf.addRow("Solvent", self.solvent)
        root.addWidget(mode_box)

        gas_box = QGroupBox("Inlet Gas")
        gf = QFormLayout(gas_box)
        self.G = _dspin(0.001, 1e7, 100.0, 3, 10)
        self.y_in = _dspin(0.0, 0.999, 0.05, 5, 0.001)
        self.T = _dspin(-50, 400, 40.0, 2, 1)  # °C display
        self.P = _dspin(1, 1e7, 101.325, 3, 10)  # kPa display
        gf.addRow("Flow [kmol/h]", self.G)
        gf.addRow("y solute", self.y_in)
        gf.addRow("T [°C]", self.T)
        gf.addRow("P [kPa]", self.P)
        root.addWidget(gas_box)

        liq_box = QGroupBox("Lean Liquid / Solvent")
        lf = QFormLayout(liq_box)
        self.L = _dspin(0.0, 1e7, 150.0, 3, 10)
        self.x_in = _dspin(0.0, 0.999, 0.0, 5, 0.001)
        self.solvent_factor = _dspin(1.0, 5.0, 1.5, 3, 0.1)
        self.use_Lmin = QCheckBox("Use L = factor × L_min (design)")
        self.use_Lmin.setChecked(True)
        lf.addRow("L [kmol/h]", self.L)
        lf.addRow("x solute", self.x_in)
        lf.addRow("L/L_min factor", self.solvent_factor)
        lf.addRow(self.use_Lmin)
        root.addWidget(liq_box)

        tgt_box = QGroupBox("Targets & Equipment")
        tf = QFormLayout(tgt_box)
        self.recovery = _dspin(0.01, 0.9999, 0.95, 4, 0.01)
        self.n_stages = QSpinBox()
        self.n_stages.setRange(0, 500)
        self.n_stages.setValue(10)
        self.n_stages.setSpecialValueText("auto")
        self.packing_height = _dspin(0.0, 100.0, 0.0, 3, 0.5)
        self.htu = _dspin(0.05, 5.0, 0.6, 3, 0.05)
        self.is_packed = QCheckBox("Packed column")
        self.tray_eff = _dspin(0.05, 1.0, 0.5, 3, 0.05)
        tf.addRow("Recovery target", self.recovery)
        tf.addRow("N stages (0=auto)", self.n_stages)
        tf.addRow("Packing height [m]", self.packing_height)
        tf.addRow("HTU_OG [m]", self.htu)
        tf.addRow(self.is_packed)
        tf.addRow("Tray efficiency", self.tray_eff)
        root.addWidget(tgt_box)
        root.addStretch(1)

        for w in (
            self.mode, self.method, self.solute, self.solvent,
            self.G, self.y_in, self.T, self.P, self.L, self.x_in,
            self.solvent_factor, self.recovery, self.n_stages,
            self.packing_height, self.htu, self.tray_eff,
        ):
            if hasattr(w, "valueChanged"):
                w.valueChanged.connect(lambda *_: self.changed.emit())
            elif hasattr(w, "currentTextChanged"):
                w.currentTextChanged.connect(lambda *_: self.changed.emit())
        self.use_Lmin.toggled.connect(lambda *_: self.changed.emit())
        self.is_packed.toggled.connect(lambda *_: self.changed.emit())

    def to_absorber(self) -> Absorber:
        solute = self.solute.currentText().strip()
        solvent = self.solvent.currentText().strip()
        y = self.y_in.value()
        gas = Stream(
            name="gas_in",
            temperature_k=self.T.value() + 273.15,
            pressure_pa=self.P.value() * 1000.0,
            total_flow_kmol_h=self.G.value(),
            mole_fractions={solute: y, "carrier": max(0.0, 1.0 - y)},
            phase="vapor",
        )
        x = self.x_in.value()
        liq = Stream(
            name="liquid_in",
            temperature_k=self.T.value() + 273.15,
            pressure_pa=self.P.value() * 1000.0,
            total_flow_kmol_h=self.L.value(),
            mole_fractions={solute: x, solvent: max(0.0, 1.0 - x)},
            phase="liquid",
        )
        n = self.n_stages.value()
        a = Absorber(
            name="Absorber",
            mode=ColumnMode(self.mode.currentText()),
            method=EquilibriumMethod(self.method.currentText()),
            solute_id=solute,
            solvent_id=solvent,
            gas_in=gas,
            liquid_in=liq,
            recovery_target=self.recovery.value(),
            n_stages=n if n > 0 else None,
            packing_height_m=self.packing_height.value() or None,
            liquid_rate_kmol_h=None if self.use_Lmin.isChecked() else self.L.value(),
            solvent_factor=self.solvent_factor.value(),
            temperature_k=self.T.value() + 273.15,
            pressure_pa=self.P.value() * 1000.0,
            is_packed=self.is_packed.isChecked() or self.method.currentText() == "ntu_htu",
            tray_efficiency=self.tray_eff.value(),
        )
        a.packing.htu_og_m = self.htu.value()
        if self.is_packed.isChecked():
            a.packing.packing_type = PackingType.PALL_METAL
        return a

    def load_absorber(self, a: Absorber) -> None:
        self.mode.setCurrentText(a.mode.value)
        self.method.setCurrentText(a.method.value)
        self.solute.setCurrentText(a.solute_id)
        self.solvent.setCurrentText(a.solvent_id)
        self.G.setValue(a.gas_in.total_flow_kmol_h)
        self.y_in.setValue(a.gas_in.mole_fraction(a.solute_id))
        self.T.setValue(a.temperature_k - 273.15)
        self.P.setValue(a.pressure_pa / 1000.0)
        self.L.setValue(a.liquid_rate_kmol_h or a.liquid_in.total_flow_kmol_h)
        self.x_in.setValue(a.liquid_in.mole_fraction(a.solute_id))
        self.solvent_factor.setValue(a.solvent_factor)
        if a.recovery_target:
            self.recovery.setValue(a.recovery_target)
        self.n_stages.setValue(a.n_stages or 0)
        if a.packing_height_m:
            self.packing_height.setValue(a.packing_height_m)
        if a.packing.htu_og_m:
            self.htu.setValue(a.packing.htu_og_m)
        self.is_packed.setChecked(a.is_packed)
        self.tray_eff.setValue(a.tray_efficiency)
        self.use_Lmin.setChecked(a.liquid_rate_kmol_h is None)


class StripperPanel(QWidget):
    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._build()

    def _build(self) -> None:
        root = QVBoxLayout(self)
        mode_box = QGroupBox("Mode & Method")
        mf = QFormLayout(mode_box)
        self.mode = QComboBox()
        self.mode.addItems(["design", "rating"])
        self.method = QComboBox()
        self.method.addItems(["kremser", "stage_by_stage", "ntu_htu"])
        self.solute = QComboBox()
        self.solute.addItems(["H2S", "CO2", "SO2", "NH3"])
        self.solute.setEditable(True)
        self.solvent = QComboBox()
        self.solvent.addItems(["MDEA", "DEA", "MEA", "H2O"])
        self.solvent.setEditable(True)
        mf.addRow("Mode", self.mode)
        mf.addRow("Method", self.method)
        mf.addRow("Solute", self.solute)
        mf.addRow("Solvent", self.solvent)
        root.addWidget(mode_box)

        liq = QGroupBox("Rich Liquid")
        lf = QFormLayout(liq)
        self.L = _dspin(0.001, 1e7, 100.0, 3, 10)
        self.x_in = _dspin(0.0, 0.999, 0.25, 5, 0.01)
        self.T = _dspin(0, 250, 120.0, 2, 1)
        self.P = _dspin(1, 1e6, 200.0, 3, 10)
        lf.addRow("L [kmol/h]", self.L)
        lf.addRow("x solute", self.x_in)
        lf.addRow("T [°C]", self.T)
        lf.addRow("P [kPa]", self.P)
        root.addWidget(liq)

        gas = QGroupBox("Stripping Gas / Steam")
        gf = QFormLayout(gas)
        self.G = _dspin(0.0, 1e7, 40.0, 3, 5)
        self.y_in = _dspin(0.0, 0.999, 0.0, 5, 0.001)
        self.strip_factor = _dspin(1.0, 5.0, 1.4, 3, 0.1)
        self.use_Vmin = QCheckBox("Use V = factor × V_min (design)")
        self.use_Vmin.setChecked(True)
        gf.addRow("G [kmol/h]", self.G)
        gf.addRow("y solute", self.y_in)
        gf.addRow("V/V_min factor", self.strip_factor)
        gf.addRow(self.use_Vmin)
        root.addWidget(gas)

        tgt = QGroupBox("Targets & Equipment")
        tf = QFormLayout(tgt)
        self.recovery = _dspin(0.01, 0.9999, 0.95, 4, 0.01)
        self.n_stages = QSpinBox()
        self.n_stages.setRange(0, 500)
        self.n_stages.setValue(10)
        self.packing_height = _dspin(0.0, 100.0, 0.0, 3, 0.5)
        tf.addRow("Strip recovery", self.recovery)
        tf.addRow("N stages (0=auto)", self.n_stages)
        tf.addRow("Packing height [m]", self.packing_height)
        root.addWidget(tgt)
        root.addStretch(1)

        for w in (
            self.mode, self.method, self.solute, self.solvent,
            self.L, self.x_in, self.T, self.P, self.G, self.y_in,
            self.strip_factor, self.recovery, self.n_stages, self.packing_height,
        ):
            if hasattr(w, "valueChanged"):
                w.valueChanged.connect(lambda *_: self.changed.emit())
            elif hasattr(w, "currentTextChanged"):
                w.currentTextChanged.connect(lambda *_: self.changed.emit())

    def to_stripper(self) -> Stripper:
        solute = self.solute.currentText().strip()
        solvent = self.solvent.currentText().strip()
        x = self.x_in.value()
        liq = Stream(
            name="rich",
            temperature_k=self.T.value() + 273.15,
            pressure_pa=self.P.value() * 1000.0,
            total_flow_kmol_h=self.L.value(),
            mole_fractions={solute: x, solvent: max(0.0, 1.0 - x)},
            phase="liquid",
        )
        y = self.y_in.value()
        gas = Stream(
            name="strip_gas",
            temperature_k=self.T.value() + 273.15,
            pressure_pa=self.P.value() * 1000.0,
            total_flow_kmol_h=self.G.value(),
            mole_fractions={"H2O": max(0.0, 1.0 - y), solute: y},
            phase="vapor",
        )
        n = self.n_stages.value()
        return Stripper(
            name="Stripper",
            mode=ColumnMode(self.mode.currentText()),
            method=EquilibriumMethod(self.method.currentText()),
            solute_id=solute,
            solvent_id=solvent,
            liquid_in=liq,
            gas_in=gas,
            recovery_target=self.recovery.value(),
            n_stages=n if n > 0 else None,
            packing_height_m=self.packing_height.value() or None,
            gas_rate_kmol_h=None if self.use_Vmin.isChecked() else self.G.value(),
            strip_factor=self.strip_factor.value(),
            temperature_k=self.T.value() + 273.15,
            pressure_pa=self.P.value() * 1000.0,
            is_packed=self.method.currentText() == "ntu_htu",
        )

    def load_stripper(self, s: Stripper) -> None:
        self.mode.setCurrentText(s.mode.value)
        self.method.setCurrentText(s.method.value)
        self.solute.setCurrentText(s.solute_id)
        self.solvent.setCurrentText(s.solvent_id)
        self.L.setValue(s.liquid_in.total_flow_kmol_h)
        self.x_in.setValue(s.liquid_in.mole_fraction(s.solute_id))
        self.T.setValue(s.temperature_k - 273.15)
        self.P.setValue(s.pressure_pa / 1000.0)
        self.G.setValue(s.gas_rate_kmol_h or s.gas_in.total_flow_kmol_h)
        self.y_in.setValue(s.gas_in.mole_fraction(s.solute_id))
        self.strip_factor.setValue(s.strip_factor)
        if s.recovery_target:
            self.recovery.setValue(s.recovery_target)
        self.n_stages.setValue(s.n_stages or 0)
        if s.packing_height_m:
            self.packing_height.setValue(s.packing_height_m)


class CascadePanel(QWidget):
    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        self.absorber_panel = AbsorberPanel()
        self.stripper_panel = StripperPanel()
        circ = QGroupBox("Circulation & Loadings")
        cf = QFormLayout(circ)
        self.lean = _dspin(0.0, 1.0, 0.01, 4, 0.005)
        self.rich_max = _dspin(0.0, 1.0, 0.45, 4, 0.01)
        self.L_circ = _dspin(0.0, 1e7, 0.0, 3, 10)
        self.L_circ.setSpecialValueText("auto")
        cf.addRow("Lean loading", self.lean)
        cf.addRow("Rich loading max", self.rich_max)
        cf.addRow("Circulation [kmol/h] (0=auto)", self.L_circ)
        layout.addWidget(circ)
        layout.addWidget(QLabel("Absorber"))
        layout.addWidget(self.absorber_panel)
        layout.addWidget(QLabel("Stripper"))
        layout.addWidget(self.stripper_panel)
        self.absorber_panel.changed.connect(self.changed.emit)
        self.stripper_panel.changed.connect(self.changed.emit)
        self.lean.valueChanged.connect(lambda *_: self.changed.emit())
        self.rich_max.valueChanged.connect(lambda *_: self.changed.emit())

    def to_cascade(self) -> AbsorberStripperCascade:
        abs_ = self.absorber_panel.to_absorber()
        str_ = self.stripper_panel.to_stripper()
        L = self.L_circ.value()
        return AbsorberStripperCascade(
            name="Cascade",
            mode=abs_.mode,
            absorber=abs_,
            stripper=str_,
            lean_loading=self.lean.value(),
            rich_loading_max=self.rich_max.value(),
            solvent_circulation_kmol_h=L if L > 0 else None,
            sour_gas=abs_.gas_in,
            include_energy_balance=True,
        )

    def load_cascade(self, c: AbsorberStripperCascade) -> None:
        self.absorber_panel.load_absorber(c.absorber)
        self.stripper_panel.load_stripper(c.stripper)
        if c.lean_loading is not None:
            self.lean.setValue(c.lean_loading)
        if c.rich_loading_max is not None:
            self.rich_max.setValue(c.rich_loading_max)
        if c.solvent_circulation_kmol_h:
            self.L_circ.setValue(c.solvent_circulation_kmol_h)
