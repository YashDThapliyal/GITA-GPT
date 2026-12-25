from gita_gpt.index import build_index, ensure_index, open_collection, verse_id
from gita_gpt.retrieval import search
from gita_gpt.verses import Verse, load_verses
from tests.conftest import FakeCollection, HashEmbedding

VERSES = tuple(
    Verse(chapter=1, chapter_title="Title", verse=str(n), reference=f"1.{n}", text=f"text {n}")
    for n in range(1, 6)
)


def test_verse_id_is_stable_and_readable():
    assert verse_id(VERSES[0]) == "bg-1.1"


def test_build_index_upserts_in_batches():
    collection = FakeCollection()

    indexed = build_index(collection, VERSES, batch_size=2)

    assert indexed == 5
    assert [len(batch["ids"]) for batch in collection.upserts] == [2, 2, 1]
    first = collection.upserts[0]
    assert first["documents"][0] == "text 1"
    assert first["metadatas"][0] == {
        "chapter": 1,
        "chapter_title": "Title",
        "verse": "1",
        "reference": "1.1",
    }


def test_build_index_removes_verses_no_longer_in_the_dataset():
    collection = FakeCollection(ids=("bg-1.1", "bg-9.99"))

    build_index(collection, VERSES)

    assert collection.deleted == [["bg-9.99"]]


def test_build_index_deletes_nothing_when_no_verse_is_stale():
    collection = FakeCollection(ids=("bg-1.1",))

    build_index(collection, VERSES)

    assert collection.deleted == []


def test_real_collection_drops_removed_verses(settings):
    collection = open_collection(settings, HashEmbedding())
    verses = load_verses(settings.data_path)
    build_index(collection, verses)

    build_index(collection, verses[:2])

    assert collection.count() == 2


def test_ensure_index_builds_when_the_collection_is_incomplete():
    collection = FakeCollection(count=2)

    assert ensure_index(collection, VERSES) is True
    assert collection.upserts


def test_ensure_index_skips_a_complete_collection():
    collection = FakeCollection(count=len(VERSES))

    assert ensure_index(collection, VERSES) is False
    assert collection.upserts == []


def test_real_collection_retrieves_the_matching_verse(indexed_collection):
    results = search(indexed_collection, "what is my duty and the fruits of actions", 2)

    assert len(results) == 2
    assert results[0].reference == "2.47"
    assert results[0].chapter_title == "Sankhya Yog"
    assert all(0.0 <= verse.similarity <= 100.0 for verse in results)
    assert results[0].similarity >= results[1].similarity


def test_real_collection_uses_cosine_distance(settings):
    collection = open_collection(settings, HashEmbedding())
    build_index(collection, (Verse(2, "Title", "1", "2.1", "duty duty duty"),))

    assert search(collection, "duty", 1)[0].similarity == 100.0


def test_rebuilding_the_index_does_not_duplicate_verses(settings):
    collection = open_collection(settings, HashEmbedding())
    verses = load_verses(settings.data_path)

    build_index(collection, verses)
    build_index(collection, verses)

    assert collection.count() == len(verses)
    assert open_collection(settings, HashEmbedding()).count() == len(verses)
