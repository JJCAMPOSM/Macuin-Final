import os
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from database import get_db
import models
from utils import get_current_user

router = APIRouter()

FASTAPI_ROOT = Path(__file__).resolve().parent.parent
UPLOAD_PRODUCTS_DIR = FASTAPI_ROOT / "uploads" / "products"
ALLOWED_IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
MAX_IMAGE_BYTES = 5 * 1024 * 1024

PUBLIC_API_BASE = os.getenv("PUBLIC_API_URL", "").rstrip("/")


def public_imagen_url(stored: str | None) -> str | None:
    if not stored or not str(stored).strip():
        return None
    s = str(stored).strip()
    if s.startswith("http://") or s.startswith("https://"):
        return s
    if PUBLIC_API_BASE:
        path = s if s.startswith("/") else f"/{s}"
        return f"{PUBLIC_API_BASE}{path}"
    return s


def product_payload(p: models.Producto, db: Session) -> dict:
    inv = db.query(models.Inventario).filter(models.Inventario.producto_id == p.id).first()
    return {
        "id": p.id,
        "sku": p.sku,
        "nombre": p.nombre,
        "descripcion": p.descripcion,
        "marca": p.marca,
        "precio": float(p.precio),
        "categoria": p.categoria.nombre if p.categoria else "",
        "stock": inv.stock_actual if inv else 0,
        "imagen_url": public_imagen_url(p.imagen_url),
    }


@router.get("/")
def get_products(
    skip: int = 0,
    limit: int = 100,
    search: str = None,
    categoria: str = None,
    precio_min: float = None,
    precio_max: float = None,
    db: Session = Depends(get_db),
):
    query = db.query(models.Producto).filter(models.Producto.activo == True)

    if search:
        query = query.filter(
            models.Producto.nombre.ilike(f"%{search}%") | models.Producto.marca.ilike(f"%{search}%")
        )
    if categoria:
        query = query.join(models.Categoria).filter(models.Categoria.nombre.ilike(f"%{categoria}%"))
    if precio_min is not None:
        query = query.filter(models.Producto.precio >= precio_min)
    if precio_max is not None:
        query = query.filter(models.Producto.precio <= precio_max)

    total = query.count()
    products = query.offset(skip).limit(limit).all()
    result = [product_payload(p, db) for p in products]
    return {"total": total, "products": result}


@router.get("/{product_id}")
def get_product(product_id: int, db: Session = Depends(get_db)):
    p = db.query(models.Producto).filter(models.Producto.id == product_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Product not found")
    return product_payload(p, db)


@router.post("/")
def create_product(data: dict, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    cat = db.query(models.Categoria).filter(models.Categoria.nombre == data.get("categoria", "General")).first()
    if not cat:
        cat = models.Categoria(nombre=data.get("categoria", "General"), descripcion="")
        db.add(cat)
        db.commit()

    raw_url = data.get("imagen_url")
    if raw_url is not None and isinstance(raw_url, str) and not raw_url.strip():
        raw_url = None

    p = models.Producto(
        categoria_id=cat.id,
        sku=data["sku"],
        nombre=data["nombre"],
        descripcion=data.get("descripcion", ""),
        marca=data.get("marca", ""),
        precio=data["precio"],
        imagen_url=raw_url,
    )
    db.add(p)
    db.commit()
    db.refresh(p)

    inv = models.Inventario(
        producto_id=p.id,
        stock_actual=data.get("stock", 0),
        stock_minimo=data.get("stock_minimo", 5),
    )
    db.add(inv)
    db.commit()
    return {"id": p.id, "nombre": p.nombre}


@router.post("/{product_id}/image")
async def upload_product_image(product_id: int, file: UploadFile = File(...), db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    p = db.query(models.Producto).filter(models.Producto.id == product_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Product not found")

    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_IMAGE_EXT:
        raise HTTPException(
            status_code=400,
            detail=f"Tipo no permitido. Use: {', '.join(sorted(ALLOWED_IMAGE_EXT))}",
        )

    UPLOAD_PRODUCTS_DIR.mkdir(parents=True, exist_ok=True)
    fname = f"{uuid.uuid4().hex}{ext}"
    dest = UPLOAD_PRODUCTS_DIR / fname

    content = await file.read()
    if len(content) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=400, detail="Imagen demasiado grande (máximo 5 MB)")

    dest.write_bytes(content)

    p.imagen_url = f"/uploads/products/{fname}"
    db.commit()
    db.refresh(p)

    return {
        "message": "Imagen guardada",
        "imagen_url": public_imagen_url(p.imagen_url),
        "stored_path": p.imagen_url,
    }


@router.put("/{product_id}")
def update_product(product_id: int, data: dict, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    p = db.query(models.Producto).filter(models.Producto.id == product_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Product not found")
    if "nombre" in data:
        p.nombre = data["nombre"]
    if "descripcion" in data:
        p.descripcion = data["descripcion"]
    if "marca" in data:
        p.marca = data["marca"]
    if "categoria" in data:
        cat_name = str(data["categoria"]).strip()
        if cat_name:
            cat = db.query(models.Categoria).filter(models.Categoria.nombre == cat_name).first()
            if not cat:
                cat = models.Categoria(nombre=cat_name, descripcion="")
                db.add(cat)
                db.commit()
                db.refresh(cat)
            p.categoria_id = cat.id
    if "precio" in data:
        p.precio = data["precio"]
    if "imagen_url" in data:
        v = data["imagen_url"]
        p.imagen_url = v.strip() if isinstance(v, str) and v.strip() else None
    if "stock" in data:
        inv = db.query(models.Inventario).filter(models.Inventario.producto_id == p.id).first()
        if inv:
            inv.stock_actual = data["stock"]
    db.commit()
    return {"message": "Product updated"}


@router.delete("/{product_id}")
def delete_product(product_id: int, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    p = db.query(models.Producto).filter(models.Producto.id == product_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Product not found")
    p.activo = False
    db.commit()
    return {"message": "Product deactivated"}
