from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import Base, engine
from app.routers import admin, admin_academic, workshop, applications, auth, employer, modules, jobs, recommend, skillgap, chatbot, profile, experience, github_connect
from app.models import user, module, job, programme, application  # noqa: F401
from app.models import profile as profile_model  # noqa: F401 — registers tables with Base
from app.models import email_code_send  # noqa: F401 — 23 Nov, registration email verification
from app.models import request_count  # noqa: F401 — 24 Nov, usage limits (deployment audit)


@asynccontextmanager
async def lifespan(app: FastAPI):
    from app.services.skill_profile import limit_blas_threads
    limit_blas_threads()     # 18 Oct (E5): small matrix products are faster on one core
    from app.routers.auth import check_account_schema, delete_old_codes
    check_account_schema()   # stops with a clear message if migrate_account_security.py hasn't been run
    from app.services.mailer import check_outbox
    check_outbox()           # 23 Nov: E2E_OUTBOX only on the skillmap_e2e database
    from app.services.production import check_production
    check_production()       # 24 Nov (deployment audit): PRODUCTION=1 refuses unsafe settings
    from app.config import setting_typos
    for typo in setting_typos():   # 2 Dec (code audit item 7): e.g. PRODCUTION=1 would be ignored without a word
        print(f"WARNING: {typo}", flush=True)
    from app.routers.profile import check_profile_schema
    check_profile_schema()   # the same for migrate_profile_skill_evidence.py
    from app.routers.jobs import check_jobs_schema
    check_jobs_schema()      # the same for migrate_add_job_gone_at.py
    from app.routers.applications import check_applications_schema
    check_applications_schema()   # the same for migrate_applications.py (11 Oct)
    from app.routers.admin import check_admin_schema
    check_admin_schema()     # the same for migrate_admin_structure.py (7 Oct)
    delete_old_codes()
    # 30 Nov (audit: the tidy ran only at start-up, so a server that stays up kept old records): again every 24 hours
    import threading as _threading
    def _tidy_daily():
        import time as _time
        while True:
            _time.sleep(24 * 3600)
            try:
                delete_old_codes()
            except Exception as e:   # noqa: BLE001 — a failed tidy must not stop the loop; it runs again tomorrow
                print(f"Daily tidy failed: {type(e).__name__}")
    _threading.Thread(target=_tidy_daily, name="daily-tidy", daemon=True).start()
    from app.config import settings
    if len(settings.secret_key.encode()) < 32:   # 22 Oct (security audit): RFC 7518 3.2, HS256 keys of 32+ bytes
        print("WARNING: SECRET_KEY is shorter than 32 characters, so sign-in tokens are easier to guess. Make a new one: "
              'python -c "import secrets; print(secrets.token_urlsafe(48))"')
    from app.mongo import history_ok
    if not history_ok():     # a warning, not a stop: the chatbot works without MongoDB, chats are just not saved
        print("WARNING: MongoDB is not running, so chat history will not be saved. Start the MongoDB service.")
    from app.routers.recommend import build_job_cache
    build_job_cache()
    # Load the skill relationship model in the background (8 Oct): the API is ready at once, and the first student
    # after a restart no longer waits for the model to load (a request that comes earlier simply waits for it)
    import threading
    from app.services import skill_relation
    threading.Thread(target=skill_relation.warm_up, name="relation-warm-up", daemon=True).start()
    # 29 Nov: the career office's skill gaps are worked out once at start-up (not under pytest: tests use their own data)
    import sys
    if "pytest" not in sys.modules:
        from app.routers.admin import warm_gaps
        warm_gaps()
    yield


Base.metadata.create_all(bind=engine)

# 2 Dec (code audit item 1 + re-audit): no Swagger UI, ReDoc or /openapi.json on the real server (nginx passes /api/
# through, so /api/docs and /api/openapi.json listed every endpoint to anyone). The healthchecks read / instead.
from app.config import docs_urls  # noqa: E402
app = FastAPI(title="FYP Skill Map API", version="0.1.0", lifespan=lifespan, **docs_urls(settings.production))


@app.middleware("http")
async def bind_ai_user(request, call_next):
    """24 Nov (deployment audit re-check): who is asking, for the AI limits at every Groq / Gemini call
    (app/services/rate_limit.py). Only reads the user id from the sign-in token; whether the token is valid is still
    decided by the route itself (get_current_user)."""
    from app.auth.utils import decode_token
    from app.services.rate_limit import bind_request
    user_id = None
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        try:
            user_id = int(decode_token(auth[7:]).get("sub"))
        except Exception:   # noqa: BLE001 — a bad token is the route's business (401), not the limiter's
            user_id = None
    bind_request(user_id)
    return await call_next(request)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],   # CORS_ORIGINS in .env
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(modules.router)
app.include_router(jobs.router)
app.include_router(recommend.router)
app.include_router(skillgap.router)
app.include_router(chatbot.router)
app.include_router(profile.router)
app.include_router(experience.router)
app.include_router(github_connect.router)
app.include_router(admin.router)
app.include_router(admin_academic.router)
app.include_router(workshop.router)
app.include_router(employer.router)
app.include_router(applications.router)


@app.get("/")
def root():
    return {"status": "ok", "message": "FYP Skill Map API running"}