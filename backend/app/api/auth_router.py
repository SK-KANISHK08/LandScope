from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import verify_password, get_password_hash, create_access_token
from app.core.permissions import get_current_user, require_roles, ROLE_ADMIN
from app.core.audit import log_audit
from app.models.user_models import User, Role
from app.schemas.auth_schema import UserRegister, UserLogin, TokenResponse, UserOut, RoleUpdateRequest

router = APIRouter(prefix="/auth", tags=["Authentication & Users"])

def _serialize_user(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        designation=user.designation,
        role_name=user.role.name if user.role else "Unknown",
        department_name=user.department.name if user.department else None,
        is_active=user.is_active,
    )

@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=400, detail="Email is already registered")
    role = db.query(Role).filter(Role.name == payload.role_name).first()
    if not role:
        raise HTTPException(status_code=400, detail=f"Invalid role: {payload.role_name}")

    user = User(
        full_name=payload.full_name,
        email=payload.email,
        hashed_password=get_password_hash(payload.password),
        designation=payload.designation,
        role_id=role.id,
        department_id=payload.department_id,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    log_audit(db, user.id, "USER_REGISTERED", "users", user.id, {"role": role.name})

    token = create_access_token({"sub": user.email, "role": role.name})
    return TokenResponse(access_token=token, user=_serialize_user(user))

@router.post("/login", response_model=TokenResponse)
def login(payload: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is deactivated. Contact Administrator.")

    role_name = user.role.name if user.role else "Project Planner"
    token = create_access_token({"sub": user.email, "role": role_name})
    log_audit(db, user.id, "USER_LOGIN", "users", user.id)
    return TokenResponse(access_token=token, user=_serialize_user(user))

@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return _serialize_user(current_user)

@router.get("/users", response_model=List[UserOut])
def list_users(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles([ROLE_ADMIN])),
):
    return [_serialize_user(u) for u in db.query(User).all()]

@router.put("/users/{user_id}/role", response_model=UserOut)
def update_user_role(
    user_id: int,
    payload: RoleUpdateRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles([ROLE_ADMIN])),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    role = db.query(Role).filter(Role.name == payload.role_name).first()
    if not role:
        raise HTTPException(status_code=400, detail="Role not found")
    user.role_id = role.id
    user.is_active = payload.is_active
    db.commit()
    db.refresh(user)
    log_audit(db, admin.id, "USER_ROLE_UPDATED", "users", user.id, {"new_role": role.name})
    return _serialize_user(user)