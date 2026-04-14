@extends('layouts.app')

@section('title', 'Mi Perfil')

@section('content')
<div class="py-6">
    <div class="max-w-3xl mx-auto sm:px-6 lg:px-8">
        <div class="mb-6">
            <h1 class="text-3xl font-extrabold text-gray-900">Mi Perfil</h1>
            <p class="text-sm text-gray-500 mt-1">Administra tu información de cuenta.</p>
        </div>

        @if(session('success'))
            <div class="mb-4 p-3 bg-green-50 border border-green-200 rounded-lg text-sm text-green-700">{{ session('success') }}</div>
        @endif
        @if(session('error'))
            <div class="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg text-sm text-red-700">{{ session('error') }}</div>
        @endif
        @if ($errors->any())
            <div class="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg text-sm text-red-800">
                <p class="font-semibold mb-1">Corrige lo siguiente:</p>
                <ul class="list-disc list-inside space-y-0.5">
                    @foreach ($errors->all() as $err)
                        <li>{{ $err }}</li>
                    @endforeach
                </ul>
            </div>
        @endif

        <div class="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
            <div class="p-6 border-b border-gray-100">
                <h2 class="text-lg font-bold text-gray-900">Datos personales</h2>
            </div>
            <div class="p-6">
                <form method="POST" action="{{ route('profile.update') }}" class="space-y-4">
                    @csrf
                    <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
                        <div>
                            <label class="block text-sm font-medium text-gray-700">Nombre</label>
                            <input type="text" name="nombre" required maxlength="100"
                                pattern="[a-zA-ZáéíóúÁÉÍÓÚñÑüÜ\s]+" title="Solo letras y espacios (sin números ni caracteres especiales)"
                                value="{{ old('nombre', $user['nombre'] ?? '') }}"
                                class="name-input mt-1 block w-full border border-gray-300 rounded-md shadow-sm p-2.5 focus:ring-brand focus:border-brand sm:text-sm">
                        </div>
                        <div>
                            <label class="block text-sm font-medium text-gray-700">Apellidos</label>
                            <input type="text" name="apellidos" required maxlength="100"
                                pattern="[a-zA-ZáéíóúÁÉÍÓÚñÑüÜ\s]+" title="Solo letras y espacios (sin números ni caracteres especiales)"
                                value="{{ old('apellidos', $user['apellidos'] ?? '') }}"
                                class="name-input mt-1 block w-full border border-gray-300 rounded-md shadow-sm p-2.5 focus:ring-brand focus:border-brand sm:text-sm">
                        </div>
                    </div>

                    <div>
                        <label class="block text-sm font-medium text-gray-700">Correo</label>
                        <input type="email" name="email" required maxlength="150"
                            value="{{ old('email', $user['email'] ?? '') }}"
                            class="mt-1 block w-full border border-gray-300 rounded-md shadow-sm p-2.5 focus:ring-brand focus:border-brand sm:text-sm">
                    </div>

                    <div>
                        <label class="block text-sm font-medium text-gray-700">Teléfono (opcional)</label>
                        <input id="telefono" type="text" name="telefono" inputmode="numeric" pattern="\d{10}" minlength="10" maxlength="10" autocomplete="tel"
                            value="{{ old('telefono', $user['telefono'] ?? '') }}"
                            class="mt-1 block w-full border border-gray-300 rounded-md shadow-sm p-2.5 focus:ring-brand focus:border-brand sm:text-sm">
                        <p class="mt-1 text-xs text-gray-500">Debe tener 10 dígitos (solo números).</p>
                    </div>

                    <div class="pt-2 border-t border-gray-100">
                        <h3 class="text-sm font-bold text-gray-900">Cambiar contraseña (opcional)</h3>
                        <p class="text-xs text-gray-500 mt-1">Déjala vacía si no quieres cambiarla.</p>
                        <div class="mt-3 grid grid-cols-1 sm:grid-cols-2 gap-4">
                            <div>
                                <label class="block text-sm font-medium text-gray-700">Nueva contraseña</label>
                                <input type="password" name="password" minlength="8" maxlength="128" autocomplete="new-password"
                                    class="mt-1 block w-full border border-gray-300 rounded-md shadow-sm p-2.5 focus:ring-brand focus:border-brand sm:text-sm">
                            </div>
                            <div>
                                <label class="block text-sm font-medium text-gray-700">Confirmar contraseña</label>
                                <input type="password" name="password_confirmation" minlength="8" maxlength="128" autocomplete="new-password"
                                    class="mt-1 block w-full border border-gray-300 rounded-md shadow-sm p-2.5 focus:ring-brand focus:border-brand sm:text-sm">
                            </div>
                        </div>
                    </div>

                    <div class="pt-4 flex justify-end">
                        <button type="submit"
                            class="inline-flex items-center justify-center rounded-lg border border-transparent bg-brand px-6 py-3 text-sm font-bold text-white shadow-sm hover:bg-brand-dark">
                            Guardar cambios
                        </button>
                    </div>
                </form>
            </div>
        </div>

        <div class="mt-6 bg-white rounded-xl shadow-sm border border-red-200 overflow-hidden">
            <div class="p-6 border-b border-red-100">
                <h2 class="text-lg font-bold text-red-700">Zona peligrosa</h2>
                <p class="text-sm text-gray-600 mt-1">Eliminar tu cuenta desactivará el acceso.</p>
            </div>
            <div class="p-6 flex items-center justify-between gap-4">
                <div class="min-w-0">
                    <p class="text-sm font-semibold text-gray-900">Eliminar mi cuenta</p>
                    <p class="text-xs text-gray-500">Esta acción no se puede revertir desde el portal.</p>
                </div>
                <button type="button" onclick="document.getElementById('modal-delete-account').style.display='flex'"
                    class="inline-flex items-center justify-center rounded-lg border border-transparent bg-red-600 px-5 py-2.5 text-sm font-bold text-white hover:bg-red-700">
                    Eliminar cuenta
                </button>
            </div>
        </div>

        <!-- Modal: Confirmar eliminación de cuenta -->
        <div id="modal-delete-account" class="fixed z-50 inset-0 bg-gray-900 bg-opacity-60 items-center justify-center p-4" style="display:none">
            <div class="bg-white rounded-xl shadow-xl w-full max-w-md border-t-4 border-brand">
                <div class="px-6 py-5">
                    <div class="flex items-start gap-4">
                        <div class="flex-shrink-0 h-10 w-10 rounded-full bg-red-50 text-red-700 flex items-center justify-center">
                            <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01M5.07 19h13.86c1.54 0 2.5-1.67 1.73-3L13.73 4c-.77-1.33-2.69-1.33-3.46 0L3.34 16c-.77 1.33.19 3 1.73 3z" />
                            </svg>
                        </div>
                        <div class="min-w-0">
                            <h3 class="text-lg font-extrabold text-gray-900">Eliminar cuenta</h3>
                            <p class="mt-1 text-sm text-gray-600">
                                ¿Seguro que deseas eliminar (desactivar) tu cuenta?
                            </p>
                            <p class="mt-1 text-xs text-gray-500">Esto cerrará tu sesión y desactivará tu acceso.</p>
                        </div>
                    </div>
                </div>
                <div class="bg-gray-50 px-6 py-4 flex justify-end gap-3 border-t border-gray-200">
                    <button type="button" onclick="document.getElementById('modal-delete-account').style.display='none'"
                        class="px-5 py-2 rounded-lg border border-gray-300 text-sm font-bold text-gray-700 hover:bg-gray-100">
                        Cancelar
                    </button>
                    <form method="POST" action="{{ route('profile.delete') }}">
                        @csrf
                        <button type="submit"
                            class="px-5 py-2 rounded-lg bg-brand text-white text-sm font-extrabold hover:bg-brand-dark">
                            Eliminar
                        </button>
                    </form>
                </div>
            </div>
        </div>

    </div>
</div>

<script>
(function () {
    var tel = document.getElementById('telefono');
    if (!tel) return;
    function sanitize() {
        var v = tel.value || '';
        v = v.replace(/\D+/g, '').slice(0, 10);
        if (tel.value !== v) tel.value = v;
    }
    tel.addEventListener('input', sanitize);
    tel.addEventListener('paste', function () { setTimeout(sanitize, 0); });
    sanitize();
})();

// Sanitizar campos de nombre/apellidos
(function () {
    var nameInputs = document.querySelectorAll('.name-input');
    var nameRe = /[^a-zA-ZáéíóúÁÉÍÓÚñÑüÜ\s]/g;
    nameInputs.forEach(function (el) {
        el.addEventListener('input', function () {
            var v = el.value || '';
            var cleaned = v.replace(nameRe, '');
            if (el.value !== cleaned) el.value = cleaned;
        });
        el.addEventListener('paste', function () {
            setTimeout(function () {
                var v = el.value || '';
                var cleaned = v.replace(nameRe, '');
                if (el.value !== cleaned) el.value = cleaned;
            }, 0);
        });
    });
})();
</script>
@endsection

