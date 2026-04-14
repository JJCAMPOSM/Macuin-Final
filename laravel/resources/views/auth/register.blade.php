@extends('layouts.app', ['hideNav' => true])

@section('title', 'Registro de Cliente')

@section('content')
<div class="min-h-screen flex items-center justify-center bg-gray-50 py-12 px-4 sm:px-6 lg:px-8">
    <div class="max-w-md w-full">
        <div class="text-center mb-10">
            <h1 class="text-4xl font-extrabold text-brand tracking-tighter">MACUIN</h1>
            <p class="text-gray-500 mt-2 text-sm uppercase tracking-wider font-semibold">Registro de Nuevo Cliente</p>
        </div>

        <div class="bg-white py-8 px-6 shadow-xl rounded-xl border border-gray-100 sm:px-10">
            @if($errors->any())
                <div class="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg text-sm text-red-700">
                    <p class="font-semibold mb-1">Revisa los siguientes datos:</p>
                    <ul class="list-disc list-inside space-y-0.5">
                        @foreach($errors->all() as $err)
                            <li>{{ $err }}</li>
                        @endforeach
                    </ul>
                </div>
            @endif
            @if(session('success'))
                <div class="mb-4 p-3 bg-green-50 border border-green-200 rounded-lg text-sm text-green-700">
                    {{ session('success') }}
                </div>
            @endif

            <form class="space-y-5" action="{{ route('register.post') }}" method="POST">
                @csrf
                <div class="grid grid-cols-2 gap-4">
                    <div>
                        <label for="nombre" class="block text-sm font-medium text-gray-700">Nombre</label>
                        <input id="nombre" name="nombre" type="text" required maxlength="100" autocomplete="given-name" pattern="[a-zA-ZáéíóúÁÉÍÓÚñÑüÜ\s]+" title="Solo letras y espacios (sin números ni caracteres especiales)" value="{{ old('nombre') }}" class="name-input mt-1 appearance-none block w-full px-3 py-2 border border-gray-300 rounded-lg shadow-sm placeholder-gray-400 focus:outline-none focus:ring-brand focus:border-brand sm:text-sm">
                    </div>
                    <div>
                        <label for="apellidos" class="block text-sm font-medium text-gray-700">Apellidos</label>
                        <input id="apellidos" name="apellidos" type="text" required maxlength="100" autocomplete="family-name" pattern="[a-zA-ZáéíóúÁÉÍÓÚñÑüÜ\s]+" title="Solo letras y espacios (sin números ni caracteres especiales)" value="{{ old('apellidos') }}" class="name-input mt-1 appearance-none block w-full px-3 py-2 border border-gray-300 rounded-lg shadow-sm placeholder-gray-400 focus:outline-none focus:ring-brand focus:border-brand sm:text-sm">
                    </div>
                </div>

                <div>
                    <label for="email" class="block text-sm font-medium text-gray-700">Correo Electrónico</label>
                    <input id="email" name="email" type="email" autocomplete="email" required maxlength="150" value="{{ old('email') }}" class="mt-1 appearance-none block w-full px-3 py-2 border border-gray-300 rounded-lg shadow-sm placeholder-gray-400 focus:outline-none focus:ring-brand focus:border-brand sm:text-sm">
                </div>

                <div>
                    <label for="telefono" class="block text-sm font-medium text-gray-700">Teléfono <span class="text-gray-400 font-normal">(opcional)</span></label>
                    <input id="telefono" name="telefono" type="text" minlength="10" maxlength="10" inputmode="numeric" pattern="\d{10}" autocomplete="tel" value="{{ old('telefono') }}" placeholder="5512345678" class="mt-1 appearance-none block w-full px-3 py-2 border border-gray-300 rounded-lg shadow-sm placeholder-gray-400 focus:outline-none focus:ring-brand focus:border-brand sm:text-sm">
                    <p class="mt-1 text-xs text-gray-500">Debe tener 10 dígitos (solo números).</p>
                </div>

                <div>
                    <label for="password" class="block text-sm font-medium text-gray-700">Contraseña <span class="text-gray-400 font-normal">(mín. 8 caracteres)</span></label>
                    <input id="password" name="password" type="password" required minlength="8" maxlength="128" autocomplete="new-password" class="mt-1 appearance-none block w-full px-3 py-2 border border-gray-300 rounded-lg shadow-sm placeholder-gray-400 focus:outline-none focus:ring-brand focus:border-brand sm:text-sm">
                </div>

                <div>
                    <label for="password_confirmation" class="block text-sm font-medium text-gray-700">Confirmar contraseña</label>
                    <input id="password_confirmation" name="password_confirmation" type="password" required minlength="8" maxlength="128" autocomplete="new-password" class="mt-1 appearance-none block w-full px-3 py-2 border border-gray-300 rounded-lg shadow-sm placeholder-gray-400 focus:outline-none focus:ring-brand focus:border-brand sm:text-sm">
                </div>

                <div class="pt-2">
                    <button type="submit" class="w-full flex justify-center py-2.5 px-4 border border-transparent rounded-lg shadow-sm text-sm font-medium text-white bg-brand hover:bg-brand-dark focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-brand transition-colors">
                        Registrarme
                    </button>
                </div>
            </form>

            <div class="mt-6 text-center">
                <p class="text-sm text-gray-600">
                    ¿Ya tienes una cuenta? 
                    <a href="{{ route('login') }}" class="font-medium text-brand hover:text-brand-dark">
                        Inicia sesión aquí
                    </a>
                </p>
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
