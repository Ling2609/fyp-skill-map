"""
Module catalogue with extracted skills.
GET /modules/ (10 Oct): a student sees their own intake's module list (else their programme's starting list), with
the year and kind (common / specialised / elective) the module has there; anyone else, or a student before setup,
sees the whole catalogue.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.module import Module, ModuleSkill
from app.models.programme import IntakeModule, ProgrammeModule
from app.models.user import User
from app.routers.auth import get_current_user

router = APIRouter(prefix="/modules", tags=["modules"])


def _skills_by_module(db: Session) -> dict[int, list[str]]:
    out: dict[int, list[str]] = {}
    for mid, name in db.query(ModuleSkill.module_id, ModuleSkill.skill_name).order_by(ModuleSkill.id):
        out.setdefault(mid, []).append(name)
    return out


def _row(mod: Module, skills: list[str], level: int, kind: str) -> dict:
    return {"id": mod.id, "code": mod.code, "name": mod.name, "level": level, "type": kind,
            "institution": mod.institution, "skills": skills, "skill_count": len(skills)}


def module_codes_for(db: Session, programme_id: int | None, intake_id: int | None) -> set[str] | None:
    """20 Oct: the module codes a student with this programme and intake sees (the same rule as GET /modules/):
    the intake's own list when it has one, else the programme's. None = no list (no programme)."""
    if intake_id and db.query(IntakeModule).filter(IntakeModule.intake_id == intake_id).first():
        return {c for (c,) in db.query(Module.code).join(IntakeModule, IntakeModule.module_id == Module.id)
                .filter(IntakeModule.intake_id == intake_id)}
    if programme_id:
        return {c for (c,) in db.query(Module.code).join(ProgrammeModule, ProgrammeModule.module_id == Module.id)
                .filter(ProgrammeModule.programme_id == programme_id)}
    return None


@router.get("/")
def get_modules(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Modules with their extracted skills: the student's programme only, once they have picked one."""
    skills = _skills_by_module(db)
    if user.role == "student" and user.intake_id and \
            db.query(IntakeModule).filter(IntakeModule.intake_id == user.intake_id).first():
        rows = (db.query(Module, IntakeModule.year, IntakeModule.kind)
                .join(IntakeModule, IntakeModule.module_id == Module.id)
                .filter(IntakeModule.intake_id == user.intake_id)
                .order_by(IntakeModule.year, IntakeModule.id).all())    # brochure order, as copied
        return [_row(m, skills.get(m.id, []), year, kind) for m, year, kind in rows]
    if user.role == "student" and user.programme_id:
        rows = (db.query(Module, ProgrammeModule.year, ProgrammeModule.kind)
                .join(ProgrammeModule, ProgrammeModule.module_id == Module.id)
                .filter(ProgrammeModule.programme_id == user.programme_id)
                .order_by(ProgrammeModule.year, ProgrammeModule.id).all())   # brochure order
        return [_row(m, skills.get(m.id, []), year, kind) for m, year, kind in rows]
    mods = db.query(Module).order_by(Module.level, Module.code).all()
    return [_row(m, skills.get(m.id, []), m.level, m.type) for m in mods]


@router.get("/{code}")
def get_module(code: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):   # 4 Dec (audit): signed-in only, like every other route
    """Get a single module by code with its skills."""
    mod = db.query(Module).filter(Module.code == code).first()
    if not mod:
        raise HTTPException(status_code=404, detail="Module not found")
    skills = [s.skill_name for s in db.query(ModuleSkill).filter(ModuleSkill.module_id == mod.id).all()]
    return _row(mod, skills, mod.level, mod.type)
