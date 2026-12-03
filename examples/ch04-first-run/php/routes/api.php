<?php

use Illuminate\Support\Facades\Route;

Route::get('/orders/{id}', function (string $id) {
    if ($id !== '42') {
        return response()->json(['error' => 'order_not_found'], 404);
    }

    return response()->json(['id' => 42, 'status' => 'paid']);
});
