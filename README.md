# SkillMap

An explainable academic-to-career platform. SkillMap turns a student's academic record (modules + grades) and optional self-declared evidence (projects, certifications) into an industry skill profile, matches it against live Malaysian and Singapore ICT jobs, explains matched skills and gaps with evidence, and guides learning through an AI chatbot.

Final Year Project · Low Wei Ling (TP080089) · BSc (Hons) Software Engineering, Asia Pacific University · Supervisor: Mr Au Yit Wah

## How it works

```text
Module descriptors ──► skill extraction (LLM, checked by the career office) ──┐
Projects / certificates / awards / GitHub languages ──► skill extraction ─────┼─► Graduate Skill Profile
Module grades (strength of academic evidence, never "has it") ────────────────┘            │
                                                                                         ▼
Live jobs (JSearch) + jobs posted on SkillMap ──► skill extraction with quotes ──► matching: same skill, else
                                                  (employers check theirs)        SBERT + relationship model
                                                                                         │
2024 JobStreet postings ──► build + test the models, pick live-job searches (not shown)  ▼
          Job Matches · Skill Gap · Dashboard (goal, career comparison, "what opens up") · AI Assistant (learning plans)
```

| Part | Technology |
|---|---|
| Frontend | React 19, Vite, Tailwind CSS v4 (pages load on first use) |
| Backend | FastAPI (Python 3.13), SQLAlchemy, JWT (PyJWT; python-jose until 22 Oct), bcrypt |
| Databases | PostgreSQL 18 (all app data; the code also ran on 16); MongoDB (AI Assistant chat history, and a record of every AI skill reading with what people changed afterwards; SkillMap still works without it) |
| Skill extraction + AI Assistant | gpt-oss-120b via the Groq API (gpt-oss-20b when its daily limit is reached) |
| Job description formatting (display only) | Gemini (`gemini-3.1-flash-lite`) |
| Matching | SBERT `all-MiniLM-L6-v2` (pre-trained) + a fine-tuned DeBERTa relationship model ("does skill A cover job skill B?") when `RELATION_MODEL_DIR` is set; without it, cosine similarity only. The backend prints which one is in use at start-up |
| Learning plan PDF | ReportLab (A4, black and white) |
| Live jobs | JSearch API (RapidAPI) |

## Roles

- **Student:** academic record (modules + grades), projects, certificates, awards, career goal, Job Matches, Skill Gap, applying to jobs posted on SkillMap (with progress), the AI Assistant (career counsellor, learning plans)
- **Employer** (approved by the career office): post and edit jobs (skills read from the ad, checked by the employer), review applicants, invite graduates who fit and chose to be visible
- **Admin** (career office): approve employers, deactivate accounts, keep programmes, intakes and module lists, review the skills found in each module

## Folder map

The backend follows a **layered architecture** (FastAPI's "bigger applications" structure): routers receive HTTP requests, services and nlp hold the logic, models define the database. Routers are grouped **by feature**, because features such as login and jobs are shared by several roles. The frontend groups pages **by role**, because each role has its own screens.

```text
fyp-skill-map/
├── README.md               this file
├── CHANGELOG.md            what changed, when, in which commit
├── docker-compose.yml      SkillMap in containers: database, MongoDB, API and web app (see "Run with Docker")
├── docker/db/              restore.sh, and your own skillmap.dump (never committed)
├── docs/
│   └── evidence/           run outputs kept for the report (extraction scores, relationship model, test logs)
├── backend/
│   ├── app/                the API (runs as the web server)
│   │   ├── main.py         start-up, CORS, creates tables
│   │   ├── config.py       settings read from backend/.env
│   │   ├── database.py     PostgreSQL connection; mongo.py: MongoDB (chat history; services/extraction_records.py: AI skill readings; services/evaluation_runs.py: evaluation runs)
│   │   ├── routers/        HTTP endpoints by feature: auth, profile, modules, jobs, recommend, skillgap,
│   │   │                   applications, chatbot, employer, admin, admin_academic
│   │   ├── services/       skill_profile.py (the Graduate Skill Profile + matching), skill_relation.py
│   │   │                   (relationship model), job_requirements.py (required / preferred, "fit"),
│   │   │                   evidence.py (quote checks), learning_resources.py + plan_pdf.py (learning plans), ...
│   │   ├── nlp/            skill_extractor.py (LLM calls), embedder.py (SBERT + disk cache)
│   │   ├── models/         database tables (SQLAlchemy)
│   │   ├── schemas/        request / response shapes (Pydantic)
│   │   └── auth/           password hashing and JWT helpers
│   ├── scripts/            command-line jobs, never imported by the app (see table below)
│   │   ├── pipeline/       build the data: clean JobStreet, taxonomy, extract job / module skills, learning resources
│   │   ├── live_jobs/      generate search queries from market data, fetch current jobs from JSearch
│   │   └── tools/          diagnostics and maintenance
│   ├── migrations/         one-off database changes (see below)
│   ├── tests/              the regression suite (see Tests)
│   ├── tests_unit/         unit tests: the core rules, no database (see Tests)
│   ├── data/               data files only: modules.json, programmes.json, skill_taxonomy.json, learning
│   │                       resources, caches
│   └── requirements.txt
└── frontend/
    └── src/
        ├── pages/
        │   ├── auth/       Login, Register, Forgot password
        │   ├── student/    Dashboard, My Profile, Job Matches, Job Detail, My applications, AI Assistant, setup
        │   ├── employer/   Dashboard, My jobs, Post / edit a job, Applicants, applicant profile
        │   ├── admin/      Dashboard, Users, Academic structure
        │   └── AccountSettings.jsx (every role)
        ├── components/     shared: Sidebar, PageHeader, Skeleton, LevelTag, ApplicationSteps, ...
        ├── context/        logged-in user (AuthContext)
        ├── api.js          axios client, adds the login token to every request
        └── App.jsx         routes; RoleRoute limits pages by role
```

## Setup

**Backend** (Windows, Git Bash):

```bash
cd backend
python -m venv venv
source venv/Scripts/activate        # PowerShell: venv\Scripts\activate
pip install -r requirements.txt
```

Copy `backend/.env.example` to `backend/.env` and fill in your values (never commit `.env`; it is in `.gitignore`). The example lists every setting with a comment. The API starts with only `DATABASE_URL` and `SECRET_KEY`; `GROQ_API_KEY` is needed for reading skills and the AI Assistant:

```bash
cp .env.example .env
```

**Connect GitHub (optional, 5 minutes).** Students prove which GitHub accounts are theirs by signing in to GitHub, so a project's repo can show as their own and Import from GitHub lists only their repos. It needs a free GitHub OAuth app:

1. GitHub → Settings → Developer settings → OAuth Apps → **New OAuth App**.
2. Application name `SkillMap (local)`; Homepage URL `http://localhost:5173`; Authorization callback URL `http://localhost:5173/github/callback`. Register.
3. Copy the **Client ID**; **Generate a new client secret** and copy it (shown once).
4. In `backend/.env`: `GITHUB_CLIENT_ID=...` and `GITHUB_CLIENT_SECRET=...`, then restart the backend.

No permissions are asked for (public information only), and GitHub's access key is used once to read the username, then dropped. For a deployment, register another app with the deployed address and set `FRONTEND_URL` to it. Without the app, everything else works; students see "Not linked to your GitHub" on projects with a repo, and employers see no badge.

Without `SMTP_USER` and `SMTP_PASSWORD`, no email is sent: the reset code is printed in the backend console instead, so Forgot password still works on a local machine.
Start the API: `uvicorn app.main:app --reload` (<http://localhost:8000>, docs at /docs). On an empty database the tables are created automatically at start-up.

**Frontend:**

```bash
cd frontend
npm install
npm run dev                          # http://localhost:5173
```

Optional `frontend/.env` (copy `frontend/.env.example`): `VITE_API_URL` (default <http://localhost:8000>) and `VITE_PRIVACY_CONTACT`, the email of the career office that runs SkillMap, shown in the privacy notice for questions and complaints (PDPA). Without it the notice shows the demo address `careers@university.example` (local development only: the production build and the backend both refuse to start without a real address, see *Deploying to a real server*).

## Run with Docker

Built 28 Oct 2026 and run on Windows on 29 Oct 2026 (system test TC-67: all nine smoke checks passed). One command starts the database, MongoDB, the API and the web app. You need Docker Desktop (Compose v2) and your `backend/.env` (API keys, SMTP, GitHub app; the same file the API reads without Docker).

| Service | Image | Where |
|---|---|---|
| `db` | `postgres:18` | `localhost:5433` for pgAdmin (5433, so it never clashes with a local PostgreSQL on 5432) |
| `mongo` | `mongo:9` | inside Docker only |
| `backend` | built from `backend/Dockerfile` (Python 3.13, CPU-only PyTorch, SBERT model inside the image) | <http://localhost:8000> |
| `frontend` | built from `frontend/Dockerfile` (Node build, served by nginx) | <http://localhost:5173> (the same address as `npm run dev`) |

**First start** (Git Bash, from the project folder):

1. Make a dump of your database, so the containers have the jobs, programmes, modules and test accounts. It holds real accounts, so it is in `.gitignore`:

   ```bash
   pg_dump -U <your user> -d <your database> -Fc -f docker/db/skillmap.dump
   ```

   The `postgres` image must be the same major version as the PostgreSQL that made the dump (`pg_restore` refuses a dump from a newer version). The compose file uses 18; if yours is different, change `image: postgres:18` in `docker-compose.yml` to match. In Git Bash `pg_dump` is not on the PATH by default: use `"/c/Program Files/PostgreSQL/<version>/bin/pg_dump"`.

2. Build and start (the first build takes several minutes: PyTorch and the models):

   ```bash
   docker compose up --build
   ```

   The first start restores the dump (`docker/db/restore.sh`). Wait until `docker compose ps` shows `backend` as healthy; the API first loads the models and the job cache, which takes up to a few minutes.
3. Open <http://localhost:5173>. To check everything at once, from `backend/` run `python scripts/tools/docker_smoke.py`: nine checks (API, CORS, web app and a deep link, built JavaScript, job data, register and sign in, a database read, delete the account, an idle connection stays open) that need only Python. Save the output with `| tee ../docs/evidence/docker/smoke_<date>.txt`.

4. Sign in. In the submitted zip, `docker/db/skillmap.dump` is already included, so step 1 can be skipped. The
   database has demo accounts with data (password `Teal-Harbour-58`, sign in with the username or the email):

   | Role | Username | What it shows |
   |---|---|---|
   | Student | `demo_izzah` | an application accepted by an employer |
   | Student | `demo_jiahui` | one application shortlisted, one waiting |
   | Employer | `demo_tropika` | 2 jobs, 4 applicants |
   | Employer | `demo_lumen` | 2 jobs, 3 applicants |

   The career-office (admin) account is in `backend/test_credentials.txt`.

**Things to know:**

- `DATABASE_URL` and `MONGODB_URL` in `backend/.env` are replaced inside the container by the container addresses; Compose gives the `environment` setting priority over `env_file`.
- `backend/data/` is mounted into the API container, not copied: the data files, the relationship model folder named in `RELATION_MODEL_DIR` (gigabytes) and the caches stay on your computer.
- The dump is restored **only when the database volume is empty**, that is the first start. To start again from the dump, or after a failed restore, run `docker compose down -v` (this deletes the Docker volumes: the database and the chats in Docker, not your own PostgreSQL), then `docker compose up`.
- With no dump the database starts empty and the API makes the tables. Then follow "Database migrations" below with `docker compose exec backend python migrations/<file>.py`, create the career-office account with `docker compose exec backend python scripts/tools/create_admin.py` (remove one later with `scripts/tools/remove_admin.py`), and load jobs with the scripts in the next section.
- The API runs as one process with `--timeout-keep-alive 15`. uvicorn's default is 5 s, which dropped idle connections in the load test (`docs/evidence/performance/load_runs/`).
- The web app is built with the API address the **browser** uses (`VITE_API_URL`, default `http://localhost:8000`) and the privacy contact (`VITE_PRIVACY_CONTACT`). To change them, set them in a `.env` file next to `docker-compose.yml` and run `docker compose up --build`. The same file can set `POSTGRES_PASSWORD` (default `skillmap_local`, fine for a laptop only).
- If the PyTorch download fails, set `TORCH_INDEX=` (empty) in the same `.env` to use PyPI instead (a larger image).
- Check that MongoDB is reached: `docker compose logs backend` shows a start-up warning if it is not. Stop with `docker compose down`; follow the API with `docker compose logs -f backend`.
- The containers run as root and are meant for a laptop or a demo, not for the internet (hardening is future work).

## Scripts

Run every script from `backend/` with the venv active, e.g. `python scripts/tools/check_skill_profile.py low1`.

| Script | What it does | Uses |
|---|---|---|
| `pipeline/clean_jobstreet.py` | Filters the Kaggle JobStreet CSV to ICT jobs | – |
| `pipeline/taxonomy_analysis.py` | Builds `data/skill_taxonomy.json` from ESCO + JobStreet frequency | – |
| `pipeline/extract_job_skills.py` | Extracts skills for the 2024 JobStreet sample (resumable) | Groq |
| `pipeline/extract_module_skills.py` | First-time setup: loads `modules.json` and extracts module skills | Groq |
| `pipeline/reextract_module_skills.py` | Re-extracts module skills from name + description; backs up old skills first. `--dry-run`, `--module CODE` | Groq |
| `pipeline/extract_job_skills_v2.py` | Fix plan Stage 1 dry run: job skills with an evidence quote, type (hard/soft) and level (required/preferred/trained); quotes checked against the ad (`app/services/evidence.py`), unsupported skills rejected; compared with the stored skills. Dry run by default; `--save` stores the checked skills (old ones backed up, `--undo` restores them), `--all-live` processes every live job not yet saved and resumes after Groq's daily limit. `--title`, `--company`, `--live N`, `--dataset N`, `--repeat N` | Groq |
| `skill_relations/build_pairs_esco_onet.py` | Training set v1 for the skill relationship model (fix plan Stage 2), without an LLM: skill pairs labelled SAME / NARROWER / BROADER / RELATED / DIFFERENT from ESCO (synonyms, skill hierarchy, skill relations) and O*NET (software tools and their categories) plus A8's verified pairs; split by skill → `data/skill_relations/pairs_esco_onet_v1.csv`. Needs the ESCO CSV in `data/external/esco/` and O*NET "Software Skills" as `data/external/onet_software_skills.csv` | – |
| `skill_relations/train_relation_model.ipynb` | Colab notebook: SBERT-cosine baseline vs a trained cross-encoder (3 classes, 3 seeds), macro-F1, confusion matrix, direction test. Built from `skill_relations/make_notebook.py` | Colab GPU |
| `skill_relations/sample_reference_pairs.py` | Reference set (Stage 2B): ~400 real "module skill → job skill" pairs from the database, picked per SBERT band (0.85+ / 0.75–0.85 / 0.65–0.75 / 0.55–0.65 / < 0.55), skills seen in training and same-A8 pairs left out, ≤ 3 pairs per skill, band sizes saved for weighting → `data/skill_relations/reference_pairs_v1.csv` | – |
| `skill_relations/judge_reference_pairs.py` | LLM judge for the reference pairs with the label guide; blind (names only), saves after every batch and resumes, waits on busy/rate limits. `--judge gpt_oss` or `--judge qwen` (`--limit N` to test) → `data/skill_relations/reference_labels/label_<judge>.csv` `--pairs` / `--out-dir` / `--batch` label any pairs file (used for training set v2); saves safely after every batch | Groq |
| `skill_relations/merge_reference_labels.py` | Merges the three judges' labels into `reference_pairs_v1.csv`, maps them to the 3 classes, marks unanimous / 2-of-3 pairs, prints Fleiss' and Cohen's kappa, draws the author's 50-pair spot-check (`reference_spotcheck.csv`) | – |
| `skill_relations/evaluate_reference.py` | Cosine (the app's rule) vs the trained relationship model on the reference pairs: macro-F1, "has the skill" precision / recall, per band and weighted by band size → `reference_predictions.csv`, `docs/evidence/relation_model/reference_eval.json` | – |
| `skill_relations/build_pairs_skillmap.py` | Training set v2 candidates from SkillMap's own job-skill names (named in ≥ 2 ads): 1,200 pairs (close 0.55–0.95, word-overlap hard negatives, far, abbreviation merges), both orders, reference-set skills left out → `data/skill_relations/pairs_skillmap_v2_candidates.csv` | – |
| `skill_relations/merge_training_labels.py` | Keeps v2 pairs where gpt-oss and Qwen agree in both orders and the orders mirror (NARROWER ↔ BROADER), maps BROADER → RELATED, splits by skill → `data/skill_relations/pairs_skillmap_v2.csv` for the Colab notebook | – |
| `pipeline/find_abbreviations.py` | Abbreviation dictionary: finds "long form (SHORT)" in the job ads and ESCO, groups spellings, auto-accepts single-meaning short forms seen in ≥ 2 ads, gpt-oss judges the rest, Qwen checks all; `--judge`, `--sample N` (author's blind check), `--apply` (→ `skill_merge_overrides.json`) | Groq |
| `pipeline/decide_skill_merges.py` | A8 layer 2: asks the LLM whether close skill names (SBERT ≥ 0.85, after the layer-1 rules) are the same skill; answers saved in `data/skill_merges.json`, resumable, stops at Groq's daily limit. `--dry-run`, `--limit N`, `--verify` (second, stricter check; merge only if both say same) | Groq |
| `live_jobs/generate_live_queries.py` | Builds the search queries from the most common ICT roles per subcategory in the 2024 JobStreet data; writes `data/live_job_queries.json`. Preview by default, `--save`, `--my N --sg N` | – |
| `live_jobs/fetch_live_jobs.py` | Fetches live jobs for those queries (non-ICT titles skipped) and extracts their skills. `--dry-run`, `--use-cache`, `--new-only` | JSearch, Groq |
| `pipeline/build_learning_resources.py` | Builds `data/learning_resources.json` from `data/learning_resources_curated.csv` and the most-asked skills in real ads (`--from-db`: your live jobs); saves the ranking to `docs/evidence/` | – |
| `tools/check_learning_links.py` | Opens every link in `data/learning_resources.json` and marks it ok / not ok; the AI Assistant only gives students links marked ok. `--coverage` lists the most-asked job skills with no resources yet | Internet |
| `tools/seed_demo.py` | Adds demo data to your database through the API: 8 students (grades, projects, certificates, experience), 3 employers with 5 jobs, 1 employer waiting for approval, applications in every status, invitations (open, declined with a reason, no reply). No AI calls. Accounts end in `@skillmap-demo.example.com`, password `Teal-Harbour-58`; `--remove` deletes them all | — |
| `tools/seed_states.py` | Seed data in every state for all three roles, with volume (1 Dec): 2 admins with a decision history; 7 employers (jobs open, paused, date moved, date passed, filled, closed with and without a hire; an older sign-up, no jobs, waiting, not approved, deactivated, one that left); 9 named students (every application outcome, invitations, other sites, goal without live jobs, hidden, deactivated) and `--students N` generated ones (default 30). No AI calls; `--remove` deletes it all. Accounts `@skillmap-seed.example.com`, password in the script | – |
| `tools/count_rows.py` | Prints the number of rows in every table. Run before and after an upgrade and compare, to show nothing was lost | — |
| `tools/extraction_report.py` | From MongoDB `extraction_records`: per source (job ads, modules, student projects) and prompt version, how many skills the AI proposed, how many the checks rejected and why, and how often people removed, added or re-levelled skills afterwards. `--since`, `--csv` | MongoDB |
| `tools/evaluation_runs.py` | MongoDB `evaluation_runs`: `list` every run (date, commit, main numbers), `export` to `docs/evidence/evaluation_runs.json`, `add-reference <summary.json>` for an earlier relation-model check. Scoring an evaluation records its run automatically | MongoDB |
| `tools/compare_profile_extraction.py` | Before/after check for project and certificate skills: old prompts vs the new quote-checked extraction on 6 sample projects (hand-written gold lists) and 4 certificates; precision, recall, unsupported skills → `docs/evidence/profile_extraction_before_after.csv` | Groq |
| `tools/check_skill_profile.py` | Read-only: a student's skill count, sources and near-duplicates. `--no-sbert` | – |
| `tools/compare_scoring.py` | Read-only (step 2): a student's coverage under different rules for which matched skills count, sensitivity table, and a random sample of related pairs for labelling (`docs/evidence/`) | – |
| `tools/compare_match_pages.py` | Read-only debug (A8): for one job, each job skill's best matching student skill (and spelling) and its score, as Job Matches and Job Detail compute it. `<user> "<job title>"` | – |
| `tools/format_all_descriptions.py` | Pre-formats job descriptions in bulk | Gemini |
| `tools/restore_full_descriptions.py` | Puts the full ad text back into `jobs.description` (2024 ads were stored cut at 2,000 characters, live ads at 6,000) from `data/jobstreet_clean.csv` and `data/live_jobs_cache.json`. Preview by default, `--save` | – |
| `tools/remove_duplicate_jobs.py` | Lists live jobs saved twice (same title, company, location) and deletes the extra copies after you confirm | – |
| `tools/remove_non_ict_jobs.py` | Lists saved live jobs whose title isn't an ICT role (same rule as the fetcher) and deletes them after you confirm | – |
| `tools/check_skill_mapping.py` | Read-only (A8): groups the skill names in the database by rules (`app/services/skill_names.py`) and counts the close pairs an LLM would check; `--taxonomy` for the first analysis against `skill_taxonomy.json`. Writes evidence CSVs to `docs/evidence/` | – |
| `evaluation/evaluate_load.py` | Load test (27 Oct): starts the API as one process, runs 5, 10, 20 and 40 simulated students and a stress stage with Locust, applies the pass rule fixed beforehand; writes `docs/evidence/performance/load/`. `pip install -r requirements-dev.txt` first | Postgres |
| `evaluation/locustfile.py` | One simulated student for the load test (Job Matches, Job Detail, Dashboard); started by `evaluate_load.py`, not by hand | – |
| `tools/docker_smoke.py` | Nine checks on the running Docker containers (see "Run with Docker"); standard library only | – |

Groq's free tier allows about 200,000 tokens a day (≈ 100 jobs). Don't run two Groq-heavy scripts on the same day. To save long output: `PYTHONIOENCODING=utf-8 python <script> 2>&1 | tee out.txt`.

## Deploying to a real server (24 Nov 2026, deployment audit)

Set `PRODUCTION=1` in `backend/.env` on the server. The backend then refuses to start, listing what is wrong, if email
(`SMTP_USER`, `SMTP_PASSWORD`) isn't set up, `SECRET_KEY` is shorter than 32 characters, the database password is
missing or the local default, `E2E_OUTBOX` is on, or `IP_LIMIT_MULTIPLIER` is above 1. It also never prints an email
(or a code) to the log. Run every migration first, including `migrate_email_verified.py` and `migrate_request_counts.py`.

**Privacy contact (30 Nov, required).** In the `.env` next to `docker-compose.prod.yml` on the server, set
`PRIVACY_CONTACT=` to a real email address that someone reads: the privacy notice gives it for questions, complaints and
employers' deletion requests. `docker compose -f docker-compose.prod.yml up -d --build` stops at once if it is missing, and the
backend refuses `PRODUCTION=1` with an empty or placeholder address (`*.example`, `*.invalid`, `*.test`).

**Security headers (30 Nov).** `docker/caddy/Caddyfile` sends HSTS, `X-Content-Type-Options`, `Referrer-Policy`,
`X-Frame-Options: DENY`, a `Permissions-Policy` (no camera, microphone or location) and a `Content-Security-Policy`: scripts
only from SkillMap itself, styles from itself and Google Fonts, fonts from Google's font server, API calls only to the same
address, and no framing by other sites. Checked on a production build: every page of every role loads with nothing blocked.
If a new feature loads something from another site (an image host, an analytics script), add that site to the policy.

**Record clean-up (30 Nov).** At start-up and then every 24 hours the backend deletes used or expired one-time codes,
email-send records older than 48 hours, usage-limit windows older than 2 days, and failed sign-in records older than a day
(unless a pause is still running). The privacy notice's retention lines describe exactly these rules.

**Deleting an employer (30 Nov).** Employers can't delete their own account; they email the privacy contact, and an admin uses
Users → ⋯ → Delete account. Their name, email, username, password, website and SSM number are replaced, sign-in becomes
impossible, open jobs close (applicants still waiting see "left SkillMap, so this job closed"), unanswered invitations are
withdrawn, and the company name stays on past job ads and students' application records. The decision is kept in the account's
history (`admin_actions`).

Usage limits (`app/services/rate_limit.py`): AI requests per user, all AI features together (`AI_REQUESTS_PER_HOUR`,
default 60; `AI_REQUESTS_PER_DAY`, 200; at most `AI_PARALLEL_PER_USER`, 2, running at the same moment), enforced at every
Groq / Gemini call so any route that reaches the AI counts, and per address: sign-ups 20 an hour, sign-ins 60 per 10 minutes, password
resets and code resends 20 an hour. These are starting values; adjust them after measuring real use. Behind a reverse
proxy (HTTPS), start uvicorn with `--proxy-headers --forwarded-allow-ips=<the proxy's address>`, otherwise every
visitor looks like the proxy and shares one per-address count. Still to set for the chosen host: the public HTTPS
address, `CORS_ORIGINS`, `FRONTEND_URL` and the GitHub OAuth callback, and only the web port open to the internet.

## Database migrations

`migrations/` holds one-off scripts that change an **existing** database (add a column, create or drop a table). They were run in this order and each is safe to run again:

| File | Date | Change |
|---|---|---|
| `migrate_add_formatted_description.py` | 14 Sep 2026 | `jobs.formatted_description` |
| `migrate_phase1.py` | 23 Sep 2026 | `user_modules`, `user_skills_cache`, `password_reset_otps`, new `users` columns |
| `migrate_add_live_job_columns.py` | 27 Sep 2026 | live-job columns on `jobs` |
| `migrate_drop_user_skills_cache.py` | 29 Sep 2026 | drops the unused `user_skills_cache` |
| `migrate_add_job_skill_evidence.py` | 1 Oct 2026 | adds `evidence_quote`, `level`, `skill_type`, `match_score`, `alternative_group` to `job_skills` (fix plan Stage 1) and an index on `job_skills.job_id` |
| `migrate_account_security.py` | 4 Oct 2026 | adds `users.password_changed_at` and `purpose`, `new_email` to `password_reset_otps`; drops `login_throttle` (replaced by `login_attempts`); deletes used/expired codes. The API refuses to start until this has run |
| `migrate_profile_skill_evidence.py` | 4 Oct 2026 | adds `user_projects.skill_quotes` (the student's words behind each project skill) and `user_certifications.skills_source` (listed / estimated). The API refuses to start until this has run |
| `migrate_add_job_gone_at.py` | 6 Oct 2026 | adds `jobs.gone_at` (live jobs missing from the latest search are hidden). The API refuses to start until this has run |
| `migrate_admin_structure.py` | 7 Oct 2026 | new tables `programmes`, `intakes`, `programme_modules`; `modules.description` (filled from `data/modules.json`) and `skills_reviewed_at`; `users.programme_id`, `intake_id`, `company_name`, `employer_status`; `jobs.posted_by_user_id`, `hidden_by_admin_at`; creates the SE programme with its modules; marks existing employers approved. The API refuses to start until this has run |
| `migrate_admin_actions.py` | 7 Oct 2026 | new table `admin_actions` (who, when, what, why) for every approve / reject / deactivate / reactivate. The API refuses to start until this has run |
| `migrate_profile_showcase.py` | 8 Oct 2026 | adds `users.headline`, `about`, `linkedin_url`, `portfolio_url`, `github_url`, `show_grades_to_employers`; new table `user_awards` (honours and awards with their skills). The API refuses to start until this has run |
| `migrate_career_goal.py` | 9 Oct 2026 | adds `users.target_category` (the student's career goal, a job category; empty = open to all ICT roles). The API refuses to start until this has run |
| `migrate_all_programmes.py` | 10 Oct 2026 | adds `programme_modules.kind` (a module's type per programme); adds the modules in `data/modules.json` that are missing (198 in all) and the 17 computing programmes in `data/programmes.json` (APU July 2026 brochure) with each module's year and type. Then run `python scripts/pipeline/extract_module_skills.py` to find skills for the new modules (they start "To review"). The API refuses to start until this has run |
| `migrate_intake_modules.py` | 10 Oct 2026 | new table `intake_modules` (each intake's own module list) and `intakes.other_codes`; every programme without intakes gets demo intakes for March, July and September 2023–2025 (Year 1 codes like `APU1F2409CS(DA)`), and every intake gets a copy of its programme's list. The API refuses to start until this has run |
| `migrate_employer_jobs.py` | 11 Oct 2026 | adds `jobs.closed_at` (an employer closes or reopens a post). The API refuses to start until this has run |
| `migrate_applications.py` | 11 Oct 2026 | new table `applications` (one per student per job, with its status). The API refuses to start until this has run |
| `migrate_privacy_contact.py` | 14 Oct 2026 | adds `users.phone`, `city`, `available_from` (optional contact details, shown to an employer only after shortlisting) and `privacy_accepted_at` (when the privacy notice was accepted at sign-up). The API refuses to start until this has run |
| `migrate_transparency.py` | 14 Oct 2026 | adds `jobs.decide_by` (existing posts: 30 days after posting), `decide_extended_reason`, `applications_stopped_at`, `close_reason`; `applications.reason`, `note`, `reason_skills`, `match_have`, `match_total`. The API refuses to start until this has run |
| `migrate_record_keeping.py` | 14 Oct 2026 | audit fixes: adds `jobs.decide_by_original` (the first decision date, kept when it is moved), `applications.match_at` (when the skill counts for "where you stand" were worked out) and `users.privacy_version` (which notice was accepted; existing users get `2026-10-14`, the only version so far). The API refuses to start until this has run |
| `migrate_github_accounts.py` | 14 Oct 2026 | new table `github_accounts` (GitHub accounts a student connected); `user_projects.repo_check`, `repo_check_as` (is the repo hers). The API refuses to start until this has run |
| `migrate_job_requirements.py` | 19 Oct 2026 | adds `jobs.min_qualification`, `study_field`, `languages` (what a SkillMap post asks for besides skills, chosen by the employer in Post a Job, with "Other" for their own words; shown to students as pills under the job title). Existing posts stay empty. The API refuses to start until this has run |
| `migrate_profile_more_evidence.py` | 21 Oct 2026 | new table `user_experiences` (work experience and activities, with their skills); adds `users.languages`, `cgpa`, `show_cgpa` (CGPA shown to employers only if switched on) and `user_projects.role`, `team_size`, `outcome`, `demo_url`. The API refuses to start until this has run |
| `migrate_application_copy.py` | 21 Oct 2026 | adds `applications.sent_profile` and `sent_at`: a copy of what the employer was shown when the student applied (her profile and match, no contact details). The employer sees it by default, with "see latest" when the profile changed since. Older applications stay empty and show the latest profile. The API refuses to start until this has run |
| `migrate_invitation_replies.py` | 25 Oct 2026 | adds `job_invitations.decline_reason` and `decline_note`: the optional reason a student gives when saying "No thanks" to an employer's invitation (shown to the employer). The API refuses to start until this has run |
| `migrate_email_verified.py` | 23 Nov 2026 | registration email verification: adds `users.email_verified_at` (no default: new accounts start unverified) and the table `email_code_sends` (cooldown and daily limit for codes); marks every account that exists at the first run as verified. One transaction; a rerun only checks and never marks anyone verified. The API refuses to start until this has run |
| `migrate_request_counts.py` | 24 Nov 2026 | usage limits (deployment audit): new table `request_counts` (requests per key and time window: AI requests per user, sign-ups / sign-ins / resets per address). The API refuses to start until this has run |

A **new, empty** database gets its tables from `app/models/` when the API starts (the 12 Oct tables `application_events` and `job_invitations` too), but three of these scripts also load **data** a new install needs, so after the first start run, in this order: `migrate_admin_structure.py`, `migrate_all_programmes.py`, `migrate_intake_modules.py` (17 programmes, 198 modules, demo intakes), then `python scripts/pipeline/extract_module_skills.py` (module skills, Groq) and `python scripts/tools/create_admin.py` (the career-office account). Checked by `tests/test_install.py` on a brand-new database. Post a job lists the job categories already in the database, so load the JobStreet data (or fetch live jobs) before employers post. To apply one: `python migrations/<file>.py` from `backend/`.

**Upgrading an existing database** (e.g. after a `git pull`): run the scripts you haven't run yet, **top to bottom in the table** (it is in date order). If unsure which, run them all in that order: every script is safe to run again: `tests/test_install.py` runs them all again on a database in use and checks that no row in any table changes and that modules the career office removed stay removed (until 14 Oct, `migrate_admin_structure.py` and `migrate_all_programmes.py` put them back on a rerun; fixed). The data scripts only fill a programme's module list when it has none yet. If one is missing, the API refuses to start and names the script to run; `tests/test_audit_fixes.py` checks that for the newest one. To prove an upgrade on real data without risking it, try it on a copy first (Git Bash; adjust the PostgreSQL path and database name):

```bash
PG="/c/Program Files/PostgreSQL/16/bin"
"$PG/pg_dump" -U postgres -Fc -f skillmap_backup.dump <your database>          # 1. back up
"$PG/createdb" -U postgres -O <app user> skillmap_upgrade                      # 2. an empty copy
"$PG/pg_restore" -U postgres -d skillmap_upgrade --no-owner --role=<app user> skillmap_backup.dump
DATABASE_URL=postgresql://<app user>:<password>@localhost:5432/skillmap_upgrade python scripts/tools/count_rows.py > before.txt
DATABASE_URL=...skillmap_upgrade python migrations/<each script not run yet>.py  # 3. upgrade the copy
DATABASE_URL=...skillmap_upgrade python scripts/tools/count_rows.py > after.txt
diff before.txt after.txt                                                       # 4. same rows (new tables may appear)
```

Then start the API on the copy and sign in. The backup file also lets you go back if anything goes wrong. A new database change gets a new `migrate_<what_it_does>.py` and a row in this table.

## Tests

`backend/tests/` (12 Oct 2026) runs the real API on a **throwaway** PostgreSQL database that is dropped and made again on every run, so your own data is never touched. It checks a brand-new install (start-up, data migrations, running every migration twice), sign-up and sign-in, role checks, admin decisions, applying and the student's progress (Viewed, Shortlisted, Undo, the 14- and 30-day notes, closing a job), invitations, editing a posted job, contact details only after shortlisting, decision dates, stopping and closing with a reason, reasons for Not selected (one or many), where a student stands among applicants, the employer's on-time record, the privacy notice at sign-up and the version accepted, Download my data, deleting an account (including retrying after a partial failure), chats expiring after 18 months, a database one migration behind, learning plans (only checked links, the PDF), the Dashboard's "what opens up" counts, accepted grades, and that nobody reaches another person's records by changing an id. Since 21 Oct also: work experience, languages and the opt-in CGPA (export and deletion included), agreeing to an updated privacy notice, the copy of each application as sent (and "See latest"), shortlisting several at once (only those at Applied), and that after anyone applies a job can ask for less but not more, with an edit and an application at the same moment taking turns (a row lock). Since 19–25 Nov also: saved workshop proposals and the workshop planner (`test_workshop.py`), registration email verification and resending codes (`test_email_verification.py`), the usage limits per user (AI requests an hour, a day and at once, including the long-call slot renewal) and per network address (`test_rate_limits.py`), simultaneous requests that must not slip past a limit or a lock (`test_audit_concurrency.py`) and the production start-up checks (`tests_unit/test_production_settings.py`). Evidence of each run: `docs/evidence/tests/` (the newest dated file is the latest run). Skill extraction and matching quality are not tested here (see `docs/evidence/`): the embedding model is replaced by a small stand-in and the relationship model is off, so the tests are fast and need no API keys.

`backend/tests_unit/` (22 Oct) holds the **unit tests**: the rules SkillMap's answers rest on, each tested as a plain function with no database, server or AI model: the match and gap counts (required skills, either-or groups, nice-to-haves and skills learnt in the role kept out of the %), grade weights, a skill read from an ad must be quoted from it, job levels from titles and years, made-up links removed from learning plans, password rules, and that after anyone applies a job can ask for less but not more. `python -m pytest tests_unit` runs them alone in about a second. `backend/tests/test_mongodb_real.py` checks the real MongoDB server (in a separate `skillmap_test` database): the chat expiry indexes, saving and reopening chats, and that Download my data and Delete my account cover MongoDB; it is skipped when MongoDB isn't running. The **front-end unit tests** (27 Oct; Vitest and Testing Library) are the `*.test.js` and `*.test.jsx` files in `frontend/src/`: the saved-answer cache and the sign-in expiry in `api.js` and `pageCache.js`, the live password guidance, and small components and rules (level tag, confirm box, info tip, toast, skill names, greeting, profile checklist, admin decisions). `npm test` from `frontend/` runs them in a few seconds; `npm run test:coverage` adds a coverage table. The **browser (end-to-end) tests** are in `frontend/e2e/` (`docs/testing/e2e.md`); the system test cases in `docs/testing/`.

From `backend/` with the venv active, run `python -m pytest` (unit and integration tests together). It uses the server, user and password of `DATABASE_URL` in `backend/.env` with a separate database called `skillmap_test`, made for the run (your own database is never touched). To use a different throwaway database, set `TEST_DATABASE_URL` first (its name must contain "test"). If your database user may not create databases, make it once as `postgres` (pgAdmin Query Tool or psql): `CREATE DATABASE skillmap_test OWNER <your user>;` — the tests then empty it at the start of each run. Takes about eight to ten minutes (the coverage run a little longer).

**Continuous integration** (30 Nov): `.github/workflows/checks.yml` runs on every push and pull request: Ruff, Bandit and
the unit tests (`tests_unit`) for the backend; ESLint, Vitest, a production build and `npm audit` for the front end. The
integration suite (`backend/tests`, a PostgreSQL database and about 9 minutes) and the browser tests stay a local step before
a release. **Run one `pytest` at a time:** two runs share the `skillmap_test` database, and the second one's reset breaks the first.

**Code quality** (26 Oct; tools in `backend/requirements-dev.txt`). From `backend/`: `ruff check app tests tests_unit scripts migrations` (Ruff's default rules, settings in `ruff.toml`), `bandit -r app` (security scan of the app's own code; a few false positives are marked in the code with `# nosec` and the reason) and `python -m pytest -q --cov --cov-report=term` (coverage of `app/`, settings in `.coveragerc`). Reports: `docs/evidence/quality/`.

**Front-end unit tests** (27 Oct): the `*.test.js` and `*.test.jsx` files in `frontend/src/` (Vitest and Testing Library). `npm test` from `frontend/` runs them in a few seconds; `npm run test:coverage` adds a coverage table. They check the saved-answer cache and the sign-in expiry (`api.js`, `pageCache.js`), the live password guidance and small components and rules (level tag, confirm box, info tip, toast, skill names, greeting, profile checklist, admin decisions). Pages are covered by the browser tests, not by these.

**Load test** (27 Oct): `python scripts/evaluation/evaluate_load.py` from `backend/` (about 20 minutes; do not use the computer for anything heavy meanwhile). It starts the API itself and uses test students it removes again. The pass rule was fixed before the first run: no failed call and every call's p95 under 1 s with 5, 10 and 20 students, under 10 s with 40. Results, three runs and what changed between them: `docs/evidence/performance/` and `docs/planning/references.md`.

## Known limitations

- Job skills and module skills are read by a language model; employers and the career office check them, and a quote from the ad or description backs each one, but a skill can still be missed or misread (scores in `docs/evidence/`).
- "Fit" (half or more of a job's required skills) and the match counts compare skills only, not experience, degree or interview performance.
- Live jobs are recent, not confirmed open: as fresh as the last JSearch fetch (each card shows how long ago the job was posted; jobs over 45 days old are not recommended), and one can close on the company's site before the next fetch; the 2024 JobStreet postings are used to build and test the models and to choose live-job searches, not shown to students (they can't be applied to).
- Learning-plan links are checked to open, not reviewed in full; Coursera / YouTube links are searches.
- The login token is kept in an httpOnly, SameSite=Strict cookie (`skillmap_session`, Secure on HTTPS) that page scripts cannot read; a change signed in by the cookie, sign-out included, must also carry the `X-SkillMap: 1` header, which another site cannot add. Sessions end after `ACCESS_TOKEN_EXPIRE_MINUTES`.
- A new account is checked with a code sent to its email (23 Nov), and changing an email asks for a code sent to the new address.
- Students can delete their account themselves; employers ask the career office, which removes their personal details and keeps the company name on past ads and students' records (30 Nov); admin accounts are created and removed on the server only: `scripts/tools/create_admin.py` creates one and `scripts/tools/remove_admin.py` removes one (1 Dec; its details are replaced, its past decisions keep "Deleted admin" as their author, and the last admin who can sign in can't be removed). No screen deletes or deactivates an admin. Deleting spans two databases, so it is not one transaction: chats go first, and a failure after that is safe to retry (`docs/data_flow.md`).
- GitHub ownership is proved by signing in; LinkedIn and portfolio links are typed (LinkedIn's sign-in doesn't return the profile address). A repo counts as the student's if a connected account owns it or is among its first 100 contributors.
- The privacy notice is a draft for the university that deploys SkillMap: its data-user name, contact address and Malay text must be checked by that university.
- Capacity: one API process on one laptop kept every call under 1 s (p95) with 20 students using it at the same time (about 10 calls a second) and under 10 s with 40; above about 28 calls a second it slows down (`docs/evidence/performance/load/`). Pauses between pages were assumed, not measured from real students.
- Tests use a stand-in embedding model with the relationship model off: they check behaviour, not matching quality (that is the evaluation, `docs/evidence/`).

## Never commit

`backend/.env`, `backend/test_credentials.txt`, `backend/data/live_jobs_cache.json`, `backend/data/embedding_cache.npz`, `docker/db/skillmap.dump` (all in `.gitignore`).
