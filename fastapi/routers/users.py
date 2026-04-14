from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database import get_db
import models
import schemas
from utils import get_password_hash, get_current_user

router = APIRouter()

@router.post("/external", response_model=schemas.UserResponse)
def create_external_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    exist = db.query(models.Usuario).filter(models.Usuario.email == user.email).first()
    if exist:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # 2 es típicamente el ID del cliente externo en el init de la base de datos
    rol_cliente = db.query(models.Role).filter(models.Role.nombre == 'Cliente Externo').first()
    rol_id = rol_cliente.id if rol_cliente else 2

    db_user = models.Usuario(
        email=user.email,
        password_hash=get_password_hash(user.password),
        nombre=user.nombre,
        apellidos=user.apellidos,
        telefono=user.telefono,
        rol_id=rol_id 
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

@router.post("/internal", response_model=schemas.UserResponse)
def create_internal_user(user: schemas.UserCreate, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    exist = db.query(models.Usuario).filter(models.Usuario.email == user.email).first()
    if exist:
        raise HTTPException(status_code=400, detail="Email already registered")
        
    db_user = models.Usuario(
        email=user.email,
        password_hash=get_password_hash(user.password),
        nombre=user.nombre,
        apellidos=user.apellidos,
        telefono=user.telefono,
        rol_id=user.rol_id 
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

@router.get("/list", response_model=list[schemas.UserResponse])
def get_users(db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    return db.query(models.Usuario).all()


@router.put("/{user_id}", response_model=schemas.UserResponse)
def update_user(user_id: int, data: schemas.UserUpdate, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    u = db.query(models.Usuario).filter(models.Usuario.id == user_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="User not found")

    payload = data.model_dump(exclude_unset=True)

    if "email" in payload:
        new_email = payload["email"]
        exist = (
            db.query(models.Usuario)
            .filter(models.Usuario.email == new_email, models.Usuario.id != user_id)
            .first()
        )
        if exist:
            raise HTTPException(status_code=400, detail="Email already registered")
        u.email = new_email

    if "password" in payload and payload["password"]:
        u.password_hash = get_password_hash(payload["password"])

    if "nombre" in payload:
        u.nombre = payload["nombre"]
    if "apellidos" in payload:
        u.apellidos = payload["apellidos"]
    if "telefono" in payload:
        u.telefono = payload["telefono"]
    if "rol_id" in payload and payload["rol_id"] is not None:
        u.rol_id = int(payload["rol_id"])
    if "activo" in payload and payload["activo"] is not None:
        u.activo = bool(payload["activo"])

    db.commit()
    db.refresh(u)
    return u


@router.delete("/{user_id}")
def deactivate_user(user_id: int, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    u = db.query(models.Usuario).filter(models.Usuario.id == user_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="User not found")
    u.activo = False
    db.commit()
    return {"message": "User deactivated"}
