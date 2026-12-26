import logging
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from dotenv import load_dotenv
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

import crud
from database import SessionLocal

load_dotenv()
logger = logging.getLogger(__name__)

# ==========================================================
# Password Hashing
# ==========================================================

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
)

# ==========================================================
# JWT Configuration
# ==========================================================

_env_secret = (os.getenv("SECRET_KEY") or "").strip()
if _env_secret:
    SECRET_KEY = _env_secret
else:
    # Ephemeral secret for local development only; set SECRET_KEY in .env for persistent tokens.
    SECRET_KEY = secrets.token_urlsafe(32)
    logger.warning("SECRET_KEY not set in environment; generated an ephemeral dev key.")

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


# ==========================================================
# Database Dependency
# ==========================================================

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ==========================================================
# Password Functions
# ==========================================================

def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


# ==========================================================
# Create JWT
# ==========================================================

def create_access_token(
    data: dict,
    expires_delta: Optional[timedelta] = None,
) -> str:
    to_encode = data.copy()
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


# ==========================================================
# Verify JWT
# ==========================================================

def verify_token(token: str) -> int:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid authentication token.",
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        farmer_id = payload.get("sub")
        if farmer_id is None:
            raise credentials_exception
        return int(farmer_id)
    except (JWTError, ValueError):
        raise credentials_exception


# ==========================================================
# Current Logged-in Farmer
# ==========================================================

def get_current_farmer(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
):
    farmer_id = verify_token(token)
    farmer = crud.get_farmer(db, farmer_id)
    if farmer is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Farmer not found.",
        )
    return farmer
