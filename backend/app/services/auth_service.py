from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.schemas.auth import TokenResponse, UserCreate
from app.utils.security import create_access_token, hash_password, verify_password


class AuthService:
    async def register(self, db: AsyncSession, payload: UserCreate) -> TokenResponse:
        existing = await db.execute(select(User).where(User.email == payload.email))
        if existing.scalar_one_or_none():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already exists")

        user = User(email=payload.email, password_hash=hash_password(payload.password))
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return TokenResponse(access_token=create_access_token(user.email), user=user)

    async def login(self, db: AsyncSession, payload: UserCreate) -> TokenResponse:
        result = await db.execute(select(User).where(User.email == payload.email))
        user = result.scalar_one_or_none()
        if not user or not verify_password(payload.password, user.password_hash):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
        return TokenResponse(access_token=create_access_token(user.email), user=user)


auth_service = AuthService()
