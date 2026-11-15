"""Schemas Pydantic para Usuario."""

from datetime import datetime

from pydantic import BaseModel, EmailStr


# ── Request ────────────────────────────────────────────────────────
class UsuarioCreate(BaseModel):
    """Datos requeridos para registrar un usuario."""

    nombre: str
    email: EmailStr
    password: str


class UsuarioLogin(BaseModel):
    """Datos requeridos para login."""

    email: EmailStr
    password: str


# ── Response ───────────────────────────────────────────────────────
class UsuarioResponse(BaseModel):
    """Datos públicos de un usuario."""

    id: int
    nombre: str
    email: str
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    """Respuesta de autenticación con JWT."""

    access_token: str
    token_type: str = "bearer"
