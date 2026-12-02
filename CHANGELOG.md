# Changelog

What changed, when, and in which commit. Newest first. Built from `git log` (full detail: `git log --oneline`).
Planning, reasoning and research behind each decision are in the project roadmap and references.

## 2 Dec 2026 — Code audit fixes, first-use intro

- **Code audit (read-only review, 7 items):** no Swagger page, ReDoc or `/openapi.json` on the real server
  (`docs_urls()`; nginx also answers 404 for `/api/openapi.json`, `/api/docs`, `/api/redoc`; the healthchecks read `/`); every frontend request has a time limit (20 s reads, 60 s matching, 120 s saves and AI;
  `timeoutFor()` in `api.js`); the integration suite now runs in CI on a throwaway PostgreSQL 18 (`checks.yml`, job
  `integration`); 4 tests for the Academics routes (add / edit / remove a module, a graded module can't be removed, an
  intake students picked can't be deleted, admins only); `model_config` / `ConfigDict` replace every Pydantic `class Config` (settings and 5 response models) and
  `declarative_base` comes from `sqlalchemy.orm`; the three role checks are one module (`app/auth/guards.py`); a
  mistyped setting (e.g. `PRODCUTION=1`) is named in the log at start-up (`setting_typos()`); every `# nosec` says why.
  The three ways the schema is updated (create_all, migration scripts, start-up checks) are kept and noted as a limitation.
- **First-use intro:** on a new student's empty Dashboard and a new employer's Dashboard before their first job, the
  graduate and employer show their part, fuse into the SkillMap mark, and talk to the person ("Let's get started! Add what
  you've done below." / "Glad you're here! Post your first job below.", the other wishes them luck, then "Welcome to SkillMap"). The intro has its own card above what to add or the
  three steps (her review), and runs 1.4 times slower (one factor, `--ss-k`). Less repetition: the employer's card is
  "Your first graduate hire in three steps" (the header already greets), each step has an icon; the student's
  bubble says "Pick one below". Both welcome cards use the page header's glass (`.start-glass`); while an employer has
  no jobs, "Post your first job" under the steps is the one action (the header's Post a job and its line return with
  the first job). "+ Post your first job" has the header button's style (3px press); the five add boxes lift 2px on hover
  and press on click; no movement under reduced motion. Loops; a click, Enter or hover pauses
  it; still under reduced motion; phones show the talk as one line of text (`components/StartScene.jsx`).
- **Docker smoke test** (`scripts/tools/docker_smoke.py`): check 1 asks `/` (production no longer serves `/openapi.json`);
  on local Docker the script marks its own new test account as email-verified (required since 23 Nov), so checks 6-8
  run again instead of failing. The other scripts that wait for the backend (`all_browsers.sh`, the load and
  response-time runs) also ask `/` now.
- **After the first CI run:** `test_evaluation_runs.py` names the run-6 (DeBERTa) summary instead of taking the first
  of two files (file order differs on Linux); `ws` 8.23.1 / 7.5.14 (advisory GHSA-37g9-w4hg-h9qr, published 2 Dec; only
  the Lighthouse tool uses it); `actions/cache@v5` (Node 24).
- **Copy finished live ads between databases** (`scripts/tools/transfer_live_jobs.py export|import`): live JSearch ads
  with their checked skills, from the laptop to the server, so the server spends no JSearch credits or AI tokens on them
  again; adds only ads the database doesn't have (same id, or same title + company + location), `--dry-run`,
  `--hide-missing`; employer posts and anything about a person are never copied. 4 tests.
- **Setup** now ends on the Dashboard (the intro and the five ways to add evidence) instead of My Profile › Modules.

## 1 Dec 2026 — Messages from real data, who posted a job, seed data in every state, test hardening

- **No fixed claims (rule: every factual sentence is chosen from real data, unknown = claim nothing):** the "employer
  left" and "closed without filling" notes say whether someone was already accepted (`job_stats.accepted`; `EmployerLeft.jsx`);
  the Delete-employer form and its confirmation show THIS employer's real effects (`GET /admin/users/{id}/delete-employer`,
  `deleteEffects.js`), and the form stays off if they can't be loaded; deactivate/reactivate explain what happens for the
  account's role; the employer Dashboard says "everyone who fits" only when the list holds everyone (`graduates_total`);
  "Similar jobs" became "More {category} jobs" (hidden without a category); a sweep of all 1,056 sentences fixed 11 more
  (email vs phone after shortlisting, "decisions are not emailed", "no live jobs right now", grades are not the only source).
- **Who posted a job (Job Detail):** an "Approved by the career office" seal after the company name (hover, tap or focus
  explains it; only while the employer is approved), the company name links to its website when given (`siteOf.js`); what the
  ad asks for is a labelled list in the job description card; "Reply by" joins the salary line; phones remember the last view.
- **Admin accounts:** `scripts/tools/remove_admin.py` removes one on the server (details replaced, decisions keep an author,
  never the last admin); Account settings says so.
- **UI:** the sign-in story keeps playing while you type (pauses on hover, keyboard focus on the chapters, or a chapter
  click); My Profile's tabs and tools stay on one line (icons below about 1,070px); My Applications' note column is amber only
  for warnings ("Next: check email" after a shortlist).
- **Seed data:** `scripts/tools/seed_states.py`: 2 admins, 7 employers and 9 named + N generated students in every state
  (`--students N`, `--remove`); no AI calls.
- **Dependencies:** react-router 7.18.7 and cross-spawn 7.1.2 (npm advisories published 1 Dec); `npm audit` 0.
- **Tests:** sign-in helper waits for the Dashboard to finish loading (Firefox aborted navigations); TC-28 times the real click
  (WebKit's pre-click check had been counted). Evidence: pytest 325 (78% coverage), Vitest 166, e2e 18/18 on Chromium,
  Firefox, WebKit, Edge and Chrome (WebKit apply 171 ms), pip-audit, bandit and npm audit clean.

## 26–30 Nov 2026 — Deployment, final evidence, UI review rounds, and the 30 Nov audit fixes

- **Deployment (`bd94bc5`, `a548518`, 26 Nov):** Google Cloud VM (Singapore) with Caddy (HTTPS, Let's Encrypt), nginx serving
  the web app and passing `/api` to the backend, verified proxy headers for the per-address limits; emails through Brevo
  (`SMTP_FROM`; Gmail refuses logins from Google Cloud addresses).
- **Evidence (`04b0011`, `52903c8`, `ffa64fb`, 26 Nov):** e2e 18/18, devices 99/99, Lighthouse 33/33, pytest 296, Vitest 125;
  the relationship-model comparison on blind set v4 (fine-tuned vs untuned vs cosine, objective 5).
- **Privacy notice 27 Nov (`2b84fa8`, `08e466c`):** hosting, Brevo, SSM number, IP address; "New" marks on changed sections.
- **UI review rounds (`959e723` … `21f4be0`, 26–30 Nov):** My Plans with PDF timeline charts, job-ad highlights that match the
  skill-gap list (`jdMarks.js`), phone layouts for every page (tables as cards, list-then-detail on Academics, pinned save and
  proposal bars), one light blue for table heads and search fields, My Applications scrolls under a pinned filter bar with a
  "Where" filter, the ⋯ menu the same height as its row's buttons, dropdown lists as wide as their longest choice.
- **Extraction evaluation (29 Nov):** a lenient score and an error breakdown beside the strict one
  (`scripts/evaluation/evaluate_extraction_lenient.py`, `docs/evidence/job_skill_extraction/`); 13 of 20 checked rows agreed.
- **30 Nov audit fixes (this change):**
  - *Deleting an employer:* the privacy notice offered every role "Account settings → Delete account", which only students have.
    Employers now ask the career office (Account settings → "Ask to delete…" opens an email), and an admin deletes the account
    (`POST /admin/users/{id}/delete-employer`): personal details replaced, sign-in impossible, open jobs closed with the reason
    `employer_left` (waiting applicants see why), unanswered invitations withdrawn, company name and decided applications kept.
  - *Privacy notice 30 Nov:* role-aware deletion wording and the new retention rule, in English and Bahasa Malaysia
    (`PRIVACY_VERSION = "2026-11-30"`, so everyone sees the update once). `privacyText.test.js` checks the swaps took effect.
  - *Retention:* the tidy runs every 24 hours, not only at start-up; failed sign-in records carry `last_failed_at` (added by
    the tidy itself, `ALTER TABLE … IF NOT EXISTS`) and go after a day; a deleted student's AI usage counts go too.
  - *Production:* `PRIVACY_CONTACT` is required (the build stops without it; `PRODUCTION=1` refuses a placeholder).
  - *Security headers:* Content-Security-Policy, Permissions-Policy and X-Frame-Options in the Caddyfile.
  - *Front end:* an error boundary ("This page couldn't load · Reload"; a page file gone after a redeploy reloads once by
    itself); two unused Google font families removed (Instrument Sans, Bricolage Grotesque); the "New" key on the privacy
    page shown on phones too.
  - *Code:* the 5 Ruff findings in the 29 Nov script fixed (Ruff: all checks passed again; Bandit 0); a stale model comment
    on `company_website` corrected; `.github/workflows/checks.yml` runs the checks that need no database on every push.
  - *Tests:* `tests/test_delete_employer.py` (5), 3 new production-setting cases, `ErrorBoundary.test.jsx` (3),
    `privacyText.test.js` (4).
  - *Review of the fixes (same day):* the tidy's `ALTER TABLE` no longer depends on the right to change tables when the
    column is already there (a missing column stops the start-up with the one SQL line to run, as the other schema checks
    do); deleting an account also frees any AI slot still held (`ai:inflight:user:N:*`); the error page's one automatic
    reload becomes available again 10 s after a page has loaded. Tests: one more case each.
  - *e2e TC-50 (30 Nov run, 17 of 18 passed):* clicking the Intakes tab right as Academics opened could be undone by the
    page's own "open the first module" step, which rebuilt the address from the copy of its last draw. Academics and
    Users now build each address change from the live address (`window.location.search`; React Router 7 hands even an
    updater function the last render's copy). Not reproducible locally (8 of 8 runs passed, also with a slow first load),
    so the fix removes the only way the click could be lost; re-run TC-50 to confirm.
  - *Evidence (her run, 30 Nov, on the final code):* ruff all checks passed, bandit 0, pytest **318 passed** (6:28,
    coverage **78%** of 7,835 statements), Vitest **146**, e2e **18/18**, Lighthouse **33/33 at 100**, devices **99/99**
    (`docs/evidence/tests/`, `e2e/`, `lighthouse/all/`, `ui/devices/`).
- **Not yet done:** redeploy with `PRIVACY_CONTACT` and the live checks (smoke test, security headers), user acceptance testing.

## 17–25 Nov 2026 — Redesign, workshop planner, My Plans, email verification and the deployment audit fixes

- **UI redesign (`7b55088`, 19 Nov; then `9cbf918` … `280fe29`, 20–22 Nov):** sidebar navigation (icon rail on tablets,
  bottom tab bar on phones), glass page headers with count strips, every list and dashboard page fits one screen (long lists
  scroll inside their card), charts on the admin and employer dashboards, phone and tablet layouts for the admin pages,
  My Jobs and the applicant page. Employer registration asks for the company's SSM number (website optional).
- **Workshop planner for the career office (`49ef78c`, `67c261e`, `40af96d`, `8d53017`):** pick skill gaps, draft a
  proposal (Groq, with a template fallback), autosave to MongoDB `workshop_proposals`, redraft, copy, PDF.
- **My Plans (`e0c4c31`, `c5dc7aa`, `5a09fb6`, `1cfe846`, `24fa72b`):** learning plans from the AI Assistant listed in one
  place (read from saved chats, no new collection); PDFs with fillable tick boxes and justified text.
- **Sessions and pop-ups (`5bcfd18`, `e58318d`):** a clear "signed out" path when a session expires, confirmation dialogs,
  pop-ups and tooltips kept inside the window.
- **Registration email verification (`cc96377`, `96dc46e`, `92ecad5`, 23–24 Nov):** a new account is unverified until its
  6-digit emailed code is entered (10 minutes, 5 tries, 60 s between sends, 5 sends a day); HTML account emails with the
  logo; verifying from Sign in signs the user straight in. Column `users.email_verified_at` and table `email_code_sends`
  (`migrations/migrate_email_verified.py`; existing accounts were marked verified). Tests: `tests/test_email_verification.py`.
- **Deployment audit, items 2–7 (`636c92d`, 25 Nov):** production start-up checks (`PRODUCTION=1` refuses weak or test
  settings); failed sign-ins counted in one atomic statement; usage limits per user for every AI call (60 an hour, 200 a
  day, at most 2 at once, slots renewed while a call runs) and per network address (sign-ups, sign-ins, password resets,
  code resends), kept in the new table `request_counts` (`migrations/migrate_request_counts.py`). Tests: `tests/test_rate_limits.py`,
  `tests/test_audit_concurrency.py`, `tests_unit/test_production_settings.py`. Item 1 (hosting) waits for the server.
- **Limit messages where users look (`1b3372c`, 25 Nov):** Post a Job shows a reading error beside its button; profile
  forms scroll their error into view; "Send again" on Check your email shows its own message.
- **Not yet done:** the full test run on this commit (see `docs/evidence/tests/` once run), deployment, user acceptance testing.

## 16 Nov 2026 — First full test run since 26 Oct: 217 passed; one test made independent of leftover data

- **Full backend suite (her laptop, Windows, Python 3.13.7, pytest 9.0.3, `tests/` and `tests_unit/`):** first run on the current
  code, after the employer-availability and decision-date fixes: **216 passed, 1 failed** (480.95 s). After the test fix below:
  **217 passed in 419.27 s (6 min 59 s)**. The last full run before this was 184 passed on 26 Oct. Log: `docs/evidence/tests/`,
  `pytest_2026-11-16_143700_full.txt` (the failing first run is kept beside it: `pytest_2026-11-16_142123_full.txt`).
- **The one failure was the test, not the app:** `test_graduates_with_nice_to_have_skills_come_first` expects two graduates in the
  employer dashboard's list, which shows only the best 10 (`FIT_SHOWN`). The test database keeps every student the earlier tests made,
  and visible students with the default Python and SQL skills fit that job at 2 of 3, the same as the test's "plain" graduate, so
  the name tie-break pushed "plain" out of the 10 once enough had piled up (new tests this week added more). Alone, the test passed.
  The "with the nice-to-have comes first" rule was never broken. The suspension and decision-date changes do not touch this ranking.
- **Fix (test only, no app change):** the two graduates now have 3 of the job's 4 required skills (a fourth, Elixir, which nobody
  has), so they outrank leftover students (2 of 4) on the match itself, and the only difference between them is still the
  nice-to-have. Confirmed by the full run above. Other tests that read the capped list could become fragile in the same way as
  the test database fills up: the same fix applies.
- **Front end (her laptop: `vitest_2026-11-16.txt`):** new Vitest tests for the two Retry buttons close the gap noted on 10 Nov
  ("No automated test was added for these two paths yet"): `ModulesEditor.test.jsx` (3) and `GithubImport.test.jsx` (4), with the
  network replaced by `api.get`. Each rule was broken on purpose and the tests failed: the old behaviour (error swallowed), a Retry
  that does nothing (both components), and "not connected" treated as a failed list. A first version of the two "failed Retry" tests
  still passed with a Retry that did nothing (the old message stays on screen), so they also check how many times the server was
  asked. Front-end tests: **108 passed in 14 files** (101 in 12 before); lint clean. Mutation checks (the rules broken on purpose) were run in Claude's sandbox.

## 16 Nov 2026 — Pause new recruitment after the promised decision date

- **Pushed in `3a91748`:** employer posts whose `decide_by` has been reached leave
  current recommendations/discovery and cannot accept new applications or new
  single/bulk invitations. Expired invitations no longer offer an application.
- **Existing applicants are preserved:** expiry does not set `closed_at`, write
  `applications_stopped_at`, reject applicants or change their status. Review and
  real decisions remain available, with clear overdue/intake-paused messages.
- The shared Python and SQL date rules agree at the exact deadline and normalize
  timezone-aware/legacy-naive timestamps. External jobs and undated legacy posts
  keep their previous deadline behaviour.
- Existing pre-deadline one-time 7/14-day extensions remain. Resume/reopen cannot
  bypass an expired promise; no after-deadline reset or mandatory reposting rule
  was added. The posting-form hint no longer claims pending applications close.
- **No migration/ERD change.** Existing employer-suspension checks remain in force.
  The experimental admin job-hide page was reverted, not shipped as a new feature.
- **Saved local evidence:** 50 unit tests passed in 1.59 s
  (`pytest_2026-11-16_130941_unit.txt`). The deadline API regression run passed **38 tests in 101.18 s**
  (`pytest_2026-11-16_130948_deadline_regression.txt`).
  These are focused checks, not a new full-backend-suite or browser pass.
- Markdown rules are synchronized here; Word use-case specifications and draw.io
  activity wording still need the matching update. The UI redesign stays a mock.

## 15 Nov 2026 — Suspended or rejected employers stop taking new applications

- **Bug found and fixed** (`f482127`, `24229dc`, `37d5ed6`): when Admin deactivated or rejected an employer, that employer's jobs stayed in
  Job Matches and students could still apply. Now such a job leaves Job Matches, shows "not taking applications" on the job page and in
  My Applications, is left out of invitations, and Apply is refused with "This employer is not currently accepting applications."
  Applications already sent are kept (status unchanged), a job the employer closed stays closed after the account is reactivated, and
  reactivating or approving the employer brings the job back without a restart.
- **How:** one rule in `services/employer_availability.py` (employer posts need an approved, active employer; live and dataset jobs are
  unchanged), used as a database filter for the listings and as a check on the job page, My Applications and Apply. Apply takes a shared lock on
  the employer's row until commit, so an Admin change cannot slip in between the check and saving the application.
- **Tests:** `tests/test_employer_availability.py` (3: deactivate and reject both block and restore, closed job stays closed) and
  `tests_unit/test_employer_availability_rules.py` (10: the database filter and the single-job check agree for 9 owner states, and
  a reactivation is seen at once). Evidence: `docs/evidence/tests/pytest_2026-11-15_*` (unit 42 passed; applications, invitations,
  transparency and the new file 35 passed). The full suite has not been re-run on this commit yet.
- **Small fixes:** Admin history dialog wraps long reasons (the class is `wrap-break-word`; `wrap-break-words` with an s makes no CSS, so it
  would not have wrapped); the apply pop-up width is `w-md` (same 28 rem); skeleton rows use an index key.

## 10 Nov 2026 — Retry when the modules or the GitHub list fail to load

- **Modules tab** (`8dff41e`): when the modules and grades cannot be loaded the student sees "Couldn't load your modules and grades. Please try again."
  with a Retry button (before, the failure was only written to the console and nothing showed). A slow answer from an earlier try can no longer
  overwrite a newer one, and Save grades does nothing while the load has failed.
- **GitHub import** (`8dff41e`): a failed repository list shows "Couldn't load your GitHub repositories. Please try again." with a Retry button,
  separate from the other import messages.
- Both now match the wording of use cases UC07 and UC09 in the specification. No automated test was added for these two paths yet.
- Ethics approval for the usability study received from the supervisor (about 3 participants).

## 29 Oct 2026 — Docker runs

- **First run on Windows (Docker Desktop):** `docker compose up --build` started all four containers (database, MongoDB and API healthy,
  web app up) and `docker_smoke.py` passed 9 of 9 checks, including an idle connection staying open for 7 s with the 15 s
  keep-alive. System test **TC-67 passes**: the workbook is now 81 rows, 81 Pass, none Not run (`88caca0` and this commit).
- Image versions follow the laptop: **PostgreSQL 18** (a dump from 18 cannot be restored by 16; from 18 the data volume is mounted
  at `/var/lib/postgresql`) and **MongoDB 9**. README: pg_dump path in Git Bash and the same-major-version rule.
- `docker_smoke.py` turns every kind of failed connection (nothing listening, closed without an answer, a half-started
  server) into a FAIL line instead of a traceback; the output is saved in `docs/evidence/docker/`.
- Use case diagram redrawn with a general User actor, nine `<<extend>>` relationships and merged use cases; locked in.

## 28 Oct 2026 — Front-end unit tests, and SkillMap in Docker

- **Front-end unit tests (Vitest and Testing Library, `18dc18e`):** 101 tests in 12 files, run with `npm test` from `frontend/`
  (log and coverage table in `docs/evidence/tests/`). They check the sign-in expiry and the plain message for a failed
  input check (`api.js`), the saved-answer cache (kept 15 minutes, dropped at once after a profile change, 15 entries),
  the live password guidance (length only, common-password list, 72 bytes) and small components and rules. Ten rules were
  broken on purpose and every break made a test fail. The whole front-end is 3.7% covered: pages are covered by the browser
  tests, these cover logic and small components.
- **Docker:** `docker-compose.yml` starts the database (`postgres:18`, to match the PostgreSQL the dump is made with), MongoDB, the API and the web app;
  `backend/Dockerfile` (CPU-only PyTorch, SBERT model inside the image, data folder mounted, one process with
  `--timeout-keep-alive 15`) and `frontend/Dockerfile` (Node build, served by nginx, deep links fall back to the app).
  `docker/db/restore.sh` restores your own `skillmap.dump` on the first start. `backend/scripts/tools/docker_smoke.py`
  checks nine things on the running containers (tested here against stand-in servers: check 9 fails on a 2 s
  keep-alive, as the load test's dropped connections did). The first run on Windows is recorded under 29 Oct. README: "Run with Docker".
- Test-case workbook: TC-79 to TC-81 (load test, Vitest), TC-67 describes the Docker check; 81 rows, 80 Pass, 1 Not run (TC-67 passed on 29 Oct).
- Docs: README (Docker, scripts, tests, limits), this file, roadmap and references brought up to date for 23 to 28 Oct.

## 27 Oct 2026 — Load test: how many students at once

- **Locust load test** (`backend/scripts/evaluation/evaluate_load.py`, `locustfile.py`; `3a21567`, `5df8451`, `a3057f7`, `2fc70cd`):
  the API runs as one process; simulated students open Job Matches, Job Detail and the Dashboard with a 3 to 10 second pause;
  stages of 5, 10, 20 and 40 students plus a stress stage with almost no pause. The pass rule was fixed before the first
  run: no failed call and every call's p95 under 1 s up to 20 students, under 10 s at 40.
- **Result:** 5, 10 and 20 students pass in all three runs (comfortable capacity 20 students, about 10 calls a second;
  slowest call `POST /recommend/`, p95 0.45 to 0.92 s at 20). At 40 students runs 1 and 2 failed (1 and 4 of about 3,600
  calls, all `GET /auth/me` with a dropped connection, nothing in the server log); run 3 with `--timeout-keep-alive 15`
  (uvicorn's default is 5 s, the simulated pauses run to 10 s) had no failures. Only the server setting changed, not the
  rule. Stress: no failures, about 28 calls a second, `POST /recommend/` p95 3.7 s. All three runs are kept in
  `docs/evidence/performance/` (`load_runs/run1`, `run2`, and `load/` for run 3).
- Runner fixes found along the way: Locust's `N/A` for a call with no times no longer stops the script and is reported;
  progress lines every 30 s; Locust's output and the server's messages go to log files; server CPU is counted over the
  whole process tree (run 1 measured only the Windows launcher, 0%).
- Test cases TC-79 and TC-80.

## 26 Oct 2026 — Code quality, graduates who fit, workbook

- **Ruff, Bandit and coverage** (`1bcc6ac`, `76c3d91`): Ruff 62 findings to 0 (one automatic "unsafe" fix would have
  turned a database filter into a plain Python test and was replaced); Bandit on `app/` 0 High, 2 Medium, 9 Low to 0 issues
  (the two Medium were real: the relationship model now loads local files only; the nine Low were reviewed false positives,
  each marked with its reason); coverage 75% of the app's statements. Dev tools in `backend/requirements-dev.txt`;
  reports in `docs/evidence/quality/`.
- **Graduates who fit** (`181b182`): graduates not yet invited come first, then invited ones, best match first in each group.
- Browser tests 18 of 18 in Chromium, pytest 184 passed (`87eb238`, `a53f598`, `c05dcef`). Workbook rows TC-70 to TC-78
  (`c8bc6dd`, `619f01f`).

## 25 Oct 2026 — Invitations, employer dashboard, job rules

- **Invitations** (`979f4fd`): a graduate can answer "No thanks" with an optional reason (employers see it, or "No reason
  given"); no answer ends as "No reply" after 14 days; "Invite selected" on View applicants (no invite-all, 50 at a time).
- **Employer Dashboard and View applicants** (`d6fa177`, `9c8ee1d`, `d0b8d21`): columns end on the same line, a colour
  per job on each graduate row, tips float above the cards, tick boxes turn the title strip into the action bar, graduates
  show only the nice-to-have skills they have, "Not viewed yet" with a tooltip.
- **Job rules** (`2552b59`): the decision date moves once, up to 2 weeks, and only before it passes; Stop and Take
  applications again ask first and state the rules; restarting never moves the date. "Decide by" in days (`42cf73e`);
  graduates who fit are ranked by nice-to-have skills as a tie-break. Done messages are a short toast (`8339f2a`).

## 24 Oct 2026 — Manual checks, and a skill-reader fix

- Forgot password tested by hand with real Gmail (TC-53, `d3cbd2d`) and AI Assistant chat kept (TC-26, `264469f`).
- AI Assistant reply times measured: 1.3 to 6.7 s, all under 10 s, SkillMap's own part 0.0 s; no streaming for now
  (`4ed5c81`).
- When the skill reader is down while posting a job, the employer is told in about 9 s (was 45 s with "no skills") and adds
  skills by hand (TC-64, `8021b9c`).

## 23 Oct 2026 — Five browsers, real MongoDB tests, stale-answer fixes

- Browser tests run in Chromium, Firefox, WebKit, Edge and Chrome (`2388037`, `c990ae2`, `738ab3e`); applying takes under
  1 s in each. In WebKit the keyboard tests focus the link and check Enter (Safari's Tab skips links by design).
- Tests against a real MongoDB (indexes, chats, export and delete, evaluation runs; `1f63466`).
- **Stale-answer races fixed in 8 places** (`c2b3407`): only the latest request updates a page; 18 of 18 browser tests in
  all five browsers (`d5327d2`).
- Markdown lint and British-English spell-check settings (`57234db`).

## 22 Oct 2026 — Stronger tests after a second outside audit

- **Concurrency through the real endpoints:** an application and a stricter edit run at the same moment in both orders;
  the edit is refused if the application came first, and the application is made under the new ad if the edit came
  first. Both tests fail when the row lock is removed. Also: applications from before 21 Oct (no saved copy) still
  show. 140 tests.
- System test cases: 67 rows linked to the IR objectives, each with its evidence (`docs/testing/`).
- **Browser tests (Playwright):** 13 tests click through the real app as a student, an employer and the career office
  (`frontend/e2e/`), on a separate database filled by `backend/scripts/tools/setup_e2e.py`; how to run:
  `docs/testing/e2e.md`. Bugs they found, now fixed: on Sign in and Register, filling two fields quickly (as
  password managers do) emptied one of them; the sign-in fields, the sign-up fields, the grade lists and the
  show-password buttons had no labels for screen readers; a wrong sign-in is now announced.
- After her look at the test screenshots: a page meant for another role now says so ("That page is for employers,
  so you're back on your Dashboard") instead of a silent jump; Job Detail's two tabs are announced as tabs, with the
  selected one; evidence screenshots wait for fades to finish. The employer's waiting page (her pick A of the mock-up):
  centred, a clock icon, and what happens next, as there is no approval email.
- The browser tab says "SkillMap" with the SkillMap logo, instead of "frontend" and Vite's lightning icon.
- **Security audit of the libraries** (`docs/evidence/security/`): frontend `npm audit` 3 high -> 0 (`npm audit fix`);
  backend `pip-audit` 58 advisories in 6 packages -> 0: pillow, urllib3, certifi and pytest upgraded, and python-jose
  (an advisory with no fix) replaced by PyJWT, so ecdsa and rsa are gone too. Existing sign-ins keep working. The API
  warns at start-up if SECRET_KEY is shorter than 32 characters.
- **Unit tests** (`backend/tests_unit/`, 32): the match and gap counts, grade weights, quotes from the ad, job levels,
  no made-up links, password rules and the ask-for-less rule, each as a plain function with no database. Each was
  checked to fail when its rule is broken on purpose. `python -m pytest` now runs 172 tests.
- **Accessibility** (`frontend/e2e/5-accessibility.spec.js`, evidence `docs/evidence/e2e/accessibility*`): 18 pages scanned
  with axe-core (WCAG 2.1 AA). Before: low-contrast grey text on 17 pages, two unlabelled tick boxes, a link told apart by
  colour only; after: 0. Grey captions one step darker; job titles on Job Matches and applicant names on View applicants
  are now links, so both lists work with Tab and Enter (checked by two keyboard tests). 16 browser tests.
  After her first Lighthouse run (Sign in 93): show-password buttons 28 px (WCAG 2.2 target size), a main landmark on
  Sign in, Register, Forgot password and Study set-up, the sidebar one landmark; the scan now also uses WCAG 2.2 and
  best-practice rules (623 checks on 18 pages, 0 problems). Her question "are these enough?": the scan now also opens
  Forgot password, Privacy notice, Account settings, Preview as employer, What the employer will see, Edit job and the
  main pop-ups (Add project, Apply, Not selected reason, admin actions menu, edit a module list): 30 pages and states,
  1,050 checks; it found the Privacy notice's in-text links shown by colour only (now underlined). 0 problems.
  Then, her "should be all pages": `frontend/scripts/lighthouse_all.mjs` runs Lighthouse on every page of every role
  (33, 100 each, `docs/evidence/lighthouse/all/`). It found a real bug: an employer link missing its `?job=` made
  the page print the backend's list of field errors and the whole app went blank; `api.js` now turns such a list
  into one sentence for every page (new browser test). The scan also opens the Add work / certificate / award forms:
  their month pickers and lists had no linked labels (`Field` now links its label). 33 states, 0 problems; 17 tests.
- **Other browsers** (her request): the browser tests can run in Firefox, WebKit (Safari's engine), Microsoft Edge or
  Google Chrome as well as Chromium (`BROWSER=firefox npx playwright test`, set in `frontend/playwright.config.js`); each browser's
  evidence in its own folder under `docs/evidence/e2e/`.
  Results on her laptop: Chromium, Firefox and Edge 17 of 17; WebKit 15 of 17, the two keyboard tests, because Safari
  (and WebKit) leave links out of the Tab order by default. Option+Tab didn't reach them in Playwright's WebKit on
  Windows either, so in WebKit the keyboard tests focus the link directly and check that Enter opens it (noted in the
  report); reaching it with Tab is checked in the other four browsers.
  TC-28 now waits for "Applied · \<date\>" before opening My Applications: in WebKit, leaving at once had cancelled the
  application before it was sent (a timing flaw in the test, not in SkillMap). Her question "how long should it wait?":
  the test measures it and fails above 1 second (Google RAIL: beyond 1 s users lose focus); measured 0.17 s here.
  Her WebKit run: 17 passed, applying 427 ms. `frontend/scripts/all_browsers.sh` runs every browser one after another,
  unattended (re-seed, start the backend, test, stop), with a summary at the end.
- **Tidy documents** (her VS Code showed thousands of Markdown and spelling warnings): `.markdownlint.jsonc` (line
  length, table-pipe alignment and emphasis style off, with reasons; everything else on), `.markdownlintignore`
  (tool-generated evidence), and the documents fixed: blank lines around headings, lists and code blocks, web addresses
  as links, code blocks labelled. Placeholders such as \<company\> are escaped: GitHub had been hiding them as HTML
  tags. `cspell.jsonc`: British English plus SkillMap's own names and terms. markdownlint 0 issues, cspell 0 issues.
- **MongoDB for real** (her question): `backend/tests/test_mongodb_real.py` runs against the real MongoDB server in a
  separate `skillmap_test` database: the 18-month expiry indexes really exist, a chat is saved, listed, reopened,
  continued and deleted (and another student can't reach it), Download my data and Delete my account cover
  everything in MongoDB, and an evaluation run is saved and read back. Skipped with a message when MongoDB is off.

## 21 Oct 2026 — Fuller profiles, what employers see, fairness after applying, one look everywhere

Why: graduate recruiters weigh work experience, activities and languages, not only modules; employers should see the
application as it was sent; and an employer must not change the rules after students applied (research:
references.md "What employers look for in graduates", "After applying", "Changing a job's requirements after
people applied", "Actions on several applicants at once").

- **Profile evidence** (`cd46ac2`): work experience and activities (AI suggests skills only if quoted from her own
  words), project role/team/outcome/demo link, languages, CGPA shown only if she switches it on; a Profile & privacy
  page; updated privacy notice (21 Oct) with a pop-up and a Dashboard reminder until agreed. Needs
  `migrate_profile_more_evidence.py`.
- **Apply pop-up** (`af0194e`): one tip from the ad (missing required skills, or a language it asks for).
- **Employer's applicant page and the student's preview** (`f630cec`, `a6dc983`, `515aec3`, `5b2a942`): the same
  page for both; a CV column and a match panel, each scrolling on its own; the job's skills first; no repo-ownership
  mark for employers; links beside the name (`bc1112c`).
- **Application copy** (`729ae86`): each application keeps what the employer was shown when the student applied
  (no contact details); employers see that copy first with "See latest". Needs `migrate_application_copy.py`.
- **Profile checklist** (`1fd12a3`): "Your profile · N of 5 done" on My Profile's tab row; hidden when empty or
  complete. Job-ad evidence for what ads ask for besides skills: `docs/evidence/profile_items_in_ads.csv`
  (`5e8f87a`, `3737f89`).
- **Bulk Shortlist** (`f830be3`): next to Not selected; only applications at Applied move; Accepted stays one at a
  time.
- **Ask for less, not more, after anyone applies** (`a96f64e`): an edit can fix the ad or drop requirements; adding a
  required skill, a higher qualification, a field or a language is refused with "Post a new job with these
  changes"; students see what the job no longer requires and their old and new match. The job's row is locked
  while an edit or an application is saved, so the two can't cross (after an outside audit).
- **Employer dashboard** (`3a008df`, `b54a691`): no row cut in half on shorter screens; "Nothing urgent" with the
  next decision date; "Needs your attention" amber while something waits.
- **One look everywhere** (`7cfea32`, `d231f11`, `a929af2`): the same line greys, grey table titles (blue means
  clickable), card corners and titles on student, employer and admin pages; fixed column titles on scrolling tables;
  narrow windows stack or scroll sideways instead of cutting content; square logo in the collapsed sidebar.
- **Test evidence** (`a050903`): 136 passed on her laptop, lint clean, build fine (`docs/evidence/tests/`).

## 20 Oct 2026 — Applications on other sites, My Applications, employer dashboard

- **Applications on other sites** (`111d09a`, `f367cef`): after "Apply on …", SkillMap asks on return whether she
  applied and keeps it in My Applications with a stage she updates; in-app confirms instead of browser pop-ups.
- **My Applications** (`dda85da` to `60bf0e8`): one section each for SkillMap and other sites, filters across both,
  one row open at a time with steps, numbers and status colours; rows fit the screen.
- **Employer dashboard** (`eb739e3`): rows that fill the screen, "What you can do now", decision dates.
- **Fix** (`ed09bbb`): 500 error on `/applications/invitations` for students with an outside record.

## 19 Oct 2026 — What the ad asks for besides skills (E6), and Job Detail

- **E6 rules** (`e8aa4ca`, `b7d978f`): qualification, field, languages and salary read from the ad text by fixed
  rules, scored on 30 unseen live ads against bars set beforehand; citizenship found 0 of 2 real cases, so not shown.
- **Job Detail** (`313b6dc`, `2ee4e7c`, `fcc4878`): the reply date and the employer's record in one box under the
  title; requirement pills (live ads: the E6 rules; SkillMap posts: the employer's own fields).
- **AI Assistant** (`f8648d6`): "Back to \<page\>" for every way in; Learn reopens the earlier chat for that skill.
- **Design fixes** (`18ada59`, `6101103`): one thin scrollbar, one capital style, a save bar only when grades changed.

## 18 Oct 2026 — Ranking and response-time evaluations, faster matching, honest descriptions

- **Ranking vs keyword baseline (step 4)** (`3a13a88`): nDCG@10 0.796 vs 0.526, PASS (3 judges, 3,000-character ads,
  her spot-check 26 of 27).
- **Response times (E5)** (`eca17c8`, `5334e36`): PASS on run 3 after two fixes that keep the answers identical
  (`ea1c669` faster `match_matrix`; `a0d8f2a` one numpy thread); runs 1 and 2 kept as evidence.
- **Invented job descriptions fixed** (`ae94eab`, `73bb9d6`): employer posts shown as written; AI-formatted ads keep
  the ad's words and every answer is checked against the ad (3 of 48 saved descriptions had invented text, none live).
- **Employer's reply record on Job Detail** (`fc649a5`) before a student applies.
- Test log: 105 passed (`49be164`).

## 16 Oct 2026 — Ranking evaluation set-up

- Judges see 3,000 characters of each ad; missed pairs asked one by one; only current pairs counted
  (`2aa0e0a`, `09e24a4`, `ace38b5`). Roadmap and references added to the repo (`1f4216e`).

## 15 Oct 2026 — Evaluation, and module skills with prompt v2

Why: features are frozen; the evaluation measures each part against fixed rules written before the results
(research and numbers: references.md; every run in MongoDB `evaluation_runs`, exported to
docs/evidence/evaluation_runs.json).

- **Evaluation runs.** Every evaluation is saved with its git commit, the app setup (relation model, cut-off,
  embedder, extractor) and a fingerprint of each file it read (`app/services/evaluation_runs.py`,
  `scripts/tools/evaluation_runs.py list | export`).
- **spaCy baseline** on the 30 job ads of E1b: the LLM extractor's F1 is 0.43-0.45 higher than spaCy dictionary
  matching (Sprint 2 dictionary or ESCO + O*NET), from recall; precision is no better (the IR's spaCy deviation).
- **Module skills (step 3):** 30 modules, F1 0.523. Error analysis: half the misses were wording; the prompt left
  out the module's main subject and dropped tools written "X or Y".
- **Prompt v2** (main subject, every named tool by its plain name, no added words) tested on 30 NEW modules:
  F1 0.581 -> 0.746 (paired 95% CI of the gain +0.048 to +0.283), passing the rule set beforehand. The app now
  extracts module skills with v2. O*NET tool names on top of v2 added nothing (v2b = v2).
- **Bringing existing modules to v2:** `scripts/pipeline/upgrade_module_skills_v2.py`. Modules not reviewed yet get
  v2's skills (career-office additions kept); reviewed modules are never changed, their new suggestions go to
  `data/module_v2_suggestions.csv` to add in Admin.

## 14 Oct 2026 — Transparency between employers and students

Why: a student could wait weeks and then see a job close with no reason; SkillMap can't force an employer to reply,
so it asks for a promise up front, ends the wait at that date, asks for a reason with every outcome, and shows
students what it already knows (research: references.md "Employer replies, ghosting and transparency").

- **Decision date.** Posting a job asks "Decide by" (2 weeks, 4 weeks, 30 days, 6 weeks). Students see it before
  applying and on My applications. The employer can move it once, by 1 or 2 weeks, with a reason students see.
  Existing posts get 30 days from posting.
- **When the date passes with no decision** the student sees "\<Company\> missed its decision date. Focus on other
  jobs; any reply will still appear here." It is not a rejection in the employer's name (the UK teacher-training
  service removed automatic rejection as the worst experience for candidates). The employer's Dashboard and My jobs
  show the passed date in red.
- **Stop new applications vs Close job.** Stopping takes the job off Job Matches (Apply shows "Applications closed")
  while the employer keeps deciding. Closing needs a reason (filled through SkillMap, filled another way, not filling
  now) and every applicant still waiting gets "Not selected" with it. No silent close.
- **Reasons for Not selected:** Missing required skills (each student sees their own missing skills, with "Plan
  these"), Position filled, More experience needed, or Other with a written note (300 characters). Several
  applicants can be marked at once from the applicants list. A student whose application closed without a reason
  sees "\<Company\> gave no reason".
- **What students see while waiting:** how many applied and were shortlisted, the decision date, where they stand on
  required skills ("ahead of 7 of 11 applicants", from 5 applicants, with an ⓘ that says it is skills only), and the
  employer's record ("decided on time for 3 of its 4 jobs").
- Job Detail checks fresh whether a SkillMap job still takes applications (the skill gap is kept for 15 minutes).
- Admin Academics: with "To review" on, or after changing programme or intake, the first module in the list opens;
  the module open before stayed open even when it wasn't in the list.
- Migration `migrate_transparency.py`. Tests: `tests/test_transparency.py` (8), closing and nudges updated in
  `tests/test_applications.py`.

## 14 Oct 2026 — Privacy notice reads as one document

- Compared with JobStreet's and Monzo's notices: one white document with headed sections and thin rules instead of a
  card per section on grey; the "In short" summary is the only box, and the text column is narrower for reading.
- The back link is blue (underlined on hover or tap) and says where it goes: "Back to sign-up" when the notice was
  opened from the sign-up form (it closes the notice's tab, so the half-filled form is kept), "Back to SkillMap"
  when signed in, "Back to sign in" otherwise. "this version" in the change list is a blue tag.
- The notice can be read at any time, not only at sign-up: a "Privacy notice" link under the sign-in form, and a
  row in Account settings (back link: "Back to Account settings"). Account settings now has a "Privacy and data"
  section (Download my data, Privacy notice, Delete account) apart from Security (password). (NN/g: link the policy
  on every entry page, or in Settings when there is no footer.)

## 14 Oct 2026 — Privacy notice: same look as the other pages, every version kept

- The header follows the app's detail pages: a grey "← Back to SkillMap" above the title on the left (to the
  Dashboard when signed in, else to sign-in), the title and date, and a blue Bahasa Malaysia / English button on the
  right. Only the content scrolls; the header stays, and the contents list stays beside the sections.
- Every version of the notice is kept (`privacyText.js`, `VERSIONS`, newest first, each with a summary of what
  changed). "Changes to this notice" lists them and opens an earlier one at `/privacy?version=<date>`, with a note
  that it isn't the current version. `users.privacy_accepted_at` tells which version a person accepted.

## 14 Oct 2026 — Personal data: privacy notice, contact after shortlisting, Download my data

- Sign-up needs "I have read and agree to the Privacy notice" ticked (the notice is a blue link, as on most sign-up
  forms); the time is kept (`users.privacy_accepted_at`). The notice is a public page, `/privacy`, in English
  and Bahasa Malaysia (PDPA s.7(3)): an "In short" summary on top, a numbered table of contents in a left rail, then
  ten sections covering everything PDPA s.7 asks for (what, why, where it comes from, required vs optional with a
  table, who it is shared with, data sent outside Malaysia, how long it is kept, your choices, your rights, how to
  complain). Layout after NN/g on privacy pages; the Malay text is a draft to proofread.
  The university's career office is named as responsible for the data (the PDPA "data user"), with its email for
  questions and complaints from `VITE_PRIVACY_CONTACT` (demo: `careers@university.example`).
- Students can add an optional phone, city and "available from" month (My Profile → Edit profile). No IC number,
  date of birth, gender, race, religion or photo: matching doesn't need them.
- **Contact details only after shortlisting.** An employer sees a student's email, phone, city and start month only
  once they shortlist them on SkillMap (before: the email on applying). Visible graduates are findable and can be
  invited, but never show contact details. So contacting someone always shows on SkillMap as a shortlist.
- Account settings → **Download my data**: one JSON file with everything SkillMap holds about you (account, grades,
  projects, certificates, awards, applications with their history, invitations, AI Assistant chats); the password
  hash and security records are left out (PDPA access principle; 2024 data portability).
- `docs/data_flow.md`: what PostgreSQL, MongoDB, the cache files and outside services hold, and the gaps found.
- Migration `migrate_privacy_contact.py`. Tests: `tests/test_personal_data.py`, the contact rule in
  `tests/test_invitations.py`, the notice in `tests/test_auth.py`.

## 13 Oct 2026 — AI Assistant: the message box keeps the cursor

- The box was switched off while a reply loaded, which took the cursor away, so each answer needed a click on the box
  before typing. It now stays active (the next message can be typed while waiting; sending waits for the reply), and
  the cursor goes back to it after a starter or follow-up button.

## 13 Oct 2026 — AI Assistant: CV points and interview practice

- The Career Counsellor now helps with the two things the IR's Sprint 4 promised and it didn't cover: "resume tips"
  and "interview preparation". Three starter buttons under its greeting: Which roles suit me? / Turn my projects into
  CV points / Practise interview questions with me.
- CV points are written only from the student's own profile, read from the database (programme, projects with their
  skills, certifications, awards, modules graded A or A-): action verb + what they did + result (Yale Office of Career
  Strategy); a number is never invented ("[number?]" asks for the real one); aimed at the target job or goal; says
  which missing skills not to claim yet.
- Interview practice asks one question at a time (a skill they have, a skill they miss, a "tell me about a time"
  question their projects can answer), then gives one good point and one to improve, checking the STAR order for
  behavioural answers (National Careers Service). Test: `tests/test_counsellor_cv.py`.

## 13 Oct 2026 — Dashboard: compare careers in the goal picker

- The goal drop-down is now a list of every career (job category), best fit first, each with a bar and how many of its
  top skills the student has ("8 of 10"); the current goal is marked. Students with a goal see it too (it was only
  shown before a goal was set), so they can check whether another career fits them better before switching.
- Replaces the planned separate market page (decided 13 Oct: a page used once, mostly repeating the goal card). The
  numbers come from the live jobs, the same ones the goal card counts. `GET /recommend/fit`, asked for only when the
  list is opened, so the Dashboard is no slower. Test: `tests/test_career_fit.py`.
- Phone fix: "Still to learn" rows with "+N more jobs you'd fit" overlapped the skill name on narrow screens; the line
  now goes under the skill.

## 13 Oct 2026 — Fixes from the 13 Oct audit

- Students can delete their account (Account settings → Security → Delete account…): the password is asked again,
  then their profile, grades, projects, certificates, awards, applications, invitations, codes and AI Assistant chats
  are deleted (table by table, not relying on cascade rules older databases may lack). If chat history can't be
  reached, nothing is deleted. Employers and admins ask the career office. `POST /auth/me/delete`; 3 tests.
- README brought up to date: employer and admin are built (were "planned"), MongoDB, the relationship model and the
  PDF library in the stack, every router and page in the folder map, new `.env` settings, a Known limitations list.
- Job Matches and the Dashboard's top matches say what a count is out of: "6/10 required", or "listed" / "preferred"
  for an ad that marks no skill as required (Job Detail already said so).
- Module grades: only the pass grades the page offers (A to C) are accepted; any number from 0 to 4 was, so a fail
  sent straight to the API would have counted that module's skills. Test: `tests/test_grades.py`.
- Pages load on first use (React lazy): the first file went from 759 kB to 267 kB, and the size warning is gone.
- Websites allowed to call the API come from `CORS_ORIGINS` in `.env` (default <http://localhost:5173>), so a demo on
  another address works without changing code.

## 13 Oct 2026 — Dashboard: what one skill would open up (small what-if)

- The goal card's "Still to learn" now says what each skill would do for the student: "+N more jobs you'd fit" =
  goal jobs where that ONE skill takes them to half or more of the required skills (the same line as employers'
  "Graduates who fit"). "What opens up" lists those jobs with their count before -> after ("1 -> 2 of 4 required
  skills"), what was checked and its limits. A skill that opens no new job keeps the old "asked by N%" text.
- Exact, not an estimate: the same skill check and scoring as Job Matches, with the skill added as one more profile
  skill; one batched model call. Jobs already a fit are not counted. Nothing in the profile changes.
- `FIT_MIN` (half or more) moved to `app/services/job_requirements.py`, shared by the employer dashboard and this.
- Research: references.md "What-if simulator" (counterfactual explanations; Google PAIR on saying what data was used;
  plain words instead of "within reach"). Test: `tests/test_whatif.py`.

## 13 Oct 2026 — Learning plan PDF: no more black squares

- The 3 blocked links (Linux Journey, Kaggle, Tableau) opened by hand on 13 Oct: marked in `checked_by_hand`; Linux
  Journey's address updated to where it moved (labex.io/linuxjourney). All 49 resources can now be shown.
- Her first real PDF showed "data■heavy", "step■by■step": the AI writes non-breaking hyphens and thin spaces, which
  the PDF's built-in font can't draw. They (and ≥, ≤, →) are swapped for plain characters before printing. Test added.

## 13 Oct 2026 — AI Assistant asks for the hours a week in the chat

- The "Hours a week 3 5 10" buttons above the chat are gone (her review: unclear). Before the first plan in a chat the
  assistant asks "how many hours a week can you spend learning this?" with 3 / 5 / 10 / 15+ hours as buttons (or a
  typed number), then plans for the answer. "I don't know what to learn" isn't asked; each new chat asks again.
- Skill ranking for the learning resources lists ties by name, so the file is the same on every computer.
- From the 13 Oct audit: the "Add it to SkillMap" step must be the plan's LAST row (a "My Profile" mention in an
  earlier step no longer counts); the PDF note says links were checked to open, not reviewed in full, and that
  Coursera / YouTube links are searches; command blocks are printed in the PDF. Tests: a 24-step plan with long
  links prints on several pages; the last-row rule.

## 13 Oct 2026 — AI Assistant: learning plans to follow, check and print

- Skill Development answers a "learn X" request as one plan: why it matters for the job (with the ad's words), 2-4
  resources, a table of 3-5 steps with the time each takes (fitted to the student's hours a week: 3, 5 or 10, picked
  above the chat) and "Done when" (something they can show), and a portfolio project. The last step is always "Add
  it to SkillMap" (the project on My Profile, so the skill counts); the backend adds it if the reply leaves it out.
- Links: only from `data/learning_resources.json` (34 skills most asked for in 213 live ads; official docs and
  well-known free courses), and only once `scripts/tools/check_learning_links.py` has opened them. Any other link in a
  reply, in either mode, is removed and its words kept.
- Every skill can have links: a skill with no checked resource gets Coursera and YouTube search links (built by
  SkillMap, so they always open; the plan says they are search results).
- The link check also catches "soft 404s" (a page that opens but says "Page not found"), saves each page's title, and
  lists links whose title doesn't mention the skill under "Check by hand". It writes the results into the JSON
  file itself.
- Where the list comes from is now reproducible: `data/learning_resources_curated.csv` (the resources, editable in
  Excel) + `scripts/pipeline/build_learning_resources.py` (ranks the skills real ads ask for, writes
  `docs/evidence/learning_resources_skill_counts.csv` and the JSON). Explained in `backend/data/README.md`.
- A chat no longer fails when the PDF library isn't installed yet (only the PDF download needs it).
- Link check, after her first run (46 of 49 ok): sites that stop robots ("Just a moment...", reCAPTCHA, "Access
  Denied": Linux Journey, Kaggle, Tableau) are now "blocked", not failed; open them and put the date in the CSV's
  `checked_by_hand` column. The scikit-learn tutorial page is gone (404): replaced by its Getting Started page.
- "I don't know what to learn": the assistant suggests 2-3 of the skills most often missing in the student's matches
  and asks which one to plan.
- "Download plan (PDF)" on every plan message: A4, black and white, with who it is for, the goal, the job, the skills
  they have and miss, the plan with a Done box per step, and a note that the AI wrote it (`POST /chatbot/plan-pdf`).
- Follow-up suggestions above the chat box after a plan (explain step 1, another project, a shorter plan); they go
  once one is used.
- New: `app/services/learning_resources.py`, `app/services/plan_pdf.py`, `tests/test_learning_plan.py` (5 tests);
  requirements: reportlab, pillow.

## 13 Oct 2026 — One-form Post a job; the same loading bars on every page

- Post a job and Edit job are one form, top to bottom (her review: the two columns felt crowded). "Read the skills"
  adds the skills under the description; Cancel and Publish (or Save changes) are at the end. The page scrolls down to
  the skills after the first read.
- Loading: admin (Dashboard, Users, Academic structure, history), employer (Dashboard, My jobs, Applicants, applicant
  profile) and student (My applications, Job Detail) pages now show grey bars in the page's shape, like the student
  Dashboard and My Profile (9 Oct, NN/g "Skeleton Screens 101"), instead of "Loading…" text or a spinner.
- ⋯ menu: Reopen job is green text (Close job is red).
- A long ad pasted into the description is no longer cut off at 12,000 characters without a word: it pastes whole,
  the counter turns red and the employer is asked to shorten it.
- ⋯ menu: the first item no longer looks greyed out when the menu is opened with the mouse (the grey band now
  shows only when moving through the menu with the keyboard).
- Admin Users ⋯ menu: Approve and Reactivate account are green text (Deactivate stays red), like Reopen job.

## 13 Oct 2026 — Employer: edit a posted job

- (this commit) Her design after research (references.md "Editing a published job"): My jobs rows have View
  applicants and a ⋯ menu (Edit job, Close job / Reopen job; Indeed puts a menu beside each job). Edit job opens the
  Post a job page filled in. Title, location and category are locked once posted (AJobThing locks the title; some
  boards lock title, location and industry), with a line saying to close the job and post a new one to change them.
  Description, salary and skills can change; changing the ad means reading the skills again (the same rule as
  posting). The posted date stays; applicants stay attached and their match is worked out from the saved skills.
  Job Matches rebuilds the job from the new skills straight away.
- API: GET /employer/jobs/{id}/edit, PUT /employer/jobs/{id} (title, location, category ignored). 3 new tests
  (37 in all): locked fields kept, an applicant's match follows the new skills, rules as for posting, owner only.
- The ⋯ menu's items stacked side by side inside a table cell that doesn't wrap; they now always stack.

## 12 Oct 2026 — Tests work with a database user that may not create databases

- (this commit) Her second run: her app's user (fyp_user) has no CREATEDB right. The tests now empty an existing
  `skillmap_test` by recreating its `public` schema (no special right needed) and only create the database when it
  is missing; if they can't, they say the one line to run as postgres. Checked with a user like hers: clear message
  first, then 34 passed twice in a row after `CREATE DATABASE skillmap_test OWNER ...`.

## 12 Oct 2026 — Tests use backend/.env's database login by default

- (this commit) Her first run on Windows failed at the database password (the README asked her to type it into a
  command). The tests now take the server, user and password from `DATABASE_URL` in `backend/.env` and use a
  separate `skillmap_test` database (made for the run; her own database is untouched); `TEST_DATABASE_URL` still
  overrides it. So the whole run is `python -m pytest`.

## 12 Oct 2026 — Post a job: no stale skills after a failed re-read; Reopen grey until hovered

- (this commit) From a second audit: when the employer changed the ad and SkillMap's skill reader was down (503),
  the skills read from the EARLIER ad stayed and could be published with the new one. Now they are dropped and only
  the skills the employer typed stay, so the employer adds the rest by hand (checked in the browser: old-ad Python /
  SQL gone, typed Kotlin kept, publish still possible).
- My jobs: Reopen is grey like Close job and turns green on hover (her question: the same rule for both; View
  applicants stays the blue main action). The code comment moved out of the button tag (it built fine, but reads
  better there).

## 12 Oct 2026 — Regression test suite (backend/tests) and a checked fresh install

- (this commit) The audit's main point: no repeatable tests in the repository. `backend/tests/` (pytest, 34 tests)
  runs the real API on a throwaway database that is made again on every run: a brand-new install (start-up on an
  empty database, the data migrations, every migration run twice without changing data, unique rules present),
  sign-up and sign-in (company name for employers, no admin sign-up, duplicate email, wrong password, a
  deactivated account's old token), role checks, admin decisions with history, applying (once, four at the same
  time, closed / gone / live jobs), progress (Viewed only when the profile is opened, shortlist → back → again,
  reject then correct, Undo from history, the 14- and 30-day notes), closing a job with waiting applicants,
  invitations (once only, hidden or applied students, closed jobs, the email never shown before applying,
  deactivated students), and cross-employer / cross-student access by changing ids. Checked that the tests catch
  real faults: putting back the Undo bug and the missing "gone" check makes two of them fail.
- README: how to run the tests; a new install also needs three data migrations (programmes, modules, intakes),
  module skill extraction and an admin account (it said a new database needs no migrations); the two 11 Oct
  migrations added to the table. `pytest` added to requirements.txt.
- My jobs (her review): View applicants is blue, Reopen green, and Close job turns red on hover.

## 12 Oct 2026 — Fixes from an outside audit of the application flow

- (this commit) Checked each point of the audit against the code, then fixed what was real:
  - Undo set whatever status the request asked for; it now restores the status before the undone change from the
    history (found by the new edge-case tests).
  - Two applications or invitations sent at once returned a server error; now "You already applied" / "already
    invited" (409). The unique constraints stay.
  - Applying uses the same "current job" rule as Job Matches (gone, closed or hidden).
  - "Viewed" is recorded on the first opening of the profile even if a status was set from the list first.
  - Admin Users reloads the current filter after approve / reject / deactivate / reactivate (an approved employer
    used to stay under Waiting) and says what happened.
  - Written down, not changed: one invitation per job per student (after "Not interested" the employer can't ask
    again), and any status can follow any other so mistakes can be put right (Accepted / Rejected ask first).
  - 25 new edge-case API checks (simultaneous applies, status before opening, shortlist → back → again, reject then
    correct, closing twice, reopening, gone job, cross-employer access, deactivated student).

## 12 Oct 2026 — Her review of the application flow: layout fixes

- (this commit) My applications uses the full page width. Job Detail: no extra sentence under a "Not selected"
  (a rejected application opens on Skill Gap Analysis instead); "All your applications →" sits under the progress
  steps instead of under the status pill; a step passed over shows "—" instead of "Shortlisted: skipped". My jobs:
  every column left-aligned and the actions are buttons. Post a job: the description box takes the height left, so
  the whole form fits the screen (checked at 1440×900 and 1536×730).

## 12 Oct 2026 — Application flow: progress for students, invitations, clearer employer actions

- (this commit) Her review of the employer flow, then a walk through the whole application flow for both roles
  (research: references.md "Application progress, waiting time, status feedback, invitations").
  - **Student progress:** every SkillMap application shows Applied → Viewed → Shortlisted → Decision with dates.
    "Viewed" is recorded the first time the employer opens the profile (LinkedIn's "Application viewed"). After 14 days
    with no change: "Keep applying to other jobs while you wait"; after 30: treat it as unlikely (MyCareersFuture: follow
    up after 1-2 weeks, move on after about a month). "Kayu usually views applications within N days" once the employer
    has viewed 3. Not selected links to the job's skill gap.
  - **My applications:** one column, newest update first. **Job Detail:** the same steps; the outcome pill replaces the
    green "Applied" (it stayed green after a rejection). **Job Matches:** "You applied · status" and "Invited to apply"
    tags; the "Posted on SkillMap" pill no longer has its bottom cut off.
  - **Invite to apply** (her supervisor's point): an employer invites a visible graduate who fits an open job (at
    least half its required skills: TalentWorks found matching 50% of listed skills is as likely to get an interview).
    The student sees it on the Dashboard and My applications (badge on the sidebar) and can apply or say "Not
    interested" (the employer isn't told). In-app only, one per job per student; the email stays private until they apply.
  - **Status changes:** Rejected and Accepted ask first and say what the student will see; Shortlisted and back to
    Applied change at once with an Undo toast (Undo removes the change from the student's progress).
  - **Employer dashboard:** "Needs your attention" (applications to review with "not opened", applicants waiting 14+
    days, week-old jobs with no applicants and how many graduates fit them, the employer's usual time to view);
    Recent activity; Invite in Graduates who fit; columns no longer run off the screen at 1440px.
  - **Applicants:** not-opened applications bold with "Not opened" (like an unread email), "Invited" tag; the
    profile links to the next application still to review.
  - **Closing a job** with applicants still waiting asks whether to tell them "Not selected" or only close it.
  - **After publishing:** "N visible graduates already fit it: invite them from your Dashboard".
  - **Layout:** employer page headers match the other pages (eyebrow, title, one line; Post a job only in the
    sidebar); headers stay put and only the content scrolls; My jobs says "N to review" instead of "1 · 1 new";
    the collapsed sidebar shows a dot beside the icon instead of a number on top of it.
  - New tables application_events and job_invitations (created at start-up; no migration to run).

## 12 Oct 2026 — Employer dashboard (layout E), My jobs table fix, "new" badge

- (this commit) Her pick E after mock-ups A–E (research: references.md "Employer dashboard layout"). An approved
  employer's home is now a **Dashboard**; **My jobs** moved to its own sidebar item (/employer/jobs).
  - **Applications to review:** every application still at "Applied", across all their jobs, newest first, with the
    match ("2 of 2 required") and Review. Empty: "All caught up" or "No applications yet".
  - **Your open jobs:** each with a stacked bar (applied / shortlisted / accepted / rejected). Shows 3, then scrolls,
    with "See all N in My jobs".
  - **Graduates who fit your jobs:** students with "Visible to employers" on who haven't applied to that job and have
    at least half its required skills; best match first, top 10. Their profile opens without the email or status menu
    ("They haven't applied, so their email isn't shared"); a hidden student or another employer's job gets 404.
  - The page fills the screen and each card scrolls on its own (her rule); below laptop width the cards stack.
  - Sidebar: **My jobs** shows a badge with the number of new applications; it updates when a status changes.
  - My jobs table: fixed column widths so the gaps between columns are even.
  - Student profile: the "Visible to employers" hints now say what it does and doesn't do (applying still shares the
    profile and email with that employer).

## 12 Oct 2026 — Register: company name for employers

- (this commit) Her test: the Register page had no company field, so an employer reached Admin with no company to
  check (the API accepted `company_name` since 7 Oct, but nothing sent it). Choosing Employer now shows a required
  "Company name" field with a note that the career office approves it first; the API refuses an employer sign-up
  without one ("Add your company name.").

## 11 Oct 2026 — Employer flow, batch 2: Apply on SkillMap, My applications, applicants (3A), applicant profile

- (this commit) Following the 9 Oct mock-ups (boards 3A, 4, 5 and 6):
  - **Student, Job Detail:** a job posted on SkillMap has **Apply with my SkillMap profile** (the employer sees
    the profile and the match for this job); afterwards "Applied · date" with the status. Live jobs keep "Apply on
    LinkedIn / Hiredly ↗". A closed post says so. Applying needs a profile with skills.
  - **Student, My applications** (new sidebar item): every application with the match ("3 of 3 required"), date,
    status and when it last changed; tabs by status; "Job closed" tag. The employer's "Rejected" reads "Not selected".
  - **Employer, My jobs:** Applicants column ("2 · 2 new") and **View applicants**.
  - **Employer, applicants list (her pick 3A):** best match first, required skills each has ("3 of 3", "missing
    Git"), applied date, a status menu per row (Applied / Shortlisted / Accepted / Rejected), tabs with counts.
  - **Employer, one applicant:** "For this job: X of Y required skills" with where each comes from (module,
    project, certificate; self-declared marked), what is missing, then projects, strongest modules (grades only if
    the student allows it), certificates and awards, contact links; the status can be changed here too.
- Backend: `applications` table (`app/models/application.py`, one per student per job), `app/routers/applications.py`
  (student: apply, mine, status for one job), employer endpoints for applicants, status and one applicant (only
  for their own posts; another employer gets 404). The skill gap was split into `skill_gap_for(student, job, db)`
  so the employer sees exactly the match the student sees; Job Detail now knows when a SkillMap post is closed.
- **Run once:** `python migrations/migrate_applications.py`.

## 11 Oct 2026 — E1b checker stop gate: not adopted (two runs)

- (this commit) The skill checker (Cohere Command A Plus) on the 30 development ads, two full runs with the same
  prompt: F1 +0.008 (95% CI -0.011 to +0.030) and +0.023 (+0.004 to +0.041); precision up (+0.041 / +0.055),
  recall down (-0.042 / -0.029). Both are below the pre-registered gate (F1 +0.03), so the checker is not adopted
  and no new ads are labelled. The two runs dropped different skills (run 1 dropped React, Node.js, TypeScript;
  run 2 kept them and dropped Kotlin), so its decisions are not stable either. Run 2's files are in
  `docs/evidence/job_skill_extraction/`, run 1's in `checker_run1/`.

## 11 Oct 2026 — Employer flow, batch 1: approval screen, My jobs, Post a job

- (this commit) Registration with a company and Admin approval existed (7 Oct), but an employer who signed in saw
  the student dashboard. Following the 9 Oct mock-ups (boards 1 and 2):
  - **Not approved yet / rejected:** the home page says where they stand; nothing else is reachable.
  - **My jobs** (`/dashboard` for employers): their posts in Open / Closed tabs, skills per post, Close job / Reopen.
  - **Post a job** (`/employer/post`): the ad on the left; "Read the skills" runs the same extractor and quote check
    as live jobs and fills Required / Nice to have / Taught on the job on the right. The employer removes and adds
    chips (hover shows the ad's words for each), then publishes. Editing the ad asks for the skills to be read
    again; typed skills stay. If the AI is down they can add the skills themselves.
- Backend: new `app/routers/employer.py` (approved employers only; 403 says "pending" / "rejected"). A post is
  source `employer`: shown in Job Matches like a live job, never expiring by age, until closed. A skill the employer
  typed is saved as `added by employer` with no quote; a quote is kept only if it is in the published ad.
- Job Matches, category chips, locations and the career goal now use one rule for "current" jobs (live or posted
  on SkillMap, not gone, not closed, not hidden by Admin); closed and hidden jobs leave Job Matches at once.
  Cards and Job Detail mark these jobs "Posted on SkillMap".
- **Run once:** `python migrations/migrate_employer_jobs.py` (adds `jobs.closed_at`; the API refuses to start
  until it is run).
- Applying, My applications and the applicants list come in batch 2.

## 11 Oct 2026 — Skill checker waits and retries on a server error too

- (this commit) Her run stopped at ad 5 on a Cohere 500 ("internal server error, reported to our developers"), a
  passing fault on their side. A 5xx is now handled like a rate limit: wait 20 / 40 / 60 s and try again; other
  errors (wrong key, bad request) still stop at once.

## 11 Oct 2026 — Skill checker: answers list only drops and renames

- (this commit) Her first Cohere run stopped at ad 8 with cut-off JSON: listing a decision and reason for every
  skill (up to 64 in one ad) ran past the output limit. The checker now lists only the skills to drop or rename
  (reason at most 8 words); a skill left out is kept, as before. Output limit 8,000 tokens; one retry if an answer
  is still not valid JSON. The 7 ads checked with the old prompt are run again so all 30 use the same prompt.

## 11 Oct 2026 — Skill checker runs on Cohere Command A Plus

- (this commit) Mistral's free API answered 429 (rate limit) on the very first call, even after 2 minutes of
  waiting, and her Groq key has no Llama. Free options researched (references.md "Which model can be the checker?"):
  Cohere's trial key (20 chat calls a minute, 1,000 a month; ~60 needed) gives a model from another company and
  family: `command-a-plus-05-2026` (COHERE_API_KEY in backend/.env). Not a labeller and not the extractor's family.
  Options kept: `CHECKER_PROVIDER=groq` (gpt-oss-20b, same family as the extractor) or `mistral`. All three wait and
  retry on a per-minute limit; `check` prints which model it uses.

## 11 Oct 2026 — Skill checker: a second model reviews the extracted job skills (stop gate on the 30 development ads)

- (this commit) Her idea after the E1b result (precision 0.61): model 1 (gpt-oss) extracts, model 2 checks. New
  `app/services/skill_checker.py`: Mistral Medium through Mistral's own free API (Large is not in the free tier;
  waits and retries on its per-minute limit) (MISTRAL_API_KEY in backend/.env;
  Groq's Llama is not open to her free account) — not the extractor's family, not a labeller — reads the ad and the
  extracted skills with their quotes and answers keep / drop (with a reason) / rename (split "PP/QM" -> "SAP PP",
  "SAP QM", or name it as the ad does). Code checks every rename (each new name must share a word with the ad's
  quote, otherwise the original stays); no answer = keep; told to keep when unsure. Research: a model correcting
  itself without outside feedback often does not improve (Huang et al., ICLR 2024); outside feedback helps (CRITIC,
  Gou et al., ICLR 2024).
- E1 script: `check` (resumes after a daily limit) and `score --checked` (`scores_checked.txt`, `per_ad_checked.csv`,
  `errors_checked.csv`, `checker_log.csv` with whether each dropped skill was in the answer key, and the change in
  P / R / F1 with a paired bootstrap). Not used by the app yet.
- Rules fixed before any new ads exist: stop if F1 rises by less than 0.03 on these 30 development ads; otherwise
  test on 30 new ads and keep the checker only if F1 is higher and recall drops by no more than 0.03.

## 11 Oct 2026 — Answer key: "IMU" and "IMUs" are the same skill

- (this commit) Her first score listed "IMU" as extra and "IMUs" as missed in the same ad: the plural rule skipped
  words ending "-us" / "-is" (status, analysis), so an acronym's plural ("IMUs", "APIs", "GPUs") never matched the
  acronym. Fixes the code to do what the 10 Oct rule already said (plurals are one skill); the rule itself is unchanged.

## 10 Oct 2026 — Spot-check: "unsure" allowed, ad sentence shown

- (this commit) Her worry: she can't always judge a skill outside her field. Each spot-check row is now answered from
  the ad text only (correct = the ad names it and it is a technical skill by the guide; wrong = it doesn't, or it is a
  task / soft skill / company product); `unsure` is accepted, left out of the rate and counted in scores.txt.
- `merge` adds two columns to `spot_check.csv` so she doesn't have to search the ad: `in_ad` (found / words found /
  partly / not found) and `where_in_ad` (the ad sentence that names the skill; plain text search, no AI). Her answers
  are kept when `merge` runs again.

## 10 Oct 2026 — Answer key: majority vote of three labellers; same skill under different names counted once

- (this commit) Her first merge left 283 skills to decide, many only wording ("Amazon S3" / "AWS S3" / "S3",
  "Predictive modelling" / "modeling", "ERP" / "ERP systems"), so one skill could be decided two or three times and
  three labellers who agreed were counted as three single votes. Names are now grouped as one skill when the app's
  canonical key matches or they are equal after safe rules (British/American spelling, a leading AWS / Amazon /
  Microsoft / MS, a trailing generic word such as systems / platforms / methodology / OS, plurals). The same grouping
  is used when scoring, so the extractor is not marked wrong for writing "AWS S3" where the key says "Amazon S3".
  Looser matches (one name's words inside another's, e.g. "Segmentation" / "Image segmentation") are never merged
  automatically: `disagreements.csv` shows them in a new `similar_in_answer_key` column so she can drop repeats fast.
  Decided before any result was seen.
- Still 252 single-labeller skills after that (real scope differences, e.g. Gemini listing tasks the guide leaves
  out), too many to decide by hand. Answer key = majority vote (at least 2 of 3), as with several non-expert annotators
  (Snow et al., EMNLP 2008): `merge` writes it at once, single-labeller skills stay out, keeping one in
  `disagreements.csv` is optional. Her spot-check of 5 ads measures what the majority vote gets wrong or misses.

## 10 Oct 2026 — Answer key from three labellers + the author's spot-check

- (this commit) Her choice ("1+2"), made before any result: Gemini added as a third labeller (`gemini` step,
  `answer_key_gemini.json`); a skill listed by at least 2 of Claude, Qwen and Gemini goes in the answer key, one listed
  by only one comes to her (`disagreements.csv`). Spot-check from the 9 Oct plan, missing from the first version: she
  checks every agreed skill in 5 ads (seed 2, `spot_check.csv`: correct / wrong, plus rows for skills all three
  missed); `score` reports it as the answer key's own error rate. The extractor (gpt-oss) is still never a labeller.

## 10 Oct 2026 — Evaluation files renamed: "answer key" instead of "gold"

- (this commit) Her request: `gold_claude.json`, `gold_qwen.json`, `gold.json` → `answer_key_claude.json`,
  `answer_key_qwen.json`, `answer_key.json`; per_ad.csv column `answer_key`; errors.csv says "missed (in answer key)" /
  "extra (not in answer key)". Plain wording for the report (same meaning as "gold standard").

## 10 Oct 2026 — Job skill extraction evaluation script (E1)

- (this commit) `scripts/evaluation/evaluate_job_skill_extraction.py` (plan agreed 9 Oct, fixed before results): 30 live ads stratified
  by ICT subcategory (seed 1, full ad text); answer key = technical skills listed by both Claude and Qwen (the
  extractor gpt-oss never grades itself), the rest decided by the author in `disagreements.csv`; compared with the
  stored hard skills by the app's canonical key; precision / recall / F1 with a 95% bootstrap interval over ads;
  every extra and missed skill listed for the error analysis. Steps: sample → (Claude labels) → qwen → merge → score.
  Results go to `docs/evidence/job_skill_extraction/`; `ads.json` / `ads.md` hold full ad text, so they stay out of git like the JSearch cache.

## 10 Oct 2026 — GitHub import: clearer "not ready" cards, character counter; switch hints follow the setting

- (this commit) Her test: a card whose description she changed said "Find the skills again" but it wasn't a button,
  so she couldn't tell how to make it ready. Now: leaving the description box finds the skills by itself; until then
  the card says "Skills not updated" with a "Find skills" button. The counter under a description shows the box's
  maximum ("12 / 3000"); the 20-character minimum is said in words while the text is shorter.
- Links & visibility: each switch has a short fixed label ("Visible to employers", "Show grades") and the text under it
  states what is true now ("Your profile is hidden. Employers cannot find or view it." / "Employers can find your
  profile…"), the way PatternFly and Sainsbury's design systems and Handshake's settings word it (references.md).

## 10 Oct 2026 — Projects: find skills before saving, GitHub import checked before adding, cards

- (this commit) Her review of My Profile > Projects (researched: references.md "Projects tab and GitHub import").
- Projects work like certificates and admin modules: the pop-up has a "Find skills" step (new
  `POST /profile/projects/suggest`: her words read by the AI if there is at least a sentence, plus the repo's main
  languages; nothing saved), she checks the chips (× removes, typing adds one as "Added by you"), then "Add project" /
  "Save" sends them (`skills` on POST/PUT /profile/projects; evidence that no longer holds is kept as "Added by you").
  Changing the name, description or link after finding asks to find them again; skills she typed stay. Before, skills
  were found silently on save, and on edit only when the text changed, so it looked random.
- When Find skills can't run yet, the form says why ("Describe what you built in at least one sentence.", "11 / 20
  characters"; a length check only: the skill a project needs can come from the repo's code or be typed); the
  admin new-module form now says what is missing too (her test with "g" / "vb" gave a greyed-out button and no reason).
- Import from GitHub: pick repos, then one "Check your N projects" page. Each picked repo gets its GitHub description,
  or the first paragraph of its README (new `GET /profile/github/readme`; template text such as "bootstrapped with
  Create React App" is skipped; a paragraph ending in ":" keeps the list after it), and its skills, all at once. Cards say Ready / Needs a description; "Add N projects"
  adds the ready ones with the skills she checked. The long yellow "no description on GitHub, so add one (✎)…" note
  is gone.
- Projects, Certificates and Awards: each item is a card in one column (her pick over two columns); ✎ and ✕ are always
  shown (were hover-only), hovering tints the card blue. The "Self-declared" pill left these three tabs (Job Detail
  still labels where a matched skill came from).

## 10 Oct 2026 — Module lists per intake

- (this commit) Her design (researched: references.md "Module lists per intake"): a student follows the module list of
  the intake they joined; a new intake starts as a copy of the latest intake's list ("rollover") and only what is new
  is changed; changing one intake never changes another, so a student's list can't change after they start.
- New table `intake_modules`; `intakes.other_codes` (APU gives each year its own code, e.g. APU1F2409CS(DA) →
  APU3F2605CS(DA), so the group's later codes can be listed). `migrations/migrate_intake_modules.py` adds both, gives
  every programme without intakes demo intakes for March / July / September 2023–2025, and copies each programme's
  list into its intakes. The API refuses to start until it has run.
- Admin > Academics: an Intake picker next to the programme (latest picked by default); the Modules tab shows that
  intake's list, says which intake and what it is compared with; modules are marked "New in this intake" or with
  their changed type; modules the intake before had are listed crossed out with "Put back". "+ Add module" opens a
  catalogue search (a module keeps its description and skills; added at its catalogue year and type unless changed), with
  "Create a new module" for one that isn't there. Remove takes a module out of this intake only (refused if a student
  of this intake has a grade for it). Intakes tab: add an intake with its later codes and "Copy of \<latest\>"
  preselected; each intake shows its module count, "Latest", and how many changes it has against the one before;
  "Edit list" opens it; only the table scrolls. A module's description, skills and review stay one per module everywhere.
- New module (her flow, like a student's certificate): fill in the details, "Find skills" (new
  `POST /admin/modules/suggest`, saves nothing), remove or type skills, then "Add module": it is saved with the checked
  skills and starts "Reviewed". If the description changes after finding, the skills must be found again (typed ones
  stay).
- Students: modules come from their intake's list. A student whose programme has intakes must pick one (sent to the
  setup step until they do: `needs_study` on /auth/me); the intake drop-down shows the code, the group's later codes
  and the start month, with a short hint ("As on your timetable, e.g. APU3F2605CS(DA)").

## 10 Oct 2026 — Admin module panel: less crowded, clear-search button

- (this commit) Her review of Admin > Academics: the action bar ("Find skills again" / "Mark as reviewed") now stays
  at the bottom of the panel while the rest scrolls; sections spaced further apart; the long "Also taught in 13 other
  programmes: …" box folded into one line, "Shared by 14 programmes ▾", which opens the programme codes on request;
  description box 3 rows. Skills note now says what the list is for, "Every student who completes this module gets
  these skills", instead of a count of students (the admin sets one list per module; students never set module
  skills, so the same module gives everyone the same skills). Search box has an ✕ to clear it (Esc still works).
  Long module names in the list wrap to two lines instead of being cut. Year headers in the list: light grey band
  "Year 1 · 16 modules" instead of the dark "YEAR 1" band (her pick A of two drawn on the real page). The details
  panel is as tall as the module list, with a line under the module name and details (justified skill pills were
  tried and dropped: she preferred them left-aligned).

## 10 Oct 2026 — Four oddly worded module skills renamed

- (this commit) From her refresh run: `scripts/tools/rename_module_skills.py` renames "Permission rule setting" →
  "Security testing authorisation" and "Scope definition" → "Project scoping" (Investigations in Cyber Security, Game
  Development), and "Investigation reporting" → "Technical report writing" (FinTech, same as the other modules).
  Stored as admin-added (same as doing it by hand in Admin), so "Find skills again" keeps them; if the new name is
  already listed, the old one is just removed. Running it twice changes nothing.

## 10 Oct 2026 — Investigations modules described as the FYP investigation phase; VR/AR names

- (this commit) Her review: the 15 investigations descriptions were one sentence with the subject swapped (so all gave
  the same skills), and an Investigations module is really the investigation phase of the final year project, whose
  output is the Investigation Report (IR). The 16 investigations descriptions (now incl. SE's) describe that phase:
  define the problem, review literature and similar systems, gather requirements from target users, choose a method
  and plan the project, plus what differs by field (e.g. Digital Forensics: legal rules on evidence; Data Analytics:
  data sources and permission; AI: data set, evaluation measures, bias; Cyber Security: scope and permission for
  testing; Game Development: player survey, prototype scope).
- "VRAR" written "VR/AR" in three module names, her call, as in the brochure's programme title (Introduction to VR/AR
  and Metaverse, VR/AR Design Principles, VR/AR Design Project).
- `refresh_module_descriptions.py` also copies changed names (no AI call, review kept); its list now includes
  SE-L3-003, MM-L2-009 and MM-L3-007. **Run, from `backend/`: `python scripts/pipeline/refresh_module_descriptions.py`**
  (renames 3, refreshes 16 with Groq; modules already Reviewed are skipped and listed).

## 10 Oct 2026 — Clearer descriptions for project, investigations and four intro modules

- (this commit) Her extraction run (158 modules, 818 skills) showed padded skills caused by the descriptions' wording:
  every project module gave "\<X\> solution design / development / evaluation", every investigations module
  "Literature review; Critical analysis; Research proposal writing" plus a vague "\<X\> investigation", and four intro
  modules gave "awareness"-type skills (Threat and attack awareness, team role awareness, metaverse applications
  awareness, decision support understanding). 34 descriptions in `data/modules.json` rewritten to name concrete
  content (e.g. Cyber Security project: threat modelling, building a security tool, penetration testing; Data
  Analytics project: data cleaning, predictive models, dashboard). The 40 SE modules are unchanged (A11 evidence).
- New `scripts/pipeline/refresh_module_descriptions.py`: copies the new text into the database for those 34 modules
  only (or `--codes`), finds the skills again with the same prompt, keeps skills an admin added, and skips modules
  already marked Reviewed. `--dry-run` lists old skills and new text. Resumable; a second run changes nothing.
  **Run, from `backend/`: `python scripts/pipeline/refresh_module_descriptions.py`** (34 Groq calls).

## 10 Oct 2026 — All 17 computing programmes

- (this commit) Her request: add every programme in APU's July 2026 Computing brochure, not only Software Engineering.
  `data/programmes.json` holds the 17 programmes (7 IT, SE, 4 CS, 2 Cyber Security, 2 Interactive Media, Game
  Development) with each module's year and kind; `data/modules.json` grows from 40 to 198 modules (158 new, with
  representative descriptions; see `data/README.md` for how names were joined and codes chosen). 620 programme links.
- `programme_modules.kind`: a module's type now belongs to the programme (Mathematical Concepts for Computing is common
  in IT, specialised in SE). `migrations/migrate_all_programmes.py` adds the column, the modules and the programmes;
  running it twice changes nothing; links an admin made are kept.
- Students: `GET /modules/` now needs sign-in and returns the student's own programme's modules, with that
  programme's year and type, in brochure order (whole catalogue before setup, and for other roles).
- Admin > Academic structure: a programme picker (with each programme's "to review" count); year and type show and
  are edited per programme; a shared module says which other programmes teach it (its description, skills and review
  apply to all). Removing takes a module out of the picked programme only; it is deleted when no programme teaches
  it any more. Intakes are added to the picked programme. The dashboard's "Review" link opens the first programme
  with modules to review.
- `scripts/pipeline/extract_module_skills.py` rewritten: finds skills only for modules that have none (same prompt
  and label as Admin "Find skills again"); it no longer re-creates modules from the JSON, which would have deleted
  their programme links. `reextract_module_skills.py` now skips modules an admin reviewed or added skills to.
  **Run, from `backend/`: `python migrations/migrate_all_programmes.py`, then
  `python scripts/pipeline/extract_module_skills.py`** (158 Groq calls; resumable if the daily limit stops it).

## 9 Oct 2026 — Skills-employers-want list: whole names, aligned bars

- (this commit) Her review of ab69b13: names were cut at 9rem. The list is now a table: the name column is as wide as
  the longest name in the list, so every name shows in full and every bar starts at the same point with the same
  length. A name longer than 16rem (9rem on a phone) wraps to a second line instead of squeezing the bars; a bar is
  never shorter than 4rem. Measured with short, long and very long names at 1440px and 390px: one start point, one
  length, nothing cut.

## 9 Oct 2026 — Skills-employers-want bars fill the row

- (this commit) Her review: in "Your skills employers want most" a short bar at the far right left a wide gap after
  the skill name. Each row is now name | bar across the middle | %, so the bars are long enough to compare. The bar
  stays out of 100% of the jobs (a short bar is the honest reading).

## 9 Oct 2026 — Skill-name merges after the re-extraction: 79 added, 6 refused

- (this commit) Results of review_skill_merges.py on her data (evidence for the report):
  - decide_skill_merges.py: 418 new close pairs since the re-extraction; 126 "same", 47 confirmed by --verify.
  - review_skill_merges.py: 600 further pairs in use (78 disputed, 297 near, 225 plus one word); both judges
    (gpt-oss-120b, Qwen) said "same" for 85; they disagreed on 72 (not merged).
  - Blind sample of 20 of the 85: author 16 agree, 4 unsure, 0 disagree. Second reading of the same 20 by Claude
    (a third model, not the author): 18 agree, 2 disagree (ETL / ETL/ELT; Automation / Process automation: one is
    broader, label guide rule 3).
  - Kept apart ("different"), by label guide rules 1, 3 and 4, after reading all 85: ETL / ETL/ELT, Automation /
    Process automation, Software development / Software programming (would also have joined "Software development"
    with "Coding"), Team management / team leadership, Usability evaluation / Usability testing, Inventory management /
    Inventory Control. 79 merges stay, including CI/CD / CI/CD pipelines.
  - Largest merged group: 6 names (the automation-workflow group); no generic skill joins a whole area.
- review_skill_merges.py: "unsure" in the author's sample now stops a merge, like "disagree" (label guide rule 1).

## 9 Oct 2026 — Review script for skill-name duplicates the merge step missed

- (this commit) `scripts/pipeline/review_skill_merges.py`: after the Stage 1 re-extraction students saw the same skill
  under two names ("Docker Containerisation" / "Docker Containers", "CI/CD" / "CI/CD Pipelines"). It lists three kinds
  of pairs, only names used in live jobs or profiles, most used first: (a) disputed: decide_skill_merges.py's first
  check said "same", its stricter second check did not; (b) near: similarity 0.75-0.85, just under its cut-off;
  (c) plus one word: one name is the other plus one word, whatever the similarity. Two judges from different model
  families (gpt-oss-120b and Qwen via Groq) label each pair with the label guide's rules; a pair is merged only if
  both say "same" (as for the abbreviations). The author checks a blind sample; a pair she disagrees with is written
  as "different" and never merged. `--apply` writes into `data/skill_merge_overrides.json`.
  Tested on a copy with fake judges and a fake embedder: 13 checks (all three kinds found, author decisions skipped,
  resume, disagreeing judges = no merge, blind sample, author veto, apply twice = no duplicates, app sees the merge).

## 9 Oct 2026 — "Your skills employers want most" counts each employer skill once

- (this commit) Her review of 1f42ff4: the card listed her own skill names, and every one that covered the same job
  requirement got credit, so "Java Programming", "Advanced Java Programming" and "Enterprise Java Development" all
  showed (17%, 16%, 15%) for mostly the same "Java" ads; "Python Data Analysis" and "Python Programming" likewise.
  Now it counts the employers' skills (canonical key), once per job, under the spelling employers use most
  ("Java", "Python", "SQL"), the same names and rule as the goal card. For a skill she has, its % equals the goal
  card's "asked by" %. The Docker merge stays (it is still the same skill everywhere else).

## 9 Oct 2026 — Student role tidy-up: evidence labels, evidence strength, one Docker skill, phone layout

- (this commit) Small student items before the employer flow:
  - **Where skills come from (A6):** Modules says "Skills set by your programme" (from the module descriptions,
    reviewed by the career office; the student only enters grades). Projects, Certificates and Awards say
    "Self-declared" (read by AI, confirmed by the student). Hover for a one-line explanation. Not "from university":
    students enter their own grades (decided 7 Oct).
  - **Grade as strength of evidence (B4):** in Job Detail's "where these come from", a module shows its grade with
    "strong / good / fair evidence" (A and A- / B+ to B- / below); certificates, projects and awards say
    "Self-declared". The grade never decides a match.
  - **One Docker skill:** "Docker Containerisation", "Docker Containerization" and "Docker Containers" are one skill
    (two human "same" decisions in `data/skill_merge_overrides.json`; the LLM's second check had not confirmed them).
    Plain "Docker" stays separate. Restart the backend to load it.
  - **Phone layout:** 16px side margins below 640px (32px above); AI Assistant: past chats start closed and open
    over the chat, the mode switch wraps under the title, wider message bubbles; Job Matches: the Search button no
    longer runs off the edge; Modules: the grade box drops under the module name.

## 9 Oct 2026 — AI Assistant grounded in the job's skill gap and the career goal (E3)

- (this commit) "Learn →" on a job now passes the job's id (`job_id`), not only its title. The backend reads that
  job's skill gap itself (`analyse_skill_gap`, the same numbers Job Detail shows) and gives the AI: the job and
  company, "has X of N", the skills she already has for it and where from (module + grade, project, certificate),
  the skills still missing, nice-to-haves, and the ad's own words about the skill she wants to learn. Every chat
  also gets her career goal. A job that has gone, or an empty profile, just leaves those lines out.
- The Skill Development prompt now builds on what she already has and suggests a project that covers other missing
  skills too; it says whether the ad requires the skill or only lists it as nice to have.
- A saved chat keeps the job id, so reopening it keeps the same grounding. The unused `&reason=` link part removed
  (the chat page never read it).
- The message box grows with its text (up to about 7 lines, then scrolls), with normal line spacing: the
  counsellor's pre-typed question showed as one cut-off line with its own scroll bar. Send stays at the bottom.

## 9 Oct 2026 — Loading screens in the shape of each page

- (this commit) Her review: an empty box or a lone spinner "doesn't look nice". While a page loads it now shows grey
  bars in the shape of its real layout, so nothing jumps when the content arrives (NN/g, skeleton screens; the pulse
  stops for anyone who turns on reduced motion). New `components/Skeleton.jsx` (Bar, RowSkeleton, LoadingLabel for
  screen readers).
  - Dashboard: goal card, both right-hand cards, Continue a chat; the Top job matches list while it loads.
  - My Profile: header, tabs and list; the Modules tab: year buttons and module rows with a grade box.
  - Job Matches: header, search bar, filter buttons and job cards on first load. A search keeps its step text and %
    (it can take over 10 s, when a progress indicator is the better choice) with job cards underneath.
  - AI Assistant: grey rows in the past-chats list (it used to say "Your chats will be saved here" while loading).
- Removed `frontend/App.jsx`, a stray copy of `frontend/src/App.jsx` added by mistake in 0b08dc1 (never used).

## 9 Oct 2026 — Fuller Dashboard cards; narrower sidebar

- (this commit) Her review of b060ac1 on her own data:
  - No goal: the 5 job categories that fit best (was 3; at most ~6 radio buttons, more go in a drop-down), and the
    goal drop-down lists every category best fit first with its fit ("Testing & Quality Assurance · 5 of 10 skills").
  - "Your skills employers want most" shows up to 10 (the card fills; the rest scroll).
  - Card titles larger on white with a clear line under them (a grey band matched the page; a blue band looked
    "selected"); "View all" on the subtitle line; darker lines between rows.
  - 10 of 10: "You have every skill on this list. Well done!" and "See the N jobs and apply".
  - Under "Still to learn": a skill counts once a project, certificate or grade in My Profile shows it (the ticks
    only choose what to plan).
  - Goal drop-down wider, so long category names aren't cut.
  - Sidebar 224px → 192px (empty space after the labels). The admin link "Academic structure" is now "Academics" so
    it still fits beside its badge (the page title is unchanged).

## 9 Oct 2026 — Career goal; one-screen Dashboard

- (this commit) **Career goal** (`users.target_category`, a JobStreet ICT job category; empty = "Open to all ICT
  roles"). Asked once at first sign-in as an optional step 2 (after programme + intake, before the Modules tab), and
  changeable any time from the Dashboard. `PUT /profile/goal` accepts only a category with current live jobs.
  **Run `python migrations/migrate_career_goal.py` from `backend/`** (the API refuses to start until it has run).
- **Dashboard rebuilt around the goal** (`GET /recommend/goal`), fitting one laptop screen; lists scroll inside their
  cards, and cards stack on narrow screens:
  - Goal set: "8/10 of the top skills these jobs ask for" (core + bonus skills only, same matching rule as Job
    Matches), the skills you have, and "Still to learn" with tick boxes; "Plan how to learn X and Y" opens the AI
    Assistant on those skills and the goal; "See the N jobs" opens Job Matches on the goal.
  - No goal: the 3 job categories your skills fit best, "Set as my goal", and "Not sure? Talk to the counsellor",
    which opens the career counsellor with a question already typed (not sent).
  - Top job matches and "Your skills employers want most" say what they are based on (the goal, or all live jobs).
  - Empty profile: invites modules, projects, certificates and awards, not only grades.
- **Job Matches opens on the goal category** (cleared or changed with the category filter as before); the filter row
  wraps on a phone.
- Below 768px the sidebar starts as the icon rail, so phone-width pages keep most of the width.

## 9 Oct 2026 — Programme in the header; module skills use the full row

- (this commit) Her review of d7f612e, to give the module lists more room:
  - Programme, intake and "Change" moved into the page header, on the skill-count line, right-aligned under
    "Links & visibility" (it describes the student; the space was empty, so no extra height). The Year row is back
    to Year 1-3, the unsaved-changes note and Save Grades. On a small window the programme drops under the count.
  - List hints right-aligned ("14 modules · leave blank…", "Tick the ones you took"), upright (no italics).
  - A module's skills, when opened, run across the whole row width (under the grade box too), so fewer lines.

## 9 Oct 2026 — Roomier module lists

- (this commit) "Compulsory Modules" and "Elective Modules" share one line with their hints, so the lists get more
  room (her review of fc13195); clearer lines between module rows.

## 9 Oct 2026 — My Profile header tidied; each module shows its skills

- (this commit) Her review of 12324ef:
  - **Header**: one line about you (name, LinkedIn / GitHub / portfolio links, visibility) with **"Links & visibility"**
    (was "Edit profile": it only changes links and who can see the profile) at its right end, level with the name.
    The skill count sits below in large type ("178 skills found in your modules, …").
  - "Hidden from employers" now amber, like "Visible to employers" is green (words and colour, not colour alone).
  - **Modules tab**: under each module, "3 skills ▾" opens its skills as small chips (closed by default, so rows keep
    their size). Shows why a grade matters: the module's skills come from it.
  - "Import from GitHub" in the same light-blue style as "Links & visibility", with an import icon.

## 9 Oct 2026 — Modules tab shows the grade grid; centred empty tabs

- (this commit) Her review of 50c72da: the Modules tab IS the year-by-year grade grid (no read-only list and side
  panel: one click fewer), with programme + intake and "Change programme" above it. Leaving the tab or the page with
  grades not saved asks first. `ModulesPanel.jsx` replaced by `ModulesEditor.jsx`. First sign-in and `/modules` open
  `/profile?tab=modules`; the address follows the open tab.
- Empty Projects / Certificates / Awards tabs: message centred in the panel, emoji back (🗂️ 🎓 🏆).
- Header: Edit profile on the skill-count line, styled like "Update profile" on Job Matches (blue, pencil icon); a
  line separates the header from the tabs.

## 9 Oct 2026 — My Profile becomes the input page; sidebar follows the flow

- (this commit) Her redesign after several rounds of mock-ups (references.md "Profile layout with many categories",
  "Dashboard redesign and career goal"): My Profile is where a student puts things in; results move to the Dashboard.
  - **My Profile**: the same header as the other pages (name, green "Visible to employers" / grey "Hidden from
    employers", skill count and links; Edit profile on the far right) and four tabs with counts: **Modules**
    (programme + intake on top with "Change programme", graded modules by year, Edit modules & grades panel),
    **Projects** (Import from GitHub, + Add project), **Certificates**, **Awards**. Each tab is one white panel; only
    its list scrolls on a wide screen; tabs wrap, never scroll sideways.
  - **Edit profile**: "Your other profiles" (LinkedIn, GitHub, portfolio) and "Profile visibility" (two switches).
    Headline, About, the Skills card, the checklist and "See all skills" are gone from the page (the columns stay).
  - **Sidebar**: Dashboard, My Profile, Job Matches, AI Assistant (input before results).
  - Setup: "Pick your programme / intake" can't be chosen.
- No migration needed.

## 8 Oct 2026 — One My Profile page, programme + intake setup, Import from GitHub, faster job matches

- (this commit) Her rethink of c721aad: one page instead of My Profile + Skill Profile (clean A mock-up).
  - **My Profile** (`/profile`; `/my-profile` and `/modules` still work): edit where it is shown. Each card has one
    Edit / + Add; a row's ✎ and ✕ appear on hover. Modules & grades open in a wide side panel (`ModulesPanel.jsx`,
    the old year grid unchanged). Side column: "Finish your profile" checklist (6 items; hides itself when done,
    returns if something is removed) and Profile details (links + the two employer switches, which save at once).
  - **Programme + intake**: `GET / PUT /profile/study`. A student without a programme is sent to `/setup` (one step,
    two drop-downs) before anything else; editable later under Edit intro. Decided 7 Oct (references.md).
  - **Import from GitHub**: `GET /profile/github/repos` lists the account's own public repos (1 GitHub call; forks
    left out; repos already added greyed out). Each repo ticked is added through the normal `POST /profile/projects`,
    so its languages (>= 10% of the code) become skills and it can be edited. "+ Add" stays for other projects.
  - Files: `profileForms.jsx` (all pop-up forms), `profileSections.jsx` (cards), `GithubImport.jsx`,
    `StudySetup.jsx`; `Profile.jsx`, `AwardsTab.jsx`, `AboutLinksTab.jsx` removed. Sidebar: one "My Profile" item.
- (this commit) Faster job matches after sign-in: the relation model loads at start-up in a background thread, and
  all jobs' candidate skill pairs are scored in one batch per request (was one model call per job). The backend
  prints `[recommend] X s: N jobs for user U` for each request.
- No migration needed.

## 8 Oct 2026 — Showcase profile: My Profile, Awards, About & links

- (this commit) Supervisor meeting 8 Oct: one profile, like LinkedIn, that gathers portfolio, LinkedIn,
  certifications and awards to show a student's skills and strong points (references.md "Showcase profile").
  - **My Profile** (`/my-profile`, new sidebar item): read-only page built from what the student already entered
    (`GET /profile/showcase`, `app/services/showcase.py`). Top skills list their evidence (module + grade, project,
    certificate, award), which a LinkedIn skill does not have. Employers will see the same page in the Employer flow;
    grades are then hidden unless the student allows it.
  - **Awards** tab on Skill Profile (`AwardsTab.jsx`, `user_awards` table): title, given by, date, what it was for;
    the AI suggests skills, the student keeps or removes them before saving. Award skills count in matching.
  - **About & links** tab (`AboutLinksTab.jsx`): headline, About, LinkedIn / portfolio / GitHub links (checked),
    "Let employers see my profile" (the existing `is_visible_to_employers`) and "Show my grades to employers".
  - Shared chips, pop-ups and buttons moved from `Profile.jsx` to `profileParts.jsx` and `profileUtils.js`, so the
    new tabs look and behave exactly like Projects and Certifications.
- Run `python migrations/migrate_profile_showcase.py` once (safe to rerun).

## 7 Oct 2026 — Run 6 prep: soft labels, every seed kept and averaged, blind set v4, cut-off chooser

- (this commit) After run 5 failed the pass rule (7e6af09), research-backed changes (references.md "How to improve the
  relation model"): run 4 is over-confident (p 0.99 / 0.001) on pairs that share words, and half the labelled pairs
  were thrown away because the two judges disagreed.
  - **Soft labels:** `merge_training_labels.py --soft` keeps every pair with 3+ of its 4 votes (2 judges x 2
    orders) and writes the vote shares as the target (`p_satisfies`, `p_related`, `p_not`): v2 1,153 pairs
    (was 482 agreed), v3 393; pairs with a skill of any blind set v1-v3 left out (47 + 7). Uma et al. 2021;
    Wu et al. 2023.
  - **Notebook:** trains on the vote shares (class-weighted cross-entropy against a distribution), option
    `DROP_SOURCES=skillmap_extend` (the pairs that made run 5 over-correct), saves **every seed**
    (`relation_model_<run>/seed_<n>/`), reports the seed ensemble; installs sentencepiece for DeBERTa-v3.
  - **Seed ensemble in the app and the evaluation:** a model folder may hold `seed_*/` sub-folders; their
    probabilities are averaged (`app/services/model_folder.py`, `skill_relation.py`, `evaluate_reference.py`).
    One-model folders (run 4) work as before. Xu et al. 2020.
  - **Blind set v4** (`sample_reference_pairs.py --set v4`, seed 13; skills of every training file incl. the
    soft files and pairs of v1-v3 left out); `merge_reference_labels.py --set v4`; `evaluate_reference.py --set v4`
    and `--baseline-cutoff` (run 4 stays at 0.8 while a run-6 model uses its own cut-off).
  - **`choose_cutoff.py`:** picks a model's p_satisfies cut-off on v1-v3 (weighted F1, majority labels) before v4
    exists, so the v4 test stays blind.
- Checked offline with a tiny stand-in model (the sandbox can't download models): the notebook runs end to end
  (soft targets on 2,694 rows, 398 extend rows dropped, seed_13/ and seed_42/ saved, ensemble reported), the app
  loads a seed folder ("2 seeds averaged") and caches scores, evaluation and the cut-off chooser read it.

## 7 Oct 2026 — Academic structure: add, edit and remove modules; darker year headers

- (0ce4c25) Her review: modules were only pre-filled by the migration (from `data/modules.json`), with no way to
  add one. Now (one programme, her decision: no "add programme"):
  - **+ Add module** (code, name, year, type, description): saved into the programme, then its skills are found in
    the description straight away (IR Objective 1) and it starts "To review". If the AI doesn't answer, the module is
    still saved with no skills and a note says to use Find skills again later. Duplicate codes refused.
  - **⋯ → Edit details** (name, year, type; the code stays, students' grades are stored under it).
  - **⋯ → Remove module…** (asks first); refused once a student has entered a grade for it, so no profile loses
    skills it has evidence for.
  - Year headers in the list are dark (white on slate) so Year 1 / 2 / 3 stand out; search on its own row.
  - Endpoints: `POST /admin/modules`, `PUT /admin/modules/{id}`, `DELETE /admin/modules/{id}`.
- Checked in a browser at 1333×680 (12 checks, AI extraction replaced by a stand-in): add with skills, list and badge
  update, duplicate code, AI down, edit, remove, removal blocked with students; earlier 17 checks re-run.

## 7 Oct 2026 — Admin, batch 2: Academic structure (module skills review, intakes)

- (c601701) New admin page **Academic structure** (sidebar, badge = modules still to review; her pick A of two
  mock-ups: list and details side by side, Microsoft list/details pattern, references.md "Admin Academic structure
  layout"). No migration: the tables came with `migrate_admin_structure.py`.
  - **Modules:** list by year with "To review" / "Reviewed" (search, "To review" filter); the chosen module on the
    right: description (edit and save; saving marks it "To review" again), its skills (× removes one, "+ Add skill"
    adds one, shown as a white chip "Added by an admin"), "Find skills again" (one Groq call on the saved description,
    same prompt as `reextract_module_skills.py`; skills an admin added are kept; if the AI doesn't answer, nothing
    changes and a message says so), "Mark as reviewed" (moves on to the next module to review). Shows how many
    students have the module. Students' profiles are built live, so a change shows in their matches at once
    (IR Objective 1 with a human review step).
  - **Intakes:** add (code upper-cased, start date; duplicates refused), list with how many students picked each,
    delete only when no student has picked it. Students choose an intake in the first sign-in setup (next batch).
  - New router `app/routers/admin_academic.py` (`/admin/academic`, `/admin/modules/{id}`…, `/admin/intakes`).
  - Dashboard: "Module skills to review" now has a **Review** button that opens the list filtered to "To review".
  - Users: the search box has a magnifying glass and ✕ to clear, like the Job Matches search.
- Checked in a browser at 1333×680 (17 checks, AI extraction replaced by a stand-in because the sandbox can't
  reach Groq): badge, Review link, filter, remove / add / duplicate skill, save description, find again keeps
  admin skills, mark reviewed moves on and the badge drops, AI failure leaves skills unchanged, intakes add /
  duplicate / delete, no page errors; Users page re-checked (19 checks).

## 7 Oct 2026 — Admin Users: filter buttons, one ⋯ menu per row, decision history

- (3f1b6d8) Her review of an external audit and four mock-ups (her pick: B; references.md "Admin Users table"):
  - Filter buttons with counts replace the Role and Status dropdowns: All · Students · Employers · Waiting ·
    Deactivated (one click; the number says what is there). New `GET /admin/users/counts?q=` (counts for the
    current search). Dashboard links (`?role=student`, `?role=employer`) still open the matching filter.
  - One "⋯" menu per row instead of up to three buttons: waiting employer → Approve, Reject…, View history,
    Deactivate account…; deactivated → Reactivate account…, View history; others → View history, Deactivate
    account…. Keyboard: arrow keys, Esc; opens upwards near the bottom of the screen. One-click Approve / Reject
    stays on the dashboard's "Needs your action".
  - View history: a pop-up listing every decision on the account (approved / rejected / deactivated / reactivated),
    when, by whom and why, from `admin_actions`. The reason line left the rows, so every row is one line high.
  - Full width with the spare space shared between Name, Role, Joined and Status and only the ⋯ column narrow
    (measured at 1333 px: gaps 221 / 157 / 158 / 175 px, was one 400+ px gap). "Active" in green; waiting rows
    tinted amber; status chip "Waiting" (short). "Showing the newest 500 accounts" when the server cap is reached.
  - Example reasons changed: "Graduated and left the university" contradicted the scope (graduates are users) →
    "Duplicate account"; reactivate → "Student asked to keep this account".
  - Removed: the measured Actions column and `Select.jsx` (no dropdowns left).
- Checked in a browser at 1333×680 (18 checks): counts, Waiting filter, menu items per state, approve and reject
  from the menu (counts update), deactivate with the new example, reason not in the row, history pop-up, Esc and
  click-outside, last row's menu stays on screen, dashboard link, titles aligned, no page errors.

## 7 Oct 2026 — Admin Users: Actions column only as wide as its buttons

- (6e1b233) Her review: the Actions column kept room for three buttons (Approve, Reject, Deactivate) even when
  the list had only Deactivate. Its width is now measured from the buttons on screen: one button's width for a
  list of students, three when waiting employers are listed. Name takes the spare width; buttons are right-aligned
  so every Deactivate lines up in a mixed list. (A "Last sign-in" column was tried and dropped: not needed for
  the objectives.)
- `ReasonForm.jsx` removed (replaced by `ReasonDialog.jsx` in cee02d7; unzipping had left it in the repo).
- Checked in a browser at 1333×680: students only → Actions 115 px; all accounts → 259 px; titles line up with
  the columns; pop-up checks still pass.

## 7 Oct 2026 — Admin dashboard fills its space; Users table and decision pop-up

- (cee02d7) Dashboard (her review): the two bottom panels spread their rows over the space they have instead of
  leaving a blank foot; when the to-do list is long they shrink back and the page scrolls. "Needs your action"
  shows 3 waiting employers at most, then "and N more employers waiting →" (opens the filtered Users list), so it
  can't push everything else off the screen. Every count card has a second line now: students joined in the last
  30 days, employers waiting for approval, newest live job, modules whose skills were reviewed. Skill gaps show up
  to 8 skills.
- Users (her review; references.md "Admin Users table and decision pop-up"): column titles in a blue strip above
  the list, so they stand out from the page and the scroll bar starts at the first account (the strip follows
  sideways scrolling; screen readers still get real column headings). Status takes the spare width and Actions is
  just wide enough for its buttons, so there's no wide gap between them. Long names and emails are cut with "…".
  The count sits at the end of the filter row, in line with the table (PatternFly). Dropdowns have their own arrow,
  set in from the edge.
- Deactivate, Reactivate and Reject (here and on the dashboard) open a pop-up instead of the cramped in-row box:
  "Deactivate \<name\>?", one line on what happens, a Reason box (required to deactivate / reactivate, optional to
  reject), Cancel and "Deactivate account" (Carbon danger modal, Primer). Enter confirms, Esc or a click outside
  cancels; a failed save shows its error inside the pop-up. `ReasonForm.jsx` replaced by `ReasonDialog.jsx`.
- Checked in a browser at 1333×680 and 1440×900 (13 checks): columns line up with the titles, the list scrolls
  under the strip, header colour differs from the page, arrow 14 px in, count in line with the table, pop-ups for
  all three decisions (reason rules, Enter, Esc, click outside), sidebar stays put when the dashboard scrolls.

## 7 Oct 2026 — Admin decisions kept with a reason; greeting; full-height dashboard

- (33b2d93) Run `python migrations/migrate_admin_actions.py` once (safe to rerun): new table `admin_actions`.
  Every approve / reject / deactivate / reactivate is recorded with who, when and why (references.md
  "Deactivating and reactivating accounts": OWASP logging, NIST AC-2, GitHub asks for a reason). A reason is
  required to deactivate and to reactivate, optional to reject (to be shown to the employer later), not asked to
  approve. Repeating a decision ("already deactivated") is refused. `/admin/users/{id}/history` lists them all.
- Users: the reason box opens in the row (Enter confirms, Esc cancels; the button stays off until a reason is
  typed). Under each status: the latest decision, e.g. "Deactivated 7 Oct by Career Office · Graduated". The
  account count moved up next to the filters.
- Dashboard: "Good afternoon, \<name\> 👋" header like the student one; the two bottom panels stretch to the foot of
  the screen. Reject there asks for an optional reason too.
- Checked in a browser on a database copy (13 checks: greeting, full height, count position, reason required /
  optional, Esc, last-decision line, reasons carried from dashboard to Users, no page errors).

## 7 Oct 2026 — Admin pages full width; only the user list scrolls

- (fd5dd8e) Admin pages use the full width like the student pages (her review). On Users the page itself no
  longer scrolls: only the list does, and its column titles stay on top (checked in a browser with 49 accounts).

## 7 Oct 2026 — Admin pages: dashboard (layout D) and Users

- (7074cf4) Admins now get their own screens (her pick: layout D, references.md "Admin layout"). Sidebar for
  Admin: Dashboard and Users, with a badge counting employers waiting for approval (refreshed on every page and
  right after an approval). `/dashboard` shows each role its own home.
- Dashboard: "Needs your action" first (waiting employers with Approve / Reject; modules whose skills nobody has
  reviewed), then counts (students and employers open a filtered user list), then "Most common skill gaps" and
  "Student profiles". The skill-gap panel is its own call (`/admin/skill-gaps`), so the page opens at once and the
  panel fills in; `/admin/counts` feeds the badge.
- Users: search, role and status filters (kept in the address, so a link opens the same list), Approve / Reject for
  employers, Deactivate (asks "Deactivate? Yes / No" first) and Reactivate. Admins can't be deactivated, nor change
  their own account here.
- A deactivated user who is signed in is sent to the login page with "This account has been deactivated. Please
  contact the career office." Skill Profile and AI Assistant are student-only pages now (an admin is sent home).
- Checked in a browser on a database copy (11 checks: badge, approve, filters, search, deactivate + its message,
  reactivate, students keep the student app and can't open Admin pages). The app's layout is desktop-only on every
  page (the sidebar takes 224 px of a phone screen): not changed here.

## 7 Oct 2026 — Admin, batch 1: academic structure tables, user management, dashboard data

- (d63aae2) Backend only (pages come in a later batch). Run `python migrations/migrate_admin_structure.py`
  once (safe to rerun): new tables programmes, intakes, programme_modules; module descriptions moved into the
  database from data/modules.json; users get programme / intake (students) and company name / approval status
  (employers); jobs get "posted by" and "hidden by admin". The prototype's one programme (BSc (Hons) Software
  Engineering, code SE) is created with its modules by year. Employers who signed up before approvals existed are
  marked approved, so nobody is locked out.
- `/admin` endpoints (admin only): dashboard data for layout D (to-do: employers waiting, modules not reviewed;
  counts; student profiles; most common skill gaps = students' own "skills to learn next" counted over students,
  cached 5 minutes), user list with role / status / search filters, approve / reject employers, deactivate /
  reactivate accounts.
- Deactivation now works: `is_active` existed but was never checked. A deactivated account is signed out on its next
  request and can't sign in (told only after the right password). New employers start as "pending".
- `scripts/tools/create_admin.py`: the only way to make an Admin account (Admin can't be chosen at sign-up).
- Models now load the tables they point at, so scripts that save users or jobs on their own keep working.
- Cut-off comment clarified (audit): 0.8 is run 4's cut-off, chosen on blind set v1; run 5's comes from v1 + v2.

## 6 Oct 2026 — Pass rule in the evaluation script; each skill pair scored once

- (5a21996) `evaluate_reference.py`: "has it" judged as the app decides it (model p_satisfies >= `--cutoff`,
  default 0.8; cosine >= 0.7), population-weighted precision / recall / F1 (each band scaled to its real number of
  candidate pairs; checked against the hand calculation: v1 model 0.63 / 0.44 vs cosine 0.42 / 0.29). `--set v3`
  and `--baseline <run-4 folder>` print both models side by side and the run-5 pass rule verdict (fixed in
  references.md before blind set v3 existed: beat cosine on precision AND recall, beat run 4 on F1).
  `merge_reference_labels.py --set v3`.
- `skill_relation.py`: a pair is scored once whatever its capitals (the run-4 warm-up scored 7,228 pairs for 5,471
  distinct ones).

## 6 Oct 2026 — Relationship model can decide "has it" (off until switched on)

- (9554796) The trained skill relationship model can now replace the cosine >= 0.7 rule in matching
  (`app/services/skill_relation.py`, `skill_profile.match_matrix`). Same skill (A8) is still "has it" first; for
  other pairs SBERT picks the candidates (cosine >= 0.55: no real match on either blind set was below 0.551) and the
  model decides "student skill -> job skill" (p_satisfies >= 0.8, the cut-off chosen on blind set v1). Job Matches
  and Skill Gap use the same function, so they still agree on every job (checked).
- Off by default: only on when `RELATION_MODEL_DIR` is set in `backend/.env`. Off, or the folder missing, = the
  old rule exactly (checked on 200 random cases). Every scored pair is saved in `data/relation_cache.json`
  (not in git), shared by all students and tied to the model folder; `warm_relation_cache.py` fills it before a
  demo so no page waits.

## 6 Oct 2026 — Run 5 prep: targeted training pairs (v3) and blind set v3

- (f8fc5e1) Scripts only, nothing in the app changes. Run 4's errors on both blind sets were of two kinds, so
  `build_pairs_skillmap.py --targeted` picks ~400 SkillMap pairs aimed at them: "extend" (one name plus 1–3
  words, e.g. "ETL" / "ETL pipelines": the model missed these) and "sibling" (same topic, different activity word,
  e.g. "Server Administration" / "Server Migration": the model wrongly said "has it"). Picked by words, not cosine;
  a vague short side ("Systems", "Reporting") is skipped; at most 3 pairs per skill. Skills of both blind sets
  (v1, v2) and pairs already in the v2 candidates are left out. Output: `pairs_skillmap_v3_candidates.csv`
  (800 rows to label, both orders).
- `merge_training_labels.py --set v3` (v3_labels → `pairs_skillmap_v3.csv`); the leak check now covers both blind
  sets. `--set v2` (default) gives the same file as before (checked).
- `sample_reference_pairs.py --set v3`: a third blind set, same bands as v2, leaving out skills of all three
  training files and pairs of v1 and v2. Notebook note: the run-5 file list.

## 6 Oct 2026 — Skill names in Title Case on every page

- (5b2442f) One helper, `frontend/src/skillName.js`, shows skill names the same way everywhere: Dashboard, Job
  Detail (missing skills, skills you have, "via …", nice-to-have chips), Job Matches card chips and Skill Profile
  chips. Display only: saved names, matching and quotes from the ad are unchanged ("From the ad: …" stays word for
  word). Brands written in lower case on purpose are kept ("dbt", "shadcn/ui": the only 2 among 2,611 live job
  skill names).

## 6 Oct 2026 — Dashboard skill names in Title Case, no clipped letters

- (78836a3) Skill names on the Dashboard in Title Case ("Business Process Analysis", her choice): all-lower-case
  words get a capital, small joining words stay lower ("Version Control with Git"), words with capitals already are
  kept ("UI/UX Design", "iOS Development", "ISTQB"). The "Skill to learn next" card clipped the tails of p / y
  (`truncate` hides overflow and `leading-none` left no room below the line): line height is now `leading-snug`.

## 6 Oct 2026 — Chat never blocked by the daily limit; Dashboard "Next steps"

- (d9c884f) Chatbot: Groq's free daily token limit is per model, and the job-ad extraction runs use
  gpt-oss-120b too, so a big extraction day left no tokens for chatting. The chat now tries gpt-oss-120b, then
  gpt-oss-20b (same family, its own daily limit) when 120b's limit is reached (her choice). Only when both are used
  up does the student see "The assistant has reached its daily usage limit. Please try again in about N minutes"
  (time read from Groq's message), not "Something went wrong". Other errors are not retried on the second model.
  Extraction stays on 120b only (the evaluated model).
- Dashboard: the four shortcut cards that repeated the sidebar (one greyed out) are replaced by "Next steps" (her
  choice A of three mock-ups): "Skills to learn next" (the required skills missing most often in your top matches,
  each with "missing in N of your top M matches" and Learn →), counted over the matches the student chooses
  ("Based on: All my matches / a job category", remembered on the browser; Harper et al. 2015: users rate
  recommendations they can steer much more positively), and "Continue a chat" (3 latest chats from MongoDB, opens
  the chat). Skill names start with a capital ("Business process analysis").
- Tests: 24 backend checks (fallback, both models limited, other errors not retried, chat history); 6 browser checks
  on the Dashboard (category choice, remembered, Learn link, opening a chat).

## 6 Oct 2026 — Chat history in MongoDB (hybrid database, IR §2.3.5)

- (b1cff24) MongoDB joins PostgreSQL: `app/mongo.py` (pymongo), collection `chat_sessions`, one document per
  conversation (user, mode, title, the job/skill it is about, messages). Settings `MONGODB_URL` / `MONGODB_DB`
  (defaults: local install, database `skillmap`). Each reply is saved to the student's chat; a chat keeps one mode.
  New endpoints: `GET /chatbot/sessions` (list, newest first), `GET /chatbot/sessions/{id}`, `DELETE ...`. A student
  only ever sees, continues or deletes their own chats (someone else's id -> 404, never written to).
- MongoDB off never breaks the chatbot: the reply still comes back, unsaved; the list says history is off; the
  backend prints a warning at start-up instead of stopping.
- AI Assistant page: past chats on the left (her choice A of three mock-ups), grouped Today / Earlier, "+ New chat",
  delete with an inline confirm; « folds the list to a thin strip (» and + stay), remembered on the browser. Opening a chat restores its mode and what it was about ("Learning ISTQB for
  Software QA Engineer"), so the answers stay personalised; it never re-sends the "I want to learn X" question.
- Groq errors no longer show the raw error to the student (external audit): logged on the server, plain message.
- Tests: 21 backend checks with an in-memory MongoDB (mongomock) and a fake Groq; 14 browser checks with a fake
  backend. Setup: `pip install pymongo==4.18.2` in the backend venv.

## 6 Oct 2026 — Clearer messages when GitHub or the certificate AI can't help

- (782becb) GitHub languages: the note now says why they weren't read. GitHub's hourly limit for calls without
  a key (60 an hour; 403/429 with no calls left) gets its own message; no internet / slow answer another. Saving a
  project again now retries GitHub when it has a link but no languages yet (before, only a changed project or one
  with no skills at all was read again, so "try again later" did not work for a project with skills from its text).
- Certificate: "SkillMap couldn't suggest skills for this certificate. Please add the ones listed on it." →
  "SkillMap doesn't know this certificate well enough to suggest skills. Type the skills shown on your certificate
  (or its Credly badge) in the box above." The AI returns nothing for a certificate it doesn't know, on purpose
  (no guessed skills).

## 6 Oct 2026 — Job Matches shows only the latest search results; company apply links

- (ac1a5e8) New column `jobs.gone_at` (run `migrations/migrate_add_job_gone_at.py`; the backend stops with a
  clear message until it is run). `fetch_live_jobs.py` now syncs saved live jobs with the cache (the latest search
  results) at the end of every saving run, or alone with `--sync-only` (0 credits, no Groq; add `--dry-run` to
  preview): a job the results no longer return is hidden (kept for the report), shown again if a later refresh
  returns it. Every search in the cache counts, also the 26 from 27 Sep that are no longer in the query list, so
  no job is hidden just because the query list changed; a full refresh drops those retired searches first. Nothing
  is hidden while a current query is missing from the cache (a failed search must not hide its jobs). Job Matches,
  categories and locations leave hidden jobs out on the next request, no uvicorn restart.
- Apply link: the company's own site (its careers site or the hiring system it runs: Workday, Greenhouse, Lever,
  SmartRecruiters, SuccessFactors, Eightfold...) is preferred over job boards. Checked on the 918 cached jobs:
  JSearch already lists the company's link first, so the old rule already picked it in all 99 cases; what changes
  is the label ("Apply on Workday" / "Eightfold AI" -> "\<company\> careers") and 1 more job kept (Ørsted's own
  careers page, not on the trusted list before). The sync updates saved jobs' labels too.
- Tested on a copy of the test database: 7 jobs not in the results hidden, 1 hidden job returned again shown, 1
  label fixed; a second run changes nothing; hidden jobs leave the job cache, locations and categories at once.

## 6 Oct 2026 — Either-or lists read in the whole sentence

- (448b66b) The either-or rule now reads the quote's whole sentence in the ad, not just the quote: Bitdeer
  "Strong programming ability in one or more languages, including Go, Python, C++, Java, Rust, or related
  technologies" was quoted as "including Go, Python, C++, Java, Rust", lost its "one or more" and "or related",
  and became 5 requirements (a Java-only student got Go, Rust, C++ as gaps). "one or more / at least one / any of
  / either ... including A, B, C" is now a choice; "including A, B, C" alone stays all-wanted. Replayed on the 132
  jobs in the evidence CSV with their ads: 2 jobs change (Bitdeer; and Network Engineer LAN/WAN, where "Huawei
  equipment" and "Huawei network devices", both quoted as "Huawei", now count once).
- Level cue: "an added key advantage" (Malaysia Airports) is read as preferred (was only "an added advantage").
- Apply to saved jobs: `python scripts/pipeline/tidy_saved_job_skills.py` (dry run), then `--save`.

## 6 Oct 2026 — Pages load only when something changed; "Back to job" in the context bar

- (5ef303c) One short-lived cache for the slow read-only requests (`frontend/src/pageCache.js`): scoring every
  job (Dashboard, Job Matches and the chatbot all ask for the same default list), one job's skill gap, a job's
  formatted ad, the skill profile, categories and locations. Kept 15 minutes in sessionStorage; dropped at once by
  api.js after any profile change (grades, projects, certificates), so the 30 Sep stale-numbers problem cannot
  come back. The same request asked twice at once runs once. Click-through test with a mocked backend: Dashboard,
  Job Matches, a job, the chatbot, back to the job, back to Job Matches, Dashboard again = 1 scoring request
  (was 6); after a profile save the next page scores again, once. Dashboard takes the name from the signed-in user
  instead of asking /auth/me again.
- Chatbot opened from a job: the context bar reads "Learning ISTQB for Software QA Engineer" with "← Back to job" at
  its right end (her choice of three mock-ups); the top-left link is gone.
- Skill Development prompt: only name courses, providers and universities it is sure exist (else the words to
  search for); never say what a named company requires unless the ad says so ("Hytech requires ISTQB" was made up);
  no made-up statistics.

## 6 Oct 2026 — Chat replies render properly; back links; Job Matches keeps its place

- (19a84cb) Chat replies are rendered as Markdown with react-markdown + remark-gfm (GitHub-flavoured: tables,
  task lists, nested lists, code). The old line-by-line renderer showed tables as "| a | b |", "---" lines, and
  "**FREE**" inside a heading as raw symbols. Raw HTML in a reply is ignored; links open in a new tab.
- Skill Development prompt: no made-up URLs (a reply linked a YouTube playlist ID that cannot be checked); name the
  resource instead, link only official documentation home pages. One small table at most, no emoji numbering,
  under ~350 words. Career Counsellor: no made-up URLs, salaries or company facts.
- Send button: Heroicons v2 paper-airplane, pointing right (v1's pointed up and looked like an arrow).
- "Learn →" on a job opens the chatbot with "← Back to \<job\>", which returns to the same job on the same tab.
- Job Detail: "Back to Job Matches" / "Back to Dashboard" (where it was opened from), on the same left edge as other
  page headings. A job opened in a new tab goes back to Job Matches.
- Job Matches no longer searches again when going back from a job: results, sort, "show more" and scroll position
  are kept for 15 minutes, and dropped at once after any profile change (grades, projects, certificates).
- Setup: `cd frontend` then `npm install react-markdown remark-gfm`.

## 6 Oct 2026 — Modules tab follows the IR: completed modules only, "Not graded yet"

- (030ded0) Checked against the IR: users are final-year students and recent graduates ("the main user group",
  §3.2.2) and they "confirm completed modules and enter grades" (§1.6.1). Compulsory card subtitle:
  "9 modules · leave blank if not completed yet". The grade list starts with "Not graded yet" (was a disabled
  "Select grade"), so a grade picked by mistake can be cleared; ungraded modules are not saved, as before.

## 5 Oct 2026 — Her review, part 2: inline-label duties, skill-poor ads, nice-to-have chips, formatting

- (73c955c) Duty rule reads inline labels: Motorola "Web Development: Assist in developing robust frontend
  interfaces" (no heading, label then verb) was saved as required; the label is now read like a heading, the verb
  after it is the first word, and "This includes ..." takes the previous sentence's answer. Under a generic heading
  ("Job Description", "Detailed Description") the label decides. On 83 saved jobs: 98 duty changes (was 81); every
  new one read by hand (Motorola fresh graduate: frontend / backend development, AI integration, LLMs, RAG, cloud
  operations... no longer required; Oracle DBA, Software Quality Engineer duties).
- Ads that name almost no skills: a job was kept with its old name-only skills when the new extraction found fewer
  than 3 hard skills, even when every sentence was read (AFED "Petroleum Data Analyst Trainee": degree and CGPA
  only, but showed Python, SQL, Statistical modelling). Now the new result is saved when every sentence was read;
  a job with nothing to score is left out of Job Matches. Old skills are kept only when sentences were skipped.
- Nice-to-have chips: the ones you have first; the others are buttons that open the AI Assistant (like "Learn →").
- Job Description formatting keeps every item in the advert's own section (Motorola's "Understanding of vector
  databases" had been moved to Nice to have); ## Nice to have only for a section the advert itself heads so.
  Clear the cached text again: `UPDATE jobs SET formatted_description = NULL WHERE source = 'live';`
- Tested: duty rule on 83 saved jobs and a heading/label test ad, 46 earlier test cases, lint, production build.

## 5 Oct 2026 — Her review of two re-extracted jobs: display, ranking, job age, level from years

- (this commit) Checked Meta "Software Engineer, Machine Learning" and Hytech "Software QA Engineer" against the
  original ads: the saved skills were right (Meta's "Minimum Qualifications" name one skill, the rest are under
  "Preferred Qualifications"; Hytech's Python / Java are under "Additional Good to Have"). The Job Description tab
  merged those sections into "Requirements", because the formatting prompt allowed only four headings. It now has
  "## Nice to have" and must keep preferred items there. Clear the cached text once:
  `UPDATE jobs SET formatted_description = NULL WHERE source = 'live';`
- Tidy rule 2b (`cue_levels`): an "unspecified" skill under a "Good to Have" / "Preferred" / "What you'll learn"
  heading takes that level. Heading only: on the saved jobs the sentence cue was wrong on mixed sentences
  ("Comfortable with writing database queries ... with an added advantage of ..."); the heading version changed
  6 skills on 83 jobs, all correct.
- Ranking: Best fit and "Most skills matched" use the lower bound of the Wilson score interval of the coverage
  (Evan Miller, "How Not To Sort By Average Rating"), so 1 of 1 (0.21) no longer ranks above 9 of 10 (0.60). The
  card still shows "1/1 skills". Of 83 saved jobs, 7 require only 1–3 skills.
- Job level: when the title names no level, "N+ years ... experience" in the ad decides (5 or more = Senior, from
  LinkedIn's Mid-Senior "5-10+ years"). On 807 live ICT titles: 47 of 464 unstated titles become Senior; 15
  spot-checked, all right. Meta (8+ years) is now Senior and ranked lower.
- Job age (F8): live jobs posted more than 45 days ago are not recommended (most postings stay up about 30 days,
  Indeed); cards show "12 days ago"; Job Detail says "Posted over a month ago · it may have closed" after 30 days.
- Modules tab hint moved next to the grades: Compulsory card subtitle "10 modules · add a grade once you have it".
- Tested: test database (60-day job hidden, 8+ years → Senior, confidence and age returned), 46 earlier test cases,
  every heading-cue change on 83 saved jobs read by hand, lint, production build.

## 5 Oct 2026 — Real module grade on Job Detail; transcript hint on the Modules tab

- (this commit) Job Detail "Show where these come from" showed the grade from its weight, and C+ and C share a
  weight, so a C showed as "C+". `/skillgap/` now returns the grade itself (`grade`) and the page maps it to a letter.
- Modules tab: one grey line "Add a module once you have its grade. Use the grade on your transcript." Decided
  5 Oct: users are final-year students and graduates; grades are entered by the student, completed modules only
  (option B: in-progress modules are not evidence yet, precision first). No honesty checkbox: the study behind
  signing a pledge first was retracted and a large replication found no effect (Kristal et al. 2020); self-reported
  grades are mostly accurate, r ≈ .85 (Sticca et al. 2017); and a grade only sets the evidence strength, never a
  match.
- Tested: endpoint returns the grade (3.7 → "A-"), letter mapping for every grade option, lint, production build.

## 5 Oct 2026 — Job Matches card chips show what the job asks for

- (this commit) The skill chips on each Job Matches card were the job's first skills in stored order, so a card could
  show a duty ("Printers") or a soft skill. Now: the searched skill first (as before), then the skills the % counts
  (required, or the fallback basis), then nice-to-have, then other hard skills; never soft skills
  (`recommend.card_skills()`). Jobs extracted before Stage 1 have no levels and keep their stored order.
- Cards stay general on purpose (no have / missing marks): a list entry gives just enough to decide whether to
  click (NN/g, list entries and information scent), and LinkedIn also keeps "How you match" on the job page; the
  explanation is on Job Detail.
- Tested on a test database: a duty stored first moves to the end; Job Matches responds as before.

## 5 Oct 2026 — A duty mention no longer drops a nice-to-have group

- (this commit) `evidence.merge_mentions()` rule 1: a skill named only in the duties ("unspecified") no longer
  makes a preferred either-or group redundant. Found in bulk run day 2: INSPHERE "Connect semiconductor equipment
  with MES, EAP" (duty) + "MES, EAP, SCADA, SPC or RMS systems" (a plus) dropped SCADA, SPC and RMS, so a student
  with SCADA got no nice-to-have credit. Now SCADA / SPC / RMS stay as one nice-to-have group. A required mention
  still covers a group ("Python" required + "Python or Java" = Python), as before.
- The DROPPED line now names the skill that covers the choice ("MES, EAP is asked for on its own") instead of
  saying "another required skill", which was wrong when that skill was not required.
- Tested: the INSPHERE ad, the F25 edge cases, all earlier tidy test suites (46 cases).

## 5 Oct 2026 — Job Detail shows why each skill is asked for (the ad's own words)

- (this commit) Skill Gap Analysis: each missing skill shows the ad's quote under it ("From the ad: "Good
  programming skills in Android Native language Java and Kotlin""), wrapped to 2 lines; skills you have and
  nice-to-have skills show it on hover. Objective 3 (explainable gap): the quotes were saved since Stage 1 but never
  shown. Jobs extracted before Stage 1 have no quote and look as before.
- `/skillgap/` returns `ad_quote` on matched, missing and nice-to-have rows (`job_requirements.unit_quote()`: an
  either-or group shares one quote). Chosen from two layouts side by side (always shown vs a "Why?" toggle): always
  shown, so the reason needs no click.
- Tested: endpoint on a test database (quotes returned, Job Matches unchanged), lint, production build.

## 5 Oct 2026 — Tidy rules for job skills (found in the first bulk run)

- (this commit) New `app/services/job_skill_tidy.py`, run by `job_skill_store.check_job_skills()` (so the bulk run
  and the live-job fetcher both use it). Four rules, all from the quote, level and ad text, no Groq:
  1. a hard skill whose quote does not name it is rejected (Harumio "Redis" quoting the tag line);
  2. "required" from a duty becomes "unspecified" (under "Responsibilities" / "What you'll do", or an unheaded task
     sentence, unless it has requirement words);
  3. skills listed as options in one quote ("A, B or C", "e.g. A, B", "such as A, B") become one either-or group;
     "and" lists and partly extracted lists are left alone;
  4. one skill named with and without describing words at the end ("CI/CD" + "CI/CD pipelines") is merged under
     the plain name, keeping the strongest mention.
  Options dropped because another required skill already meets the choice (F25) are now printed, never silent.
- New `scripts/pipeline/tidy_saved_job_skills.py`: the same rules over jobs already saved (dry run, `--save`,
  `--undo`); running it twice changes nothing.
- `extract_job_skills_v2.py`: shows each tidy change on the job's lines and a tidy total; the summary now divides
  by the ads actually processed (it divided by all 214 when the run stopped at the daily limit).
- `evidence.locate()` factored out of `cue_level()` (same behaviour).
- Tested on 52 real ads with full text (1,537 skills): 4 rejected, 89 duty levels changed, 33 skills grouped,
  11 names merged; every change read by hand. An independent review found 5 bugs (e.g. "What you'll do" headings
  not recognised, siblings merged through a shared base, "Java" accepted for "JavaScript"); all fixed, 46
  test cases pass, second pass changes nothing on all 61 job runs; bulk script and backfill run end to end on a
  test database with a stand-in model.

## 5 Oct 2026 — F25: strongest level per skill; live-job fetcher on the evidence extractor

- (this commit) F25: the evidence extractor kept only the first mention of each skill, so a skill named in the
  duties before the requirements was saved as "unspecified" instead of "required", an either-or group could lose a
  member (the rest became separate requirements = false gaps), and a skill whose first quote failed the check was
  lost even if a later mention was real. Now every mention is quote-checked on its own, groups are checked with all
  mentions present (a group = label + quote), and `evidence.merge_mentions()` keeps one entry per skill: strongest
  level, a group dropped when one of its skills is also asked for on its own. Groups that share a skill are NOT
  joined ("any of Python, Java, C#" would count a Java-only student as meeting both = false "has it"); the shared
  skill stays in its first group, so a false gap is the accepted error (precision first).
- `scripts/tools/count_shared_groups.py` (read-only, no Groq): upper bound on how many ads offer one skill in two
  either-or choices, to report that limitation with a number.
- New `app/services/job_skill_store.py`: check + merge + save, shared by `fetch_live_jobs.py` and
  `extract_job_skills_v2.py`, so both save identical skills.
- `fetch_live_jobs.py` uses the evidence extractor (quotes, type, level, either-or groups; `extracted_by` =
  the prompt version, so `--all-live` skips these jobs), extracts before writing the job, saves job + skills in one
  commit, needs ≥ 3 checked hard skills, and stops cleanly at Groq's daily limit (`--use-cache` resumes).
- Tested without Groq (stand-in model): 8 merge cases (case 5: Java-only student no longer counted as meeting both choices) × 20 shuffled orders; fetcher on a test database (limit hit
  on day 1, resume on day 2, no job without skills); bulk script dry run, `--save`, resume, `--undo`.

## 2 Oct 2026 — Training set v2: candidates and label merge (labelling in progress)

- (this commit) `build_pairs_skillmap.py`: 1,200 candidate pairs from 2,348 SkillMap job skills (close 650, word-overlap
  hard negatives 350, far 100, abbreviation merges 100), each in both orders (2,400 rows); all 511 reference-set skill
  keys left out. Abbreviation pairs have a median SBERT cosine of 0.29, i.e. SBERT does not see "WAF" = "Web
  Application Firewalls".
- `judge_reference_pairs.py`: `--pairs`, `--out-dir`, `--batch`, so the same blind judges label the v2 pairs.
  Training judges are gpt-oss-120b and Qwen3.8-27B; Claude, the third judge of the test set, stays out of training.
- `merge_training_labels.py`: keeps a pair only if both judges give the same label in both orders and the orders
  mirror; BROADER → RELATED; output in the v1 format for the notebook. Labelling runs over several days (free Groq
  tier, 200k tokens per model per day; 678 / 2,400 rows by gpt-oss on day 1).
- Safe save in `judge_reference_pairs.py` (temporary file, then swapped in), so an interruption can never leave a
  cut-off label file. Qwen labels complete (2,400 / 2,400); gpt-oss 838 / 2,400.
  
## 2 Oct 2026 — Abbreviation dictionary (A8 add-on)

- (this commit) `scripts/pipeline/find_abbreviations.py`: short form ↔ long form pairs ("RAG" = "Retrieval-Augmented
  Generation") from 2,660 job ads (Schwartz & Hearst 2003 letter check, word initials first) and ESCO alternative
  labels; spelling variants grouped; only meanings a SkillMap skill uses (270). 66 auto (one meaning, ≥ 2 ads), 204
  judged by gpt-oss-120b (usual meaning in ICT ads?), every proposed pair checked by Qwen3.8-27B; merged only if
  both agree, at most one meaning per short form → 155 merges (models disagreed on 22). Author blind check of 20
  merged pairs: 19 agree (95%). Merges written to `skill_merge_overrides.json`; fixes duplicates such as LLMs /
  Large Language Models within one ad.

## 2 Oct 2026 — Reference-set result: the v1 relationship model does not beat cosine on real pairs

- (this commit) `merge_reference_labels.py`: three judges merged; Fleiss' κ 0.47; 204 unanimous pairs (79 SATISFIES,
  30 RELATED, 95 NOT), 374 with a 2-of-3 majority. Author spot-check of 50 unanimous pairs: 40 agree, 5 disagree,
  5 unsure (89% of decided); all 5 disagreements are general → specific pairs (e.g. project management → IT Project
  Management) that the guide labels BROADER (= NOT) and the author sees as RELATED.
- `evaluate_reference.py` on the 204 unanimous pairs: cosine macro-F1 0.575, "has it" precision 0.58 / recall 0.79,
  45 false "has it"; **model (esco_onet, 10 epochs) macro-F1 0.416, precision 0.49 / recall 0.96, 79 false "has it"**,
  and only 63% right on clearly unrelated pairs (< 0.55). The 374-pair set shows the same. The model is
  overconfident on pairs that share words (Backlog management → Log management 0.99), so a confidence threshold
  does not help (precision 0.52 at 0.9). Cause: trained on ESCO/O*NET phrasing with easy negatives (domain shift).
  Not used in the app; next: training set v2 from SkillMap's own skill names with hard negatives.
- Stage 1 v8 on 10 unseen live ads (seed 7, appended to `stage1_dryrun_evidence-v8.csv`): every sentence answered in
  all 10 ads, 0 quotes rejected, about 31 skills per ad. Seen: duplicates within an ad (LLMs / Large Language Models)
  and over-split lists (projector, speaker, microphone…) → to measure in E1.
  
## 2 Oct 2026 — Reference set of real SkillMap pairs (Stage 2B), three judges

- (this commit) `scripts/skill_relations/sample_reference_pairs.py`: 400 pairs "module skill → job skill" from the
  database, picked per SBERT cosine band instead of at random (real matches are rare among 209 × 7,018 candidate
  pairs), skills seen in training and same-A8 pairs left out, at most 3 pairs per skill, rows shuffled. Band sizes
  saved for weighting (0.85+ 69 · 0.75–0.85 255 · 0.65–0.75 784 · 0.55–0.65 2,292 · < 0.55 1,463,272), so results
  are reported per band and any overall figure is weighted. Output `data/skill_relations/reference_pairs_v1.csv`.
- `scripts/skill_relations/judge_reference_pairs.py`: one LLM judge per run with the label guide (names only).
  Judges: Claude (labelled in the chat, `label_claude.csv`), Qwen3.8-27B on Groq (`label_qwen.csv`) and
  gpt-oss-120b on Groq (`label_gpt_oss.csv`).
  Gemini was planned but dropped as a judge (3.8 Flash overloaded, 2.5 Flash retired for new users, flash-lite too
  small) and stays on job-description formatting only. Agreement: Fleiss' κ 0.47 (moderate; pairwise Cohen's κ
  0.40–0.53); 204 / 400 pairs unanimous on the 3 training classes (high-confidence set), 374 with a 2-of-3 majority.

## 1 Oct 2026 — Small fixes

- d24d998: Job Matches sort hints in plain words ("Most skills matched" no longer says "required", since jobs
  with no required skills are scored on their listed ones). CHANGELOG: v1 pair counts corrected to 6,101
  (4,242 / 901 / 958).
- (this commit) This entry, left out of d24d998.

## 1 Oct 2026 — Skill relationship model: first training run (Colab)

- (this commit) Trained on `pairs_esco_onet_v1.csv`, 3 seeds. Test macro-F1: SBERT cosine (today's method) 0.490;
  model 4 epochs 0.744 ± 0.006; **model 10 epochs 0.770** (seeds 0.770 / 0.770 / 0.769). Epochs chosen on val,
  not test (best val mean 0.763 → 0.780); val plateaus after ~epoch 5, so the limit is the data (noisy ESCO/O*NET
  labels), not training length. SATISFIES precision 0.87 → 0.84, recall 0.52 → 0.78. Direction test (268
  NARROWER/BROADER pairs): model 0.750, cosine 0.500 (cosine scores both orders the same).
- Results in `docs/evidence/relation_model/` (`esco_onet_4epochs.json`, `esco_onet_10epochs.json`). The trained
  model (`backend/data/relation_model_esco_onet/`, ~90 MB) is not in git; rebuild it with the notebook.
- `make_notebook.py`: default 10 epochs (was 4).

## 1 Oct 2026 — Skill relationship model: training set v1 from public data + notebook

- (this commit) **No LLM needed for a first model** ("distant supervision": labels from existing expert data).
  `scripts/skill_relations/build_pairs_esco_onet.py` builds 6,101 pairs from ESCO v1.2.1 (digital skills: synonyms = SAME,
  skill → broader skill = NARROWER, skill relations and siblings = RELATED), O*NET 31.0 Software Skills (hot
  technologies → their software category = NARROWER, tools in the same small IT category = RELATED), A8's
  verified same pairs, and random unrelated pairs (DIFFERENT); BROADER = NARROWER reversed. Split by skill
  (hierarchy pairs follow the parent; negatives drawn within a split): 4,242 train / 901 val / 958 test.
  Ambiguous ESCO "related" pairs where one name contains the other ("perform data mining" / "data mining") are
  dropped. Known noise: some non-ICT ESCO skills, loose synonyms, broad O*NET categories; negatives are easy.
- `scripts/skill_relations/train_relation_model.ipynb` (Colab): SBERT cosine baseline (0.7 / 0.6) vs a cross-encoder
  fine-tuned from the app's all-MiniLM-L6-v2 (3 classes, class weights, best epoch on val, 3 seeds); reports
  macro-F1, confusion matrix and a direction test (NARROWER vs the same pair reversed). Tested end to end on CPU
  with a tiny stand-in model.

- Naming: folders and files named by purpose like the rest of the repo (`scripts/skill_relations/`,
  `data/skill_relations/`), not by the plan's stage numbers; `docs/stage2_label_guide.md` renamed to
  `docs/skill_relation_label_guide.md`. Pairs are now built in a fixed order (Python sets were iterated in a
  different order on every start), so every run gives the same file: 6,101 pairs.

- Fixed: `build_pairs_esco_onet.py` read `skill_merges.json` without `encoding="utf-8"`, so on Windows one
  A8 name came out garbled ("Wiâ€‘Fi management"); found by running the script on Windows and comparing files.

## 1 Oct 2026 — Stage 3A revised: unspecified skills are a fallback

- (this commit) The coverage % now counts **required** hard skills only. Unspecified skills are used only when an
  ad requires none ("of listed skills"), and preferred only when it has neither ("of preferred skills"). Evidence
  (v8 dry run, 6 unseen ads): sentence-by-sentence extraction labels most duty phrases "unspecified" ("URL
  structure", "Escalation management"; ~40 in one ad), which diluted the % for every student; on NEXTDC × 4 the
  required skills were near-identical (18/18/18/22) while the items that changed between runs were all
  unspecified. Old skills without a level still count as before (40-response regression identical); tested on
  seeded jobs with required, unspecified-only and preferred-only skills.

## 1 Oct 2026 — Fix plan, Stage 1: sentence-by-sentence extraction (v7)

- (this commit) The second "what did you miss" pass (v6) did not help: NEXTDC × 3 gave 39, 24 and 12 hard skills
  (mean Jaccard 0.44 vs 0.43 before; `docs/evidence/stage1_dryrun_evidence-v6.csv`). The first pass stops part-way
  through the ad at random, and the second pass repeats that randomness. v7 sends the ad as numbered sentences,
  each with its section heading, and the model must answer for every sentence number; code checks the numbers,
  re-asks only for skipped sentences and prints "sentences answered: X/Y". Long ads go in batches of 45.
  `evidence._segments(include_headings=True)` keeps heading-like lines (a short "Python, SQL, Docker" line was
  being dropped as a heading), and "Desirable: Kafka." with text after the colon is no longer a heading.
- v8, the actual cause: NEXTDC × 3 on v7 gave 2 / 34 / 3 hard skills. The two bad runs were exactly the ones with
  Groq "Failed to validate JSON" errors and answered only 8 and 9 of 34 sentences; the good run answered 34 of 34.
  gpt-oss is a reasoning model whose hidden reasoning shares the output budget (Groq docs: the default "may be
  too low for complex reasoning"), so long reasoning cuts the JSON short. Now `max_completion_tokens=16384` and
  `reasoning_effort="low"` (dropped if Groq refuses it), and each call reports finish reason and output tokens
  ("calls: stop/1234") so a cut-off answer shows up in the dry run.
  Result (NEXTDC × 3): 34 of 34 sentences answered in every run, no cut-off answers; hard skills 33 / 47 / 44,
  mean Jaccard 0.71 (was 0.43), 29 in every run. The remaining differences are granularity (product models such
  as Juniper EX / QFX listed in two runs) and duty-like items (config backup, bulk changes). The stability report
  now also shows the required + unspecified skills alone, the ones the coverage % counts.

## 1 Oct 2026 — Fix plan, Stage 2: label guide

- (this commit) `docs/stage2_label_guide.md`: one written rule set for SAME / NARROWER / BROADER / RELATED /
  DIFFERENT (student skill → job skill: "would a recruiter accept that having A means having B?", asked both
  ways), tie-break rules (cautious label wins), 14 worked examples. Used by the LLM labelling prompt, the three
  judges of the reference set and the author's spot-check, so labels mean the same thing everywhere.

## 1 Oct 2026 — Fix plan, Stage 3A: how job skills count

- (this commit) **Required skills = the shown %; the rest shown apart** (`app/services/job_requirements.py`, used
  by Job Matches and Job Detail). Coverage counts hard skills that are required or unspecified; an either-or
  group ("C# or Java") counts once, met by any member. Preferred skills: a "Nice-to-have skills" box on Job
  Detail (bonus, not in the %) plus a small ranking bonus (at most +0.05, less than one level step). Skills the
  role will teach and soft skills are left out of the % and not listed (her review: "you'll learn on the job"
  reads oddly; soft skills are already in the description). Skill Gap headings say "Required skills you're
  missing / you have". A job with no required skills is scored on its preferred ones ("of preferred skills"). Skills extracted before Stage 1 have no level, so they count as
  before: the 40-response regression (old vs new code, same data) is identical. Tested on seeded jobs with
  levels and in the browser. Research: references.md "Scoring must-have vs nice-to-have".

## 1 Oct 2026 — Fix plan, Stage 1: job skills with evidence

- (this commit) **Saving the new extraction** (`extract_job_skills_v2.py --save`, not run on the real data yet):
  replaces a job's skills with the checked ones (one row per skill by A8 key, strongest level kept), copies
  the old rows once to `job_skills_pre_stage1` so `--undo` can restore them, and keeps the old skills when the
  new extraction has fewer than 3 hard skills. `--all-live` resumes where it stopped and ends cleanly at Groq's
  daily limit. Fixed: the reject loop reused the run counter `r`. Tested on a test database with a stand-in
  extractor (save, too-few-skills, daily limit, resume, undo).
- (this commit) `compare_scoring.py`: output labels follow the thresholds (they still said "sbert >= 0.8" and
  "0.6-0.79" while the code uses 0.7); found by an external review.
- (c0379d5) **Dry run of evidence-based job extraction** (`scripts/pipeline/extract_job_skills_v2.py`, no
  database writes). The LLM must return each skill with a verbatim quote from the ad, its type (hard / soft) and
  level (required / preferred / trained / unspecified), using Groq's strict JSON schema. `app/services/evidence.py`
  checks each quote is in the ad (fuzzy, 85%, because LLMs tidy text when quoting) and rejects skills without one,
  and reads cue words in the quote's sentence and section heading to flag level disagreements. Tested on the Nokia
  ad text: an invented "Troubleshooting" is rejected, reworded quotes still match, headings like "Nice to have:"
  and "What You'll Learn" set the level of the list under them.
- Prompt v2 after the first dry run (10 live ads: 249 skills, 9 rejected, ~2× the old count). v1 listed duties
  ("Escalation", "Research"), work conditions ("Willingness to travel"), generic parents ("Programming language"
  next to Python) and joined quotes with "..." (so Splunk, Docker and others were rejected though they are in
  the ad). v2 adds a rule for each; the quote check now splits on "..." and needs every part in the ad. The dry
  run reads the full live text from `data/live_jobs_cache.json` (the database copy is cut at 6,000 characters).
- Prompt v3 after the Nokia re-run (29 skills, 0 rejected): team and track names ("Customer Engineering",
  "Service Delivery"), personality traits ("Curiosity", "Self-driven") and one idea listed twice ("Automation" +
  "Network automation") are now excluded; what a graduate programme covers counts as "trained". `--print-ad`
  prints the checked ad text.
- Prompt v4 after 20 more ads (seeds 42 and 7: 383 skills, 0 rejected, ~19 per ad; the "..." fix kept Splunk,
  Docker, Kubernetes): ads often accept alternatives ("C#, Python, or equivalent", "OSCP or CREST CRT"), and
  listing each as a separate skill gave a student with one of them a false gap for the other. Each skill now
  has `alternative_group`; a group is kept only if its members quote the same words and those words offer a
  choice ("or", "such as", "e.g."), otherwise each skill counts on its own. Dry-run CSV is now one file per
  prompt version.
- Prompt v5 after the v4 re-run (seed 7: 167 skills, 13.1 hard-skill requirements per ad, 5 either-or groups,
  all correct): recall fell (NEXTDC Network Engineer 22 -> 5 skills; Nokia's programme content dropped). Cause:
  v2 had removed v1's "list every skill the advert asks for or will teach", leaving only "do not list" rules.
  Restored. `--repeat N` extracts the same ad N times and reports stability (Jaccard of hard skills);
  `--company` picks one ad when titles repeat.
- v6, a second "what did you miss" pass (gleaning, Edge et al. 2024). v5 fixed the prompt (Nokia: programme
  content now "trained", no tracks or traits) but `--repeat 3` on the NEXTDC ad gave 14, 8 and 31 hard skills
  (Jaccard 0.43, 8 in every run): runs stop early at random. The second pass shows the model its own list and
  asks only for missing skills; each item records its pass, so the gain is measurable. `--no-glean` for one pass.
- Storage (same commit): `job_skills` gets `evidence_quote`, `level`, `skill_type`, `match_score`
  (`migrations/migrate_add_job_skill_evidence.py`, plus the index on `job_id` from F15). Full ad text:
  `scripts/tools/restore_full_descriptions.py` puts back the text cut at 2,000 / 6,000 characters, and
  `fetch_live_jobs.py` no longer cuts new live ads. Tested on a fresh database with the old table layout:
  migration safe to rerun; only cut-off copies of the same ad are replaced; second run changes nothing.

## 30 Sep – 1 Oct 2026 — Only skills you have count (step 2)

- (this commit) Comments and evidence updated to the 0.7 threshold used since `7aea173` (they still said 0.8).
- `7aea173` **Threshold 0.7, not 0.8**: on the Nokia job (about 7 of 12 skills really held) 0.6 counted 9 (2 wrong),
  0.8 counted 2 (missed 5), 0.7 counts 6 (1 wrong); the labelled 0.70-0.79 band was 15 of 16 at least mostly right.
  Plus the audit fixes: Dashboard message when nothing is missing, full skill name on hover, chatbot stops re-asking
  on an empty profile, dead code removed, script guards.
- `0cb287e` **Coverage counts only skills the student has**: the same skill (A8) or SBERT above the threshold. Before,
  any skill at 0.6 counted, and 52% of all matches were only related (0.6-0.79); in a labelled sample only 9 of 60 related
  pairs were the same skill, while 29 of 30 pairs at >= 0.8 were (`docs/evidence/step2_scoring_summary.txt`,
  `step2_related_sample_labels.csv`). Partial credit (0.25-0.5) was rejected: any value is a judgement that can't be
  measured without manual labels. **Skill Gap is now strict and plain**: skills you have (with the module and grade
  they come from, "via X" when worded differently) and skills to learn, with no "partly covered" / "builds on" reasons
  and no "Also mention in your CV" (weak explanations mislead users, Papenmeier et al. 2019). Related knowledge still
  lifts a job in Best fit via profile similarity. Dashboard: "Openings you align with" replaced by **"Skill to learn
  next"** (the skill missing most often in your top 20 matches; `skills_to_learn` in `/recommend/`). Job Matches no
  longer shows a saved old list (always fetches fresh, keeps the last search); the chatbot fetches its top jobs itself.
- `2108fd3` `scripts/tools/compare_scoring.py`: coverage under different rules for which matches count, sensitivity
  table, random sample of related pairs (`docs/evidence/step2_related_sample.csv`, labelled in `..._labels.csv`).

## 30 Sep 2026 — Skill normalisation (A8)

- `13641f3` **A8 layer 2**: `scripts/pipeline/decide_skill_merges.py` asks gpt-oss-120b (via Groq, temperature 0)
  whether pairs of close skill names are clearly the same skill ("SQL Server" = "MS SQL Server"; "CSS" ≠ "HTML/CSS").
  Answers are saved in `data/skill_merges.json` so each pair is asked once; resumable; stops at Groq's daily limit.
  All 1,777 pairs asked: 634 judged the same. **Blind test** of the harder pairs (Claude labelled 75 pairs without
  seeing the answers, `docs/evidence/a8_llm_eval.csv`): 41 of 50 "same" answers right (**precision 82%**, target 95%);
  errors were narrower names ("Dart" vs "Flutter Dart"), versions ("HTML5" vs "HTML"), look-alikes ("Flow Control"
  vs "control flow") and different activities. So `--verify` adds a second, stricter check of every "same" pair
  (Chain-of-Verification); a pair is merged only if both checks say "same". After `--verify`: 349 pairs kept. Fresh
  blind test of 50 kept pairs (`docs/evidence/a8_llm_eval_verified.csv`): 49 right (**precision 98%**). Trade-off:
  stricter means some real synonyms stay separate (lower recall), which is the safer error for gap analysis.
  **A8 now used in matching.** `canonical_key()` in `app/services/skill_names.py` = rule key + verified LLM merges
  (groups are never chained across a pair judged different; human decisions in `data/skill_merge_overrides.json`
  win). The graduate profile, job skills (duplicates in one job removed) and the skill gap page all compare by it:
  a job skill with the same canonical key as a graduate skill counts as a direct match, whatever SBERT says.
  A merged skill keeps every spelling (`SkillEvidence.spellings`) and each one is compared, so merging never loses a
  match (keeping only one spelling had dropped a Nokia job from 9/12 to 8/12 on her profile).
  `scripts/tools/compare_match_pages.py` shows, for one job, each skill's best match on both pages.
  Also fixed: "Node.js Development" and "Vue.js framework" now get the same key as "Node.js" and "Vue.js".
- `78b7409` **A8 analysis.** `scripts/tools/check_skill_mapping.py --taxonomy`: mapping the 8,305 skill names onto the
  ESCO-based taxonomy matched only ~15% of skill uses exactly, and SBERT suggestions never reached 95% precision in
  any similarity band (110 labelled rows, `docs/evidence/a8_mapping_sample_labels.csv`, `a8_taxonomy_summary.txt`).
  So A8 groups the database's own skill names instead: rules in `app/services/skill_names.py` ("Power BI" = "PowerBI"
  = "Microsoft Power BI", "React JS" = "React", "Python programming" = "Python"); the default report shows the
  groups and counts the close pairs an LLM check would need.
  First run on her data: 9,483 names → 7,828 skills (1,655 spellings merged). 40 random merges checked: 39 clearly
  the same, 1 arguable ("Linux development" → Linux) (`a8_rule_merge_sample_labels.csv`). Two rule bugs found in the
  top groups and fixed: "Microsoft Teams Collaboration" was merged into "Team Collaboration" (vendor prefix now dropped
  only for listed products such as Excel, Power BI, Kafka) and "Methodologies" ≠ "Methodology" (plural "-ies" added).

## 29 Sep 2026 — Project structure for all three roles

Files moved with **names unchanged** and history kept (`git log --follow <file>`).

- (this commit) **ICT title rule tuned on the first generated-query dry run** (494 results, `docs/evidence/generated_queries_dryrun.txt`).
  Now kept: plurals ("System Engineers"), service desk, firewall, ERP spelled out, tech support, agile / scrum / product owner.
  Now skipped: electrical, mechanical, power-systems and similar engineering titles, unless they also name software work.
  11 of 245 titles seen that day changed, all as intended.
- `32b2415` **Live-job queries generated from market data**, replacing the hand-written list.
  `scripts/live_jobs/generate_live_queries.py` reduces each 2024 JobStreet ICT title to its role ("Senior Java Developer
  (KL)" → "java developer"; manager and lead titles, non-ICT and one-word roles left out), takes the top role of every ICT
  subcategory, then fills the budget with the most common remaining roles, skipping roles that only add words to a chosen
  one ("IT support executive" after "IT support"). The list is saved to `data/live_job_queries.json`, which
  `fetch_live_jobs.py` reads. The job level and ICT title rules moved to `app/services/job_titles.py` so the API, the
  fetcher and the generator use the same rules.
- `32b2415` `scripts/tools/remove_non_ict_jobs.py` removes non-ICT live jobs saved before the title check (e.g. a marine
  engineering "Graduate Programme" that the A7 entry-level ranking had lifted to the top). Job level now also reads plural
  titles ("Internships", "Graduate Trainees") as entry level.
- `32b2415` **Live jobs must have an ICT title.** Broad queries such as "IT intern" also returned electrical, HR and
  finance jobs, which would have been saved under an ICT subcategory. `fetch_live_jobs.py` now skips a job whose title has
  no ICT word (software, developer, data, network, IT, …) before Groq sees it, and lists each skipped title. Jobs already
  saved are not affected.
- `b2ca3f5` **Job level on every match** (A7, F10). The level is read from the title, checking the most senior first
  (so "Senior Associate" is senior, not entry level), and "intern", "internship", "fresh graduate" and "graduate programme"
  now count as entry level; "specialist" no longer counts as senior. Job Matches and the Dashboard tag each job as
  Entry level / Senior / Lead / Manager (no tag when the title doesn't say). Senior roles are **ranked lower, never hidden**:
  the level penalty now applies to the whole Best-fit score instead of only its similarity half.
- `b119d65` **Graduate-level job queries** (A7): `fetch_live_jobs.py` adds 10 Malaysian queries (junior developer,
  fresh graduate IT, IT intern, junior data analyst / network engineer / QA tester, technical support graduate, Android iOS
  developer, software engineer in Penang and in Johor), so more live openings suit fresh graduates. "mobile app developer"
  removed (0 usable jobs). 32 queries in total. Superseded by `32b2415`: most of these returned
  non-ICT or duplicate jobs, which led to generating queries from market data.
- `947b39c` **Duplicate live jobs (F9).** One rule for "same job" (title + company + location, ignoring case,
  punctuation and spacing) in `app/services/job_keys.py`. `scripts/tools/remove_duplicate_jobs.py` lists duplicates and deletes
  the extra copies after confirmation, keeping the most recently posted one. `fetch_live_jobs.py` now also skips a posting
  already saved under another id (e.g. from another publisher), and saves each skill only once per job.
- `e0c3423` Small fixes: Gemini AFC warning off, `ModuleSkill.extracted_by` default removed (every script sets
  the real label), unused import, script and migration usage lines updated to the new paths; README and this changelog.
- `536252d` Unused `UserSkillCache` model removed; `migrate_drop_user_skills_cache.py` drops its table.
  A11 run outputs moved to `docs/evidence/` (`a11_run.txt`: all 40 modules old vs new; `dryrun.txt`: the reviewed dry run).
- `8f5a2cd` Backend: scripts grouped by purpose in `backend/scripts/` (`pipeline/`, `live_jobs/`, `tools/`), migrations
  moved to `backend/migrations/`; unused `nlp/recommender.py` and two old test scripts removed. `password_reset_otps`
  kept for the planned forgot-password feature.
- `1f044d7`, `0f1a167` Frontend: pages grouped by role in `src/pages/auth/` and `src/pages/student/` (`employer/` and
  `admin/` to follow); unused `Navbar`, `JobCard`, `SkillBadge`, `Modules` page, `hero.png`, `icons.svg` removed.
- `e4c9912` Module skill prompt keeps the level the description states (A11). Re-extraction run on all 40 modules:
  **468 → 244 skills**; old skills kept in `module_skills_name_only` for comparison.

## 28 Sep 2026 — Phase A: one skill profile, honest module skills

- `c20d8ca` Job description **formatting** (display only) moved from Groq to **Gemini** to save Groq's daily
  limit. All **skill extraction** stays on gpt-oss-120b via Groq, so module and job skills are worded consistently.
- `02fe5cb` **Module skills from the descriptor, not the name** (A11). The old extraction sent only the module
  name, so skills were guessed from the title (e.g. NumPy / Pandas for an intro Python module). New prompt uses
  name + description; `reextract_module_skills.py` added. Dashboard: "Openings you align with" replaces the raw
  skill count. `check_skill_profile.py` diagnostic added.
- `944ddb4` **Dashboard loads its summary from the backend** (A10), same request as Job Matches, so the top 3 always agree.
- `c347a02` **One shared Graduate Skill Profile** (A1, A9): `app/services/skill_profile.py` used by Job Matches,
  Skill Gap and the chatbot; thresholds defined once; profiles with only projects/certifications now work.

## 27 Sep 2026 — Live jobs, audits, embedding cache

- `500bc4e` Second audit fixes (thread-safe embedder, session-expiry handling, input limits).
- `4cee51d` SBERT **embedding cache** saved to disk: restarts no longer re-embed ~2,400 jobs.
- `9df0b1b` First audit fixes F1–F7, F12 (e.g. login required on LLM endpoints, job cache syncs without restart).
- `aff1b5d`, `3aacfe4` Job Matches shows **live jobs only**; one visible score everywhere = **skill coverage**.
- `36c0a7e` **Live jobs via the JSearch API** with trusted-source filtering and real "Apply on …" links
  (migration `migrate_add_live_job_columns.py`).
- `627f2e2`, `0e747bf` Job Detail: evidence source for each matched skill ("Show where these come from").

## 22–26 Sep 2026 — Explainable skill gap, saved grades

- `f6be34b`, `55159a5` Evidence levels on Job Detail (Direct / Related / Partly covered / Missing).
- `f38fb11`, `ec6e8f1` Skill gap reads saved modules from the database; each gap explains why it is missing.
- `91b531f`, `018ba05`, `fdc5f79` Recommendation: pre-computed skill vectors, seniority penalty, subcategory filter, hybrid ranking score.
- `710e02e` Module grades saved per student (`user_modules`), password-reset table (migration `migrate_phase1.py`).
- `78676fd`, `a57184a`, `d811095` Modules tab: grades, unsaved-changes warning.

## 20–21 Sep 2026 — Profile and chatbot

- `0ec012c` **Chatbot** and **Profile** pages (projects and certifications with AI-extracted skills).
- `c64ebb4` 2024 job extraction sample raised from 1,000 to 6,000 jobs.

## 8–18 Sep 2026 — Sprints 1–5: foundation

- Sprint 5 (`3aa1c31` … `7591f39`): Tailwind UI, Dashboard, Job Matches, Job Detail, registration and login polish;
  `3307ca3` job description formatting (migration `migrate_add_formatted_description.py`).
- Sprint 4 (`1ae0d06`): skill gap analysis endpoint with **SBERT** semantic matching.
- Sprint 3 (`37e1124`): recommendation engine and API.
- Sprint 2 — **skill extraction, and why it is an LLM, not spaCy:**
  `05c0530` taxonomy of 463 skills from ESCO v1.2.1 + JobStreet ICT frequency ·
  `efd1958` **spaCy PhraseMatcher** extractor built first · `1dc68de` PhraseMatcher removed ·
  `62ec41d`, `6db6a8b` Gemini extractor (temperature 0) · `d29c4a5` module skills extracted via **Groq** ·
  `f256745` JobStreet cleaning: 8,092 ICT jobs.
- Sprint 1 (`53cf00a`, `e886c37`): FastAPI backend, JWT authentication, PostgreSQL.
