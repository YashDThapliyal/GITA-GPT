import pytest

from gita_gpt.config import PROJECT_ROOT
from gita_gpt.exceptions import DataError
from gita_gpt.verses import load_verses, parse_reference

HEADER = "chapter_number,chapter_title,chapter_verse,translation\n"


def test_parse_single_verse_reference():
    assert parse_reference("2.47") == (2, "47", "2.47")


def test_parse_verse_range_normalises_spacing():
    assert parse_reference(" 1.4 – 1.6 ") == (1, "4–6", "1.4–1.6")


def test_parse_verse_range_accepts_plain_hyphen():
    assert parse_reference("8.23-8.26") == (8, "23–26", "8.23–8.26")


@pytest.mark.parametrize("raw", ["", "chapter two", "2", "2.x", "1.1 – 1.2 – 1.3"])
def test_parse_rejects_malformed_references(raw):
    with pytest.raises(DataError, match="Invalid verse reference"):
        parse_reference(raw)


def test_parse_rejects_ranges_that_span_chapters():
    with pytest.raises(DataError, match="spans chapters"):
        parse_reference("1.46 – 2.1")


def test_load_verses_reads_one_verse_per_row(sample_csv):
    verses = load_verses(sample_csv)

    assert [verse.reference for verse in verses] == ["1.1", "1.4–1.6", "2.47", "6.5"]
    duty = verses[2]
    assert duty.chapter == 2
    assert duty.chapter_title == "Sankhya Yog"
    assert duty.verse == "47"
    assert duty.text.startswith("Perform your duty")


def test_load_verses_collapses_repeated_whitespace(sample_csv):
    assert "ranks, wielding" in load_verses(sample_csv)[1].text


def test_load_verses_reports_a_missing_file(tmp_path):
    with pytest.raises(DataError, match="Could not read"):
        load_verses(tmp_path / "missing.csv")


def test_load_verses_reports_missing_columns(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_text("chapter_verse,text\n1.1,hello\n", encoding="utf-8")

    with pytest.raises(DataError, match="missing columns"):
        load_verses(path)


def test_load_verses_reports_the_line_of_a_bad_row(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_text(
        HEADER + "Chapter 1,Title,1.1,Fine\nChapter 1,Title,oops,Text\n", encoding="utf-8"
    )

    with pytest.raises(DataError, match="line 3"):
        load_verses(path)


def test_load_verses_rejects_empty_translations(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_text(HEADER + 'Chapter 1,Title,1.1,"  "\n', encoding="utf-8")

    with pytest.raises(DataError, match="empty translation"):
        load_verses(path)


def test_load_verses_rejects_duplicate_references(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_text(HEADER + "Chapter 1,Title,1.1,One\nChapter 1,Title,1.1,Two\n", encoding="utf-8")

    with pytest.raises(DataError, match="Duplicate"):
        load_verses(path)


def test_load_verses_rejects_an_empty_dataset(tmp_path):
    path = tmp_path / "empty.csv"
    path.write_text(HEADER, encoding="utf-8")

    with pytest.raises(DataError, match="No verses"):
        load_verses(path)


def test_bundled_dataset_loads_every_chapter():
    verses = load_verses(PROJECT_ROOT / "gita.csv")

    assert len(verses) == 640
    assert {verse.chapter for verse in verses} == set(range(1, 19))
    assert len({verse.reference for verse in verses}) == len(verses)
