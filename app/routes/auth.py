# app/routes/auth.py
from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.schema import UserCreate, UserOut, Token
from app.services.auth_service import get_db, register_user, authenticate_user

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/signup", response_model=UserOut, status_code=201)
def signup(user_in: UserCreate, db: Session = Depends(get_db)):
    """
    UC1.1: Sign-Up – delegates to auth_service.register_user.
    """
    user = register_user(user_in, db)
    return user


@router.post("/token", response_model=Token)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    """
    UC1.2: Sign-In – delegates to auth_service.authenticate_user.
    """
    return authenticate_user(form_data, db)
