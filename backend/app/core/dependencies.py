"""
FastAPI dependency injection providers.
Used with Depends() in route handlers.
"""

from typing import Generator

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.config import settings
from app.db.session import async_session_factory

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


# ───────────────────────── DB SESSION ─────────────────────────

async def get_db() -> Generator[AsyncSession, None, None]:
    """Provide a database session per request."""
    async with async_session_factory() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# ───────────────────────── CURRENT USER ─────────────────────────

async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
):

    credentials_exception = HTTPException(
        status_code=401,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM]
        )

        user_id = payload.get("sub")

        if not user_id:
            raise credentials_exception

        import uuid
        user_id = uuid.UUID(user_id)

    except Exception:
        raise credentials_exception

    from app.models.models import User

    result = await db.execute(
        select(User).where(
            User.id == user_id,
            User.is_active == True
        )
    )

    user = result.scalar_one_or_none()

    if not user:
        raise credentials_exception

    return user


# ───────────────────────── ROLE CHECK ─────────────────────────

def require_role(*roles: str):
    """
    Dependency factory for role-based access control.
    Usage: Depends(require_role("teacher", "admin"))
    """
    async def _check_role(current_user=Depends(get_current_user)):
        if current_user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access restricted to: {', '.join(roles)}",
            )
        return current_user

    return _check_role