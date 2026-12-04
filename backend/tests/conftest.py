"""
SkillMap regression tests (12 Oct 2026; from an outside audit: "the biggest project-wide risk is no repeatable
regression suite"). They run the real API (FastAPI TestClient) on a THROWAWAY PostgreSQL database that is dropped
and created again at the start of every run, so your real data is never touched.

Run from backend/ with the venv active:   python -m pytest
By default it uses the server, user and password of DATABASE_URL in backend/.env with the database name
"skillmap_test" (made for the run; your own database is never touched). To use another throwaway database, set
TEST_DATABASE_URL first (Git Bash: export TEST_DATABASE_URL="postgresql://user:password@localhost:5432/skillmap_test").

Safety: the database name must contain "test", and it is never the DATABASE_URL in backend/.env.
What is NOT tested here: the quality of skill extraction and matching (that is the evaluation in
docs/evidence/). The sentence-embedding model is replaced by a small word-hashing stand-in and the relationship
model is off, so tests are fast, need no downloads or API keys, and give the same answer every time; skills with
the same name still match exactly (the A8 exact-match step), which is all these flows need.
"""
import os
import re
import subprocess
import sys
import types
import zlib
from pathlib import Path

import numpy as np
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

BACKEND = Path(__file__).resolve().parents[1]
from dotenv import dotenv_values  # noqa: E402
_ENV = dotenv_values(BACKEND / ".env")
MAIN_URL = os.environ.get("DATABASE_URL") or _ENV.get("DATABASE_URL", "")   # read BEFORE it is replaced below
TEST_URL = os.environ.get("TEST_DATABASE_URL", "")
if not TEST_URL:
    # 12 Oct (her first run): typing the password into a command is error-prone, so by default the tests use the
    # same server, user and password as DATABASE_URL in backend/.env, with the database name "skillmap_test"
    if not MAIN_URL:
        pytest.exit("No DATABASE_URL in backend/.env and no TEST_DATABASE_URL set (see tests/conftest.py).", returncode=2)
    u = make_url(MAIN_URL)
    TEST_URL = u.set(database="skillmap_test", drivername="postgresql+psycopg2" if u.drivername == "postgresql" else u.drivername
                     ).render_as_string(hide_password=False)
_url = make_url(TEST_URL)


def _target(url: str):
    """Which database a URL points at: (host, port, name), ignoring user, password and driver."""
    u = make_url(url)
    host = (u.host or "localhost").lower().replace("127.0.0.1", "localhost").replace("::1", "localhost")
    return host, u.port or 5432, (u.database or "").lower()


# 24 Nov (deployment audit, item 7): this suite DROPS the public schema of the database it is given, so the guard
# is stricter than "the name contains test": the name must have "test" as a word (skillmap_test, skillmap_x_test;
# not "latest" or "contest"), and it must not be the main database (DATABASE_URL) or the browser-test database
# (E2E_DATABASE_URL), whatever its name. Even safer: run with test credentials that have no rights on the real one.
import re as _re  # noqa: E402
if not _re.search(r"(^|_)test(_|$)", (_url.database or "").lower()):
    pytest.exit(f'The test database name must contain "test" as a word, e.g. skillmap_test (got "{_url.database}").',
                returncode=2)
for _name, _other in (("DATABASE_URL", MAIN_URL), ("E2E_DATABASE_URL", os.environ.get("E2E_DATABASE_URL") or _ENV.get("E2E_DATABASE_URL", ""))):
    if _other and _target(_other) == _target(TEST_URL):
        pytest.exit(f"Refusing: the test database is the same database as {_name}. The tests would wipe it.", returncode=2)

# Settings for the app under test: environment variables win over backend/.env (pydantic-settings)
os.environ.update(DATABASE_URL=TEST_URL, SECRET_KEY="test-secret-key-for-the-regression-suite-only", MONGODB_URL="mongodb://localhost:1",
                  RELATION_MODEL_DIR="", GROQ_API_KEY="", GEMINI_API_KEY="", COHERE_API_KEY="", JSEARCH_KEY="",
                  SMTP_USER="", SMTP_PASSWORD="",
                  # 24 Nov: every test request comes from one address and the suite signs up hundreds of accounts, so
                  # the usage limits are raised here (test_rate_limits.py checks the real ones)
                  IP_LIMIT_MULTIPLIER="100000", AI_REQUESTS_PER_HOUR="100000", AI_REQUESTS_PER_DAY="100000",
                  AI_PARALLEL_PER_USER="100000")
sys.path.insert(0, str(BACKEND))


class _WordHashEmbedder:
    """Stand-in for SBERT: a fixed vector from the words, so the same text always gives the same vector."""
    def _v(self, t):
        v = np.zeros(64)
        for w in re.findall(r"[a-z0-9+#]+", (t or "").lower()):
            v[zlib.crc32(w.encode()) % 64] += 1
        return v + 1e-3

    def embed(self, t):
        return self._v(t)

    def embed_cached(self, texts):
        return np.stack([self._v(t) for t in texts]) if texts else np.zeros((0, 64))


_stub = types.ModuleType("app.nlp.embedder")
_stub.get_embedder = lambda: _WordHashEmbedder()
sys.modules["app.nlp.embedder"] = _stub


def _fresh_database():
    """Make the test database empty (a brand-new install every run). If it exists, its tables are wiped by
    recreating the "public" schema, which needs no special right; if it doesn't, it is created, which needs the
    CREATEDB right (12 Oct: her app's database user doesn't have it, so the message says how to make it once)."""
    from sqlalchemy.exc import OperationalError, ProgrammingError
    try:
        eng = create_engine(_url, isolation_level="AUTOCOMMIT")
        with eng.connect() as c:
            c.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
            c.execute(text("CREATE SCHEMA public"))
        eng.dispose()
        return
    except OperationalError as e:
        if f'"{_url.database}" does not exist' not in str(e):
            raise
    try:
        admin = create_engine(_url.set(database="postgres"), isolation_level="AUTOCOMMIT")
        with admin.connect() as c:
            c.execute(text(f'CREATE DATABASE "{_url.database}"'))
        admin.dispose()
    except ProgrammingError:
        pytest.exit(f'The database user "{_url.username}" may not create databases. Make the test database once, '
                    f'in pgAdmin (Query Tool on any database, signed in as postgres) or psql, then run the tests again:\n'
                    f'    CREATE DATABASE {_url.database} OWNER {_url.username};', returncode=2)


def run_migration(name: str) -> str:
    """Run one migrations/<name>.py against the test database, as an installer would; returns its output."""
    out = subprocess.run([sys.executable, f"migrations/{name}.py"], cwd=BACKEND, capture_output=True, text=True,
                         env={**os.environ}, timeout=300)
    assert out.returncode == 0, f"{name} failed:\n{out.stdout}\n{out.stderr}"
    return out.stdout


# 5 Dec (audit; her run and another at the same time deadlocked on DROP SCHEMA): two runs on one test database wipe
# each other's tables. Her database user may not create databases, so each run can't have its own; instead a run
# holds a PostgreSQL advisory lock for as long as it lasts, and a second run waits for it before touching anything.
# The lock belongs to this connection, so PostgreSQL releases it by itself when the run ends, crashes or is stopped.
RUN_LOCK = 80089_0512        # any fixed number; the same in every run
_lock_conn = None


def _hold_run_lock():
    global _lock_conn
    from sqlalchemy.exc import OperationalError
    for target in (_url, _url.set(database="postgres")):   # the test database may not exist yet on a first run
        try:
            _lock_conn = create_engine(target, isolation_level="AUTOCOMMIT").connect()
            break
        except OperationalError:
            continue
    if _lock_conn is None:
        return                                        # no server: the run fails with the usual connection error
    if not _lock_conn.execute(text("SELECT pg_try_advisory_lock(:k)"), {"k": RUN_LOCK}).scalar():
        sys.__stderr__.write(f'\nAnother test run is using the database "{_url.database}". This run waits until it '
                             f'ends (Ctrl+C to stop waiting).\n')
        sys.__stderr__.flush()
        _lock_conn.execute(text("SELECT pg_advisory_lock(:k)"), {"k": RUN_LOCK})
        sys.__stderr__.write("The other run has ended. Starting.\n")


_hold_run_lock()
_fresh_database()
from fastapi.testclient import TestClient  # noqa: E402  (after the settings above)
from app.main import app  # noqa: E402  (creates the tables: the "empty database" install path)

PASSWORD = "Orchid-Lantern-42"


@pytest.fixture(scope="session")
def client():
    # The data a new install needs (README "Database migrations"): programmes, modules and intakes
    for name in ("migrate_admin_structure", "migrate_all_programmes", "migrate_intake_modules"):
        run_migration(name)
    with TestClient(app) as c:          # runs the start-up checks, as `uvicorn app.main:app` does
        yield c


@pytest.fixture(scope="session")
def db():
    from app.database import SessionLocal
    s = SessionLocal()
    yield s
    s.close()


def sql(db, query, **params):
    db.rollback()
    r = db.execute(text(query), params)
    db.commit()
    return r


class Users:
    """Makes accounts through the API (as the app's own pages do) and remembers their tokens."""
    def __init__(self, client, db):
        self.client, self.db, self.tokens, self.ids, self.n = client, db, {}, {}, 0

    def _login(self, email):
        r = self.client.post("/auth/login", json={"email": email, "password": PASSWORD})
        assert r.status_code == 200, r.text
        self.tokens[email] = {"Authorization": f"Bearer {r.json()['access_token']}"}
        # 5 Dec: sign-in also sets the browser's httpOnly cookie, and the test client keeps cookies; dropped here so
        # every test says who it is with the header, and a request without one is still nobody
        self.client.cookies.clear()
        return self.tokens[email]

    def h(self, email):
        return self.tokens.get(email) or self._login(email)

    def register(self, role="student", company=None, verified=True):
        self.n += 1
        email = f"{role}{self.n}@example.com"
        body = {"username": f"{role}{self.n}", "first_name": role.title(), "last_name": f"No{self.n}", "email": email,
                "password": PASSWORD, "role": role, "accept_privacy": True}
        if company:
            body["company_name"] = company
        if role == "employer":     # 20 Nov: required at sign-up
            body.update(company_website="kayudigital.com.my", company_ssm=f"2023010{self.n:05d}")
        r = self.client.post("/auth/register", json=body)
        assert r.status_code in (200, 201), r.text
        self.ids[email] = sql(self.db, "select id from users where email=:e", e=email).scalar()
        if verified:   # 23 Nov: most tests need a usable account, so they skip email verification here, on purpose
            sql(self.db, "update users set email_verified_at = now() where id=:i", i=self.ids[email])
        return email

    def admin(self):
        from app.auth.utils import hash_password
        self.n += 1
        email = f"admin{self.n}@example.com"
        from app.models.user import User, UserRole   # as scripts/tools/create_admin.py does (no sign-up for admins)
        self.db.rollback()
        self.db.add(User(username=f"admin{self.n}", email=email, first_name="Career", last_name="Office",
                         hashed_password=hash_password(PASSWORD), role=UserRole.admin,
                         email_verified_at=text("now()")))
        self.db.commit()
        self.ids[email] = sql(self.db, "select id from users where email=:e", e=email).scalar()
        return email

    def employer(self, approved=True, company="Kayu Digital Sdn Bhd"):
        email = self.register("employer", company=company)
        if approved:
            r = self.client.post(f"/admin/users/{self.ids[email]}/approve", headers=self.h(self.admin()))
            assert r.status_code == 200, r.text
        return email

    def student(self, skills=("Python", "SQL"), visible=False):
        """A student with a project that shows these skills (no AI call: the skills are given, "Added by you")."""
        email = self.register("student")
        if skills:
            r = self.client.post("/profile/projects", headers=self.h(email), json={
                "name": "Shop API", "description": "An online shop backend with a database.",
                "skills": {s: "Added by you" for s in skills}})
            assert r.status_code == 201, r.text
        if visible:
            sql(self.db, "update users set is_visible_to_employers=true where id=:i", i=self.ids[email])
        return email


@pytest.fixture(scope="session")
def users(client, db):
    return Users(client, db)


@pytest.fixture
def post_job(client, users):
    """Publish a job for an employer with the given required skills (the employer's own check of the skills)."""
    def make(employer, title="Graduate Software Engineer", required=("Python", "SQL")):
        cats = client.get("/jobs/subcategories", params={"include_past": True}, headers=users.h(employer)).json()
        r = client.post("/employer/jobs", headers=users.h(employer), json={
            "title": title, "location": "Kuala Lumpur", "salary": "", "category": cats[0] if cats else "Developers/Programmers",
            "description": "Build REST APIs in Python and write SQL every day. " * 3,
            "skills": [{"name": s, "level": "required", "quote": "", "group": ""} for s in required], "soft": []})
        assert r.status_code == 200, r.text
        return r.json()
    return make


class FakeCollection:
    """Just enough of a MongoDB collection for extraction_records (14 Oct): the tests need no MongoDB server."""
    def __init__(self):
        self.docs = []

    def create_index(self, *a, **k):
        pass

    @staticmethod
    def _match(doc, query):
        return all(doc.get(k) == v for k, v in query.items())

    def insert_one(self, doc):
        import bson
        bson.encode(doc)                 # fails as real MongoDB would on a value it can't store (sets, objects...)
        self.docs.append(dict(doc))
        return type("R", (), {"inserted_id": doc["_id"]})()

    def find_one(self, query, sort=None, projection=None):
        found = [d for d in self.docs if self._match(d, query)]
        if sort:
            key, direction = sort[0]
            found.sort(key=lambda d: d.get(key), reverse=direction < 0)
        return found[0] if found else None

    def find(self, query, projection=None):
        hide = [k for k, v in (projection or {}).items() if not v]
        rows = [{k: v for k, v in d.items() if k not in hide} for d in self.docs if self._match(d, query)]
        return type("Cursor", (list,), {"sort": lambda self, k, d: sorted(self, key=lambda x: x.get(k), reverse=d < 0)})(rows)

    def update_one(self, query, update):
        doc = next((d for d in self.docs if self._match(d, query)), None)
        if doc:
            import bson
            bson.encode({"u": update})
            for k, v in update.get("$push", {}).items():
                doc.setdefault(k, []).append(v)
            doc.update(update.get("$set", {}))
        return type("R", (), {"matched_count": 1 if doc else 0})()

    def delete_many(self, query):
        self.docs = [d for d in self.docs if not self._match(d, query)]


@pytest.fixture(autouse=True)
def records(monkeypatch):
    """Every test gets an empty in-memory extraction_records collection (app/services/extraction_records.py)."""
    import app.services.extraction_records as er
    col = FakeCollection()
    monkeypatch.setattr(er, "_col", lambda: col)
    monkeypatch.setitem(er._state, "down_until", 0.0)
    return col
