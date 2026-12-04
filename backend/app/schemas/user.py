import re
from typing import Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator
from app.models.user import UserRole
from app.services.password_policy import MAX_BYTES, MIN_LENGTH

NAME_PATTERN = re.compile(r"^[a-zA-Z\s\-']+$")   # same rule as the Register page


def check_password(v: str) -> str:
    """Length only, so a bad request is refused before the router runs. The numbers come from
    app/services/password_policy.py, the one place the password rule lives (the router adds the common-password check)."""
    if len(v) < MIN_LENGTH:
        raise ValueError(f"Enter at least {MIN_LENGTH} characters.")
    if len(v.encode("utf-8")) > MAX_BYTES:  # bcrypt only accepts up to 72 bytes
        raise ValueError(f"Enter a shorter password (no more than {MAX_BYTES} characters).")
    return v


def check_name(v: str) -> str:
    v = v.strip()
    if not v:
        raise ValueError("This field is required.")
    if len(v) > 50:
        raise ValueError("Enter no more than 50 characters.")
    if not NAME_PATTERN.match(v):
        raise ValueError("Use only letters, spaces, hyphens and apostrophes.")
    return v


class UserRegister(BaseModel):
    username: str
    first_name: str
    last_name: str
    email: EmailStr
    password: str
    # Only these two can be chosen at sign-up. Admin accounts are created by the seed script.
    role: Literal["student", "employer"] = "student"
    company_name: str | None = Field(default=None, max_length=120)   # employers (7 Oct)
    # 20 Nov (her call: required, as real systems do): so the career office can check the company is real
    company_website: str | None = Field(default=None, max_length=200)
    company_ssm: str | None = Field(default=None, max_length=20)
    accept_privacy: bool = False     # 14 Oct: the privacy notice must be accepted to sign up (PDPA notice and choice)

    @field_validator("password")
    @classmethod
    def check_password_length(cls, v: str) -> str:
        return check_password(v)

    @field_validator("company_website")
    @classmethod
    def check_website(cls, v: str | None) -> str | None:
        v = (v or "").strip()
        if not v:
            return None
        if not re.match(r"^(https?://)?([a-z0-9-]+\.)+[a-z]{2,}(/\S*)?$", v, re.I):
            raise ValueError("Enter the company website, for example tropika.com.my.")
        return v if v.lower().startswith(("http://", "https://")) else f"https://{v}"

    @field_validator("company_ssm")
    @classmethod
    def check_ssm(cls, v: str | None) -> str | None:
        v = re.sub(r"\s+", "", (v or "")).upper()
        if not v:
            return None
        # SSM numbers: the 12-digit format every entity has had since 2019 (202301012345); the older company form
        # (1234567-X) is still accepted quietly. The message asks for the 12-digit one (20 Nov, her call)
        if not re.match(r"^(\d{12}|\d{1,7}-?[A-Z])$", v):
            raise ValueError("Enter the 12-digit SSM registration number, for example 202301012345.")
        return v

    @model_validator(mode="after")
    def employer_needs_company(self):
        """12 Oct: the Register page had no company field, so employers reached Admin with no company to check."""
        if self.role == "employer" and len((self.company_name or "").strip()) < 2:
            raise ValueError("Enter the company name.")
        # 20 Nov (her review): a small company may have no website, so only the SSM number is required
        if self.role == "employer" and not self.company_ssm:
            raise ValueError("Enter the company's SSM registration number.")
        return self

class UserLogin(BaseModel):
    email: str
    password: str

class UserOut(BaseModel):
    id: int
    username: str
    first_name: str
    last_name: str
    email: str
    role: UserRole
    # 7 Oct: the employer's approval state and the student's programme/intake (the setup step reads them)
    company_name: str | None = None
    employer_status: str | None = None
    programme_id: int | None = None
    intake_id: int | None = None
    target_category: str | None = None    # 9 Oct: career goal (empty = open to all ICT roles)
    # 10 Oct: a student with no programme, or no intake while their programme has intakes, is sent to the setup step
    needs_study: bool = False
    # 21 Oct: which privacy notice they agreed to (the notice's date); older than the newest -> "We updated" pop-up
    privacy_version: str | None = None

    model_config = ConfigDict(from_attributes=True)   # 2 Dec (re-audit): replaces class Config (Pydantic v3)

class Token(BaseModel):
    access_token: str
    token_type: str


# ── Account settings (4 Oct) ──────────────────────────────────────────────────

class NameUpdate(BaseModel):
    first_name: str
    last_name: str

    @field_validator("first_name", "last_name")
    @classmethod
    def valid_name(cls, v: str) -> str:
        return check_name(v)


class EmailChange(BaseModel):
    new_email: EmailStr
    current_password: str


class EmailCodeIn(BaseModel):
    code: str                  # the 6-digit code sent to the new address


class PasswordChange(BaseModel):
    current_password: str
    new_password: str

    @field_validator("new_password")
    @classmethod
    def valid_password(cls, v: str) -> str:
        return check_password(v)


# ── Forgot password (4 Oct) ───────────────────────────────────────────────────

class ForgotPasswordIn(BaseModel):
    identifier: str            # username or email, as on the login page


class VerifyCodeIn(BaseModel):
    identifier: str
    code: str


class ResetPasswordIn(BaseModel):
    reset_token: str           # from /auth/verify-reset-code: proves the code was checked
    new_password: str

    @field_validator("new_password")
    @classmethod
    def valid_password(cls, v: str) -> str:
        return check_password(v)


# ── Registration email verification (23 Nov) ──────────────────────────────────

class VerifyEmailIn(BaseModel):
    ticket: str                # from /auth/register or a 403 email_not_verified sign-in: NOT a sign-in token
    code: str = Field(max_length=20)   # 6 digits; spaces and dashes from a pasted code are removed


class TicketIn(BaseModel):
    ticket: str
