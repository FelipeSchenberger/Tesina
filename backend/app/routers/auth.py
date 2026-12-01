"""Router de autenticación: registro y login."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Usuario
from app.routers.deps import get_current_user
from app.schemas.usuario import TokenResponse, UsuarioCreate, UsuarioLogin, UsuarioMeResponse, UsuarioResponse
from app.utils.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/api", tags=["Autenticación"])


@router.post(
    "/register",
    response_model=UsuarioResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar nuevo usuario",
)
def register(data: UsuarioCreate, db: Session = Depends(get_db)):
    """Crea un usuario nuevo. Retorna error si el email ya existe."""
    existing = db.query(Usuario).filter(Usuario.email == data.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe un usuario con ese email",
        )

    user = Usuario(
        nombre=data.nombre,
        email=data.email,
        password_hash=hash_password(data.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Iniciar sesión",
)
def login(data: UsuarioLogin, db: Session = Depends(get_db)):
    """Autentica al usuario y retorna un JWT."""
    user = db.query(Usuario).filter(Usuario.email == data.email).first()
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales incorrectas",
        )

    token = create_access_token(data={"sub": str(user.id)})
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UsuarioMeResponse, summary="Usuario autenticado")
def me(user: Usuario = Depends(get_current_user)):
    """Devuelve los datos básicos del usuario autenticado."""
    return user
