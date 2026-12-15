CREATE DATABASE IF NOT EXISTS veterinaria;
USE veterinaria;

-- 1. Dueños de las mascotas
CREATE TABLE duenos (
    id_dueno INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(120) NOT NULL,
    telefono VARCHAR(20) NOT NULL,
    correo VARCHAR(120) UNIQUE,
    direccion VARCHAR(200)
);

-- 2. Mascotas (cada una pertenece a un dueño)
--    Si se borra el dueño, se borran sus mascotas (CASCADE)
CREATE TABLE mascotas (
    id_mascota INT AUTO_INCREMENT PRIMARY KEY,
    id_dueno INT NOT NULL,
    nombre VARCHAR(80) NOT NULL,
    especie VARCHAR(40) NOT NULL,
    raza VARCHAR(80),
    fecha_nacimiento DATE,
    sexo ENUM('M', 'F') NOT NULL,
    FOREIGN KEY (id_dueno) REFERENCES duenos(id_dueno) ON DELETE CASCADE
);

-- 3. Veterinarios
CREATE TABLE veterinarios (
    id_veterinario INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(120) NOT NULL,
    especialidad VARCHAR(100) NOT NULL,
    cedula_profesional VARCHAR(40) NOT NULL UNIQUE,
    activo BOOLEAN NOT NULL DEFAULT TRUE
);

-- 4. Citas (funcionan como el "ticket de venta")
--    No se puede borrar una mascota ni un veterinario que tenga citas (RESTRICT)
CREATE TABLE citas (
    id_cita INT AUTO_INCREMENT PRIMARY KEY,
    id_mascota INT NOT NULL,
    id_veterinario INT NOT NULL,
    fecha_hora DATETIME NOT NULL,
    motivo VARCHAR(200) NOT NULL,
    estado ENUM('programada', 'en_curso', 'completada', 'cancelada') NOT NULL DEFAULT 'programada',
    costo_consulta DECIMAL(10, 2) NOT NULL DEFAULT 0,
    FOREIGN KEY (id_mascota) REFERENCES mascotas(id_mascota) ON DELETE RESTRICT,
    FOREIGN KEY (id_veterinario) REFERENCES veterinarios(id_veterinario) ON DELETE RESTRICT
);

-- 5. Tratamientos de cada cita (los "renglones" del ticket)
--    Si se borra la cita, se borran sus tratamientos (CASCADE)
CREATE TABLE tratamientos_cita (
    id_detalle INT AUTO_INCREMENT PRIMARY KEY,
    id_cita INT NOT NULL,
    nombre_servicio VARCHAR(120) NOT NULL,
    tipo ENUM('vacuna', 'medicamento', 'estudio', 'procedimiento') NOT NULL,
    cantidad INT NOT NULL DEFAULT 1,
    precio_unitario DECIMAL(10, 2) NOT NULL,
    FOREIGN KEY (id_cita) REFERENCES citas(id_cita) ON DELETE CASCADE
);

-- ============ Datos de ejemplo ============

INSERT INTO duenos (nombre, telefono, correo, direccion) VALUES
('Valeria Morales', '9531112233', 'valeria.m@ejemplo.com', 'Calle Hidalgo 14, Centro'),
('Carlos Mendoza',  '9534445566', 'carlos.m@ejemplo.com',  'Av. Juárez 88, El Mirador'),
('Sofía Ramírez',   '9537778899', 'sofia.r@ejemplo.com',   'Privada Las Flores 5'),
('Andrés Gómez',    '9532223344', 'andres.g@ejemplo.com',  'Calle Morelos 120');

INSERT INTO mascotas (id_dueno, nombre, especie, raza, fecha_nacimiento, sexo) VALUES
(1, 'Toby',  'Perro', 'French Poodle',      '2022-04-10', 'M'),
(1, 'Mochi', 'Gato',  'Doméstico',          '2024-01-15', 'F'),
(2, 'Rocky', 'Perro', 'Criollo',            '2020-08-22', 'M'),
(3, 'Luna',  'Gato',  'Siamés',             '2023-11-03', 'F'),
(2, 'Nala',  'Perro', 'Labrador',           '2021-06-18', 'F'),
(3, 'Kiwi',  'Ave',   'Perico australiano', '2025-02-09', 'M');

INSERT INTO veterinarios (nombre, especialidad, cedula_profesional, activo) VALUES
('Dra. Elena Castro', 'Medicina interna y vacunas', 'CED-90812', TRUE),
('Dr. Luis Herrera',  'Cirugía y urgencias',        'CED-74521', TRUE),
('Dra. Mariana Soto', 'Dermatología',               'CED-65033', TRUE),
('Dr. Jorge Ruiz',    'Animales exóticos',          'CED-55102', FALSE);

INSERT INTO citas (id_mascota, id_veterinario, fecha_hora, motivo, estado, costo_consulta) VALUES
(1, 1, '2026-12-02 10:00:00', 'Refuerzo anual de vacunas',  'completada', 350.00),
(2, 1, '2026-12-05 12:30:00', 'Revisión por decaimiento',   'completada', 350.00),
(3, 2, '2026-12-08 16:00:00', 'Curación de herida en pata', 'completada', 450.00),
(4, 1, '2026-12-15 11:00:00', 'Control general',            'programada', 350.00),
(5, 2, '2026-11-20 09:30:00', 'Esterilización',             'completada', 600.00),
(5, 1, '2026-12-18 17:00:00', 'Vacuna antirrábica',         'programada', 350.00),
(6, 4, '2026-11-10 13:00:00', 'Revisión de plumaje',        'completada', 300.00),
(1, 2, '2026-12-10 18:00:00', 'Consulta por cojera',        'cancelada',    0.00),
(3, 1, '2026-12-22 10:00:00', 'Control de herida',          'programada', 350.00);

INSERT INTO tratamientos_cita (id_cita, nombre_servicio, tipo, cantidad, precio_unitario) VALUES
(1, 'Vacuna séxtuple canina',    'vacuna',        1,  420.00),
(1, 'Desparasitante oral',       'medicamento',   1,  160.00),
(2, 'Biometría hemática',        'estudio',       1,  550.00),
(3, 'Antiséptico y vendaje',     'procedimiento', 1,  280.00),
(3, 'Antibiótico inyectable',    'medicamento',   2,   95.00),
(5, 'Esterilización canina',     'procedimiento', 1, 1800.00),
(5, 'Analgésico postoperatorio', 'medicamento',   3,  120.00),
(7, 'Desparasitante para aves',  'medicamento',   1,  130.00);
