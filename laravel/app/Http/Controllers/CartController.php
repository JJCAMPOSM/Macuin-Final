<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;
use Illuminate\Support\Facades\Http;

class CartController extends Controller
{
    public function index()
    {
        $cart = session('cart', []);
        return view('cart.index', compact('cart'));
    }

    public function addItem(Request $request)
    {
        $validated = $request->validate([
            'producto_id' => ['required', 'integer', 'min:1'],
            'cantidad' => ['nullable', 'integer', 'min:1', 'max:9999'],
        ], [
            'producto_id.required' => 'No se indicó un producto válido.',
            'cantidad.min' => 'La cantidad debe ser al menos 1.',
            'cantidad.max' => 'La cantidad no puede superar 9999 unidades.',
        ]);

        $cart = session('cart', []);
        $productId = $validated['producto_id'];
        $cantidad = (int) ($validated['cantidad'] ?? 1);
        $token = session('jwt_token', '');

        if (isset($cart[$productId])) {
            $cart[$productId]['cantidad'] += $cantidad;
        } else {
            // Fetch product from API (GET products is public, but send token if available)
            try {
                $res = Http::withToken($token)->timeout(5)->get("http://api:8000/api/products/{$productId}");
                if ($res->successful()) {
                    $p = $res->json();
                    $cart[$productId] = [
                        'producto_id' => $p['id'],
                        'nombre' => $p['nombre'],
                        'precio' => $p['precio'],
                        'imagen_url' => $p['imagen_url'] ?? null,
                        'cantidad' => $cantidad,
                    ];
                }
            } catch (\Exception $e) {}
        }
        session(['cart' => $cart]);
        return redirect()->route('cart.index')->with('success', 'Producto agregado al carrito.');
    }

    public function removeItem(Request $request)
    {
        $request->validate([
            'producto_id' => ['required', 'integer', 'min:1'],
        ]);

        $cart = session('cart', []);
        unset($cart[$request->producto_id]);
        session(['cart' => $cart]);
        return redirect()->route('cart.index');
    }

    public function checkout(Request $request)
    {
        $user = session('user');
        if (!$user) return redirect()->route('login');

        $cart = session('cart', []);
        if (empty($cart)) return redirect()->route('cart.index')->with('error', 'Tu carrito está vacío.');

        $request->validate([
            'direccion' => ['required', 'string', 'min:15', 'max:2000'],
            'notas' => ['nullable', 'string', 'max:2000'],
        ], [
            'direccion.required' => 'Indica la dirección de envío completa.',
            'direccion.min' => 'La dirección debe ser más detallada (al menos 15 caracteres).',
            'direccion.max' => 'La dirección es demasiado larga.',
            'notas.max' => 'Las notas no pueden superar 2000 caracteres.',
        ]);

        $productos = array_values(array_map(fn($item) => [
            'producto_id' => $item['producto_id'],
            'cantidad' => $item['cantidad'],
        ], $cart));

        $token = session('jwt_token', '');

        try {
            $response = Http::withToken($token)->timeout(10)->post('http://api:8000/api/orders/', [
                'usuario_id' => $user['id'],
                'tipo_cliente' => 'Externo',
                'direccion_envio' => $request->input('direccion'),
                'notas' => $request->input('notas'),
                'productos' => $productos,
            ]);

            if ($response->successful()) {
                session()->forget('cart');
                return redirect()->route('orders.index')->with('success', '¡Pedido confirmado exitosamente!');
            }
            return back()->with('error', 'Error al procesar pedido: ' . $response->json('detail', 'Error desconocido'));
        } catch (\Exception $e) {
            return back()->with('error', 'No se pudo conectar con el servidor.');
        }
    }
}
