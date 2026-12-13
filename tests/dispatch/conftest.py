import pytest
from .helpers import reset


@pytest.fixture(autouse=True)
def clean_database():
    reset()
