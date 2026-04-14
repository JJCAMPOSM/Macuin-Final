from jose import jwt, JWTError
from datetime import datetime, timedelta
import hashlib
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from passlib.context import CryptContext
from passlib.exc import UnknownHashError

SECRET_KEY = "macuin_super_secret_key_change_in_prod"
ALGORITHM = "HS256"

pwd_context = CryptContext(schemes=["pbkdf2_sha256", "bcrypt"], deprecated="auto")

# Esquema de seguridad Bearer para extraer el token del header Authorization
_bearer_scheme = HTTPBearer()


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return pwd_context.verify(plain_password, hashed_password)
    except UnknownHashError:
        # Dev-only: allow plaintext stored in DB (NOT for production)
        if plain_password == hashed_password:
            return True
        # Legacy support for older SHA256 hashes
        return hashlib.sha256(plain_password.encode('utf-8')).hexdigest() == hashed_password
    except Exception:
        return False


def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=1440)  # 24 horas
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer_scheme),
) -> dict:
    """Dependencia de FastAPI que valida el JWT y retorna los datos del usuario.

    Uso: agregar ``current_user: dict = Depends(get_current_user)`` a cualquier
    endpoint que requiera autenticación.  El dict retornado contiene al menos
    ``{"id": int, "rol_id": int}``.
    """
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        rol_id = payload.get("rol_id")
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token inválido: no contiene identificador de usuario.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return {"id": int(user_id), "rol_id": rol_id}
    except JWTError as exc:
        detail = "Token expirado." if "expired" in str(exc).lower() else "Token inválido o expirado."
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=detail,
            headers={"WWW-Authenticate": "Bearer"},
        )

