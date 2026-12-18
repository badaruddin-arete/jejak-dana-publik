import os

import pytest
from hypothesis import HealthCheck, settings

from jejak_dana.core.audit import HasilAudit, jalankan_audit
from jejak_dana.simulasi import DatasetSimulasi, bangkitkan

settings.register_profile("bawaan", max_examples=100, deadline=None)
settings.register_profile(
    "ci",
    max_examples=300,
    deadline=None,
    derandomize=True,
    suppress_health_check=[HealthCheck.too_slow],
)
settings.load_profile(os.environ.get("HYPOTHESIS_PROFILE", "bawaan"))


@pytest.fixture(scope="session")
def dataset() -> DatasetSimulasi:
    return bangkitkan()


@pytest.fixture(scope="session")
def hasil_audit(dataset: DatasetSimulasi) -> HasilAudit:
    return jalankan_audit(dataset.tender, dataset.penawaran, dataset.penyaluran)
