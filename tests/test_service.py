import pytest

from gita_gpt.service import answer_question
from tests.conftest import FakeChat

RELATED = "1. What is karma?\n2. What is dharma?\n3. Who is Arjun?"


def test_answer_combines_retrieval_answer_and_related_questions(indexed_collection):
    chat = FakeChat(["Do your duty (BG 2.47).", RELATED])

    answer = answer_question(
        "duty and the fruits of actions", 2, collection=indexed_collection, chat=chat
    )

    assert answer.query == "duty and the fruits of actions"
    assert answer.ai_response == "Do your duty (BG 2.47)."
    assert [verse.reference for verse in answer.verses][0] == "2.47"
    assert len(answer.verses) == 2
    assert answer.related_questions == ("What is karma?", "What is dharma?", "Who is Arjun?")


def test_the_answer_prompt_contains_the_retrieved_verses(indexed_collection):
    chat = FakeChat(["An answer.", RELATED])

    answer_question("duty and the fruits of actions", 1, collection=indexed_collection, chat=chat)

    answer_prompt = chat.calls[0][-1]["content"]
    assert "[BG 2.47]" in answer_prompt
    assert "An answer." in chat.calls[1][-1]["content"]


def test_a_failed_related_question_call_does_not_fail_the_answer(indexed_collection):
    chat = FakeChat(["An answer.", RuntimeError("rate limited")])

    answer = answer_question(
        "duty and the fruits of actions", 1, collection=indexed_collection, chat=chat
    )

    assert answer.ai_response == "An answer."
    assert answer.related_questions == ()


def test_a_failed_answer_call_propagates(indexed_collection):
    chat = FakeChat([RuntimeError("boom")])

    with pytest.raises(RuntimeError, match="boom"):
        answer_question(
            "duty and the fruits of actions", 1, collection=indexed_collection, chat=chat
        )
