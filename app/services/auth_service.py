# app/services/auth_service.py
import os
from datetime import datetime, timedelta
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.models import User
from app.schema import UserCreate, UserOut, Token

# ================== CONFIG ==================

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:261083@localhost:5432/auction_db",
)
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "CHANGE_ME_IN_PROD")
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Shared engine for the whole app
engine = create_engine(DATABASE_URL, echo=False, future=True)

pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")


# ================== DB DEPENDENCY ==================

def get_db():
    """
    FastAPI dependency that yields a SQLAlchemy Session.
    """
    db = Session(bind=engine, future=True)
    try:
        yield db
    finally:
        db.close()


# ================== LOW-LEVEL AUTH HELPERS ==================

def _verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def _get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def _create_access_token(user_id: str) -> str:
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode = {"sub": user_id, "exp": expire}
    return jwt.encode(to_encode, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


# ================== HIGH-LEVEL SERVICE FUNCTIONS ==================

def register_user(user_in: UserCreate, db: Session) -> User:
    """
    Business logic for UC1.1 Sign-Up.
    Raises HTTPException(400) if username already taken.
    """
    existing = db.execute(
        select(User).where(User.username == user_in.username)
    ).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=400, detail="Username already taken")

    user = User(
        username=user_in.username,
        password_hash=_get_password_hash(user_in.password),
        first_name=user_in.first_name,
        last_name=user_in.last_name,
        address_street=user_in.address_street,
        address_number=user_in.address_number,
        address_city=user_in.address_city,
        address_country=user_in.address_country,
        address_postal_code=user_in.address_postal_code,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(form_data: OAuth2PasswordRequestForm, db: Session) -> Token:
    """
    Business logic for UC1.2 Sign-In.
    Validates credentials and returns a Token, or raises HTTPException(400).
    """
    user = db.execute(
        select(User).where(User.username == form_data.username)
    ).scalar_one_or_none()

    if not user or not _verify_password(form_data.password, user.password_hash):
        raise HTTPException(status_code=400, detail="Incorrect username or password")

    token = _create_access_token(user.user_id)
    return Token(access_token=token)


# ================== CURRENT USER DEPENDENCY ==================

def get_current_user(
    db: Session = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> User:
    """
    Dependency for routes that need the authenticated user.
    """
    cred_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        user_id: Optional[str] = payload.get("sub")
        if user_id is None:
            raise cred_exc
    except JWTError:
        raise cred_exc

    user = db.get(User, user_id)
    if user is None:
        raise cred_exc
    return user
