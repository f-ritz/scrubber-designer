"""Main application window."""

from __future__ import annotations

import traceback
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSplitter,
    QStatusBar,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QToolBar,
    QVBoxLayout,
    QWidget,
    QDoubleSpinBox,
    QSpinBox,
    QInputDialog,
    QLineEdit,
)

from scrubber_designer import __version__
from scrubber_designer.application.export_service import (
    export_csv,
    export_excel,
    export_report,
    format_report,
)
from scrubber_designer.application.orchestration import CalculationService
from scrubber_designer.application.project_service import Project, ProjectService
from scrubber_designer.application.sensitivity import (
    sensitivity_recovery_vs_solvent,
    sensitivity_recovery_vs_stages,
)
from scrubber_designer.application.units import UnitSystem
from scrubber_designer.data.component_library import load_component_library
from scrubber_designer.domain.models.component import Component
from scrubber_designer.domain.models.results import CascadeResults, ColumnResults
from scrubber_designer.presentation.views.workspace import (
    AbsorberPanel,
    CascadePanel,
    StripperPanel,
)
from scrubber_designer.presentation.widgets.mpl_canvas import MplCanvas


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"Scrubber Designer {__version__}")
        self.resize(1400, 900)

        self.service = CalculationService()
        self.project = ProjectService.new_blank("absorber")
        self.project_path: Optional[Path] = None
        self.last_results: Optional[Union[ColumnResults, CascadeResults]] = None
        self.preset_meta: Dict[str, Any] = {}

        self._build_ui()
        self._build_menu()
        self._build_toolbar()
        self._load_presets_list()
        self._load_components_table()
        self.statusBar().showMessage("Ready — load a preset or enter case data, then Calculate.")

    # ── UI construction ──────────────────────────────────────────────
    def _build_ui(self) -> None:
        tabs = QTabWidget()
        self.tabs = tabs
        tabs.addTab(self._build_project_tab(), "Project & Presets")
        tabs.addTab(self._build_components_tab(), "Components & Properties")
        tabs.addTab(self._build_workspace_tab(), "Calculation Workspace")
        tabs.addTab(self._build_results_tab(), "Results & Plots")
        tabs.addTab(self._build_sensitivity_tab(), "Sensitivity")
        tabs.addTab(self._build_report_tab(), "Report")
        self.setCentralWidget(tabs)
        self.setStatusBar(QStatusBar())

    def _build_project_tab(self) -> QWidget:
        w = QWidget()
        layout = QHBoxLayout(w)
        left = QVBoxLayout()
        left.addWidget(QLabel("Built-in Presets"))
        self.preset_list = QListWidget()
        self.preset_list.currentItemChanged.connect(self._on_preset_selected)
        left.addWidget(self.preset_list)
        btn_row = QHBoxLayout()
        load_btn = QPushButton("Load Preset")
        load_btn.clicked.connect(self._load_selected_preset)
        run_btn = QPushButton("Load & Calculate")
        run_btn.clicked.connect(self._load_and_run_preset)
        btn_row.addWidget(load_btn)
        btn_row.addWidget(run_btn)
        left.addLayout(btn_row)

        right = QVBoxLayout()
        right.addWidget(QLabel("Preset Documentation"))
        self.preset_docs = QTextEdit()
        self.preset_docs.setReadOnly(True)
        right.addWidget(self.preset_docs)

        proj = QGroupBox("Project")
        pf = QFormLayout(proj)
        self.proj_name = QLineEdit("Untitled Project")
        self.system_type = QComboBox()
        self.system_type.addItems(["absorber", "stripper", "cascade"])
        self.system_type.currentTextChanged.connect(self._on_system_type_changed)
        self.unit_system = QComboBox()
        self.unit_system.addItems(["SI", "US"])
        pf.addRow("Name", self.proj_name)
        pf.addRow("System type", self.system_type)
        pf.addRow("Unit system", self.unit_system)
        right.addWidget(proj)

        layout.addLayout(left, 1)
        layout.addLayout(right, 2)
        return w

    def _build_components_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.addWidget(QLabel("Component Library (built-in + custom)"))
        self.comp_table = QTableWidget(0, 6)
        self.comp_table.setHorizontalHeaderLabels(
            ["ID", "Name", "Formula", "MW", "Henry H_ref [Pa]", "Tags"]
        )
        self.comp_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.comp_table.setAlternatingRowColors(True)
        self.comp_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        layout.addWidget(self.comp_table)
        row = QHBoxLayout()
        add_btn = QPushButton("Add Custom Component")
        add_btn.clicked.connect(self._add_custom_component)
        ref_btn = QPushButton("Refresh")
        ref_btn.setObjectName("secondaryButton")
        ref_btn.clicked.connect(self._load_components_table)
        row.addWidget(add_btn)
        row.addWidget(ref_btn)
        row.addStretch(1)
        layout.addLayout(row)
        self.comp_detail = QTextEdit()
        self.comp_detail.setReadOnly(True)
        self.comp_detail.setMaximumHeight(160)
        self.comp_table.itemSelectionChanged.connect(self._show_component_detail)
        layout.addWidget(QLabel("Selected component details"))
        layout.addWidget(self.comp_detail)
        return w

    def _build_workspace_tab(self) -> QWidget:
        w = QWidget()
        layout = QHBoxLayout(w)
        splitter = QSplitter(Qt.Horizontal)

        left = QWidget()
        ll = QVBoxLayout(left)
        ll.addWidget(QLabel("System type follows Project tab"))
        self.workspace_stack_host = QVBoxLayout()
        self.absorber_panel = AbsorberPanel()
        self.stripper_panel = StripperPanel()
        self.cascade_panel = CascadePanel()
        self.workspace_stack_host.addWidget(self.absorber_panel)
        self.workspace_stack_host.addWidget(self.stripper_panel)
        self.cascade_panel.setVisible(False)
        self.stripper_panel.setVisible(False)
        ll.addLayout(self.workspace_stack_host)
        # Also keep cascade in layout but hidden
        ll.addWidget(self.cascade_panel)

        calc_btn = QPushButton("▶  Calculate")
        calc_btn.clicked.connect(self.calculate)
        ll.addWidget(calc_btn)

        right = QWidget()
        rl = QVBoxLayout(right)
        rl.addWidget(QLabel("Quick results"))
        self.quick_results = QTextEdit()
        self.quick_results.setObjectName("resultsView")
        self.quick_results.setReadOnly(True)
        rl.addWidget(self.quick_results)

        splitter.addWidget(left)
        splitter.addWidget(right)
        splitter.setSizes([700, 500])
        layout.addWidget(splitter)
        return w

    def _build_results_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        self.metrics_table = QTableWidget(0, 2)
        self.metrics_table.setHorizontalHeaderLabels(["Metric", "Value"])
        self.metrics_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.metrics_table.setMaximumHeight(220)
        layout.addWidget(self.metrics_table)

        plots = QHBoxLayout()
        self.plot_op = MplCanvas(width=5, height=4)
        self.plot_profile = MplCanvas(width=5, height=4)
        plots.addWidget(self.plot_op)
        plots.addWidget(self.plot_profile)
        layout.addLayout(plots)
        return w

    def _build_sensitivity_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        form = QHBoxLayout()
        self.sens_type = QComboBox()
        self.sens_type.addItems(["recovery vs stages", "recovery vs solvent factor"])
        self.sens_nmin = QSpinBox()
        self.sens_nmin.setRange(1, 100)
        self.sens_nmin.setValue(1)
        self.sens_nmax = QSpinBox()
        self.sens_nmax.setRange(1, 100)
        self.sens_nmax.setValue(25)
        run = QPushButton("Run Sensitivity")
        run.clicked.connect(self._run_sensitivity)
        form.addWidget(QLabel("Study:"))
        form.addWidget(self.sens_type)
        form.addWidget(QLabel("N min"))
        form.addWidget(self.sens_nmin)
        form.addWidget(QLabel("N max"))
        form.addWidget(self.sens_nmax)
        form.addWidget(run)
        form.addStretch(1)
        layout.addLayout(form)
        self.plot_sens = MplCanvas(width=8, height=5)
        layout.addWidget(self.plot_sens)
        self.sens_table = QTableWidget(0, 4)
        self.sens_table.setHorizontalHeaderLabels(["Parameter", "Recovery", "y_out / x_out", "N or L"])
        self.sens_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.sens_table)
        return w

    def _build_report_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        row = QHBoxLayout()
        gen = QPushButton("Generate Report")
        gen.clicked.connect(self._generate_report)
        exp_txt = QPushButton("Export Report…")
        exp_txt.setObjectName("secondaryButton")
        exp_txt.clicked.connect(self._export_report_file)
        exp_csv = QPushButton("Export CSV…")
        exp_csv.setObjectName("secondaryButton")
        exp_csv.clicked.connect(self._export_csv)
        exp_xlsx = QPushButton("Export Excel…")
        exp_xlsx.setObjectName("secondaryButton")
        exp_xlsx.clicked.connect(self._export_excel)
        row.addWidget(gen)
        row.addWidget(exp_txt)
        row.addWidget(exp_csv)
        row.addWidget(exp_xlsx)
        row.addStretch(1)
        layout.addLayout(row)
        self.report_view = QTextEdit()
        self.report_view.setObjectName("resultsView")
        self.report_view.setReadOnly(True)
        layout.addWidget(self.report_view)
        return w

    def _build_menu(self) -> None:
        m = self.menuBar()
        file_m = m.addMenu("&File")
        act_new = QAction("&New Project", self)
        act_new.setShortcut(QKeySequence.New)
        act_new.triggered.connect(self._new_project)
        act_open = QAction("&Open…", self)
        act_open.setShortcut(QKeySequence.Open)
        act_open.triggered.connect(self._open_project)
        act_save = QAction("&Save", self)
        act_save.setShortcut(QKeySequence.Save)
        act_save.triggered.connect(self._save_project)
        act_save_as = QAction("Save &As…", self)
        act_save_as.triggered.connect(self._save_project_as)
        act_quit = QAction("&Quit", self)
        act_quit.setShortcut(QKeySequence.Quit)
        act_quit.triggered.connect(self.close)
        file_m.addAction(act_new)
        file_m.addAction(act_open)
        file_m.addAction(act_save)
        file_m.addAction(act_save_as)
        file_m.addSeparator()
        file_m.addAction(act_quit)

        calc_m = m.addMenu("&Calculate")
        act_run = QAction("&Run Calculation", self)
        act_run.setShortcut(QKeySequence("F5"))
        act_run.triggered.connect(self.calculate)
        calc_m.addAction(act_run)

        help_m = m.addMenu("&Help")
        act_about = QAction("&About", self)
        act_about.triggered.connect(self._about)
        help_m.addAction(act_about)

    def _build_toolbar(self) -> None:
        tb = QToolBar("Main")
        tb.setMovable(False)
        self.addToolBar(tb)
        tb.addAction("New", self._new_project)
        tb.addAction("Open", self._open_project)
        tb.addAction("Save", self._save_project)
        tb.addSeparator()
        tb.addAction("Calculate", self.calculate)
        tb.addAction("Export Report", self._export_report_file)

    # ── Presets / components ─────────────────────────────────────────
    def _load_presets_list(self) -> None:
        self.preset_list.clear()
        for p in self.service.list_presets():
            item = QListWidgetItem(p["name"])
            item.setData(Qt.UserRole, p["id"])
            item.setToolTip(p.get("description", ""))
            self.preset_list.addItem(item)

    def _on_preset_selected(self, cur: Optional[QListWidgetItem], _prev=None) -> None:
        if not cur:
            return
        pid = cur.data(Qt.UserRole)
        try:
            data = self.service.load_preset_as_objects(pid)
            meta = data["meta"]
            self.preset_meta = meta
            lines = [
                f"# {meta.get('name')}",
                "",
                meta.get("description", ""),
                "",
                "## Assumptions",
            ]
            for a in meta.get("assumptions", []):
                lines.append(f"• {a}")
            lines.append("")
            lines.append("## Correlations")
            for c in meta.get("correlations", []):
                lines.append(f"• {c}")
            lines.append("")
            lines.append("## Operating ranges")
            for k, v in (meta.get("operating_ranges") or {}).items():
                lines.append(f"• {k}: {v}")
            lines.append("")
            lines.append("## References")
            for r in meta.get("references", []):
                lines.append(f"• {r}")
            self.preset_docs.setPlainText("\n".join(lines))
        except Exception as exc:
            self.preset_docs.setPlainText(str(exc))

    def _load_selected_preset(self) -> None:
        item = self.preset_list.currentItem()
        if not item:
            QMessageBox.information(self, "Preset", "Select a preset first.")
            return
        pid = item.data(Qt.UserRole)
        try:
            data = self.service.load_preset_as_objects(pid)
            meta = data["meta"]
            self.preset_meta = meta
            st = meta.get("system_type", "absorber")
            self.system_type.setCurrentText(st)
            self.proj_name.setText(meta.get("name", pid))
            if "cascade" in data:
                self.cascade_panel.load_cascade(data["cascade"])
                self.project.cascade = data["cascade"]
                self.project.system_type = "cascade"
            if "absorber" in data:
                self.absorber_panel.load_absorber(data["absorber"])
                self.project.absorber = data["absorber"]
                if st == "absorber":
                    self.project.system_type = "absorber"
            if "stripper" in data:
                self.stripper_panel.load_stripper(data["stripper"])
                self.project.stripper = data["stripper"]
            self._on_system_type_changed(st)
            self.tabs.setCurrentIndex(2)
            self.statusBar().showMessage(f"Loaded preset: {meta.get('name')}")
        except Exception as exc:
            QMessageBox.critical(self, "Preset error", str(exc))

    def _load_and_run_preset(self) -> None:
        self._load_selected_preset()
        self.calculate()

    def _load_components_table(self) -> None:
        lib = self.service.package.library
        comps = lib.list()
        self.comp_table.setRowCount(len(comps))
        for i, c in enumerate(comps):
            self.comp_table.setItem(i, 0, QTableWidgetItem(c.id))
            self.comp_table.setItem(i, 1, QTableWidgetItem(c.name))
            self.comp_table.setItem(i, 2, QTableWidgetItem(c.formula))
            self.comp_table.setItem(i, 3, QTableWidgetItem(f"{c.mw:.3f}"))
            href = f"{c.henry_href_pa:.3g}" if c.henry_href_pa else "—"
            self.comp_table.setItem(i, 4, QTableWidgetItem(href))
            self.comp_table.setItem(i, 5, QTableWidgetItem(", ".join(c.tags)))

    def _show_component_detail(self) -> None:
        rows = self.comp_table.selectionModel().selectedRows()
        if not rows:
            return
        cid = self.comp_table.item(rows[0].row(), 0).text()
        try:
            c = self.service.package.library.get(cid)
            self.comp_detail.setPlainText(
                f"{c.name} ({c.formula})\n"
                f"MW: {c.mw} kg/kmol\n"
                f"Tc: {c.tc} K  Pc: {c.pc} Pa  ω: {c.omega}\n"
                f"Antoine A,B,C: {c.antoine_a}, {c.antoine_b}, {c.antoine_c}\n"
                f"Henry A–D: {c.henry_a}, {c.henry_b}, {c.henry_c}, {c.henry_d}\n"
                f"Henry H_ref: {c.henry_href_pa} Pa @ {c.henry_tref_k} K\n"
                f"ΔH_sol: {c.henry_dh_j_mol} J/mol  ΔH_abs: {c.heat_of_absorption_j_mol}\n"
                f"Source: {c.source}\n"
                f"Custom: {c.custom}"
            )
        except Exception as exc:
            self.comp_detail.setPlainText(str(exc))

    def _add_custom_component(self) -> None:
        cid, ok = QInputDialog.getText(self, "Custom component", "Component ID:")
        if not ok or not cid.strip():
            return
        name, ok = QInputDialog.getText(self, "Custom component", "Name:", text=cid)
        if not ok:
            return
        mw, ok = QInputDialog.getDouble(self, "Custom component", "MW [g/mol]:", 50.0, 1.0, 1000.0, 3)
        if not ok:
            return
        href, ok = QInputDialog.getDouble(
            self, "Custom component", "Henry H_ref [Pa] (0 if N/A):", 1e8, 0, 1e15, 3
        )
        if not ok:
            return
        c = Component(
            id=cid.strip(),
            name=name.strip() or cid.strip(),
            formula=cid.strip(),
            mw=mw,
            henry_href_pa=href if href > 0 else None,
            henry_tref_k=298.15,
            custom=True,
            tags=["custom"],
            source="user-defined",
        )
        try:
            self.service.package.library.add(c, overwrite=True)
            self.service.reload_thermo()
            self.project.custom_components.append(c.to_dict())
            self._load_components_table()
            self.statusBar().showMessage(f"Added custom component {c.id}")
        except Exception as exc:
            QMessageBox.critical(self, "Error", str(exc))

    def _on_system_type_changed(self, st: str) -> None:
        self.absorber_panel.setVisible(st == "absorber")
        self.stripper_panel.setVisible(st == "stripper")
        self.cascade_panel.setVisible(st == "cascade")
        self.project.system_type = st

    # ── Calculate ────────────────────────────────────────────────────
    def calculate(self) -> None:
        st = self.system_type.currentText()
        try:
            if st == "absorber":
                a = self.absorber_panel.to_absorber()
                self.project.absorber = a
                v, res = self.service.run_absorber(a)
                self.last_results = res
                if not v.ok:
                    QMessageBox.warning(self, "Validation", v.summary())
            elif st == "stripper":
                s = self.stripper_panel.to_stripper()
                self.project.stripper = s
                v, res = self.service.run_stripper(s)
                self.last_results = res
                if not v.ok:
                    QMessageBox.warning(self, "Validation", v.summary())
            else:
                c = self.cascade_panel.to_cascade()
                self.project.cascade = c
                v, res = self.service.run_cascade(c)
                self.last_results = res
                if not v.ok:
                    QMessageBox.warning(self, "Validation", v.summary())

            self._display_results(self.last_results)
            self.tabs.setCurrentIndex(3)
            ok = getattr(self.last_results, "success", False)
            self.statusBar().showMessage(
                "Calculation succeeded." if ok else "Calculation finished with errors."
            )
        except Exception as exc:
            traceback.print_exc()
            QMessageBox.critical(self, "Calculation error", f"{exc}\n\n{traceback.format_exc()}")

    def _display_results(self, res: Optional[Union[ColumnResults, CascadeResults]]) -> None:
        if res is None:
            return
        text = format_report(res, title=self.proj_name.text() or "Results")
        self.quick_results.setPlainText(text)
        self.report_view.setPlainText(text)

        # Metrics table
        metrics: List[tuple] = []
        if isinstance(res, CascadeResults):
            metrics = [
                ("Success", str(res.success)),
                ("Overall recovery", f"{res.overall_solute_recovery:.4%}"),
                ("Solvent circulation [kmol/h]", f"{res.solvent_circulation_kmol_h:.4g}"),
                ("Lean loading", f"{res.lean_loading:.4g}"),
                ("Rich loading", f"{res.rich_loading:.4g}"),
                ("Absorber stages", f"{res.absorber.n_stages}"),
                ("Stripper stages", f"{res.stripper.n_stages}"),
                ("y_out (sweet gas)", f"{res.absorber.y_out:.6g}"),
                ("Q absorption [kW]", f"{(res.heat_of_absorption_w or 0)/1e3:.4g}"),
                ("Q reboiler [kW]", f"{(res.reboiler_duty_w or 0)/1e3:.4g}"),
                ("Q lean cooler [kW]", f"{(res.lean_cooler_duty_w or 0)/1e3:.4g}"),
            ]
            col = res.absorber
        else:
            metrics = [
                ("Success", str(res.success)),
                ("Method", res.method),
                ("Mode", res.mode),
                ("Recovery", f"{res.recovery:.4%}"),
                ("N stages", f"{res.n_stages}"),
                ("m", f"{res.m_equilibrium_slope:.6g}"),
                ("A", f"{res.absorption_factor}"),
                ("S", f"{res.stripping_factor}"),
                ("y_in → y_out", f"{res.y_in:.6g} → {res.y_out:.6g}"),
                ("x_in → x_out", f"{res.x_in:.6g} → {res.x_out:.6g}"),
                ("L [kmol/h]", f"{res.liquid_in_kmol_h:.4g}"),
                ("G [kmol/h]", f"{res.gas_in_kmol_h:.4g}"),
                ("L_min", f"{res.l_min_kmol_h}"),
                ("N_OG", f"{res.ntu_og}"),
                ("Z packing [m]", f"{res.packing_height_m}"),
            ]
            if res.hydraulics:
                metrics.append(("Diameter [m]", f"{res.hydraulics.diameter_m:.3g}"))
                metrics.append(("Flood fraction", f"{res.hydraulics.flood_fraction:.1%}"))
                metrics.append(("ΔP [Pa/m]", f"{res.hydraulics.pressure_drop_pa_per_m:.3g}"))
            col = res

        self.metrics_table.setRowCount(len(metrics))
        for i, (k, v) in enumerate(metrics):
            self.metrics_table.setItem(i, 0, QTableWidgetItem(k))
            self.metrics_table.setItem(i, 1, QTableWidgetItem(str(v)))

        # Operating / equilibrium plot
        if col.operating_line_x and col.equilibrium_line_x:
            self.plot_op.plot_xy(
                [
                    (col.equilibrium_line_x, col.equilibrium_line_y, "Equilibrium y*=m x", {"linestyle": "--", "color": "#b91c1c"}),
                    (col.operating_line_x, col.operating_line_y, "Operating line", {"color": "#0369a1", "linewidth": 2}),
                ],
                xlabel="x (liquid mole frac)",
                ylabel="y (gas mole frac)",
                title="McCabe–Thiele style (key solute)",
            )
        # Profile
        if col.profile and col.profile.stage_or_z:
            series = []
            if col.profile.y:
                series.append((col.profile.stage_or_z[: len(col.profile.y)], col.profile.y, "y gas", {"color": "#0369a1"}))
            if col.profile.x:
                series.append((col.profile.stage_or_z[: len(col.profile.x)], col.profile.x, "x liquid", {"color": "#15803d"}))
            self.plot_profile.plot_xy(
                series,
                xlabel="Stage or height",
                ylabel="Mole fraction",
                title="Composition profile",
            )

        self.project.results = res.to_dict()

    # ── Sensitivity ──────────────────────────────────────────────────
    def _run_sensitivity(self) -> None:
        try:
            a = self.absorber_panel.to_absorber()
            thermo = self.service.package.build_model()
            lib = self.service.package.library
            if self.sens_type.currentIndex() == 0:
                # Need fixed L for stages sweep — use rating style
                a.mode = a.mode
                if a.n_stages is None:
                    a.n_stages = 10
                # For stages sweep use rating with fixed L
                from scrubber_designer.domain.models.column import ColumnMode

                a.mode = ColumnMode.RATING
                if a.liquid_rate_kmol_h is None:
                    a.liquid_rate_kmol_h = a.liquid_in.total_flow_kmol_h
                sr = sensitivity_recovery_vs_stages(
                    a, thermo, lib, self.sens_nmin.value(), self.sens_nmax.value()
                )
                xs = [p.parameter for p in sr.points]
                ys = [p.recovery for p in sr.points]
                self.plot_sens.plot_xy(
                    [(xs, ys, "Recovery", {"marker": "o", "color": "#0369a1"})],
                    xlabel="Number of stages N",
                    ylabel="Fractional recovery",
                    title="Recovery vs stages",
                )
            else:
                sr = sensitivity_recovery_vs_solvent(a, thermo, lib)
                xs = [p.parameter for p in sr.points]
                ys = [p.recovery for p in sr.points]
                self.plot_sens.plot_xy(
                    [(xs, ys, "Recovery", {"marker": "o", "color": "#15803d"})],
                    xlabel="Solvent factor L/L_min",
                    ylabel="Fractional recovery",
                    title="Recovery vs solvent rate factor",
                )
            self.sens_table.setRowCount(len(sr.points))
            for i, p in enumerate(sr.points):
                self.sens_table.setItem(i, 0, QTableWidgetItem(f"{p.parameter:.4g}"))
                self.sens_table.setItem(i, 1, QTableWidgetItem(f"{p.recovery:.4%}"))
                self.sens_table.setItem(i, 2, QTableWidgetItem(f"{p.y_out:.5g} / {p.x_out:.5g}"))
                self.sens_table.setItem(
                    i, 3, QTableWidgetItem(f"N={p.n_stages:.3g}, L={p.extras.get('L', 0):.4g}")
                )
            self.statusBar().showMessage("Sensitivity study complete.")
        except Exception as exc:
            QMessageBox.critical(self, "Sensitivity error", str(exc))

    # ── Report / export ──────────────────────────────────────────────
    def _generate_report(self) -> None:
        if not self.last_results:
            QMessageBox.information(self, "Report", "Run a calculation first.")
            return
        meta = {"project": self.proj_name.text(), "system": self.system_type.currentText()}
        meta.update({k: str(v) for k, v in (self.preset_meta or {}).items() if k in ("id", "name")})
        self.report_view.setPlainText(
            format_report(self.last_results, title=self.proj_name.text(), meta=meta)
        )

    def _export_report_file(self) -> None:
        if not self.last_results:
            QMessageBox.information(self, "Export", "Run a calculation first.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export report", "report.txt", "Text (*.txt)")
        if path:
            export_report(self.last_results, path, title=self.proj_name.text())
            self.statusBar().showMessage(f"Report saved: {path}")

    def _export_csv(self) -> None:
        if not self.last_results:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export CSV", "results.csv", "CSV (*.csv)")
        if path:
            export_csv(self.last_results, path)
            self.statusBar().showMessage(f"CSV saved: {path}")

    def _export_excel(self) -> None:
        if not self.last_results:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export Excel", "results.xlsx", "Excel (*.xlsx)")
        if path:
            try:
                export_excel(self.last_results, path)
                self.statusBar().showMessage(f"Excel saved: {path}")
            except Exception as exc:
                QMessageBox.critical(self, "Excel export", str(exc))

    # ── Project I/O ──────────────────────────────────────────────────
    def _new_project(self) -> None:
        st = self.system_type.currentText()
        self.project = ProjectService.new_blank(st)
        self.project_path = None
        self.proj_name.setText(self.project.name)
        self.last_results = None
        self.statusBar().showMessage("New project created.")

    def _open_project(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Open project", "", "Scrubber project (*.json)"
        )
        if not path:
            return
        try:
            self.project = ProjectService.load(path)
            self.project_path = Path(path)
            self.proj_name.setText(self.project.name)
            self.system_type.setCurrentText(self.project.system_type)
            self.unit_system.setCurrentText(self.project.unit_system)
            if self.project.absorber:
                self.absorber_panel.load_absorber(self.project.absorber)
            if self.project.stripper:
                self.stripper_panel.load_stripper(self.project.stripper)
            if self.project.cascade:
                self.cascade_panel.load_cascade(self.project.cascade)
            for cd in self.project.custom_components:
                c = Component.from_dict(cd)
                self.service.package.library.add(c, overwrite=True)
            self.service.reload_thermo()
            self._load_components_table()
            self._on_system_type_changed(self.project.system_type)
            self.statusBar().showMessage(f"Opened {path}")
        except Exception as exc:
            QMessageBox.critical(self, "Open failed", str(exc))

    def _save_project(self) -> None:
        if self.project_path is None:
            self._save_project_as()
            return
        self._write_project(self.project_path)

    def _save_project_as(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Save project", "project.json", "Scrubber project (*.json)"
        )
        if path:
            self.project_path = Path(path)
            self._write_project(self.project_path)

    def _write_project(self, path: Path) -> None:
        self.project.name = self.proj_name.text()
        self.project.system_type = self.system_type.currentText()
        self.project.unit_system = self.unit_system.currentText()
        st = self.project.system_type
        if st == "absorber":
            self.project.absorber = self.absorber_panel.to_absorber()
        elif st == "stripper":
            self.project.stripper = self.stripper_panel.to_stripper()
        else:
            self.project.cascade = self.cascade_panel.to_cascade()
        if self.last_results:
            self.project.results = self.last_results.to_dict()
        ProjectService.save(self.project, path)
        self.statusBar().showMessage(f"Saved {path}")

    def _about(self) -> None:
        QMessageBox.about(
            self,
            "About Scrubber Designer",
            f"<h3>Scrubber Designer {__version__}</h3>"
            "<p>Production-quality gas absorption and stripping calculations.</p>"
            "<p>Equilibrium-stage (Kremser), stage-by-stage, NTU/HTU packed columns, "
            "and absorber–stripper cascades with solvent regeneration.</p>"
            "<p>Layered architecture: domain engine is fully unit-testable and UI-independent.</p>",
        )
