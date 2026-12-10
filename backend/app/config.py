import difflib
import os

from dotenv import dotenv_values
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    database_url: str
    secret_key: str
    algorithm: str = "HS256"
    # How long a sign-in lasts (the server's .env sets 480 = 8 hours). The privacy notice promises only that the
    # sign-in cookie "ends when you sign out or your sign-in expires" (frontend/src/pages/privacyText.js, 5 Dec):
    # if a period is ever named there, change it together with this setting.
    access_token_expire_minutes: int = 30
    gemini_api_key: str = ""
    groq_api_key: str = ""
    mistral_api_key: str = ""   # skill checker option (app/services/skill_checker.py), Mistral's free API tier
    cohere_api_key: str = ""    # skill checker (app/services/skill_checker.py), Cohere trial key
    # 8 Dec: AI check on extracted job skills: soft skills and spoken languages saved as "hard" are moved to soft, nothing
    # is dropped (app/services/job_skill_store.soft_skill_check; measured in docs/evidence/job_skill_extraction/
    # category_check_result.txt). "groq" or "cohere"; empty = off
    # (the word rules in job_skill_tidy.py still run). Off in tests, so they never call a model.
    non_skill_check: str = ""
    # 10 Dec: a model labels each sentence of a job ad (duty, requirement, nice to have ...) and the label moves a
    # skill's level (app/services/ad_sections.py, job_skill_tidy.section_levels). "groq" = on (gpt-oss-20b);
    # empty = off (heading rules only). Off in tests, so they never call a model.
    ad_sections: str = ""
    jsearch_key: str = ""   # RapidAPI key for JSearch (live jobs)
    # MongoDB: chatbot conversations (app/mongo.py). Defaults match a local install; override in backend/.env
    mongodb_url: str = "mongodb://localhost:27017"
    mongodb_db: str = "skillmap"
    # Skill relationship model (app/services/skill_relation.py). Empty = off: matching uses cosine >= 0.7.
    # e.g. RELATION_MODEL_DIR=data/relation_model_esco_onet_v1_skillmap_v2_nli_rw3x20 (folder unzipped from Colab)
    relation_model_dir: str = ""
    # p_satisfies at or above = has it. 0.8 is RUN 4's cut-off, chosen on blind set v1 only (6 Oct); run 5's is chosen
    # on v1 + v2 before blind set v3 exists (references.md, run-5 pass rule)
    relation_cutoff: float = 0.8
    # Email for "Forgot password" (Gmail SMTP + app password; see references.md "OTP, email verification and
    # forgot password"). Empty = not set up: the code is printed in the backend console instead (development only)
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    # 26 Nov (Google Cloud: Gmail refuses SMTP logins from the server's address): a sending service such as Brevo logs
    # in with its own user name, so the From address is set apart. Empty = SMTP_USER (Gmail, as before)
    smtp_from: str = ""
    # 30 Nov (audit): the address the privacy notice gives for questions and deletion requests. Required in production
    # (app/services/production.py), so the notice never shows a placeholder.
    privacy_contact: str = ""
    # Browser tests only (23 Nov, email verification): E2E_OUTBOX=1 writes every email to backend/.e2e_outbox/
    # instead of sending it, so the tests can read the code. Allowed only on the skillmap_e2e database; on any other
    # database the backend refuses to start (app/services/mailer.py check_outbox).
    e2e_outbox: bool = False
    # 24 Nov (deployment audit, item 2): PRODUCTION=1 on a real server. The backend then refuses to start without
    # email (SMTP), a strong SECRET_KEY and a real database password, refuses the e2e outbox, and never prints an
    # email (or its code) to the log (app/services/production.py). Unset = local development, as before.
    production: bool = False
    # 24 Nov (deployment audit, item 3): AI requests per user, all AI features together (app/services/rate_limit.py).
    # Starting values: adjust after measuring real use
    ai_requests_per_hour: int = 60
    ai_requests_per_day: int = 200
    ai_parallel_per_user: int = 2      # AI calls one user may have running at the same moment
    # Per-address limits x this number. Only for tests and local browser runs, where every request comes from one
    # address; PRODUCTION=1 refuses a value above 1 (app/services/production.py)
    ip_limit_multiplier: int = 1
    # Websites allowed to call the API (13 Oct audit): comma-separated, e.g. for a Docker / demo address
    # CORS_ORIGINS=http://localhost:5173,http://192.168.1.20:5173
    cors_origins: str = "http://localhost:5173"
    # Connect GitHub (14 Oct): a GitHub OAuth app proves which GitHub accounts are a student's own. Empty = not set up:
    # students can't connect, repos are still read but can't be checked as theirs. README "Connect GitHub".
    github_client_id: str = ""
    github_client_secret: str = ""
    # Where the frontend runs: GitHub sends the student back to <frontend_url>/github/callback after connecting
    frontend_url: str = "http://localhost:5173"

    # 2 Dec (code audit item 5): model_config replaces the inner "class Config", which Pydantic v3 removes.
    # Unknown keys in .env are still ignored (it also holds E2E_DATABASE_URL and other keys for scripts), so a typo
    # is caught by setting_typos() below instead of by refusing to start.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()


def docs_urls(production: bool) -> dict:
    """2 Dec (code audit item 1, and the re-audit): on the real server no API description at all, neither the
    Swagger page nor /openapi.json (the endpoint list); on a developer's computer Swagger at /docs. Never ReDoc.
    The healthchecks read / instead (docker-compose*.yml)."""
    if production:
        return {"docs_url": None, "redoc_url": None, "openapi_url": None}
    return {"docs_url": "/docs", "redoc_url": None, "openapi_url": "/openapi.json"}


def setting_typos(env_file: str = ".env") -> list[str]:
    """2 Dec (code audit item 7): a key in .env or the environment that is almost, but not exactly, a setting's
    name, e.g. PRODCUTION=1 for PRODUCTION. Such a key is ignored, so the check it was meant to turn on never runs;
    the backend names it in the log at start-up (app/main.py)."""
    known = {name.upper() for name in Settings.model_fields}
    keys = set(os.environ)
    if os.path.exists(env_file):
        keys |= set(dotenv_values(env_file))
    out = []
    for key in sorted(k.upper() for k in keys):
        if key in known or any(name in key for name in known):   # E2E_DATABASE_URL, TEST_DATABASE_URL: meant
            continue
        near = difflib.get_close_matches(key, known, n=1, cutoff=0.85)
        if near:
            out.append(f"{key} is not a setting; did you mean {near[0]}?")
    return out