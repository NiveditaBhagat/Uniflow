from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db

from app.models.users import User
from app.schemas import user_auth
from app.schemas.user_auth import UserCreate
from app.core.security import authenticate_user, bcrypt_context, create_access_token, get_current_user

router = APIRouter(prefix="/auth", tags=["auth"])

db_dependency = Annotated[AsyncSession, Depends(get_db)]
user_dependency = Annotated[User, Depends(get_current_user)]


@router.post("/create_user", status_code=status.HTTP_201_CREATED)
async def create_user(db: db_dependency, body: UserCreate):
    email = body.email.lower()

    result = await db.execute(select(User).where(User.email == email))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")

    hashed_pass=bcrypt_context.hash(body.password)


    user = User(
        email=email,
        password_hash=hashed_pass,
        full_name=body.full_name,
    )

    db.add(user)
    await db.commit()
    await db.refresh(user)
    return {"message": "User created successfully"}


@router.post("/token", response_model=user_auth.Token)
async def login_for_access_token(
    db: db_dependency,
    login_request: user_auth.UserLogin
):
    user = await authenticate_user(
        login_request.email,
        login_request.password,
        db
    )

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid credentials"
        )

    token = create_access_token(
        user.email,
        user.id,
        timedelta(minutes=15)
    )

    return {
        "access_token": token,
        "token_type": "bearer"
    }

@router.get("/users", response_model=list[user_auth.UserResponse])
async def get_all_users(db: db_dependency, current_user: user_dependency):
    result = await db.execute(select(User))
    return result.scalars().all()