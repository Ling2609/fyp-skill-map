import enum
from sqlalchemy import Column, Integer, String, Enum, DateTime, Boolean, JSON, ForeignKey, Numeric, Text
from sqlalchemy.sql import func
from app.database import Base

class UserRole(str, enum.Enum):
    student = "student"
    employer = "employer"
    admin = "admin"

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    first_name = Column(String, nullable=False)
    last_name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(Enum(UserRole), default=UserRole.student)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    is_visible_to_employers = Column(Boolean, default=False, nullable=False)
    is_active               = Column(Boolean, default=True, nullable=False)
    notification_prefs      = Column(JSON, nullable=False, server_default='{}')
    # Set when the password is changed or reset; sign-in tokens issued under an older password are refused
    # (4 Oct, migrations/migrate_account_security.py)
    password_changed_at     = Column(DateTime(timezone=True), nullable=True)
    # 23 Nov (registration email verification): when the owner proved the email is theirs. NULL = not verified, so
    # every new account starts unverified; no default on purpose (migrations/migrate_email_verified.py)
    email_verified_at       = Column(DateTime(timezone=True), nullable=True)
    # Admin + Employer flows (7 Oct, migrations/migrate_admin_structure.py)
    programme_id    = Column(Integer, ForeignKey("programmes.id", ondelete="SET NULL"), nullable=True)  # students
    intake_id       = Column(Integer, ForeignKey("intakes.id", ondelete="SET NULL"), nullable=True)     # students
    company_name    = Column(String(120), nullable=True)                                                 # employers
    employer_status = Column(String(10), nullable=True)   # employers: pending / approved / rejected (by Admin)
    # 20 Nov (her request; migrations/migrate_employer_details.py): what the career office checks before approving
    company_website = Column(String(200), nullable=True)   # employers: optional (20 Nov: required, then made optional); SSM is required
    company_ssm     = Column(String(20), nullable=True)    # employers: SSM registration number (same)
    # Showcase profile (8 Oct, Mr Au): shown on My Profile and to employers (migrations/migrate_profile_showcase.py)
    headline      = Column(String(120), nullable=True)   # one line, e.g. "Final-year Software Engineering student"
    about         = Column(Text, nullable=True)          # a short paragraph about the student
    linkedin_url  = Column(String(300), nullable=True)
    portfolio_url = Column(String(300), nullable=True)
    github_url    = Column(String(300), nullable=True)
    show_grades_to_employers = Column(Boolean, default=False, nullable=False, server_default="false")
    # Career goal (9 Oct, migrations/migrate_career_goal.py): a job category, empty = open to all ICT roles
    target_category = Column(String(80), nullable=True)
    # 14 Oct (PDPA 2010, data minimisation): contact details an employer gets only after shortlisting the student;
    # all optional. No IC number, date of birth, gender, race, religion or photo: matching doesn't need them.
    phone          = Column(String(30), nullable=True)
    city           = Column(String(80), nullable=True)
    available_from = Column(String(7), nullable=True)    # "2027-01" (month and year)
    privacy_accepted_at = Column(DateTime(timezone=True), nullable=True)   # ticked the privacy notice at sign-up
    privacy_version = Column(String(10), nullable=True)   # 14 Oct audit: which notice (its date, privacyText.js VERSIONS)
    # 21 Oct (references.md "What employers look for in graduates", migrations/migrate_profile_more_evidence.py):
    # languages as [{"language": "English", "level": "professional", "test": "MUET Band 5"}], and the CGPA the
    # student types from her transcript, shown to employers only if she switches it on
    languages = Column(JSON, nullable=False, default=list, server_default='[]')
    # 20 Nov (her supervisor: e.g. a Google Scholar page): any other profile links, [{"label": "Google Scholar", "url": ...}]
    other_links = Column(JSON, nullable=False, default=list, server_default='[]')
    cgpa = Column(Numeric(3, 2), nullable=True)
    show_cgpa = Column(Boolean, default=False, nullable=False, server_default="false")

# Load the tables users point at (programmes, intakes), so any script that saves a User works on its own (7 Oct)
from app.models import programme  # noqa: E402,F401
