from datetime import datetime, timedelta, timezone
from typing import Annotated
import uuid
from sqlalchemy import select
from app.core.database import get_db
from app.models.users import User
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import JWT_ALGORITHM, SECRET_KEY
from cryptography.fernet import Fernet
from app.core.config import ENCRYPTION_KEY



bcrypt_context=CryptContext(schemes=['bcrypt'],deprecated='auto')
# oauth2_bearer = OAuth2PasswordBearer(tokenUrl="auth/login")

bearer = HTTPBearer()


_fernet = Fernet(ENCRYPTION_KEY.encode()) 

# encrypt_token(token) locks the token. Without the key, Fernet can't encrypt anything.


def create_access_token(email: str, user_id: uuid.UUID, expires_delta: datetime.timedelta) -> str:
    payload = {
        "sub": str(user_id),
        "email": email,
        "exp": datetime.now(timezone.utc) + expires_delta
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=JWT_ALGORITHM)





async def get_current_user(
    creds: Annotated[HTTPAuthorizationCredentials, Depends(bearer)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(creds.credentials, SECRET_KEY, algorithms=[JWT_ALGORITHM])
        user_id = uuid.UUID(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise credentials_error

    user = await db.get(User, user_id)
    if not user or not user.is_active:
        raise credentials_error

    return user


async def authenticate_user(email: str, password: str, db: AsyncSession):
    result = await db.execute(select(User).where(User.email == email.lower()))
    user = result.scalar_one_or_none()
    if not user:
        return None
    if not bcrypt_context.verify(password, user.password_hash):
        return None
    if not user.is_active:
        return None
    return user






def encrypt_token(token: str) -> str:
    return _fernet.encrypt(token.encode()).decode()


def decrypt_token(token: str) -> str:
    return _fernet.decrypt(token.encode()).decode()