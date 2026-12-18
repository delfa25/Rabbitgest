import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_secret_par_defaut_refuse_hors_dev():
    with pytest.raises(ValidationError):
        Settings(env="cloud")


def test_secret_personnalise_accepte_hors_dev():
    assert Settings(env="cloud", secret_key="x" * 40).env == "cloud"
