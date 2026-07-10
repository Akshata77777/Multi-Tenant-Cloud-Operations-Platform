"""
Authentication service — handles login logic and credential verification.
"""
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from models.user import User
from auth.password_handler import verify_password
from auth.jwt_handler import create_access_token
from services import audit_service


def authenticate_user(db: Session, email: str, password: str) -> User:
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated",
        )
    return user


def login(db: Session, email: str, password: str) -> dict:
    user = authenticate_user(db, email, password)
    token = create_access_token(data={"sub": user.id, "role": user.role.value})

    audit_service.record_action(
        db, action="LOGIN", user_id=user.id, tenant_id=user.tenant_id,
        details=f"User {user.email} logged in",
    )

    return {"access_token": token, "token_type": "bearer", "user": user}
