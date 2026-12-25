import pytest

from gita_gpt.retrieval import search, similarity_from_distance
from tests.conftest import FakeCollection


@pytest.mark.parametrize(
    ("distance", "expected"),
    [(0.0, 100.0), (0.25, 75.0), (0.3333, 66.7), (1.0, 0.0), (1.4, 0.0), (-0.2, 100.0)],
)
def test_similarity_is_a_clamped_percentage(distance, expected):
    assert similarity_from_distance(distance) == expected


def test_search_maps_chroma_results_to_verses():
    collection = FakeCollection(
        result={
            "documents": [["Perform your duty."]],
            "metadatas": [
                [{"chapter": 2, "chapter_title": "Sankhya Yog", "verse": "47", "reference": "2.47"}]
            ],
            "distances": [[0.2]],
        }
    )

    (verse,) = search(collection, "duty", 3)

    assert collection.queries == [{"query_texts": ["duty"], "n_results": 3}]
    assert verse.chapter == 2
    assert verse.chapter_title == "Sankhya Yog"
    assert verse.verse == "47"
    assert verse.reference == "2.47"
    assert verse.text == "Perform your duty."
    assert verse.similarity == 80.0


def test_search_returns_nothing_for_an_empty_result():
    assert search(FakeCollection(), "anything", 3) == ()


def test_search_tolerates_missing_result_keys():
    collection = FakeCollection(result={"documents": None, "metadatas": None, "distances": None})

    assert search(collection, "anything", 3) == ()
