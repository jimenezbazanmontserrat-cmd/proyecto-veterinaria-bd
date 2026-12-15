<?php
// Funciones que usan todas las páginas.

// Protege el texto antes de mostrarlo en HTML (evita que alguien meta código)
function h($texto)
{
    return htmlspecialchars((string) $texto, ENT_QUOTES, 'UTF-8');
}

// Hace una petición a la API y devuelve la respuesta como arreglo de PHP.
// $metodo: 'GET', 'POST', 'PUT' o 'DELETE'   $ruta: por ejemplo '/citas'
function llamar_api($metodo, $ruta, $datos = null)
{
    $url = (getenv('API_URL') ?: 'http://api:8000') . $ruta;

    $ch = curl_init($url);
    curl_setopt($ch, CURLOPT_CUSTOMREQUEST, $metodo);
    curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
    if ($datos !== null) {
        curl_setopt($ch, CURLOPT_POSTFIELDS, json_encode($datos));
        curl_setopt($ch, CURLOPT_HTTPHEADER, ['Content-Type: application/json']);
    }
    $respuesta = curl_exec($ch);
    $codigo = curl_getinfo($ch, CURLINFO_RESPONSE_CODE);
    curl_close($ch);

    if ($respuesta === false) {
        throw new Exception('No se pudo conectar con la API');
    }

    $json = json_decode($respuesta, true);
    if ($codigo >= 400) {                       // 400, 404, 409, 422...
        $detalle = $json['detail'] ?? 'Error de la API';
        if (is_array($detalle)) {               // error de validación (422)
            $detalle = 'Datos inválidos: revisa el formulario';
        }
        throw new Exception($detalle);
    }
    return $json;
}
