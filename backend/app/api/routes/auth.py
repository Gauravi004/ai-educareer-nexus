"""
Auth API Routes
"""

from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from jose import jwt
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.dependencies import get_current_user, get_db
from app.models.models import Student, Teacher, User
from app.schemas.schemas import Token, UserCreate, UserProfile

router = APIRouter()

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ───────────────────────── JWT ─────────────────────────

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire, "type": "access"})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


# ───────────────────────── PASSWORD ─────────────────────────

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


# ───────────────────────── LOGIN ─────────────────────────

@router.post("/login", response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(User).where(
        User.email == form_data.username,
        User.is_active == True
    )
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user.last_login = datetime.utcnow()
    await db.commit()

    token = create_access_token(
        data={"sub": str(user.id), "role": user.role, "email": user.email}
    )

    return Token(
        access_token=token,
        token_type="bearer",
        role=user.role
    )


# ───────────────────────── ME ─────────────────────────

@router.get("/me", response_model=UserProfile)
async def get_me(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    profile_name = current_user.email
    profile_id = None

    if current_user.role == "student":
        stmt = select(Student).where(Student.user_id == current_user.id)
        result = await db.execute(stmt)
        student = result.scalar_one_or_none()

        if student:
            profile_name = student.full_name
            profile_id = str(student.id)

    elif current_user.role == "teacher":
        stmt = select(Teacher).where(Teacher.user_id == current_user.id)
        result = await db.execute(stmt)
        teacher = result.scalar_one_or_none()

        if teacher:
            profile_name = teacher.full_name
            profile_id = str(teacher.id)

    return UserProfile(
        id=str(current_user.id),
        email=current_user.email,
        role=current_user.role,
        name=profile_name,
        profile_id=profile_id,
        is_active=current_user.is_active,
    )


# ───────────────────────── REGISTER ─────────────────────────

@router.post("/register")
async def register_user(
    payload: UserCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    existing = await db.execute(
        select(User).where(User.email == payload.email)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Email already registered")

    user = User(
        email=payload.email,
        hashed_password=hash_password(payload.password),
        role=payload.role,
        is_active=True
    )

    db.add(user)
    await db.flush()

    if payload.role == "student":
        db.add(Student(
            user_id=user.id,
            full_name=payload.full_name,
            roll_number=payload.roll_number or f"STU{str(user.id)[:6].upper()}",
            department=payload.department,
            year_of_study=payload.year_of_study,
        ))

    elif payload.role == "teacher":
        db.add(Teacher(
            user_id=user.id,
            full_name=payload.full_name,
            department=payload.department,
            employee_id=payload.employee_id or f"EMP{str(user.id)[:6].upper()}",
        ))

    await db.commit()

    return {
        "success": True,
        "user_id": str(user.id),
        "message": f"User {payload.email} created"
    }