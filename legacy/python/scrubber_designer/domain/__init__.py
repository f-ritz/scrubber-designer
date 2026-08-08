"""Domain layer: pure calculation engine with no UI dependencies."""

from scrubber_designer.domain.models.component import Component, ComponentLibrary
from scrubber_designer.domain.models.stream import Stream, CompositionBasis
from scrubber_designer.domain.models.column import (
    Absorber,
    Stripper,
    ColumnMode,
    PackingType,
    TrayType,
)
from scrubber_designer.domain.models.cascade import AbsorberStripperCascade
from scrubber_designer.domain.models.results import (
    ColumnResults,
    CascadeResults,
    StageProfile,
    HydraulicResults,
)

__all__ = [
    "Component",
    "ComponentLibrary",
    "Stream",
    "CompositionBasis",
    "Absorber",
    "Stripper",
    "ColumnMode",
    "PackingType",
    "TrayType",
    "AbsorberStripperCascade",
    "ColumnResults",
    "CascadeResults",
    "StageProfile",
    "HydraulicResults",
]
