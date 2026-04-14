from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import requests
import os
import re

app = Flask(__name__)
app.secret_key = 'macuin_secret_dev_key'
API_URL = os.getenv('API_URL', 'http://api:8000')

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_LETTERS_RE = re.compile(r'^[a-zA-ZáéíóúÁÉÍÓÚñÑüÜ\s]+$')
_IMG_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
_MAX_IMAGE_BYTES = 5 * 1024 * 1024
_ORDER_STATES = {"Pendiente", "En Proceso", "Enviado", "Entregado", "Cancelado"}


def _flash_errors(errs):
    for msg in errs:
        flash(msg, "error")


def _validate_login(email, password):
    errs = []
    email = (email or "").strip()
    if not email:
        errs.append("El correo electrónico es obligatorio.")
    elif not _EMAIL_RE.match(email):
        errs.append("Introduce un correo electrónico válido.")
    pw = password or ""
    if not pw:
        errs.append("La contraseña es obligatoria.")
    elif len(pw) < 8:
        errs.append("La contraseña debe tener al menos 8 caracteres (igual que en la API).")
    elif len(pw) > 256:
        errs.append("La contraseña es demasiado larga.")
    return errs, email, pw


def _validate_image_file(storage):
    """Valida archivo de imagen opcional; devuelve mensaje de error o None."""
    if not storage or not storage.filename:
        return None
    ext = os.path.splitext(storage.filename.lower())[1]
    if ext not in _IMG_EXT:
        return "La imagen debe ser JPG, PNG, WebP o GIF."
    try:
        storage.stream.seek(0, os.SEEK_END)
        size = storage.stream.tell()
        storage.stream.seek(0)
    except Exception:
        return "No se pudo leer el archivo de imagen."
    if size > _MAX_IMAGE_BYTES:
        return "La imagen no puede superar 5 MB."
    return None


def _validate_imagen_url(url: str):
    if not url:
        return None
    if len(url) > 512:
        return "La URL de imagen no puede superar 512 caracteres."
    if not (url.startswith("http://") or url.startswith("https://")):
        return "La URL de imagen debe comenzar con http:// o https://"
    return None


def _validate_product_create(form, files):
    errs = []
    sku = (form.get("sku") or "").strip()
    nombre = (form.get("nombre") or "").strip()
    categoria = (form.get("categoria") or "").strip() or "General"
    marca = (form.get("marca") or "").strip()
    descripcion = (form.get("descripcion") or "").strip()

    if not sku:
        errs.append("El SKU es obligatorio.")
    elif len(sku) > 50:
        errs.append("El SKU no puede superar 50 caracteres.")
    if not nombre:
        errs.append("El nombre del producto es obligatorio.")
    elif len(nombre) > 150:
        errs.append("El nombre no puede superar 150 caracteres.")
    if len(categoria) > 100:
        errs.append("La categoría no puede superar 100 caracteres.")
    if len(marca) > 100:
        errs.append("La marca no puede superar 100 caracteres.")

    try:
        precio = float(form.get("precio", ""))
        if precio < 0:
            errs.append("El precio no puede ser negativo.")
    except (TypeError, ValueError):
        errs.append("Indica un precio válido.")
        precio = None

    try:
        stock = int(form.get("stock", ""))
        if stock < 0:
            errs.append("El stock no puede ser negativo.")
    except (TypeError, ValueError):
        errs.append("El stock debe ser un número entero.")
        stock = None

    try:
        stock_min = int(form.get("stock_minimo", "5") or "5")
        if stock_min < 0:
            errs.append("El stock mínimo no puede ser negativo.")
    except (TypeError, ValueError):
        errs.append("El stock mínimo debe ser un número entero.")
        stock_min = 5

    img_err = _validate_image_file(files.get("imagen_archivo"))
    if img_err:
        errs.append(img_err)

    if errs:
        return errs, None

    data = {
        "sku": sku,
        "nombre": nombre,
        "categoria": categoria,
        "marca": marca,
        "precio": precio,
        "descripcion": descripcion,
        "stock": stock,
        "stock_minimo": stock_min,
    }
    return [], data


def _validate_product_update(form, files):
    errs = []
    nombre = (form.get("nombre") or "").strip()
    categoria = (form.get("categoria") or "").strip()
    marca = (form.get("marca") or "").strip()
    descripcion = (form.get("descripcion") or "").strip()

    if not nombre:
        errs.append("El nombre del producto es obligatorio.")
    elif len(nombre) > 150:
        errs.append("El nombre no puede superar 150 caracteres.")
    if len(categoria) > 100:
        errs.append("La categoría no puede superar 100 caracteres.")
    if len(marca) > 100:
        errs.append("La marca no puede superar 100 caracteres.")

    try:
        precio = float(form.get("precio", ""))
        if precio < 0:
            errs.append("El precio no puede ser negativo.")
    except (TypeError, ValueError):
        errs.append("Indica un precio válido.")
        precio = None

    try:
        stock = int(form.get("stock", ""))
        if stock < 0:
            errs.append("El stock no puede ser negativo.")
    except (TypeError, ValueError):
        errs.append("El stock debe ser un número entero.")
        stock = None

    img_err = _validate_image_file(files.get("imagen_archivo"))
    if img_err:
        errs.append(img_err)

    if errs:
        return errs, None

    data = {
        "nombre": nombre,
        "categoria": categoria,
        "marca": marca,
        "precio": precio,
        "descripcion": descripcion,
        "stock": stock,
    }
    return [], data


def _validate_internal_user(form):
    errs = []
    nombre = (form.get("nombre") or "").strip()
    apellidos = (form.get("apellidos") or "").strip()
    email = (form.get("email") or "").strip()
    telefono = (form.get("telefono") or "").strip()
    password = form.get("password") or ""
    password2 = form.get("password_confirmation") or ""

    if not nombre:
        errs.append("El nombre es obligatorio.")
    elif len(nombre) > 100:
        errs.append("El nombre no puede superar 100 caracteres.")
    elif not _LETTERS_RE.match(nombre):
        errs.append("El nombre solo puede contener letras y espacios.")
    if not apellidos:
        errs.append("Los apellidos son obligatorios.")
    elif len(apellidos) > 100:
        errs.append("Los apellidos no pueden superar 100 caracteres.")
    elif not _LETTERS_RE.match(apellidos):
        errs.append("Los apellidos solo pueden contener letras y espacios.")
    if not email:
        errs.append("El correo es obligatorio.")
    elif not _EMAIL_RE.match(email):
        errs.append("El formato del correo no es válido.")
    elif len(email) > 150:
        errs.append("El correo es demasiado largo.")

    if telefono:
        if not re.match(r"^\d{10}$", telefono):
            errs.append("El teléfono debe tener exactamente 10 dígitos (solo números).")

    if len(password) < 8:
        errs.append("La contraseña debe tener al menos 8 caracteres.")
    elif len(password) > 128:
        errs.append("La contraseña es demasiado larga.")
    if password != password2:
        errs.append("Las contraseñas no coinciden.")

    try:
        rol_id = int(form.get("rol_id", 3))
        if rol_id not in (1, 3):
            errs.append("El rol seleccionado no es válido para personal interno.")
    except (TypeError, ValueError):
        errs.append("El rol no es válido.")

    if errs:
        return errs, None

    return [], {
        "nombre": nombre,
        "apellidos": apellidos,
        "email": email,
        "password": password,
        "telefono": telefono,
        "rol_id": rol_id,
    }


def _auth_headers():
    """Construye el header Authorization con el JWT almacenado en sesión."""
    token = session.get('token')
    if token:
        return {"Authorization": f"Bearer {token}"}
    return {}


def api_get(path):
    try:
        r = requests.get(f"{API_URL}{path}", headers=_auth_headers(), timeout=5)
        return r.json() if r.status_code == 200 else []
    except:
        return []


def api_post(path, json_data):
    try:
        r = requests.post(f"{API_URL}{path}", json=json_data, headers=_auth_headers(), timeout=5)
        return r.json(), r.status_code
    except:
        return {}, 500


def api_post_file(path, file_storage):
    try:
        r = requests.post(
            f"{API_URL}{path}",
            files={
                "file": (
                    file_storage.filename,
                    file_storage.stream,
                    file_storage.mimetype or "application/octet-stream",
                )
            },
            headers=_auth_headers(),
            timeout=60,
        )
        try:
            return r.json(), r.status_code
        except Exception:
            return {}, r.status_code
    except Exception:
        return {}, 500


def api_put(path, json_data):
    try:
        r = requests.put(f"{API_URL}{path}", json=json_data, headers=_auth_headers(), timeout=5)
        return r.json(), r.status_code
    except:
        return {}, 500


def api_delete(path):
    try:
        r = requests.delete(f"{API_URL}{path}", headers=_auth_headers(), timeout=5)
        return r.json(), r.status_code
    except:
        return {}, 500


def require_login():
    return 'user' not in session


def is_admin():
    return session.get('user', {}).get('rol_id') == 1


def is_internal_staff():
    return session.get('user', {}).get('rol_id') == 3


@app.context_processor
def inject_user_roles():
    return {
        'is_admin': is_admin(),
        'is_internal_staff': is_internal_staff()
    }


# ─── AUTH ──────────────────────────────────────────────────────
@app.route('/')
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        ve, email, password = _validate_login(
            request.form.get('email'), request.form.get('password')
        )
        if ve:
            _flash_errors(ve)
            return render_template('login.html')
        data, code = api_post('/api/auth/login', {"email": email, "password": password})
        if code == 200 and isinstance(data, dict):
            user = data.get('user')
            if not user:
                flash('Autenticación recibida, pero la respuesta no contiene datos de usuario.', 'error')
            elif user.get('rol_id') in [1, 3]:
                session['user'] = user
                session['token'] = data.get('access_token')
                flash('Inicio de sesión correcto. Redirigiendo al dashboard interno...', 'success')
                return redirect(url_for('dashboard'))
            else:
                flash(
                    f'Inicio de sesión correcto, pero tu rol actual ({user.get("rol_id")}) no tiene acceso al portal interno.',
                    'error',
                )
        elif code == 401:
            flash('Credenciales incorrectas. Verifica tu correo y contraseña.', 'error')
        elif code == 500:
            flash('Error de conexión con el servicio de autenticación. Intenta de nuevo más tarde.', 'error')
        else:
            flash(f'Error de autenticación ({code}). Por favor contacta con soporte.', 'error')
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


# ─── DASHBOARD ─────────────────────────────────────────────────
@app.route('/dashboard')
def dashboard():
    if require_login():
        return redirect(url_for('login'))
    # Estadísticas reales desde la API
    orders = api_get('/api/orders/all') or []
    products = api_get('/api/products') or []
    users = api_get('/api/users/list') or []
    total_ventas = sum(float(o.get('total', 0)) for o in orders)
    total_pedidos = len(orders)
    clientes = len([u for u in users if u.get('rol_id') == 2])
    ticket = (total_ventas / total_pedidos) if total_pedidos > 0 else 0
    stats = {
        'ventas': total_ventas,
        'pedidos': total_pedidos,
        'clientes': clientes,
        'ticket': ticket,
        'ordenes_recientes': orders[-5:][::-1]
    }
    return render_template('dashboard.html', stats=stats, is_admin=is_admin(), is_internal_staff=is_internal_staff())


# ─── INVENTARIO (CRUD completo) ─────────────────────────────────
PREDEFINED_CATEGORIES = [
    "Motor", "Transmisión", "Frenos", "Suspensión y Dirección", 
    "Eléctrico", "Carrocería", "Accesorios", "Lubricantes y Fluidos"
]
PREDEFINED_BRANDS = [
    "Bosch", "ACDelco", "Brembo", "Motorcraft", "NGK", 
    "Denso", "Valeo", "Monroe", "Sachs", "LUK", 
    "Castrol", "Mobil", "Gondher", "LTH", "Michelin"
]

@app.route('/inventory')
def inventory():
    if require_login():
        return redirect(url_for('login'))
    result = api_get('/api/products')
    if isinstance(result, dict):
        products = result.get('products', [])
    else:
        products = result or []
        
    db_categorias = {(p.get('categoria') or '').strip() for p in products if (p.get('categoria') or '').strip()}
    categorias = sorted(list(set(PREDEFINED_CATEGORIES) | db_categorias))
    
    db_marcas = {(p.get('marca') or '').strip() for p in products if (p.get('marca') or '').strip()}
    marcas = sorted(list(set(PREDEFINED_BRANDS) | db_marcas))
    
    return render_template('inventory.html', products=products, categorias=categorias, marcas=marcas)


@app.route('/inventory/create', methods=['POST'])
def inventory_create():
    if require_login():
        return redirect(url_for('login'))
    verrs, data = _validate_product_create(request.form, request.files)
    if verrs:
        _flash_errors(verrs)
        return redirect(url_for('inventory'))
    resp, code = api_post('/api/products/', data)
    if code == 200:
        pid = resp.get("id") if isinstance(resp, dict) else None
        archivo = request.files.get("imagen_archivo")
        if pid and archivo and archivo.filename:
            _, up_code = api_post_file(f"/api/products/{pid}/image", archivo)
            if up_code != 200:
                flash("Producto creado, pero hubo un error al subir la imagen.", "error")
            else:
                flash("Producto creado exitosamente.", "success")
        else:
            flash("Producto creado exitosamente.", "success")
    else:
        flash("Error al crear el producto en el servidor.", "error")
    return redirect(url_for('inventory'))


@app.route('/inventory/update/<int:product_id>', methods=['POST'])
def inventory_update(product_id):
    if require_login():
        return redirect(url_for('login'))
    verrs, data = _validate_product_update(request.form, request.files)
    if verrs:
        _flash_errors(verrs)
        return redirect(url_for('inventory'))
    _, code = api_put(f'/api/products/{product_id}', data)
    archivo = request.files.get("imagen_archivo")
    if code == 200 and archivo and archivo.filename:
        _, up_code = api_post_file(f"/api/products/{product_id}/image", archivo)
        if up_code != 200:
            flash("Producto actualizado, pero hubo un error al subir la imagen.", "error")
        else:
            flash("Producto actualizado exitosamente.", "success")
    elif code == 200:
        flash('Producto actualizado exitosamente.', 'success')
    else:
        flash('Error al actualizar el producto en el servidor.', 'error')
    return redirect(url_for('inventory'))


@app.route('/inventory/delete/<int:product_id>', methods=['POST'])
def inventory_delete(product_id):
    if require_login():
        return redirect(url_for('login'))
    _, code = api_delete(f'/api/products/{product_id}')
    if code == 200:
        flash('Producto eliminado.', 'success')
    else:
        flash('Error al eliminar el producto.', 'error')
    return redirect(url_for('inventory'))


# ─── ÓRDENES (STAFF) ───────────────────────────────────────────
@app.route('/orders')
def orders():
    if require_login():
        return redirect(url_for('login'))
    all_orders = api_get('/api/orders/all')
    return render_template('orders.html', orders=all_orders)


@app.route('/pedidos/detalle/<int:order_id>')
def pedido_detalle(order_id):
    if require_login():
        return jsonify({'error': 'No autorizado'}), 401
    all_orders = api_get('/api/orders/all')
    if not isinstance(all_orders, list):
        return jsonify({'error': 'No se pudo obtener el detalle'}), 500
    order = next((o for o in all_orders if o.get('id') == order_id), None)
    if not order:
        return jsonify({'error': 'Pedido no encontrado'}), 404
    response = {
        'cliente': order.get('cliente_nombre') or f"Usuario {order.get('usuario_id')}",
        'tipo': order.get('tipo_cliente') or 'Cliente',
        'estado': order.get('estado') or 'Pendiente',
        'total': float(order.get('total', 0.0)),
        'creado_en': order.get('creado_en'),
        'productos': [
            {
                'nombre': d.get('producto_nombre') or f"Producto #{d.get('producto_id')}",
                'cantidad': d.get('cantidad', 0),
                'precio': f"${float(d.get('precio_unitario', 0.0)):.2f}",
                'subtotal': f"${float(d.get('subtotal', 0.0)):.2f}"
            }
            for d in order.get('detalles', [])
        ]
    }
    return jsonify(response)


@app.route('/orders/update/<int:order_id>', methods=['POST'])
def update_order(order_id):
    if require_login():
        return redirect(url_for('login'))
    nuevo_estado = (request.form.get('estado') or '').strip()
    if nuevo_estado not in _ORDER_STATES:
        flash('Estado del pedido no válido.', 'error')
        return redirect(url_for('orders'))
    api_put(f'/api/orders/{order_id}', {"estado": nuevo_estado})
    flash(f'Estado del pedido actualizado a "{nuevo_estado}".', 'success')
    return redirect(url_for('orders'))


# ─── USUARIOS INTERNOS (CRUD) ────────────────────────────────────
@app.route('/users')
def users():
    if require_login():
        return redirect(url_for('login'))
    all_users = api_get('/api/users/list')
    if not isinstance(all_users, list):
        all_users = []
    return render_template('users.html', users=all_users)


@app.route('/users/create', methods=['POST'])
def create_user():
    if require_login():
        return redirect(url_for('login'))
    verrs, data = _validate_internal_user(request.form)
    if verrs:
        _flash_errors(verrs)
        return redirect(url_for('users'))
    _, code = api_post('/api/users/internal', data)
    if code == 200:
        flash('Usuario creado exitosamente.', 'success')
    else:
        flash('Error al crear el usuario. Puede que el correo ya exista.', 'error')
    return redirect(url_for('users'))


@app.route('/users/update/<int:user_id>', methods=['POST'])
def update_user(user_id):
    if require_login():
        return redirect(url_for('login'))
    # Edición simple: campos básicos, password opcional
    payload = {
        "nombre": (request.form.get("nombre") or "").strip(),
        "apellidos": (request.form.get("apellidos") or "").strip(),
        "email": (request.form.get("email") or "").strip(),
        "telefono": (request.form.get("telefono") or "").strip(),
    }
    try:
        rol_id = request.form.get("rol_id")
        if rol_id is not None and str(rol_id).strip() != "":
            payload["rol_id"] = int(rol_id)
    except (TypeError, ValueError):
        pass

    pw = request.form.get("password") or ""
    pw2 = request.form.get("password_confirmation") or ""
    if pw or pw2:
        if len(pw) < 8:
            flash("La contraseña debe tener al menos 8 caracteres.", "error")
            return redirect(url_for('users'))
        if pw != pw2:
            flash("Las contraseñas no coinciden.", "error")
            return redirect(url_for('users'))
        payload["password"] = pw

    # limpiar campos vacíos opcionales
    if payload.get("telefono") == "":
        payload["telefono"] = None

    _, code = api_put(f'/api/users/{user_id}', payload)
    if code == 200:
        flash("Usuario actualizado exitosamente.", "success")
    else:
        flash("Error al actualizar el usuario (puede que el correo ya exista).", "error")
    return redirect(url_for('users'))


@app.route('/users/delete/<int:user_id>', methods=['POST'])
def delete_user(user_id):
    if require_login():
        return redirect(url_for('login'))
    _, code = api_delete(f'/api/users/{user_id}')
    if code == 200:
        flash("Usuario eliminado (desactivado).", "success")
    else:
        flash("Error al eliminar el usuario.", "error")
    return redirect(url_for('users'))


# ─── REPORTES (DESCARGAS) ───────────────────────────────────────
@app.route('/reports/<string:formato>/<string:tipo>')
def download_report(formato, tipo):
    if require_login():
        return redirect(url_for('login'))
    try:
        r = requests.get(f"{API_URL}/api/reports/{formato}/{tipo}", headers=_auth_headers(), stream=True, timeout=15)
        if r.status_code == 200:
            return (r.content, 200, {
                'Content-Disposition': f'attachment; filename="reporte_{tipo}.{formato}"',
                'Content-Type': r.headers.get('content-type', 'application/octet-stream')
            })
    except Exception as e:
        pass
    flash("Error al generar el reporte.")
    return redirect(url_for('dashboard'))


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
