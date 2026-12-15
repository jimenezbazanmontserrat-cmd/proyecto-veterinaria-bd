<?php
require 'api.php';

// Las 10 consultas: título y ruta de la API
$consultas = [
    1  => ['Agenda de citas programadas',            '/consultas/agenda-programada'],
    2  => ['Costo total por cita',                   '/consultas/costo-por-cita'],
    3  => ['Historial clínico de una mascota',       '/consultas/historial-mascota'],
    4  => ['Ingresos por veterinario',               '/consultas/ingresos-por-veterinario'],
    5  => ['Mascotas por dueño',                     '/consultas/mascotas-por-dueno'],
    6  => ['Ingresos por tipo de tratamiento',       '/consultas/ingresos-por-tipo'],
    7  => ['Pacientes por especie y sexo',           '/consultas/distribucion-especie-sexo'],
    8  => ['Gasto acumulado por dueño',              '/consultas/gasto-por-dueno'],
    9  => ['Citas en un rango de fechas',            '/consultas/citas-por-fecha'],
    10 => ['Carga de trabajo de veterinarios',       '/consultas/carga-veterinarios'],
];

// Qué consulta se pidió (por defecto la 1)
$n = (int) ($_GET['n'] ?? 1);
if (!isset($consultas[$n])) {
    $n = 1;
}
$titulo = $consultas[$n][0];
$ruta   = $consultas[$n][1];

// Las consultas 3 y 9 necesitan un dato extra
$id_mascota = (int) ($_GET['id_mascota'] ?? 1);
$desde = $_GET['desde'] ?? '2026-12-01';
$hasta = $_GET['hasta'] ?? '2026-12-31';
if ($n === 3) {
    $ruta .= '/' . $id_mascota;
}
if ($n === 9) {
    $ruta .= '?desde=' . urlencode($desde) . '&hasta=' . urlencode($hasta);
}

$error = null;
$filas = [];
try {
    $filas = llamar_api('GET', $ruta);
} catch (Exception $e) {
    $error = $e->getMessage();
}
?>
<!doctype html>
<html lang="es">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Consultas · Clínica Veterinaria</title>
    <link rel="stylesheet" href="assets/bootstrap.min.css">
</head>
<body class="bg-light">
<div class="container py-4">

    <h1 class="h3">🐾 Clínica Veterinaria</h1>
    <p><a href="index.php">Citas</a> · <a href="consultas.php">Consultas clave</a></p>

    <div class="row">
        <div class="col-md-4 mb-3">
            <div class="list-group">
                <?php foreach ($consultas as $num => $c): ?>
                    <a href="consultas.php?n=<?= $num ?>"
                       class="list-group-item list-group-item-action <?= $num === $n ? 'active' : '' ?>">
                        <?= $num ?>. <?= h($c[0]) ?>
                    </a>
                <?php endforeach; ?>
            </div>
        </div>

        <div class="col-md-8">
            <h2 class="h5"><?= $n ?>. <?= h($titulo) ?></h2>

            <?php if ($n === 3): ?>
                <form method="get" class="row g-2 mb-3">
                    <input type="hidden" name="n" value="3">
                    <div class="col-auto"><input type="number" name="id_mascota" class="form-control" min="1" value="<?= $id_mascota ?>"></div>
                    <div class="col-auto"><button type="submit" class="btn btn-success">Ver historial</button></div>
                </form>
            <?php elseif ($n === 9): ?>
                <form method="get" class="row g-2 mb-3">
                    <input type="hidden" name="n" value="9">
                    <div class="col-auto"><input type="date" name="desde" class="form-control" value="<?= h($desde) ?>"></div>
                    <div class="col-auto"><input type="date" name="hasta" class="form-control" value="<?= h($hasta) ?>"></div>
                    <div class="col-auto"><button type="submit" class="btn btn-success">Buscar</button></div>
                </form>
            <?php endif; ?>

            <?php if ($error): ?>
                <div class="alert alert-danger"><?= h($error) ?></div>
            <?php elseif (count($filas) === 0): ?>
                <div class="alert alert-info">La consulta no devolvió resultados.</div>
            <?php else: ?>
                <table class="table table-striped bg-white">
                    <thead>
                        <tr>
                            <?php foreach (array_keys($filas[0]) as $columna): ?>
                                <th><?= h($columna) ?></th>
                            <?php endforeach; ?>
                        </tr>
                    </thead>
                    <tbody>
                        <?php foreach ($filas as $fila): ?>
                            <tr>
                                <?php foreach ($fila as $valor): ?>
                                    <td><?= h($valor) ?></td>
                                <?php endforeach; ?>
                            </tr>
                        <?php endforeach; ?>
                    </tbody>
                </table>
            <?php endif; ?>
        </div>
    </div>

</div>
</body>
</html>
