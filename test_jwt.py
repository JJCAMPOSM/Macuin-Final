import requests

API = "http://localhost:8001"

# 1. Test endpoint protegido SIN token
print("=== TEST 1: Endpoint protegido SIN token ===")
r = requests.get(f"{API}/api/users/list")
print(f"Status: {r.status_code} | Body: {r.json()}")
assert r.status_code in (401, 403), f"Expected 401/403, got {r.status_code}"
print(f"✅ RECHAZADO correctamente ({r.status_code})\n")

# 2. Test endpoint publico SIN token
print("=== TEST 2: Endpoint publico SIN token ===")
r = requests.get(f"{API}/api/products/")
print(f"Status: {r.status_code} | Body: {r.json()}")
assert r.status_code == 200, f"Expected 200, got {r.status_code}"
print("✅ ACCESIBLE correctamente (200)\n")

# 3. Login y obtener token
print("=== TEST 3: Login ===")
r = requests.post(f"{API}/api/auth/login", json={"email": "admin@macuin.com", "password": "admin123"})
print(f"Status: {r.status_code}")
data = r.json()
token = data.get("access_token")
print(f"Token recibido: {token[:30]}..." if token else "ERROR: No token!")
assert token, "Login failed!"
print("✅ LOGIN exitoso\n")

# 4. Endpoint protegido CON token
print("=== TEST 4: Endpoint protegido CON token ===")
r = requests.get(f"{API}/api/users/list", headers={"Authorization": f"Bearer {token}"})
print(f"Status: {r.status_code} | Items: {len(r.json())}")
assert r.status_code == 200, f"Expected 200, got {r.status_code}"
print("✅ ACCESIBLE con token (200)\n")

# 5. Otro endpoint protegido CON token
print("=== TEST 5: Ordenes CON token ===")
r = requests.get(f"{API}/api/orders/all", headers={"Authorization": f"Bearer {token}"})
print(f"Status: {r.status_code}")
assert r.status_code == 200, f"Expected 200, got {r.status_code}"
print("✅ ACCESIBLE con token (200)\n")

# 6. Ordenes SIN token
print("=== TEST 6: Ordenes SIN token ===")
r = requests.get(f"{API}/api/orders/all")
print(f"Status: {r.status_code} | Body: {r.json()}")
assert r.status_code in (401, 403), f"Expected 401/403, got {r.status_code}"
print(f"✅ RECHAZADO correctamente ({r.status_code})\n")

print("🎉 TODOS LOS TESTS PASARON — La protección JWT funciona correctamente.")
