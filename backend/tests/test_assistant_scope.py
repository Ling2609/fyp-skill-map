"""The AI Assistant says what it is, that it has no internet access, today's date, and that it only helps with careers
and skills (7 Dec: a tester got "Joe Biden" and "I'm GPT-4" on the live site). The language model is replaced by a
stand-in, so these tests need no API key; they check what the model is told, not what it answers."""
from datetime import datetime, timezone

import pytest

from app.routers import chatbot


class FakeGroq:
    def __init__(self):
        self.sent = None
        self.chat = self
        self.completions = self

    def create(self, **kw):
        self.sent = kw["messages"]
        msg = type("M", (), {"content": "I only help with careers and skills on SkillMap."})
        return type("R", (), {"choices": [type("C", (), {"message": msg, "finish_reason": "stop"})]})


@pytest.fixture
def groq(monkeypatch):
    fake = FakeGroq()
    monkeypatch.setattr(chatbot, "get_client", lambda: fake)
    monkeypatch.setattr(chatbot, "save_exchange", lambda req, user, reply: None)   # no MongoDB in the tests
    return fake


def test_rules_give_the_date_in_malaysia_time():
    # 20:00 UTC on 6 Dec is already 7 Dec in Malaysia (UTC+8)
    rules = chatbot.assistant_rules(datetime(2026, 12, 6, 20, 0, tzinfo=timezone.utc))
    assert "Today's date is 7 December 2026." in rules
    assert "gpt-oss" in rules and "Never claim to be GPT-4" in rules
    assert "no internet access" in rules
    assert "Only help with careers" in rules


@pytest.mark.parametrize("mode", ["career_counsellor", "skill_development"])
def test_both_modes_get_the_rules(client, users, groq, mode):
    student = users.student()
    r = client.post("/chatbot/", headers=users.h(student), json={
        "mode": mode, "messages": [{"role": "user", "content": "who is the president of usa"}]})
    assert r.status_code == 200, r.text
    first = groq.sent[0]
    assert first["role"] == "system"
    assert "About you and what you help with:" in first["content"]
    assert "Today's date is" in first["content"] and "no internet access" in first["content"]
