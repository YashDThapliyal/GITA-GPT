from pathlib import Path

import pytest

from gita_gpt.config import DEFAULT_MODEL, PROJECT_ROOT, load_settings
from gita_gpt.exceptions import ConfigError


def test_defaults_point_at_the_bundled_data():
    settings = load_settings({})

    assert settings.groq_api_key is None
    assert settings.groq_model == DEFAULT_MODEL
    assert settings.data_path == PROJECT_ROOT / "gita.csv"
    assert settings.chroma_path == PROJECT_ROOT / "chroma_db"
    assert settings.static_dir == PROJECT_ROOT / "static"
    assert settings.cors_origins == ()
    assert settings.host == "127.0.0.1"
    assert settings.port == 8000


def test_environment_overrides_defaults():
    settings = load_settings(
        {
            "GROQ_API_KEY": "  secret  ",
            "GROQ_MODEL": "some-model",
            "GITA_DATA_PATH": "/tmp/verses.csv",
            "CHROMA_PATH": "/tmp/chroma",
            "CORS_ORIGINS": "https://a.example, https://b.example ,",
            "HOST": "0.0.0.0",
            "PORT": "9001",
        }
    )

    assert settings.groq_api_key == "secret"
    assert settings.groq_model == "some-model"
    assert settings.data_path == Path("/tmp/verses.csv")
    assert settings.chroma_path == Path("/tmp/chroma")
    assert settings.cors_origins == ("https://a.example", "https://b.example")
    assert settings.host == "0.0.0.0"
    assert settings.port == 9001


def test_blank_api_key_counts_as_missing():
    assert load_settings({"GROQ_API_KEY": "   "}).groq_api_key is None


@pytest.mark.parametrize("port", ["abc", "0", "70000", "-1"])
def test_invalid_port_is_rejected(port):
    with pytest.raises(ConfigError, match="PORT"):
        load_settings({"PORT": port})


def test_settings_are_immutable():
    settings = load_settings({})

    with pytest.raises(AttributeError):
        settings.port = 1
