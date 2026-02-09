"""Authentication router."""

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..core.security import hash_password, verify_password, create_access_token
from ..core.config import settings
from ..models import User
from ..schemas import LoginRequest, LoginResponse, UserInfo, UserRole


router = APIRouter()


# Default users for PoC
DEFAULT_USERS = [
    {"email": "admin@cite.io", "password": "admin123", "full_name": "Admin User", "role": "admin"},
    {"email": "coord@cite.io", "password": "coord123", "full_name": "Coordinator User", "role": "coordinator"}
]


def ensure_default_users(db: Session):
    """Create default users if they don't exist."""
    for user_data in DEFAULT_USERS:
        existing = db.query(User).filter(User.email == user_data["email"]).first()
        if not existing:
            user = User(
                email=user_data["email"],
                hashed_password=hash_password(user_data["password"]),
                full_name=user_data["full_name"],
                role=user_data["role"]
            )
            db.add(user)
    db.commit()


@router.post("/login", response_model=LoginResponse)
def login(request: LoginRequest, db: Session = Depends(get_db)):
    """Authenticate user and return JWT token."""
    ensure_default_users(db)
    
    user = db.query(User).filter(User.email == request.email).first()
    
    if not user or not verify_password(request.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    
    user.last_login = datetime.utcnow()
    db.commit()
    
    token_data = {"sub": str(user.id), "email": user.email, "role": user.role}
    access_token = create_access_token(data=token_data, expires_delta=timedelta(minutes=settings.JWT_EXPIRE_MINUTES))
    
    return LoginResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=settings.JWT_EXPIRE_MINUTES * 60,
        user=UserInfo(id=user.id, email=user.email, full_name=user.full_name, role=UserRole(user.role))
    )
