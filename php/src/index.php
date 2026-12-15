<?php
require 'api.php';

$error = null;

// ---- Si se envió un formulario (crear, cambiar estado o eliminar) ----
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    $accion = $_POST['accion'] ?? '';
    try {
        if ($accion === 'crear') {
            llamar_api('POST', '/citas', [
                'id_mascota'     => (int) $_POST['id_mascota'],
                'id_veterinario' => (int) $_POST['id_veterinario'],
                'fecha_hora'     => $_POST['fecha_hora'],
                'motivo'         => $_POST['motivo'],
                'costo_consulta' => (float) $_POST['costo_consulta'],
            ]);
        } elseif ($accion === 'estado') {
            llamar_api('PUT', '/citas/' . (int) $_POST['id_cita'] . '/estado',
                       ['estado' => $_POST['estado']]);
        } elseif ($accion === 'eliminar') {
            llamar_api('DELETE', '/citas/' . (int) $_POST['id_cita']);
        }
        header('Location: index.php');   // vuelve a cargar la página (evita reenviar el formulario)
        exit;
    } catch (Exception $e) {
        $error = $e->getMessage();
    }
}

// ---- Datos para mostrar en la página ----
$citas = $mascotas = $veterinarios = [];
try {
    $citas        = llamar_api('GET', '/citas');
    $mascotas     = llamar_api('GET', '/mascotas');
    $veterinarios = llamar_api('GET', '/veterinarios');
} catch (Exception $e) {
    $error = $error ?? $e->getMessage();
}
?>
<!doctype html>
<html lang="es">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Citas · Clínica Veterinaria</title>
    <link rel="stylesheet" href="assets/bootstrap.min.css">
</head>
<body class="bg-light">
<div class="container py-4">

    <h1 class="h3">🐾 Clínica Veterinaria</h1>
    <p><a href="index.php">Citas</a> · <a href="consultas.php">Consultas clave</a></p>

    <?php if ($error): ?>
        <div class="alert alert-danger"><?= h($error) ?></div>
    <?php endif; ?>

    <!-- CREAR una cita -->
    <h2 class="h5">Agendar cita</h2>
    <form method="post" class="row g-2 mb-4">
        <input type="hidden" name="accion" value="crear">
        <div class="col-md-3">
            <select name="id_mascota" class="form-select" required>
                <option value="">Mascota...</option>
                <?php foreach ($mascotas as $m): ?>
                    <option value="<?= (int) $m['id_mascota'] ?>"><?= h($m['nombre']) ?> (<?= h($m['nombre_dueno']) ?>)</option>
                <?php endforeach; ?>
            </select>
        </div>
        <div class="col-md-3">
            <select name="id_veterinario" class="form-select" required>
                <option value="">Veterinario...</option>
                <?php foreach ($veterinarios as $v): ?>
                    <?php if ($v['activo']): ?>
                        <option value="<?= (int) $v['id_veterinario'] ?>"><?= h($v['nombre']) ?></option>
                    <?php endif; ?>
                <?php endforeach; ?>
            </select>
        </div>
        <div class="col-md-3">
            <input type="datetime-local" name="fecha_hora" class="form-control" required>
        </div>
        <div class="col-md-3">
            <input type="text" name="motivo" class="form-control" placeholder="Motivo" required>
        </div>
        <div class="col-md-3">
            <input type="number" name="costo_consulta" class="form-control" placeholder="Costo" min="0" step="0.01" value="350">
        </div>
        <div class="col-md-2">
            <button type="submit" class="btn btn-success">Agendar</button>
        </div>
    </form>

    <!-- LEER las citas, con botones para ACTUALIZAR el estado y ELIMINAR -->
    <h2 class="h5">Citas</h2>
    <table class="table table-striped bg-white">
        <thead>
            <tr><th>#</th><th>Fecha y hora</th><th>Mascota</th><th>Dueño</th><th>Veterinario</th><th>Motivo</th><th>Estado</th><th>Costo</th><th></th></tr>
        </thead>
        <tbody>
        <?php foreach ($citas as $c): ?>
            <tr>
                <td><?= (int) $c['id_cita'] ?></td>
                <td><?= h($c['fecha_hora']) ?></td>
                <td><?= h($c['mascota']) ?></td>
                <td><?= h($c['dueno']) ?></td>
                <td><?= h($c['veterinario']) ?></td>
                <td><?= h($c['motivo']) ?></td>
                <td><?= h($c['estado']) ?></td>
                <td>$<?= number_format((float) $c['costo_consulta'], 2) ?></td>
                <td>
                    <?php if ($c['estado'] === 'programada'): ?>
                        <form method="post" class="d-inline">
                            <input type="hidden" name="accion" value="estado">
                            <input type="hidden" name="id_cita" value="<?= (int) $c['id_cita'] ?>">
                            <input type="hidden" name="estado" value="completada">
                            <button type="submit" class="btn btn-sm btn-outline-success">Completar</button>
                        </form>
                        <form method="post" class="d-inline">
                            <input type="hidden" name="accion" value="estado">
                            <input type="hidden" name="id_cita" value="<?= (int) $c['id_cita'] ?>">
                            <input type="hidden" name="estado" value="cancelada">
                            <button type="submit" class="btn btn-sm btn-outline-secondary">Cancelar</button>
                        </form>
                    <?php endif; ?>
                    <form method="post" class="d-inline" onsubmit="return confirm('¿Eliminar esta cita?');">
                        <input type="hidden" name="accion" value="eliminar">
                        <input type="hidden" name="id_cita" value="<?= (int) $c['id_cita'] ?>">
                        <button type="submit" class="btn btn-sm btn-outline-danger">Eliminar</button>
                    </form>
                </td>
            </tr>
        <?php endforeach; ?>
        </tbody>
    </table>

</div>
</body>
</html>
