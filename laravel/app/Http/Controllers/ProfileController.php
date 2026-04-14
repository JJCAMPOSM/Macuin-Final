<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;
use Illuminate\Support\Facades\Http;

class ProfileController extends Controller
{
    public function show()
    {
        $user = session('user');
        if (! $user) {
            return redirect()->route('login');
        }
        return view('profile.index', ['user' => $user]);
    }

    public function update(Request $request)
    {
        $user = session('user');
        if (! $user) {
            return redirect()->route('login');
        }

        $validated = $request->validate([
            'nombre' => ['required', 'string', 'max:100', 'regex:/^[a-zA-ZáéíóúÁÉÍÓÚñÑüÜ\s]+$/u'],
            'apellidos' => ['required', 'string', 'max:100', 'regex:/^[a-zA-ZáéíóúÁÉÍÓÚñÑüÜ\s]+$/u'],
            'email' => ['required', 'string', 'email', 'max:150'],
            'telefono' => ['nullable', 'regex:/^\d{10}$/'],
            'password' => ['nullable', 'string', 'min:8', 'max:128', 'confirmed'],
        ], [
            'nombre.regex' => 'El nombre solo puede contener letras y espacios.',
            'apellidos.regex' => 'Los apellidos solo pueden contener letras y espacios.',
            'password.confirmed' => 'Las contraseñas no coinciden.',
            'telefono.regex' => 'El teléfono debe tener exactamente 10 dígitos (solo números).',
        ]);

        $payload = [
            'nombre' => $validated['nombre'],
            'apellidos' => $validated['apellidos'],
            'email' => $validated['email'],
            'telefono' => $validated['telefono'] ?? null,
        ];
        if (! empty($validated['password'])) {
            $payload['password'] = $validated['password'];
        }

        $token = session('jwt_token', '');

        try {
            $res = Http::withToken($token)->timeout(8)->put("http://api:8000/api/users/{$user['id']}", $payload);
            if ($res->successful()) {
                $updated = $res->json();
                // Mantener rol/id en sesión; actualizar campos editables
                session(['user' => array_merge($user, $updated)]);
                return back()->with('success', 'Perfil actualizado exitosamente.');
            }
        } catch (\Exception $e) {}

        return back()->with('error', 'No se pudo actualizar el perfil.');
    }

    public function destroy(Request $request)
    {
        $user = session('user');
        if (! $user) {
            return redirect()->route('login');
        }

        $token = session('jwt_token', '');

        try {
            $res = Http::withToken($token)->timeout(8)->delete("http://api:8000/api/users/{$user['id']}");
            if ($res->successful()) {
                session()->forget(['user', 'jwt_token', 'cart']);
                return redirect()->route('login')->with('success', 'Tu cuenta fue eliminada (desactivada).');
            }
        } catch (\Exception $e) {}

        return back()->with('error', 'No se pudo eliminar tu cuenta.');
    }
}
