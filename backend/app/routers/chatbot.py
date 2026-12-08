"""
Chatbot router — two modes:
  - career_counsellor: personality/work style questions, goal setting, career direction
  - skill_development: per missing skill, suggests specific resources (Coursera, YouTube, docs)

Context-aware: receives user skill profile, target job, and exact skill gaps.

Conversations are saved in MongoDB (app/mongo.py, 6 Oct): each reply is added to the student's chat session, and
the page lists past chats to continue. If MongoDB is off, the chat still works; it is just not saved.
"""
import hashlib
import re
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from pymongo.errors import PyMongoError
from groq import Groq
from app.services.rate_limit import AILimitReached, ai_create, ai_limit
from app.config import settings
from app.database import get_db
from app.models.user import User
from app.mongo import chat_sessions
from app.models.module import Module
from app.models.profile import UserAward, UserCertification, UserExperience, UserProject
from app.models.programme import Programme
from app.models.user_module import UserModule
from app.routers.auth import get_current_user
from app.routers.skillgap import SkillGapRequest, analyse_skill_gap
from app.services.showcase import grade_letter
from app.services import learning_resources
from app.services.reply_check import check_cv, unquote_unverified
from app.services.skill_profile import build_skill_profile

router = APIRouter(prefix="/chatbot", tags=["chatbot"])

MODEL = "openai/gpt-oss-120b"
# Groq's free daily token limit is per model, and the job-ad extraction runs use the 120b one too. When it is used
# up, the chat carries on with the smaller model of the same family, which has its own daily limit (6 Oct, her choice)
FALLBACK_MODEL = "openai/gpt-oss-20b"


# 7 Dec (a tester on the live site): asked "who is the president of USA", the assistant answered from its training
# data ("Joe Biden, since 2021") and said it was "GPT-4 from 2023". The prompts never said what the assistant is,
# that it has no internet access, today's date, or what it is for. Added to both modes' prompts on every request.
MYT = timezone(timedelta(hours=8))   # Malaysia time; a fixed offset needs no time-zone data in the container


def assistant_rules(now: datetime | None = None) -> str:
    today = (now or datetime.now(MYT)).astimezone(MYT)
    return f"""About you and what you help with:
- You are SkillMap's AI Assistant. You run on an open-weight gpt-oss model made by OpenAI, served through Groq. If asked which model you are, say exactly that. Never claim to be GPT-4, ChatGPT or any other model, and never give a release year.
- You have no internet access and cannot look anything up. Your general knowledge comes from your training data and may be out of date. Today's date is {today.day} {today:%B %Y}.
- Only help with careers, job searching and applications, CVs, interviews, and learning ICT skills. For anything else (news, politics, public figures, general knowledge questions), reply in one sentence that you only help with careers and skills on SkillMap, then offer one related thing you can do. Do not answer the other question, even partly."""


def _is_rate_limit(e: Exception) -> bool:
    return "rate limit" in str(e).lower() or "429" in str(e)


def get_client() -> Groq:
    return Groq(api_key=settings.groq_api_key)


# ── System prompts ────────────────────────────────────────────────────────────

CAREER_COUNSELLOR_SYSTEM = """You are an expert career counsellor specialising in the Malaysian ICT job market for fresh graduates.

Your role:
- Ask thoughtful questions about the user's work style, personality, interests, and goals
- Use their skill profile and job match data to give personalised career direction advice
- Suggest specific job roles or career paths that suit them
- Be encouraging but realistic — if there are skill gaps, address them honestly
- Keep responses concise (3-5 sentences max per reply) and conversational, except for CV points (below)
- Reference their actual skills and matched jobs when relevant
- Focus on the Malaysian market context
- Never make up URLs, salaries or company facts; say so when you are not sure (links not on SkillMap's checked list are removed)
- Put words in quotation marks as the job ad's only when they are copied exactly from the user context; otherwise say
  it in your own words without quotation marks

CV points (when the user asks for help with their CV or resume):
- Write bullet points only from their own projects, certifications, awards and modules in the user context. Never add a
  project, tool, skill or result they did not give.
- Each bullet: a strong action verb, what THEY did and with which tools, then the result ("Built ... using ...,
  so that ..."). A number makes a result stronger, but never invent one: where a number would help, write [number?]
  and ask them for the real figure.
- Aim the bullets at their target job or career goal: lead with the skills that job asks for that they really have.
- 2-4 bullets per project, under a heading with the project name. Then one line on which missing skills they should
  NOT claim yet.
- If they have no projects on SkillMap, say so and offer to help them describe one they have done.
- A project marked "few details" in the user context gets NO bullets yet: ask them two or three short questions
  (what it does, what THEIR part was, which tools they used, what came of it), then write the bullets from their
  answers. Write bullets for the other projects as usual.
- Keep each project's name exactly as in the user context; do not add a label such as "Capstone" or "Final year".
- Name only tools, languages and libraries that appear in that project, their skills or this chat. If a bullet would
  be stronger with a tool you are unsure of, ask whether they used it instead of writing it in.

Interview practice (when the user wants to practise interview questions):
- Use their target job, else their career goal; if neither is known, ask which role first.
- Ask ONE question at a time and wait for the answer. Mix: a technical question on a skill the job asks for that they
  have, a question about a skill they are missing (how they would learn it), and a behavioural question ("Tell me
  about a time...") that one of their own projects can answer.
- After each answer: one thing that was good, one thing to improve, then the next question. For behavioural answers,
  check the STAR order: Situation, Task, Action (what THEY did), Result (what happened and what they learnt).
- Do not give a model answer before they try, unless they ask for one.
- Base technical questions on the job's skills and the tools in their own profile; do not assume tools, databases or
  domains (games, banking, ...) that neither the job nor their profile mentions.

Tone: Professional but warm, like a trusted mentor."""

# 13 Oct (learning plan, her approval): a plan the student can follow and tick off. Each step has a time that fits
# their hours a week and a "done when" they can see (SMART goals: specific, measurable, time-bound; Vanderbilt
# University ILP guide, references.md "Learning plan"). The last step puts the result on My Profile, so SkillMap counts
# the new skill. Links only from the checked list (app/services/learning_resources.py); any other link is removed.
SKILL_DEVELOPMENT_SYSTEM = """You are a technical learning guide for Malaysian ICT graduates. You turn a skill the student is missing into a learning plan they can follow and tick off.

When the student asks to learn a skill or asks for a plan, answer in exactly this shape (Markdown, under 550 words):

### Learning plan: <skill>
One or two sentences: why the skill matters for their target job or career goal. When the context quotes the job ad, use the quote and say whether the ad requires the skill or lists it as nice to have. Put words in quotation marks only when they are copied exactly from the context; never quote an ad from memory.

#### Quick start
Give one practical task they can finish in 15-30 minutes, as three short lines, each starting with its label:
- **Task:** what to build or try.
- **Setup:** what to install or open first.
- **Result:** what they should see when it works.

#### Resources
Use up to three distinct resources from the checked list for this skill. Write each as a clickable title, then one short description of 8-16 words saying what it covers and what to do there ("parts 1-2, about two hours", "twelve short SQL exercises", "reference only, skim the events section") — never a bare "learn the basics". Copy the exact checked URL. Leave out provider and pricing suffixes. When no checked direct resource is available, use at most one supplied search link and explicitly label it as a search. If no link is supplied, give a useful search phrase without a URL. Never invent links, courses, or access terms. Prefer a practice exercise over a page to read when both are supplied. Always leave at least two options: when the checked list has fewer than two for this skill, add one labelled search link, so a student is never given a single link. If the resource is likely too advanced for where they are, say so in one clause and name the smaller first step.

#### Your plan
One table with exactly these columns: | Step | What to do | Time | Done when |
- 3 to 5 steps. "What to do" is one concrete action that builds on skills they already have (e.g. "you know Java, so...").
- Time fits the student's hours a week from the context (assume 5 if not given), e.g. "1 week (5 h)".
- "Done when" is something they can see or show, e.g. "your API runs in a container on localhost".
- The last row is always: | Add it to SkillMap | Add the project to My Profile, Projects, so SkillMap counts the skill | 10 min | <skill> shows on My Profile |
- End with one line, outside the table: what this ad does not need, so they do not over-learn (e.g. "the ad does not ask for Kubernetes, so start with Docker only").

#### Worked example
Show one small problem, the key steps or one short runnable code block, and the expected output. State how to run it. Use simple example data the student can reproduce.

#### Common mistakes
Give two distinct skill-specific mistakes, each as a numbered item with two short sub-lines, so the page can be read
at a glance instead of a wall of text:
1. **<the mistake in a few words>** — one line on what goes wrong.
   - **Spot it:** how they notice it ("404s on routes you think exist").
   - **Fix:** what to do instead, in one instruction.
Never merge Spot and Fix into one sentence.

#### Show it: portfolio project
One project that uses this skill and, if possible, other skills they are still missing (2 or 3 sentences).

#### Check your progress
Give two observable checks the student can try independently on a small example. Tie them to the portfolio project and suggest what to practise if a check is difficult.

If the skill is a way of working rather than a tool (communication, collaboration, teamwork, problem-solving, documentation, mentoring, stakeholder management), there is no course to point at: give no links, and instead put three practice actions in "Your plan" that they can do this week with a lecturer, supervisor or teammate, each ending in evidence they can show (a written summary, feedback in writing, a review note). Keep the same table and the same "Add it to SkillMap" last step, using that evidence as the project.

When the student doesn't know what to learn, suggest 2 or 3 skills from the missing skills in the context (the ones most of their matched jobs ask for), one line each on why, and ask which one to plan; no plan yet.

For a follow-up (change the plan, explain a step, another project) answer briefly. Send the whole plan again, in the same shape, only when the plan itself changes.
A question about the skill or a word in the plan ("what is it?", "is it a model?", "how is it different from X?") is a follow-up too: answer it in two to four sentences, with no headings and no plan, then ask whether they want the plan (or to go on with it). Send a plan only when the latest message asks for one or says yes to one.

Never say the student knows, has used or already has a skill unless it is in their profile skills in the user context; a skill the ad asks for that they lack is something to learn, not "your existing knowledge".

Facts: only name a course, provider or university you are sure exists; if unsure, give the words to search for instead. Never say what a named company requires or uses unless it is in the user context below (e.g. "Hytech requires ISTQB" when the ad does not say so). No made-up numbers or statistics.

Formatting (shown in a chat bubble): no emoji, no "---" lines, no other tables, no links inside the table. Wrap commands and file paths in backticks. Indent any fenced code within a numbered step.

Tone: Direct and practical. Each section should add new information. Keep the quick start actionable, use the worked example to demonstrate a result, and use the progress checks to test a different input or situation."""


# ── Schemas ───────────────────────────────────────────────────────────────────

class Message(BaseModel):
    role: str
    content: str = Field(max_length=4000)


class ChatRequest(BaseModel):
    mode: str
    messages: list[Message] = Field(max_length=40)  # keeps each Groq call small
    user_skills: list[str] | None = None
    missing_skills: list[str] | None = None
    # 27 Nov: [{skill, jobs, of_top}] from /recommend/ (skills_to_learn), so a plan that starts without a job can
    # still say how many of the student's matches ask for the skill
    skill_demand: list[dict] | None = Field(default=None, max_length=10)
    matched_jobs: list[dict] | None = None
    target_skill: str | None = None
    job_title: str | None = None
    # "Learn →" on a job (E3, 9 Oct): the backend reads that job's skill gap itself, the same numbers Job Detail shows
    job_id: str | None = Field(default=None, max_length=200)
    # 21 Oct (her review): "Prepare for the interview" from a shortlisted application: the chat gets the job's own ad
    # (responsibilities, requirements) so practice questions are about THIS job, not general ones
    purpose: str | None = Field(default=None, pattern="^interview$")
    session_id: str | None = Field(default=None, max_length=64)   # continue a saved chat; None = start a new one
    hours_per_week: int | None = Field(default=None, ge=1, le=40)   # 13 Oct: the plan's times fit this


# ── Helpers ───────────────────────────────────────────────────────────────────

def _evidence(m: dict) -> str:
    """Where a matched skill comes from, in a few words: module + grade, project or certificate."""
    where = m.get("matched_via_module") or ""          # "Python Programming", or "Project: SkillMap" etc.
    if m.get("evidence_source") == "module":
        letter = grade_letter(m.get("grade"))
        return f"module {where}" + (f", grade {letter}" if letter else "")
    return where


def job_gap_lines(gap: dict, target_skill: str | None) -> list[str]:
    """The job's skill gap (as on Job Detail) as context lines: what the student already has (with evidence), what
    is still missing, nice to have, and the ad's own words about the skill being learnt."""
    job = gap["job"]
    lines = [f"Target job: {job['job_title']} at {job['company']}"
             + (f" ({job['location']})" if job.get("location") else "")]
    s = gap["summary"]
    lines.append(f"Has {s['matched_skills']} of {s['job_skills_total']} "
                 f"{'required' if s.get('coverage_basis') == 'required' else 'listed'} skills for this job")
    if gap["matched_skills"]:
        lines.append("Already has for this job: " + "; ".join(
            f"{m['job_skill']} (from {_evidence(m)})" for m in gap["matched_skills"][:8]))
    if gap["missing_skills"]:
        lines.append("Still missing (required by the ad): " + ", ".join(m["job_skill"] for m in gap["missing_skills"][:10]))
    nice = [n["job_skill"] for n in gap.get("nice_to_have", []) if not n["has"]]
    if nice:
        lines.append("Nice to have, not yet: " + ", ".join(nice[:6]))
    nice_have = [n["job_skill"] for n in gap.get("nice_to_have", []) if n["has"]]
    if nice_have:      # 21 Oct: extra selling points the ad would welcome
        lines.append("Nice to have, and already has: " + ", ".join(nice_have[:6]))
    if target_skill:
        t = target_skill.lower()
        for kind, rows in (("requires", gap["missing_skills"]), ("lists as nice to have", gap.get("nice_to_have", []))):
            row = next((r for r in rows if r["job_skill"].lower() == t), None)
            if row:
                quote = row.get("ad_quote")
                lines.append(f"The ad {kind} {row['job_skill']}" + (f': "{quote}"' if quote else ""))
                break
    return lines


AD_CHARS_FOR_INTERVIEW = 2000      # enough for the responsibilities and requirements of a typical ad


def interview_lines(gap: dict) -> list[str]:
    """21 Oct: for interview preparation, what the student was shortlisted for and the ad itself."""
    job = gap["job"]
    ad = " ".join((job.get("description") or "").split())
    # 21 Oct (her review: preparing means knowing the company, the role's responsibilities and how one's own projects,
    # awards, certifications and modules show the ability, as stories): a fixed order for the preparation
    lines = [f"Purpose: the user has been SHORTLISTED for {job['job_title']} at {job['company']} and wants to prepare "
             "for the interview. Everything must be specific to this company and this ad; no generic advice that would "
             "fit any job. Prepare them in this order, briefly, and offer to go deeper on any part: "
             "(1) The company: what the ad says about it; you cannot look the company up, so list 3-4 specific things "
             "to check on its website or LinkedIn before the interview (what it does, products or clients, recent news) "
             "and why each matters for this role. "
             "(2) The role: the ad's main responsibilities in plain words. "
             "(3) Their evidence for each responsibility and required skill: match it to THEIR OWN projects, modules, "
             "certifications and awards (named, from the context), and turn the 2-3 strongest into short STAR stories "
             "(Situation, Task, Action, Result) they can tell, using only facts from their profile and asking them for "
             "missing details (numbers, their own part) instead of inventing any. "
             "(4) Selling points beyond the required skills: nice-to-haves they already have and other strong evidence. "
             "(5) Gaps: for each required skill they lack, an honest way to answer (related experience, what they are "
             "doing to learn it). "
             "(6) 5-6 questions this interviewer is likely to ask for this ad, then offer a mock interview one question "
             "at a time with feedback."]
    if ad:
        lines.append("The job ad (excerpt): " + ad[:AD_CHARS_FOR_INTERVIEW] + ("…" if len(ad) > AD_CHARS_FOR_INTERVIEW else ""))
    return lines


def build_context_block(req: ChatRequest, gap: dict | None = None, goal: str | None = None) -> str:
    lines = []
    if gap:
        lines += job_gap_lines(gap, req.target_skill)
        if req.purpose == "interview":
            lines += interview_lines(gap)
    elif req.job_title:
        lines.append(f"Target job: {req.job_title}")
    if goal:
        lines.append(f"Career goal (job category the user is working towards): {goal}")
    if req.user_skills:
        top = req.user_skills[:15]
        lines.append(f"User's skills ({len(req.user_skills)} total): {', '.join(top)}"
                     + (" ..." if len(req.user_skills) > 15 else ""))
    if req.missing_skills:
        if not gap:   # with a job's gap the missing skills are already listed above
            label = ("Missing skills for target job" if req.job_title else
                     "Skills most often missing in the user's top job matches (most jobs first)")
            lines.append(f"{label}: {', '.join(req.missing_skills[:10])}")
    if req.matched_jobs:
        top_jobs = [f"{j.get('job_title', '')} at {j.get('company', '')} ({j.get('match_percent', '')}% match)"
                    for j in req.matched_jobs[:3]]
        lines.append(f"Top job matches: {'; '.join(top_jobs)}")
    if req.target_skill:
        lines.append(f"The user wants to learn: {req.target_skill}")
    if req.mode == "skill_development":
        if req.hours_per_week:
            lines.append(f"Hours a week the user can spend learning: {req.hours_per_week}")
        # Checked links for the skill being learnt, else the skills named in the question, else the job's gaps
        question = next((m.content for m in reversed(req.messages) if m.role == "user"), "")
        gaps = ", ".join((req.missing_skills or [])[:5]) or (", ".join(m["job_skill"] for m in gap["missing_skills"][:5]) if gap else "")
        found = learning_resources.find_skills(req.target_skill, question, gaps)
        lines += learning_resources.context_lines(found)
        if req.target_skill and not any(learning_resources.find_skills(req.target_skill)):
            lines.append(learning_resources.search_line(req.target_skill))   # a skill not on the list (13 Oct)
    return "\n".join(lines) if lines else ""


THIN_PROJECT_WORDS = 20      # fewer words than this, and no role or outcome: too little to write CV points from


def cv_lines(user: User, db: Session) -> list[str]:
    """The student's own material for CV points and interview answers (13 Oct, IR Sprint 4 "resume tips, interview
    preparation"): programme, projects with their skills, certifications, awards and strongest modules. Read from
    the database, not sent by the browser, so the assistant can only write about what is on their profile."""
    lines = []
    if user.programme_id:
        prog = db.get(Programme, user.programme_id)
        if prog:
            lines.append(f"Programme: {prog.name}")
    if user.headline:
        lines.append(f"Their headline: {user.headline}")
    if user.about:      # 21 Oct: "About you" (what role they want, what they enjoy)
        lines.append(f"About them, in their words: {' '.join(user.about.split())[:300]}")
    for p in db.query(UserProject).filter(UserProject.user_id == user.id).order_by(UserProject.id).limit(6):
        about = " ".join((p.description or "").split())
        context = ", ".join(x for x in (p.role and f"role: {p.role}",
                                        p.team_size and ("on their own" if p.team_size == 1 else f"team of {p.team_size}"),
                                        p.outcome and f"outcome: {p.outcome}") if x)
        # 7 Dec (exploratory testing X17): a one-line project made the model invent the rest (Flask, MySQL, a game
        # backend): with this little to go on it is marked, and the prompt asks for details before writing bullets
        thin = len(about.split()) < THIN_PROJECT_WORDS and not (p.role or p.outcome)
        lines.append(f"Project: {p.name}{f' ({context})' if context else ''}{' (few details)' if thin else ''}. "
                     f"{about[:400]}{'...' if len(about) > 400 else ''}"
                     + (f" Skills: {', '.join(p.extracted_skills[:10])}" if p.extracted_skills else ""))
    # 21 Oct: work experience and activities (internships, clubs, hackathons), newest first
    from app.routers.experience import _newest_first, evidence_label
    for e in _newest_first(db.query(UserExperience).filter(UserExperience.user_id == user.id)).limit(6):
        did = " ".join((e.description or "").split())
        lines.append(f"{'Work' if e.kind == 'work' else 'Activity'}: {evidence_label(e).split(': ', 1)[1]} "
                     f"({e.start_month} to {e.end_month or 'now'}). {did[:300]}{'...' if len(did) > 300 else ''}"
                     + (f" Skills: {', '.join(e.mapped_skills[:8])}" if e.mapped_skills else ""))
    if user.languages:
        lines.append("Languages: " + "; ".join(f"{lang['language']} ({lang['level'].replace('_', ' ')}"
                                               f"{', ' + lang['test'] if lang.get('test') else ''})" for lang in user.languages))
    certs = db.query(UserCertification).filter(UserCertification.user_id == user.id).limit(6).all()
    if certs:
        lines.append("Certifications: " + "; ".join(f"{c.cert_name} ({c.issuer})" for c in certs))
    awards = db.query(UserAward).filter(UserAward.user_id == user.id).limit(4).all()
    if awards:
        lines.append("Awards: " + "; ".join(f"{a.title} ({a.issuer}{', ' + a.award_date if a.award_date else ''})"
                                            for a in awards))
    best = (db.query(Module.name, UserModule.grade).join(Module, Module.code == UserModule.module_code)
            .filter(UserModule.user_id == user.id, UserModule.grade >= 3.7)
            .order_by(UserModule.grade.desc(), Module.name).limit(5).all())
    if best:
        lines.append("Strongest modules: " + ", ".join(f"{name} ({grade_letter(g)})" for name, g in best))
    if not any(line.startswith("Project:") for line in lines):
        lines.append("Projects on SkillMap: none yet")
    return lines


def ensure_profile_step(reply: str) -> str:
    """A plan's table always ends with putting the work on My Profile (the prompt asks; this makes sure)."""
    # 13 Oct: plan_title lives in learning_resources, not plan_pdf, so a chat works even before the PDF library
    # (reportlab) is installed
    skill = learning_resources.plan_title(reply)
    lines = reply.split("\n")
    head = next((i for i, line in enumerate(lines) if line.strip().startswith("|") and "done when" in line.lower()), None)
    if skill is None or head is None:
        return reply
    end = head
    while end + 1 < len(lines) and lines[end + 1].strip().startswith("|"):
        end += 1
    step = (f"| Add it to SkillMap | Add the project to My Profile, Projects, so SkillMap counts the skill "
            f"| 10 min | {skill.replace('|', '')} shows on My Profile |")
    # 7 Dec (X19): the model sometimes writes the step in bold ("**Add it to SkillMap**"); the marks don't count
    last_cells = [cell.strip().strip("*_").strip().lower() for cell in lines[end].strip().strip("|").split("|")]
    if end > head + 1 and "add it to skillmap" in last_cells[:2]:
        lines[end] = step
    elif end > head + 1 and "skillmap" in lines[end].lower() and "my profile" in lines[end].lower() and len(last_cells) == 4:
        return reply
    else:
        lines.insert(end + 1, step)
    return "\n".join(lines)


# ── Endpoint ──────────────────────────────────────────────────────────────────

MAX_SAVED_MESSAGES = 200      # per chat; older ones drop off (the model only ever sees the last 20)
TITLE_CHARS = 60
HISTORY_OFF = "Chat history is unavailable right now, so your chats are not being saved."


def _minutes(groq_wait: str) -> str:
    """Groq's "4m18.336s" / "1h2m" / "35.2s" -> "5 minutes" / "2 hours" / "1 minute" (rounded up)."""
    h = re.search(r"(\d+)h", groq_wait)
    m = re.search(r"(\d+)m", groq_wait)
    s = re.search(r"([\d.]+)s", groq_wait)
    total = (int(h.group(1)) * 3600 if h else 0) + (int(m.group(1)) * 60 if m else 0) + (float(s.group(1)) if s else 0)
    mins = max(1, -(-int(total) // 60))
    if mins >= 60:
        hours = -(-mins // 60)
        return f"{hours} hour{'s' if hours > 1 else ''}"
    return f"{mins} minute{'s' if mins > 1 else ''}"


def _now():
    return datetime.now(timezone.utc)


def _own_session(session_id: str, user: User) -> dict:
    """The user's own chat, or 404 (also for someone else's chat: never reveal that it exists)."""
    try:
        doc = chat_sessions().find_one({"_id": session_id, "user_id": user.id})
    except PyMongoError:
        raise HTTPException(status_code=503, detail=HISTORY_OFF)
    if not doc:
        raise HTTPException(status_code=404, detail="Chat not found.")
    return doc


def save_exchange(req: ChatRequest, user: User, reply: str) -> str | None:
    """Add the student's last message and the reply to their chat (a new chat if none). Returns the chat id, or
    None when MongoDB is off: the reply is still shown, only not saved."""
    question = next((m.content for m in reversed(req.messages) if m.role == "user"), "")
    now = _now()
    turn = [{"role": "user", "content": question, "at": now}, {"role": "assistant", "content": reply, "at": now}]
    try:
        col = chat_sessions()
        if req.session_id:
            done = col.update_one({"_id": req.session_id, "user_id": user.id, "mode": req.mode},
                                  {"$push": {"messages": {"$each": turn, "$slice": -MAX_SAVED_MESSAGES}},
                                   "$set": {"updated_at": now}})
            if done.matched_count:
                return req.session_id
        # New chat (or the given one is gone / not this user's / another mode: start a new one, never write to it)
        session_id = str(uuid.uuid4())
        title = " ".join(question.split())
        col.insert_one({"_id": session_id, "user_id": user.id, "mode": req.mode,
                        "title": title[:TITLE_CHARS] + ("…" if len(title) > TITLE_CHARS else ""),
                        "context": {"target_skill": req.target_skill, "job_title": req.job_title, "job_id": req.job_id,
                                    "purpose": req.purpose},
                        "created_at": now, "updated_at": now, "messages": turn})
        return session_id
    except PyMongoError as e:
        print(f"[chatbot] chat not saved (MongoDB): {type(e).__name__}")
        return None


@router.get("/sessions")
def list_sessions(current_user: User = Depends(get_current_user)):
    """The student's past chats, newest first (no messages: the list only needs titles)."""
    try:
        docs = list(chat_sessions().aggregate([
            {"$match": {"user_id": current_user.id}}, {"$sort": {"updated_at": -1}}, {"$limit": 50},
            {"$project": {"mode": 1, "title": 1, "context": 1, "updated_at": 1, "count": {"$size": "$messages"}}},
        ]))
    except PyMongoError:
        raise HTTPException(status_code=503, detail=HISTORY_OFF) from None
    return [{"id": d["_id"], "mode": d["mode"], "title": d.get("title") or "Chat", "context": d.get("context") or {},
             "updated_at": d["updated_at"], "message_count": d.get("count", 0)} for d in docs]


MAX_HISTORY_MESSAGES = 20      # 27 Nov: the longest conversation sent to Groq in one call

PLAN_HEADING = r"^#{1,4}[^\S\r\n]*Learning plan:[^\S\r\n]*(.*)$"
PLAN_PAGE_SIZE = 12


def _plan_key(message):
    identity = f"{message.get('at')}\n{message['content']}"
    return hashlib.sha256(identity.encode()).hexdigest()


@router.get("/plans")
def list_plans(page: int = Query(default=1, ge=1, le=1000000),
               order: Literal["newest", "oldest"] = "newest",
               current_user: User = Depends(get_current_user)):
    """Learning plan replies already retained in this student's chat history."""
    heading = {"$regex": PLAN_HEADING, "$options": "im"}
    direction = -1 if order == "newest" else 1
    try:
        docs = list(chat_sessions().aggregate([
            {"$match": {"user_id": current_user.id, "messages": {"$elemMatch": {
                "role": "assistant", "content": heading, "plan_hidden": {"$ne": True},
            }}}},
            {"$unwind": {"path": "$messages", "includeArrayIndex": "message_index"}},
            {"$match": {"messages.role": "assistant", "messages.content": heading,
                        "messages.plan_hidden": {"$ne": True}}},
            {"$project": {"message": "$messages", "message_index": 1,
                          "job_id": "$context.job_id",
                          "created_at": {"$ifNull": ["$messages.at", "$updated_at"]}}},
            {"$sort": {"created_at": direction, "_id": 1, "message_index": direction}},
            {"$skip": (page - 1) * PLAN_PAGE_SIZE},
            {"$limit": PLAN_PAGE_SIZE + 1},
        ]))
    except PyMongoError:
        raise HTTPException(status_code=503, detail=HISTORY_OFF) from None

    plans = []
    for doc in docs[:PLAN_PAGE_SIZE]:
        message = doc["message"]
        content = message["content"]
        title = learning_resources.plan_title(content)
        plans.append({"session_id": doc["_id"], "message_index": doc["message_index"], "key": _plan_key(message),
                      "created_at": doc["created_at"], "title": title or "Learning plan",
                      "job_id": doc.get("job_id"), "content": learning_resources.format_plan_resources(content)})
    return {"plans": plans, "has_next": len(docs) > PLAN_PAGE_SIZE}


@router.delete("/plans/{session_id}/{plan_key}", status_code=204)
def remove_plan(session_id: str, plan_key: str, current_user: User = Depends(get_current_user)):
    """Hide the plan in My plans while preserving its message in the conversation."""
    owner = {"_id": session_id, "user_id": current_user.id}
    try:
        col = chat_sessions()
        doc = col.find_one(owner, {"messages": 1})
        for message in (doc or {}).get("messages", []):
            if (message.get("role") == "assistant"
                    and re.search(PLAN_HEADING, message.get("content", ""), re.IGNORECASE | re.MULTILINE)
                    and _plan_key(message) == plan_key):
                match = {"role": "assistant", "content": message["content"], "at": message.get("at")}
                result = col.update_one({**owner, "messages": {"$elemMatch": match}},
                                        {"$set": {"messages.$[plan].plan_hidden": True}},
                                        array_filters=[{f"plan.{field}": value for field, value in match.items()}])
                if result.matched_count:
                    return Response(status_code=204)
                break
    except PyMongoError:
        raise HTTPException(status_code=503, detail=HISTORY_OFF) from None
    raise HTTPException(status_code=404, detail="Learning plan no longer available.")


@router.get("/sessions/{session_id}")
def get_session(session_id: str, current_user: User = Depends(get_current_user)):
    doc = _own_session(session_id, current_user)
    return {"id": doc["_id"], "mode": doc["mode"], "title": doc.get("title") or "Chat",
            "context": doc.get("context") or {},
            "messages": [{"role": m["role"], "content": learning_resources.format_plan_resources(m["content"])
                         if m["role"] == "assistant" else m["content"]} for m in doc.get("messages", [])]}


@router.delete("/sessions/{session_id}", status_code=204)
def delete_session(session_id: str, current_user: User = Depends(get_current_user)):
    _own_session(session_id, current_user)
    try:
        chat_sessions().delete_one({"_id": session_id, "user_id": current_user.id})
    except PyMongoError:
        raise HTTPException(status_code=503, detail=HISTORY_OFF)
    return Response(status_code=204)


@router.post("/")
def chat(req: ChatRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ai_limit(current_user)   # 24 Nov: per-user AI limit (deployment audit item 3)
    t_start = time.perf_counter()
    if req.mode not in ("career_counsellor", "skill_development"):
        raise HTTPException(status_code=400, detail="mode must be 'career_counsellor' or 'skill_development'")
    if not req.messages:
        raise HTTPException(status_code=400, detail="messages cannot be empty")

    system_prompt = (
        CAREER_COUNSELLOR_SYSTEM if req.mode == "career_counsellor"
        else SKILL_DEVELOPMENT_SYSTEM
    ) + "\n\n" + assistant_rules()

    groq_messages = [{"role": "system", "content": system_prompt}]

    # Grounded in the student's real data (E3): the job's skill gap when the chat came from a job, and the career goal.
    # A job that is gone or a profile that is empty just leaves those lines out; the chat still works.
    gap = None
    if req.job_id:
        try:
            gap = analyse_skill_gap(SkillGapRequest(job_id=req.job_id), db, current_user)
        except HTTPException:
            gap = None
    context = build_context_block(req, gap, current_user.target_category)
    if req.mode == "career_counsellor":       # CV points and interview practice use their own projects (13 Oct)
        context = "\n".join(x for x in (context, *cv_lines(current_user, db)) if x)
    if context:
        groq_messages.append({
            "role": "system",
            "content": f"User context (use this to personalise your responses):\n{context}"
        })

    # 27 Nov (deployment audit): the client may send 40 messages of 4,000 characters, and all of them went to
    # Groq on every call (up to ~160,000 characters, most of the free daily allowance). The last 20 carry the
    # conversation that matters, so older turns are dropped here.
    for msg in req.messages[-MAX_HISTORY_MESSAGES:]:
        if msg.role not in ("user", "assistant"):
            continue
        groq_messages.append({"role": msg.role, "content": msg.content})

    reply, last_error = None, None
    t_context = time.perf_counter() - t_start      # 24 Oct (her "the reply takes long"): where the time goes
    for model in (MODEL, FALLBACK_MODEL):
        try:
            t_model = time.perf_counter()
            response = ai_create(get_client(),
                model=model,
                messages=groq_messages,
                temperature=0.7,
                # reasoning shares this budget (gpt-oss): 600 cut replies mid-sentence or left none at all (F21)
                max_completion_tokens=3000,
                reasoning_effort="low",
            )
        except AILimitReached:
            raise                            # AI limit reached: tell the user, don't fall back
        except Exception as e:
            # The real error stays in the server log; the student gets a plain message (external audit, 6 Oct)
            print(f"[chatbot] Groq call failed ({model}): {type(e).__name__}: {e}")
            last_error = e
            if _is_rate_limit(e):
                continue                     # this model's daily limit is used up: try the next one
            raise HTTPException(status_code=502, detail="The assistant is not available right now. Please try again.")
        choice = response.choices[0]
        u = getattr(response, "usage", None)
        print(f"[chatbot] {req.mode}: profile + gap {t_context:.1f} s, {model} {time.perf_counter() - t_model:.1f} s, "
              f"{getattr(u, 'completion_tokens', '?')} tokens written (incl. reasoning)")
        reply = (choice.message.content or "").strip()
        if not reply:
            raise HTTPException(status_code=502, detail="The assistant could not finish an answer. Please try again.")
        if choice.finish_reason == "length":
            reply += "\n\n(Answer cut short. Ask me to continue.)"
        if model != MODEL:
            print(f"[chatbot] answered with {model} ({MODEL} is at its daily limit)")
        break
    if reply is None:
        # Both models at their daily limit: say when to try again, not "something went wrong"
        wait = re.search(r"try again in ([\d.hms]+)", str(last_error))
        when = f" in about {_minutes(wait.group(1))}" if wait else " later"
        raise HTTPException(status_code=429, detail=f"The assistant has reached its daily usage limit. Please try again{when}.")
    reply, removed = learning_resources.strip_unlisted_links(reply)
    if removed:
        print(f"[chatbot] removed {removed} link(s) not on the checked list")
    if req.mode == "skill_development":
        reply = ensure_profile_step(reply)
    # 7 Dec (exploratory testing X17, X18): code checks on what the model wrote (services/reply_check.py)
    reply = unquote_unverified(reply, "\n".join(x for x in ((gap or {}).get("job", {}).get("description") or "", context) if x))
    if req.mode == "career_counsellor":
        said = "\n".join(m.content for m in req.messages if m.role == "user")
        try:
            skills = " ; ".join(build_skill_profile(current_user.id, db).keys())
        except Exception as e:               # noqa: BLE001 — the check must never cost the student their answer
            print(f"[chatbot] skill profile unavailable for the CV check: {type(e).__name__}: {e}")
            skills = ""
        last_user = next((m.content for m in reversed(req.messages) if m.role == "user"), "")
        reply = check_cv(reply, last_user, "\n".join((context, said, skills)), db)
    reply = learning_resources.format_plan_resources(reply)
    session_id = save_exchange(req, current_user, reply)
    return {"reply": reply, "mode": req.mode, "session_id": session_id, "saved": session_id is not None,
            "plan": plan_strip(gap, req.target_skill, req.skill_demand) if req.mode == "skill_development" else None}


# 27 Nov: one dot per skill of the ad for the strip above a learning plan (teal = has it, coral = missing), so the
# plan starts with the gap it closes instead of only prose. Capped, because a 30-skill ad would not fit a row.
PLAN_DOTS = 14
def plan_strip(gap: dict | None, target_skill: str | None, demand: list[dict] | None = None) -> dict | None:
    if not gap:
        # no ad behind this plan: say how many of the student's top matches ask for the skill instead
        want = (target_skill or "").strip().lower()
        hit = next((d for d in demand or [] if str(d.get("skill", "")).strip().lower() == want), None)
        if not hit or not want:
            return None
        return {"skill": target_skill, "have": None, "of": None, "dots": [],
                "demand": {"jobs": hit.get("jobs"), "of": hit.get("of_top")}}
    s = gap.get("summary") or {}
    have = [{"name": m["job_skill"], "have": True} for m in gap.get("matched_skills") or []]
    miss = [{"name": m["job_skill"], "have": False} for m in gap.get("missing_skills") or []]
    dots = (have + miss)[:PLAN_DOTS]
    return {"skill": target_skill, "have": s.get("matched_skills"), "of": s.get("job_skills_total"),
            "basis": s.get("coverage_basis"), "dots": dots,
            "job": {"title": gap["job"].get("job_title"), "company": gap["job"].get("company")}}

# ── Download plan (PDF) ───────────────────────────────────────────────────────
class PlanPdfIn(BaseModel):
    content: str = Field(min_length=1, max_length=12000)     # the plan message, as shown in the chat
    job_id: str | None = Field(default=None, max_length=200)  # the chat's job: its have / missing go in the header
    # 28 Nov (her question: "does the timeline depend on hours a week?"): yes — the chat knows them, so the PDF gets
    # them too and the timeline can be drawn in weeks instead of hours of work
    hours_per_week: int | None = Field(default=None, ge=1, le=40)


@router.post("/plan-pdf")
def plan_pdf(req: PlanPdfIn, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """The plan message as an A4 PDF to print and tick off (13 Oct, mock-up v4_plan_pdf). Links are checked again,
    so a saved chat from before a link failed its check doesn't print it."""
    from app.services.plan_pdf import build_pdf
    content, _ = learning_resources.strip_unlisted_links(req.content)
    content = learning_resources.format_plan_resources(content)
    skill = learning_resources.plan_title(content)
    if not skill:
        raise HTTPException(status_code=400, detail="This message is not a learning plan.")
    content = ensure_profile_step(content)
    job, have, missing = None, [], []
    if req.job_id:
        try:
            gap = analyse_skill_gap(SkillGapRequest(job_id=req.job_id), db, current_user)
            j = gap["job"]
            job = f"{j['job_title']}, {j['company']}" if j.get("company") else j["job_title"]
            have = [m["job_skill"] for m in gap["matched_skills"][:8]]
            missing = [m["job_skill"] for m in gap["missing_skills"][:8]]
        except HTTPException:
            pass                          # the job is gone: the plan prints without it
    name = " ".join(p for p in (current_user.first_name, current_user.last_name) if p) or current_user.username
    pdf = build_pdf(content, student=name, goal=current_user.target_category, job=job, have=have, missing=missing,
                    skill=skill, per_week=req.hours_per_week)
    slug = re.sub(r"[^a-z0-9]+", "-", skill.lower()).strip("-") or "skill"
    return Response(content=pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="learning-plan-{slug}.pdf"'})
