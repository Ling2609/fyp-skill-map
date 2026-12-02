"""Role checks shared by the routers (2 Dec, code audit item 7: the same three checks were copied into admin.py,
applications.py and employer.py). Use as a FastAPI dependency: user = Depends(require_admin)."""
from fastapi import Depends, HTTPException

from app.models.user import User, UserRole
from app.routers.auth import get_current_user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="Admins only.")
    return current_user


def require_student(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != UserRole.student:
        raise HTTPException(status_code=403, detail="Students only.")
    return current_user


def require_employer(current_user: User = Depends(get_current_user)) -> User:
    """Approved employers only. A pending or rejected employer gets 403 with their status (the page explains it)."""
    if current_user.role != UserRole.employer:
        raise HTTPException(status_code=403, detail="Employers only.")
    if current_user.employer_status != "approved":
        raise HTTPException(status_code=403, detail=f"Employer account {current_user.employer_status or 'pending'}.")
    return current_user
