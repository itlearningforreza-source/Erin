from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime, timedelta
import secrets
import hashlib
from passlib.context import CryptContext
from jose import jwt, JWTError
from fastapi.security import OAuth2PasswordBearer

from erin.api.core.config import settings
from erin.api.core.database import get_sqlite_db, sqlite_transaction
from erin.api.models import (
    UserCreate, UserLogin, Token, TokenData, UserResponse,
    MFASetup, MFAVerify, PasswordChange
)

router = APIRouter(tags=["auth"])

pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    to_encode.update({"exp": expire, "type": "access"})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt

def create_refresh_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "type": "refresh"})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt

async def get_current_user(token: str = Depends(oauth2_scheme), db = Depends(get_sqlite_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
        # Require an ACCESS token; reject refresh tokens used as access
        # (previously a `type=refresh` token was accepted).
        if payload.get("type") != "access":
            raise credentials_exception
        token_data = TokenData(username=username)
    except JWTError:
        raise credentials_exception
    
    with sqlite_transaction() as conn:
        cursor = conn.execute("SELECT * FROM users WHERE username = ?", (token_data.username,))
        user = cursor.fetchone()
        if user is None:
            raise credentials_exception
        # `get_current_user` enforces `is_active`.
        if not user["is_active"]:
            raise credentials_exception
        # Revocation: `token_version` must match (`logout` increments it).
        try:
            token_version = int(payload.get("token_version", 0))
        except (TypeError, ValueError):
            token_version = 0
        if token_version != int(user["token_version"] or 0):
            raise credentials_exception
    return user

async def get_current_active_user(current_user = Depends(get_current_user)):
    if not current_user["is_active"]:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user

def _validate_password_strength(password: str) -> None:
    """Enforce PASSWORD_* policy."""
    if len(password) < settings.PASSWORD_MIN_LENGTH:
        raise HTTPException(status_code=400, detail=f"Password must be at least {settings.PASSWORD_MIN_LENGTH} characters")
    if settings.PASSWORD_REQUIRE_UPPERCASE and not any(c.isupper() for c in password):
        raise HTTPException(status_code=400, detail="Password must contain an uppercase letter")
    if settings.PASSWORD_REQUIRE_LOWERCASE and not any(c.islower() for c in password):
        raise HTTPException(status_code=400, detail="Password must contain a lowercase letter")
    if settings.PASSWORD_REQUIRE_NUMBERS and not any(c.isdigit() for c in password):
        raise HTTPException(status_code=400, detail="Password must contain a number")
    if settings.PASSWORD_REQUIRE_SYMBOLS and not any(not c.isalnum() for c in password):
        raise HTTPException(status_code=400, detail="Password must contain a symbol")

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(user: UserCreate, db = Depends(get_sqlite_db)):
    with sqlite_transaction() as conn:
        cursor = conn.execute("SELECT id FROM users WHERE username = ? OR email = ?", (user.username, user.email))
        if cursor.fetchone():
            raise HTTPException(status_code=400, detail="Username or email already registered")
        
        _validate_password_strength(user.password)
        hashed_password = get_password_hash(user.password)
        user_id = secrets.token_urlsafe(16)
        roles = '["VIEWER"]'
        now = datetime.utcnow()
        
        conn.execute(
            """INSERT INTO users (id, username, email, password_hash, roles, is_active, token_version, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (user_id, user.username, user.email, hashed_password, roles, 1, 0, now, now)
        )
        
        cursor = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        user_row = cursor.fetchone()
        return UserResponse(**dict(user_row))

_MAX_FAILED_LOGINS = 5
_LOCKOUT_MINUTES = 15

@router.post("/login", response_model=Token)
async def login(form_data: UserLogin, db = Depends(get_sqlite_db)):
    with sqlite_transaction() as conn:
        cursor = conn.execute("SELECT * FROM users WHERE username = ?", (form_data.username,))
        user = cursor.fetchone()

        # Account lockout check
        if user and user["locked_until"] and datetime.utcnow() < datetime.fromisoformat(str(user["locked_until"])):
            raise HTTPException(status_code=403, detail="Account temporarily locked")

        if not user or not verify_password(form_data.password, user["password_hash"]):
            # Failed attempt: increment counter; lock after N failures
            if user:
                failed = (user["failed_login_attempts"] or 0) + 1
                locked_until = None
                if failed >= _MAX_FAILED_LOGINS:
                    locked_until = (datetime.utcnow() + timedelta(minutes=_LOCKOUT_MINUTES)).isoformat()
                conn.execute(
                    "UPDATE users SET failed_login_attempts = ?, locked_until = ? WHERE id = ?",
                    (failed, locked_until, user["id"])
                )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect username or password",
                headers={"WWW-Authenticate": "Bearer"},
            )

        if not user["is_active"]:
            raise HTTPException(status_code=403, detail="Account inactive")

        # MFA verified on login when enabled
        if user["mfa_enabled"]:
            if not form_data.mfa_code:
                raise HTTPException(status_code=400, detail="MFA code required")
            import pyotp
            if not user["mfa_secret"] or not pyotp.TOTP(user["mfa_secret"]).verify(form_data.mfa_code):
                raise HTTPException(status_code=401, detail="Invalid MFA code")

        token_version = int(user["token_version"] or 0)

        # Reset failed attempts on success
        conn.execute(
            "UPDATE users SET failed_login_attempts = 0, last_login = ?, locked_until = NULL WHERE id = ?",
            (datetime.utcnow(), user["id"])
        )

        access_token = create_access_token(data={"sub": user["username"], "token_version": token_version})
        refresh_token = create_refresh_token(data={"sub": user["username"], "token_version": token_version})

        return Token(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.JWT_EXPIRE_MINUTES * 60,
            user=UserResponse(**dict(user))
        )

@router.post("/refresh", response_model=Token)
async def refresh_token(refresh_token: str):
    try:
        payload = jwt.decode(refresh_token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid token type")
        username = payload.get("sub")
        if not username:
            raise HTTPException(status_code=401, detail="Invalid token")
        
        with sqlite_transaction() as conn:
            cursor = conn.execute("SELECT * FROM users WHERE username = ?", (username,))
            user = cursor.fetchone()
            if not user:
                raise HTTPException(status_code=401, detail="User not found")
                if not user["is_active"]:
                    raise HTTPException(status_code=401, detail="Account inactive")
                token_version = int(user["token_version"] or 0)
                if int(payload.get("token_version", 0)) != token_version:
                    raise HTTPException(status_code=401, detail="Token revoked")

        access_token = create_access_token(data={"sub": username, "token_version": token_version})
        new_refresh_token = create_refresh_token(data={"sub": username, "token_version": token_version})
        
        return Token(
            access_token=access_token,
            refresh_token=new_refresh_token,
            token_type="bearer",
            expires_in=settings.JWT_EXPIRE_MINUTES * 60,
            user=UserResponse(**dict(user))
        )
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid refresh token")

@router.post("/logout")
async def logout(current_user = Depends(get_current_active_user), db = Depends(get_sqlite_db)):
    # Revocation: bump token_version so previously issued tokens are invalid.
    with sqlite_transaction() as conn:
        conn.execute("UPDATE users SET token_version = token_version + 1 WHERE id = ?", (current_user["id"],))
    return {"message": "Successfully logged out"}

@router.get("/me", response_model=UserResponse)
async def read_users_me(current_user = Depends(get_current_active_user)):
    return UserResponse(**dict(current_user))

@router.post("/mfa/setup", response_model=MFASetup)
async def setup_mfa(current_user = Depends(get_current_active_user)):
    import pyotp
    secret = pyotp.random_base32()
    with sqlite_transaction() as conn:
        conn.execute("UPDATE users SET mfa_secret = ?, mfa_enabled = 0 WHERE id = ?", (secret, current_user["id"]))
    
    uri = pyotp.totp.TOTP(secret).provisioning_uri(current_user["username"], issuer_name="ERIN")
    return MFASetup(secret=secret, uri=uri)

@router.post("/mfa/verify", response_model=dict)
async def verify_mfa(verify: MFAVerify, current_user = Depends(get_current_active_user)):
    import pyotp
    with sqlite_transaction() as conn:
        cursor = conn.execute("SELECT mfa_secret FROM users WHERE id = ?", (current_user["id"],))
        user = cursor.fetchone()
        if not user or not user["mfa_secret"]:
            raise HTTPException(status_code=400, detail="MFA not set up")
        
        totp = pyotp.TOTP(user["mfa_secret"])
        if not totp.verify(verify.code):
            raise HTTPException(status_code=400, detail="Invalid MFA code")
        
        conn.execute("UPDATE users SET mfa_enabled = 1 WHERE id = ?", (current_user["id"],))
        return {"message": "MFA enabled successfully"}

@router.post("/password/change", response_model=dict)
async def change_password(change: PasswordChange, current_user = Depends(get_current_active_user)):
    if not verify_password(change.current_password, current_user["password_hash"]):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    
    if change.new_password != change.confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match")

    _validate_password_strength(change.new_password)
    hashed = get_password_hash(change.new_password)
    with sqlite_transaction() as conn:
        conn.execute("UPDATE users SET password_hash = ?, token_version = token_version + 1 WHERE id = ?", (hashed, current_user["id"]))
    return {"message": "Password changed successfully"}

