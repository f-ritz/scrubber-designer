"""Shared fixtures for scrubber-designer tests."""

from __future__ import annotations

import pytest

from scrubber_designer.data.component_library import default_property_package, load_component_library
from scrubber_designer.domain.thermo.henrys_law import HenrysLawModel


@pytest.fixture
def library():
    return load_component_library()


@pytest.fixture
def package():
    return default_property_package()


@pytest.fixture
def henry_model(package):
    return package.build_model()
