"""
2 Dec (code audit items 1 and 7): no API docs page on the real server, and a mistyped setting name is reported at
start-up instead of being ignored without a word.
"""
import unit_setup  # noqa: F401  (settings and the model stand-in, before the app is imported)

from app.config import docs_urls, setting_typos


def test_no_api_description_on_the_real_server():
    assert docs_urls(production=False) == {"docs_url": "/docs", "redoc_url": None, "openapi_url": "/openapi.json"}
    assert docs_urls(production=True) == {"docs_url": None, "redoc_url": None, "openapi_url": None}


def test_a_mistyped_setting_is_named(monkeypatch, tmp_path):
    env = tmp_path / ".env"
    env.write_text("PRODCUTION=1\nSMTP_USER=a@example.com\nE2E_DATABASE_URL=postgresql://x/skillmap_e2e\n")
    monkeypatch.setenv("SECRT_KEY", "x")
    found = setting_typos(str(env))
    assert "PRODCUTION is not a setting; did you mean PRODUCTION?" in found
    assert "SECRT_KEY is not a setting; did you mean SECRET_KEY?" in found
    assert not any(k in line for line in found for k in ("SMTP_USER", "E2E_DATABASE_URL", "PATH "))


def test_no_file_no_typos_from_it(tmp_path):
    assert not any("PRODCUTION" in line for line in setting_typos(str(tmp_path / "missing.env")))
