from fastapi import APIRouter, Depends, Header, status
from sqlalchemy.orm import Session

from backend.app.core.errors import AppError
from backend.app.core.security import (
    create_token,
    decode_token,
    get_bearer_payload,
    hash_password,
    revoke_token,
    validate_password_strength,
    verify_password,
)
from backend.app.database.session import get_db
from backend.app.models.entities import Job, User
from backend.app.schemas.auth import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from backend.app.services.audit_service import record_audit

router = APIRouter(tags=["auth"])


@router.post("/auth/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    pw_errors = validate_password_strength(payload.password)
    if pw_errors:
        raise AppError(
            code="WEAK_PASSWORD",
            message="Password does not meet complexity requirements.",
            status_code=422,
            details=pw_errors,
        )

    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise AppError(
            code="EMAIL_ALREADY_EXISTS",
            message="An account with this email already exists.",
            status_code=409,
        )

    user = User(
        name=payload.name.strip(),
        email=payload.email.lower(),
        password_hash=hash_password(payload.password),
        role="recruiter",  # Least privilege: self-registration always defaults to recruiter
        status="active",
    )
    db.add(user)
    db.flush()
    # Provision the 15 IT job descriptions from the collected dataset for the new recruiter
    try:
        from scripts.seed import seed_jobs_for_recruiter

        seed_jobs_for_recruiter(db, user.id, max_jobs=15)
    except Exception:
        pass

    record_audit(
        db,
        actor_id=user.id,
        action="USER_REGISTERED",
        target_type="user",
        target_id=user.id,
        metadata={"role": user.role},
    )
    db.commit()
    db.refresh(user)
    return user


@router.post("/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        record_audit(
            db,
            actor_id=user.id if user else None,
            action="LOGIN_FAILED",
            target_type="auth",
            metadata={"reason": "invalid_credentials"},
        )
        db.commit()
        raise AppError(
            code="INVALID_CREDENTIALS",
            message="Invalid email or password.",
            status_code=401,
        )
    if user.status != "active":
        raise AppError(
            code="ACCOUNT_DISABLED",
            message="This account is inactive.",
            status_code=403,
        )

    if user.role == "recruiter" and db.query(Job).filter(Job.recruiter_id == user.id).count() == 0:
        try:
            from scripts.seed import seed_jobs_for_recruiter

            seed_jobs_for_recruiter(db, user.id, max_jobs=15)
        except Exception:
            pass

    access = create_token(user.id, user.role, token_type="access")
    refresh = create_token(user.id, user.role, token_type="refresh")
    record_audit(
        db,
        actor_id=user.id,
        action="USER_LOGIN",
        target_type="user",
        target_id=user.id,
        metadata={"role": user.role},
    )
    db.commit()
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        user=UserResponse.model_validate(user),
    )


@router.post("/auth/refresh", response_model=TokenResponse)
def refresh_tokens(payload: RefreshRequest, db: Session = Depends(get_db)):
    claims = decode_token(payload.refresh_token)
    if claims.get("type") != "refresh":
        raise AppError(code="INVALID_TOKEN", message="Refresh token required.", status_code=401)
    user = db.query(User).filter(User.id == claims["sub"]).first()
    if not user or user.status != "active":
        raise AppError(code="USER_NOT_FOUND", message="User not found or inactive.", status_code=401)

    revoke_token(payload.refresh_token)
    if user.role == "recruiter" and db.query(Job).filter(Job.recruiter_id == user.id).count() == 0:
        try:
            from scripts.seed import seed_jobs_for_recruiter

            seed_jobs_for_recruiter(db, user.id, max_jobs=15)
        except Exception:
            pass

    access = create_token(user.id, user.role, token_type="access")
    new_refresh = create_token(user.id, user.role, token_type="refresh")
    return TokenResponse(
        access_token=access,
        refresh_token=new_refresh,
        user=UserResponse.model_validate(user),
    )


@router.post("/auth/logout")
def logout(
    authorization: str | None = Header(default=None),
    payload: dict = Depends(get_bearer_payload),
    db: Session = Depends(get_db),
):
    if authorization and authorization.lower().startswith("bearer "):
        revoke_token(authorization.split(" ", 1)[1])
    record_audit(
        db,
        actor_id=payload["sub"],
        action="USER_LOGOUT",
        target_type="user",
        target_id=payload["sub"],
    )
    db.commit()
    return {"status": "logged_out"}


@router.get("/users/me", response_model=UserResponse)
def get_me(
    payload: dict = Depends(get_bearer_payload),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == payload["sub"]).first()
    if not user:
        raise AppError(code="USER_NOT_FOUND", message="Authenticated user not found.", status_code=404)
    return user
