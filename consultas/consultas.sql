-- =====================================================================
-- Las 10 consultas clave de la Clínica Veterinaria
-- Para ejecutarlas todas:
--   docker compose exec -T db sh -c 'mysql -u root -prootpass veterinaria' < consultas/consultas.sql
-- (esta carpeta NO está dentro de db/ a propósito: solo init.sql se ejecuta solo)
-- =====================================================================

USE veterinaria;

-- ---------------------------------------------------------------------
-- 1. Agenda de citas programadas (con mascota, dueño y veterinario)
-- ---------------------------------------------------------------------
SELECT c.id_cita, c.fecha_hora, m.nombre AS mascota, m.especie,
       d.nombre AS dueno, d.telefono, v.nombre AS veterinario, c.motivo
FROM citas c
JOIN mascotas m ON c.id_mascota = m.id_mascota
JOIN duenos d ON m.id_dueno = d.id_dueno
JOIN veterinarios v ON c.id_veterinario = v.id_veterinario
WHERE c.estado = 'programada'
ORDER BY c.fecha_hora ASC;

-- ---------------------------------------------------------------------
-- 2. Costo total por cita (consulta base + tratamientos aplicados)
-- ---------------------------------------------------------------------
SELECT c.id_cita, m.nombre AS mascota, c.fecha_hora, c.estado, c.costo_consulta,
       COALESCE(SUM(t.cantidad * t.precio_unitario), 0) AS total_tratamientos,
       c.costo_consulta + COALESCE(SUM(t.cantidad * t.precio_unitario), 0) AS total_general
FROM citas c
JOIN mascotas m ON c.id_mascota = m.id_mascota
LEFT JOIN tratamientos_cita t ON c.id_cita = t.id_cita
GROUP BY c.id_cita, m.nombre, c.fecha_hora, c.estado, c.costo_consulta
ORDER BY c.fecha_hora;

-- ---------------------------------------------------------------------
-- 3. Historial clínico de una mascota (aquí: la mascota con id 1)
-- ---------------------------------------------------------------------
SELECT m.nombre AS mascota, c.fecha_hora, c.motivo, c.estado,
       v.nombre AS veterinario, t.nombre_servicio, t.tipo, t.cantidad, t.precio_unitario
FROM mascotas m
JOIN citas c ON m.id_mascota = c.id_mascota
JOIN veterinarios v ON c.id_veterinario = v.id_veterinario
LEFT JOIN tratamientos_cita t ON c.id_cita = t.id_cita
WHERE m.id_mascota = 1
ORDER BY c.fecha_hora DESC, t.id_detalle;

-- ---------------------------------------------------------------------
-- 4. Ingresos por veterinario (solo citas completadas)
--    Los tratamientos se suman primero por cita (subconsulta "tt"), así el
--    costo de la consulta se cuenta UNA sola vez por cita.
-- ---------------------------------------------------------------------
SELECT v.id_veterinario, v.nombre, v.especialidad,
       COUNT(c.id_cita) AS citas_atendidas,
       SUM(c.costo_consulta) AS ingresos_consultas,
       SUM(COALESCE(tt.total_tratamientos, 0)) AS ingresos_tratamientos,
       SUM(c.costo_consulta + COALESCE(tt.total_tratamientos, 0)) AS ingresos_totales
FROM veterinarios v
JOIN citas c ON v.id_veterinario = c.id_veterinario
LEFT JOIN (
    SELECT id_cita, SUM(cantidad * precio_unitario) AS total_tratamientos
    FROM tratamientos_cita
    GROUP BY id_cita
) tt ON c.id_cita = tt.id_cita
WHERE c.estado = 'completada'
GROUP BY v.id_veterinario, v.nombre, v.especialidad
ORDER BY ingresos_totales DESC;

-- ---------------------------------------------------------------------
-- 5. Cantidad de mascotas por dueño (incluye dueños con 0 mascotas)
-- ---------------------------------------------------------------------
SELECT d.id_dueno, d.nombre, d.telefono, COUNT(m.id_mascota) AS total_mascotas
FROM duenos d
LEFT JOIN mascotas m ON d.id_dueno = m.id_dueno
GROUP BY d.id_dueno, d.nombre, d.telefono
ORDER BY total_mascotas DESC, d.nombre;

-- ---------------------------------------------------------------------
-- 6. Servicios más solicitados e ingresos por tipo de tratamiento
-- ---------------------------------------------------------------------
SELECT tipo, COUNT(*) AS servicios_aplicados,
       SUM(cantidad) AS unidades_totales,
       SUM(cantidad * precio_unitario) AS ingresos_generados
FROM tratamientos_cita
GROUP BY tipo
ORDER BY ingresos_generados DESC;

-- ---------------------------------------------------------------------
-- 7. Pacientes por especie y sexo (con la edad promedio en años)
-- ---------------------------------------------------------------------
SELECT especie, sexo, COUNT(*) AS total_mascotas,
       ROUND(AVG(TIMESTAMPDIFF(YEAR, fecha_nacimiento, CURDATE())), 1) AS edad_promedio_anios
FROM mascotas
GROUP BY especie, sexo
ORDER BY especie, sexo;

-- ---------------------------------------------------------------------
-- 8. Gasto acumulado por dueño (solo citas completadas)
-- ---------------------------------------------------------------------
SELECT d.id_dueno, d.nombre,
       COUNT(c.id_cita) AS citas_completadas,
       SUM(c.costo_consulta + COALESCE(tt.total_tratamientos, 0)) AS gasto_total
FROM duenos d
JOIN mascotas m ON d.id_dueno = m.id_dueno
JOIN citas c ON m.id_mascota = c.id_mascota
LEFT JOIN (
    SELECT id_cita, SUM(cantidad * precio_unitario) AS total_tratamientos
    FROM tratamientos_cita
    GROUP BY id_cita
) tt ON c.id_cita = tt.id_cita
WHERE c.estado = 'completada'
GROUP BY d.id_dueno, d.nombre
ORDER BY gasto_total DESC;

-- ---------------------------------------------------------------------
-- 9. Citas dentro de un rango de fechas (aquí: todo diciembre de 2026)
--    "< '2027-01-01'" incluye todo el último día sin importar la hora.
-- ---------------------------------------------------------------------
SELECT c.id_cita, c.fecha_hora, m.nombre AS mascota, v.nombre AS veterinario, c.estado
FROM citas c
JOIN mascotas m ON c.id_mascota = m.id_mascota
JOIN veterinarios v ON c.id_veterinario = v.id_veterinario
WHERE c.fecha_hora >= '2026-12-01' AND c.fecha_hora < '2027-01-01'
ORDER BY c.fecha_hora ASC;

-- ---------------------------------------------------------------------
-- 10. Carga de trabajo de veterinarios activos (incluye a quien tiene 0 citas)
-- ---------------------------------------------------------------------
SELECT v.id_veterinario, v.nombre, v.cedula_profesional, COUNT(c.id_cita) AS total_citas
FROM veterinarios v
LEFT JOIN citas c ON v.id_veterinario = c.id_veterinario
WHERE v.activo = TRUE
GROUP BY v.id_veterinario, v.nombre, v.cedula_profesional
ORDER BY total_citas DESC, v.nombre;
