from gita_gpt.prompts import (
    build_answer_messages,
    build_related_messages,
    parse_related_questions,
)
from gita_gpt.retrieval import RetrievedVerse

VERSE = RetrievedVerse(
    chapter=2,
    chapter_title="Sankhya Yog",
    verse="47",
    reference="2.47",
    text="Perform your duty.",
    similarity=80.0,
)


def test_answer_messages_keep_instructions_separate_from_the_question():
    system, user = build_answer_messages("What is duty?", (VERSE,))

    assert system["role"] == "system"
    assert "What is duty?" not in system["content"]
    assert user["role"] == "user"
    assert "What is duty?" in user["content"]
    assert "[BG 2.47] Perform your duty." in user["content"]


def test_related_messages_include_question_and_answer():
    system, user = build_related_messages("What is duty?", "Duty is action.")

    assert system["role"] == "system"
    assert "What is duty?" in user["content"]
    assert "Duty is action." in user["content"]


def test_parse_numbered_questions():
    text = "1. What is karma?\n2. What is dharma?\n3. Who is Arjun?"

    assert parse_related_questions(text) == ("What is karma?", "What is dharma?", "Who is Arjun?")


def test_parse_ignores_a_preamble_when_the_list_is_marked():
    text = "Here are three questions:\n\n1) What is karma?\n- What is dharma?\n* **Who is Arjun?**"

    assert parse_related_questions(text) == ("What is karma?", "What is dharma?", "Who is Arjun?")


def test_parse_falls_back_to_plain_lines():
    assert parse_related_questions("What is karma?\n\nWhat is dharma?") == (
        "What is karma?",
        "What is dharma?",
    )


def test_parse_limits_the_number_of_questions():
    text = "\n".join(f"{n}. Question {n}?" for n in range(1, 7))

    assert len(parse_related_questions(text)) == 3
    assert len(parse_related_questions(text, limit=5)) == 5


def test_parse_drops_lines_that_are_not_questions():
    text = "1. I'm sorry, but I can't comply with that.\n2. What is karma?"

    assert parse_related_questions(text) == ("What is karma?",)


def test_parse_strips_markdown_emphasis():
    assert parse_related_questions("1. What is *karma* in the **Gita**?") == (
        "What is karma in the Gita?",
    )


def test_parse_returns_nothing_for_a_refusal():
    assert parse_related_questions("I'm sorry, but I can't comply with that.") == ()


def test_parse_handles_empty_text():
    assert parse_related_questions("  \n ") == ()
