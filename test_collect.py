import sqlite3

import pytest

import collect
from arc import parse, render
from collect import record


def test_mapping():
    row = {
        "question": "What?",
        "choices": {"text": ["one", "two"], "label": ["2", "1"]},
        "answerKey": "1",
    }
    prompt, letters, key = render(row)
    assert key == "B" and "A. one\nB. two" in prompt and "1" not in prompt
    assert parse(" B.\n", letters) == key
    for bad in ["C", "AB", "B because", "", "B.."]:
        assert parse(bad, letters) is None
    with pytest.raises(ValueError):
        render(dict(row, answerKey="3"))


def test_resume(tmp_path):
    path = tmp_path / "test.sqlite"
    db = sqlite3.connect(path)
    db.execute("create table calls(id text primary key,result text)")
    record(db, "a", lambda: 1)
    db.close()
    db = sqlite3.connect(path)
    record(db, "a", lambda: pytest.fail("repeated"))
    assert db.execute("select result from calls").fetchone() == ("1",)
    db.close()


def test_transport_limit(monkeypatch):
    attempts = []

    def offline(*args):
        attempts.append(args)
        raise TimeoutError()

    monkeypatch.setattr(collect, "request", offline)
    result = collect.generate(0, "fixture", "AB", "B")
    assert len(attempts) == 2 and result["status"] == "missing"
    assert "correct" not in result


def test_format_constraint(monkeypatch):
    def fixture(i, path, payload):
        assert payload["grammar"] == "root ::= [ABC]"
        assert payload["max_tokens"] == 8 and payload["temperature"] == 0
        return {"choices": [{"message": {"content": "A or B"}}], "usage": {}}

    monkeypatch.setattr(collect, "request", fixture)
    result = collect.generate(0, "fixture", "ABC", "A")
    assert result["status"] == "ok" and not result["correct"]
