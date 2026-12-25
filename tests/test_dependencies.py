from gita_gpt.config import load_settings
from gita_gpt.dependencies import build_dependencies
from gita_gpt.llm import GroqChatModel
from tests.conftest import HashEmbedding


def test_dependencies_build_the_index_on_first_run(settings):
    deps = build_dependencies(settings, HashEmbedding())

    assert deps.collection is not None
    assert deps.collection.count() == 4
    assert isinstance(deps.chat, GroqChatModel)


def test_dependencies_reuse_an_existing_index(settings, monkeypatch):
    build_dependencies(settings, HashEmbedding())
    rebuilds: list[int] = []
    monkeypatch.setattr(
        "gita_gpt.index.build_index", lambda _collection, verses: rebuilds.append(len(verses))
    )

    deps = build_dependencies(settings, HashEmbedding())

    assert rebuilds == []
    assert deps.collection.count() == 4


def test_missing_data_leaves_the_index_unavailable(tmp_path):
    settings = load_settings(
        {"GITA_DATA_PATH": str(tmp_path / "missing.csv"), "CHROMA_PATH": str(tmp_path / "chroma")}
    )

    deps = build_dependencies(settings, HashEmbedding())

    assert deps.collection is None
    assert deps.chat is None
