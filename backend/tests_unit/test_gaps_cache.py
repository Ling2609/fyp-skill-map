"""29 Nov 2026 (her report: "Loading the skill gaps…" took long): the career office's skill gaps are served from the last
result at once and refreshed in the background, like the tidied job ads; only a server that never worked them out waits."""
import threading
import time

from app.routers import admin


class _NoDb:
    def close(self):
        pass


def _setup(monkeypatch, value, at):
    calls = []
    done = threading.Event()
    def work(db):
        calls.append(db)
        admin._gaps_cache.update(at=time.time(), value=[{"skill": "Docker", "students": len(calls), "of_students": 9}])
        done.set()
    monkeypatch.setattr(admin, "_work_out_gaps", work)
    monkeypatch.setattr(admin, "SessionLocal", _NoDb)
    monkeypatch.setattr(admin, "_gaps_cache", {"at": at, "value": value})
    return calls, done


def test_a_fresh_result_is_served_without_work(monkeypatch):
    old = [{"skill": "Git", "students": 3, "of_students": 9}]
    calls, _ = _setup(monkeypatch, old, time.time())
    assert admin.common_skill_gaps(db=None) == old and calls == []


def test_a_stale_result_is_served_at_once_and_refreshed_in_the_background(monkeypatch):
    old = [{"skill": "Git", "students": 3, "of_students": 9}]
    calls, done = _setup(monkeypatch, old, 0.0)          # "at" = 0: marked stale after a change
    assert admin.common_skill_gaps(db=None) == old       # no waiting
    assert done.wait(5) and len(calls) == 1
    assert admin._gaps_cache["value"][0]["skill"] == "Docker"


def test_the_first_request_after_a_start_works_it_out_once(monkeypatch):
    calls, _ = _setup(monkeypatch, None, 0.0)
    assert admin.common_skill_gaps(db="session")[0]["skill"] == "Docker" and calls == ["session"]
