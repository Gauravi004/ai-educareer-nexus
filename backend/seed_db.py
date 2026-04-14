import asyncio
import uuid
from app.db.session import init_db, async_session_factory
from app.models.models import User, Student, Teacher
import bcrypt
from sqlalchemy import select

from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_pw(p):
    return pwd_context.hash(p)

async def seed():
    await init_db()

    async with async_session_factory() as s:

        # check helper
        async def user_exists(email):
            res = await s.execute(select(User).where(User.email == email))
            return res.scalar_one_or_none()

        # ADMIN
        if not await user_exists("admin@nexus.edu"):
            admin = User(
                id=uuid.uuid4(),
                email="admin@nexus.edu",
                hashed_password=hash_pw("Admin@123"),
                role="admin"
            )
            s.add(admin)

        # TEACHER
        if not await user_exists("teacher@nexus.edu"):
            teacher_user = User(
                id=uuid.uuid4(),
                email="teacher@nexus.edu",
                hashed_password=hash_pw("Teacher@123"),
                role="teacher"
            )
            s.add(teacher_user)

        # STUDENT
        if not await user_exists("student@nexus.edu"):
            student_user = User(
                id=uuid.uuid4(),
                email="student@nexus.edu",
                hashed_password=hash_pw("Student@123"),
                role="student"
            )
            s.add(student_user)

        await s.commit()
        print("✅ Seed complete")

asyncio.run(seed())
