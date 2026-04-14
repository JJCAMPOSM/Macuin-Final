<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;
use Illuminate\Support\Facades\Http;

class CatalogController extends Controller
{
    public function index()
    {
        // GET /api/products is public — no token needed, but send if available
        $token = session('jwt_token', '');
        try {
            $response = Http::withToken($token)->timeout(5)->get('http://api:8000/api/products');
            $data = $response->successful() ? $response->json() : [];
            $products = is_array($data) && array_key_exists('products', $data)
                ? $data['products']
                : $data;
        } catch (\Exception $e) {
            $products = [];
        }
        return view('catalog.index', compact('products'));
    }
}
