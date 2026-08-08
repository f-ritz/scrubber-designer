"""Project save/load and export services."""

from __future__ import annotations

import json
from pathlib import Path

from scrubber_designer.application.export_service import (
    export_csv,
    export_report,
    format_report,
)
from scrubber_designer.application.orchestration import CalculationService
from scrubber_designer.application.project_service import Project, ProjectService
from scrubber_designer.application.validation import validate_absorber
from scrubber_designer.domain.models.column import Absorber, ColumnMode
from scrubber_designer.domain.models.stream import Stream


def test_project_roundtrip(tmp_path):
    p = ProjectService.new_blank("absorber")
    p.name = "Test"
    p.absorber = Absorber(
        mode=ColumnMode.DESIGN,
        gas_in=Stream(total_flow_kmol_h=50, mole_fractions={"H2S": 0.01, "N2": 0.99}),
        recovery_target=0.9,
        solute_id="H2S",
        solvent_id="MDEA",
    )
    path = tmp_path / "p.json"
    ProjectService.save(p, path)
    p2 = ProjectService.load(path)
    assert p2.name == "Test"
    assert p2.absorber is not None
    assert p2.absorber.recovery_target == 0.9


def test_export_csv_and_report(tmp_path):
    svc = CalculationService()
    data = svc.load_preset_as_objects("water_scrubbing")
    _, res = svc.run_absorber(data["absorber"])
    assert res.success
    csv_path = tmp_path / "r.csv"
    export_csv(res, csv_path)
    assert csv_path.exists()
    txt = format_report(res)
    assert "Recovery" in txt or "recovery" in txt.lower()
    rep = tmp_path / "r.txt"
    export_report(res, rep)
    assert rep.exists()


def test_validation_catches_bad_recovery():
    a = Absorber(
        mode=ColumnMode.DESIGN,
        gas_in=Stream(total_flow_kmol_h=10, mole_fractions={"H2S": 0.01}),
        recovery_target=1.5,
        solute_id="H2S",
    )
    v = validate_absorber(a)
    assert not v.ok
