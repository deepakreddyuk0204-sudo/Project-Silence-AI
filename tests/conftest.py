"""Shared pytest configuration.

All inline HTML/text in unit tests is SYNTHETIC and exists only to test software behaviour; it is
never used in research experiments.
"""
import os

import pytest

from silence_ai.utilities.config import ROOT


def pytest_collection_modifyitems(config, items):
    run_net = os.environ.get("SILENCE_RUN_NETWORK_TESTS") == "1"
    skip = pytest.mark.skip(reason="network test; set SILENCE_RUN_NETWORK_TESTS=1")
    for item in items:
        if "network" in item.keywords and not run_net:
            item.add_marker(skip)


@pytest.fixture
def project_root():
    return ROOT
