import re

from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional, List
from datetime import datetime
from decimal import Decimal

_LETTERS_RE = re.compile(r'^[a-zA-ZáéíóúÁÉÍÓÚñÑüÜ\s]+$')

class UserAuth(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)

class UserCreate(UserAuth):
    nombre: str
    apellidos: str
    telefono: Optional[str] = None
    rol_id: int

    @field_validator('nombre', 'apellidos')
    @classmethod
    def only_letters(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError('Este campo es obligatorio.')
        if not _LETTERS_RE.match(v):
            raise ValueError('Solo se permiten letras y espacios (sin números ni caracteres especiales).')
        return v

class UserResponse(BaseModel):
    id: int
    email: str
    nombre: str
    apellidos: str
    telefono: Optional[str] = None
    rol_id: int
    activo: Optional[bool] = True
    
    class Config:
        from_attributes = True

class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    password: Optional[str] = Field(default=None, min_length=8)
    nombre: Optional[str] = None
    apellidos: Optional[str] = None
    telefono: Optional[str] = None
    rol_id: Optional[int] = None
    activo: Optional[bool] = None

    @field_validator('nombre', 'apellidos')
    @classmethod
    def only_letters(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        v = v.strip()
        if v and not _LETTERS_RE.match(v):
            raise ValueError('Solo se permiten letras y espacios (sin números ni caracteres especiales).')
        return v

class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse

class OrderItemCreate(BaseModel):
    producto_id: int
    cantidad: int

class OrderCreate(BaseModel):
    usuario_id: int
    tipo_cliente: str
    notas: Optional[str] = None
    direccion_envio: Optional[str] = None
    productos: List[OrderItemCreate]

class ProductResponse(BaseModel):
    id: int
    sku: str
    nombre: str
    descripcion: Optional[str] = None
    marca: Optional[str] = None
    imagen_url: Optional[str] = None
    precio: Decimal
    
    class Config:
        from_attributes = True
