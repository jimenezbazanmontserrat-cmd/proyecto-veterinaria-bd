# Sistema de Gestión para Clínica Veterinaria

Base de datos relacional \+ API \+ web, todo en contenedores, para administrar **dueños, mascotas, veterinarios, citas y los tratamientos** que se aplican en cada consulta.

> **Ámbito (punto de venta de servicios):** la clínica funciona como un POS. Cada **cita** es el *ticket de venta* (con el costo de la consulta) y cada renglón de **`tratamientos_cita`** es un *artículo vendido* (vacuna, medicamento, estudio o procedimiento, con cantidad y precio). Las consultas de ingresos y de gasto por cliente son los reportes de caja.

---

## Tecnologías

| Capa | Tecnología | Contenedor |
| :---- | :---- | :---- |
| Base de datos | MySQL 8.4 | `veterinaria_db` |
| API&nbsp; | Python 3.12 \+ FastAPI \+ Uvicorn \+ pymysql | `veterinaria_api` |
| Web | Apache \+ PHP 8.3 \+ Bootstrap (CSS) | `veterinaria_web` |
| Orquestación | Docker Compose | — |

&nbsp;

---

## Modelo Entidad-Relación (5 tablas)

&nbsp;

```mermaid
erDiagram
    duenos ||--o{ mascotas : posee
    mascotas ||--o{ citas : agenda
    veterinarios ||--o{ citas : atiende
    citas ||--o{ tratamientos_cita : incluye

    duenos {
        int id_dueno PK
        varchar nombre
        varchar telefono
        varchar correo UK
        varchar direccion
    }
    mascotas {
        int id_mascota PK
        int id_dueno FK
        varchar nombre
        varchar especie
        varchar raza
        date fecha_nacimiento
        enum sexo
    }
    veterinarios {
        int id_veterinario PK
        varchar nombre
        varchar especialidad
        varchar cedula_profesional UK
        boolean activo
    }
    citas {
        int id_cita PK
        int id_mascota FK
        int id_veterinario FK
        datetime fecha_hora
        varchar motivo
        enum estado
        decimal costo_consulta
    }
    tratamientos_cita {
        int id_detalle PK
        int id_cita FK
        varchar nombre_servicio
        enum tipo
        int cantidad
        decimal precio_unitario
    }
```

&nbsp;

| \# | Tabla | Descripción | Clave primaria | Claves foráneas y regla de borrado |
| :---- | :---- | :---- | :---- | :---- |
| 1 | `duenos` | Propietarios de las mascotas y su contacto | `id_dueno` | — |
| 2 | `mascotas` | Pacientes: especie, raza, fecha de nacimiento, sexo | `id_mascota` | `id_dueno` → `duenos` · **CASCADE** |
| 3 | `veterinarios` | Médicos: especialidad, cédula (única) y si está activo | `id_veterinario` | — |
| 4 | `citas` | Agenda y "ticket": fecha, motivo, estado y costo de la consulta | `id_cita` | `id_mascota` → `mascotas` · **RESTRICT** `id_veterinario` → `veterinarios` · **RESTRICT** |
| 5 | `tratamientos_cita` | Detalle de cada cita: vacunas, medicamentos, estudios, procedimientos | `id_detalle` | `id_cita` → `citas` · **CASCADE** |

Relaciones (todas 1 : N): un dueño tiene varias mascotas · una mascota tiene varias citas · un veterinario atiende varias citas · una cita incluye varios tratamientos.

**Reglas de integridad:**

- `CASCADE`: al borrar el padre se borran sus hijos (un dueño se lleva a sus mascotas; una cita se lleva su detalle).  
- `RESTRICT`: MySQL **no deja** borrar una mascota o un veterinario que ya tenga citas (protege el historial y los ingresos).  
- `UNIQUE` en `correo` y en `cedula_profesional`; `ENUM` limita los valores de `sexo`, `estado` y `tipo`.

# Definición de tipos de cada tabla

### **Tabla 1: duenos (Propietarios de las mascotas)**

Almacena la información de contacto y de identificación de los clientes de la clínica.

| Campo | Tipo de Dato (MySQL) | Clave / Restricciones | Valor por Defecto | Descripción |
| :---- | :---- | :---- | :---- | :---- |
| **id\_dueno** | INT | PK, AUTO\_INCREMENT, NOT NULL | *Generado* | Identificador único del dueño. |
| **nombre** | VARCHAR(100) | NOT NULL | — | Nombre completo del dueño. |
| **telefono** | VARCHAR(20) | NOT NULL | — | Número telefónico de contacto. |
| **correo** | VARCHAR(100) | UK *(Unique)*, NOT NULL | — | Correo electrónico único para comunicaciones. |
| **direccion** | VARCHAR(255) | NULL | NULL | Dirección de residencia del dueño. |

### 

### **Tabla 2: mascotas (Pacientes de la clínica)**

Registra a los animales que reciben atención médica en el establecimiento.

| Campo | Tipo de Dato (MySQL) | Clave / Restricciones | Valor por Defecto | Descripción |
| :---- | :---- | :---- | :---- | :---- |
| **id\_mascota** | INT | PK, AUTO\_INCREMENT, NOT NULL | *Generado* | Identificador único de la mascota. |
| **id\_dueno** | INT | FK → duenos(id\_dueno), NOT NULL | — | Dueño responsable. **Regla: ON DELETE CASCADE**. |
| **nombre** | VARCHAR(50) | NOT NULL | — | Nombre de la mascota. |
| **especie** | VARCHAR(50) | NOT NULL | — | Especie (ej: Perro, Gato, Ave, Conejo). |
| **raza** | VARCHAR(50) | NULL | NULL | Raza de la mascota. |
| **fecha\_nacimiento** | DATE | NULL | NULL | Fecha de nacimiento para cálculo de edad. |
| **sexo** | ENUM('M', 'F') | NOT NULL | — | Sexo biológico: Macho ('M') o Hembra ('F'). |

### 

### **Tabla 3: veterinarios (Personal médico)**

Almacena el registro de los médicos veterinarios habilitados para dar consulta.

| Campo | Tipo de Dato (MySQL) | Clave / Restricciones | Valor por Defecto | Descripción |
| :---- | :---- | :---- | :---- | :---- |
| **id\_veterinario** | INT | PK, AUTO\_INCREMENT, NOT NULL | *Generado* | Identificador único del médico veterinario. |
| **nombre** | VARCHAR(100) | NOT NULL | — | Nombre completo del veterinario. |
| **especialidad** | VARCHAR(100) | NOT NULL | — | Área de especialidad médica (ej: Cirugía, Medicina interna). |
| **cedula\_profesional** | VARCHAR(50) | UK *(Unique)*, NOT NULL | — | Cédula o número de licencia profesional única. |
| **activo** | BOOLEAN | NOT NULL | TRUE (1) | Indica si el médico está activo para asignar citas. |

### 

### **Tabla 4: citas (Agenda y Ticket principal)**

Representa la consulta médica y funciona como el encabezado del "ticket" de venta de servicios.

| Campo | Tipo de Dato (MySQL) | Clave / Restricciones | Valor por Defecto | Descripción |
| :---- | :---- | :---- | :---- | :---- |
| **id\_cita** | INT | PK, AUTO\_INCREMENT, NOT NULL | *Generado* | Identificador único de la cita / ticket. |
| **id\_mascota** | INT | FK → mascotas(id\_mascota), NOT NULL | — | Mascota atendida. **Regla: ON DELETE RESTRICT**. |
| **id\_veterinario** | INT | FK → veterinarios(...), NOT NULL | — | Veterinario asignado. **Regla: ON DELETE RESTRICT**. |
| **fecha\_hora** | DATETIME | NOT NULL | — | Fecha y hora programada de la cita. |
| **motivo** | VARCHAR(255) | NOT NULL | — | Razón de la consulta (ej: Control, Vacuna, Urgencia). |
| **estado** | ENUM('programada', 'completada', 'cancelada') | NOT NULL | — | Estado del ticket / cita médica. |
| **costo\_consulta** | DECIMAL(10,2) | NOT NULL | 0.00 | Costo base de la consulta médica. |

### 

### **Tabla 5: tratamientos\_cita (Detalle de la consulta / Líneas del ticket)**

Cada fila representa un artículo o servicio específico (vacuna, medicamento, análisis, cirugía) aplicado durante la cita.

| Campo | Tipo de Dato (MySQL) | Clave / Restricciones | Valor por Defecto | Descripción |
| :---- | :---- | :---- | :---- | :---- |
| **id\_detalle** | INT | PK, AUTO\_INCREMENT, NOT NULL | *Generado* | Identificador único de la línea de tratamiento. |
| **id\_cita** | INT | FK → citas(id\_cita), NOT NULL | — | Cita / Ticket asociado. **Regla: ON DELETE CASCADE**. |
| **nombre\_servicio** | VARCHAR(100) | NOT NULL | — | Nombre del servicio o artículo (ej: Vacuna séxtuple). |
| **tipo** | ENUM('vacuna', 'medicamento', 'estudio', 'procedimiento') | NOT NULL | — | Categoría del ítem aplicado. |
| **cantidad** | INT | NOT NULL | 1 | Cantidad aplicada / vendida. |
| **precio\_unitario** | DECIMAL(10,2) | NOT NULL | 0.00 | Costo por unidad del servicio o insumo. |

&nbsp;

---

## Cómo ejecutarlo

```sh
cd proyecto-veterinaria-bd
docker compose up -d --build      # construye y levanta los 3 contenedores
docker compose ps                 # db debe decir "healthy"
```

&nbsp;

| Servicio | URL |
| :---- | :---- |
| Web (citas y consultas) | [http\://localhost:8082](http://localhost:8082) |
| API con documentación y pruebas (Swagger) | [http\://localhost:8001/docs](http://localhost:8001/docs) |
| MySQL (DBeaver, Workbench…) | `localhost:3309` · usuario `appuser` · contraseña `apppass` · base `veterinaria` |

&nbsp;

> `db/init.sql` se ejecuta **solo la primera vez** (cuando el volumen está vacío). Para reiniciar la base desde cero:

```sh
docker compose down -v && docker compose up -d --build
```

&nbsp;

**Ejecutar las 10 consultas directo en MySQL:**

```sh
docker compose exec -T db sh -c 'mysql -u root -prootpass veterinaria' < consultas/consultas.sql
```

---

## Endpoints de la API (CRUD)

Base URL: `http://localhost:8001` — (se pueden probar todos en `/docs`.)

| Recurso | GET (leer) | POST (crear) | PUT (actualizar) | DELETE (borrar) |
| :---- | :---- | :---- | :---- | :---- |
| Dueños | `/duenos`, `/duenos/{id_dueno}` | `/duenos` | `/duenos/{id_dueno}` | `/duenos/{id_dueno}` |
| Mascotas | `/mascotas`, `/mascotas/{id_mascota}` | `/mascotas` | `/mascotas/{id_mascota}` | `/mascotas/{id_mascota}` |
| Veterinarios | `/veterinarios`, `/veterinarios/{id_veterinario}` | `/veterinarios` | `/veterinarios/{id_veterinario}` | `/veterinarios/{id_veterinario}` |
| Citas | `/citas`, `/citas/{id_cita}` (con tratamientos y total) | `/citas` | `/citas/{id_cita}` `/citas/{id_cita}/estado` (solo el estado) | `/citas/{id_cita}` |
| Tratamientos | `/citas/{id_cita}/tratamientos` | `/citas/{id_cita}/tratamientos` | `/tratamientos/{id_detalle}` | `/tratamientos/{id_detalle}` |

&nbsp;

- Códigos: `200` ok · `201` creado · `400` id inexistente (clave foránea) · `404` no encontrado · `409` duplicado o registro con datos relacionados · `422` datos inválidos.

---

## Consultas clave&nbsp;

### Consulta 1\. Agenda de citas programadas

Qué citas están pendientes, de qué mascota, a quién llamar (dueño y teléfono) y con qué veterinario.

```sql
SELECT c.id_cita, c.fecha_hora, m.nombre AS mascota, m.especie,
       d.nombre AS dueno, d.telefono, v.nombre AS veterinario, c.motivo
FROM citas c
JOIN mascotas m ON c.id_mascota = m.id_mascota
JOIN duenos d ON m.id_dueno = d.id_dueno
JOIN veterinarios v ON c.id_veterinario = v.id_veterinario
WHERE c.estado = 'programada'
ORDER BY c.fecha_hora ASC;
```

Cómo funciona:

- `JOIN` de 4 tablas: `citas` → `mascotas` → `duenos` y `citas` → `veterinarios`. Cada `JOIN` une una clave foránea con la clave primaria que referencia.  
- `WHERE c.estado = 'programada'` deja solo las citas pendientes.  
- `ORDER BY c.fecha_hora ASC` pone primero la más próxima.

**Resultado con los datos de ejemplo:**

| id\_cita | fecha\_hora | mascota | especie | dueno | telefono | veterinario | motivo |
| :---- | :---- | :---- | :---- | :---- | :---- | :---- | :---- |
| 4 | 2026-12-15 11:00:00 | Luna | Gato | Sofía Ramírez | 9537778899 | Dra. Elena Castro | Control general |
| 6 | 2026-12-18 17:00:00 | Nala | Perro | Carlos Mendoza | 9534445566 | Dra. Elena Castro | Vacuna antirrábica |
| 9 | 2026-12-22 10:00:00 | Rocky | Perro | Carlos Mendoza | 9534445566 | Dra. Elena Castro | Control de herida |

### Consulta 2\. Costo total por cita (consulta \+ tratamientos)

Es el "ticket de venta": para cada cita calcula lo que se cobra por la consulta, lo que se cobra por los tratamientos y el total.

```sql
SELECT c.id_cita, m.nombre AS mascota, c.fecha_hora, c.estado, c.costo_consulta,
       COALESCE(SUM(t.cantidad * t.precio_unitario), 0) AS total_tratamientos,
       c.costo_consulta + COALESCE(SUM(t.cantidad * t.precio_unitario), 0) AS total_general
FROM citas c
JOIN mascotas m ON c.id_mascota = m.id_mascota
LEFT JOIN tratamientos_cita t ON c.id_cita = t.id_cita
GROUP BY c.id_cita, m.nombre, c.fecha_hora, c.estado, c.costo_consulta
ORDER BY c.fecha_hora;
```

Cómo funciona:

- `LEFT JOIN` con `tratamientos_cita`: las citas sin tratamientos **no desaparecen** (salen con total\_tratamientos \= 0).  
- `SUM(cantidad * precio_unitario)` suma los renglones del detalle; `GROUP BY` lo hace por cada cita.  
- `COALESCE(..., 0)` cambia el `NULL` (cita sin tratamientos) por 0 para poder sumar.

**Resultado con los datos de ejemplo:**

| id\_cita | mascota | fecha\_hora | estado | costo\_consulta | total\_tratamientos | total\_general |
| :---- | :---- | :---- | :---- | :---- | :---- | :---- |
| 7 | Kiwi | 2026-11-10 13:00:00 | completada | 300.00 | 130.00 | 430.00 |
| 5 | Nala | 2026-11-20 09:30:00 | completada | 600.00 | 2160.00 | 2760.00 |
| 1 | Toby | 2026-12-02 10:00:00 | completada | 350.00 | 580.00 | 930.00 |
| 2 | Mochi | 2026-12-05 12:30:00 | completada | 350.00 | 550.00 | 900.00 |
| 3 | Rocky | 2026-12-08 16:00:00 | completada | 450.00 | 470.00 | 920.00 |
| 8 | Toby | 2026-12-10 18:00:00 | cancelada | 0.00 | 0.00 | 0.00 |
| 4 | Luna | 2026-12-15 11:00:00 | programada | 350.00 | 0.00 | 350.00 |
| 6 | Nala | 2026-12-18 17:00:00 | programada | 350.00 | 0.00 | 350.00 |
| 9 | Rocky | 2026-12-22 10:00:00 | programada | 350.00 | 0.00 | 350.00 |

### Consulta 3\. Historial clínico de una mascota

Todo lo que se le ha hecho a una mascota: cada cita con su veterinario y los tratamientos aplicados. Aquí se muestra la mascota 1 (Toby); en la API y en la web el id se puede cambiar.

```sql
SELECT m.nombre AS mascota, c.fecha_hora, c.motivo, c.estado,
       v.nombre AS veterinario, t.nombre_servicio, t.tipo, t.cantidad, t.precio_unitario
FROM mascotas m
JOIN citas c ON m.id_mascota = c.id_mascota
JOIN veterinarios v ON c.id_veterinario = v.id_veterinario
LEFT JOIN tratamientos_cita t ON c.id_cita = t.id_cita
WHERE m.id_mascota = 1
ORDER BY c.fecha_hora DESC, t.id_detalle;
```

Cómo funciona:

- `WHERE m.id_mascota = 1` limita la consulta a una sola mascota.  
- `LEFT JOIN` con tratamientos: una cita cancelada o sin tratamientos igual aparece (con columnas `NULL`).  
- Una cita con 2 tratamientos produce 2 filas (una por tratamiento).

**Resultado con los datos de ejemplo:**

| mascota | fecha\_hora | motivo | estado | veterinario | nombre\_servicio | tipo | cantidad | precio\_unitario |
| :---- | :---- | :---- | :---- | :---- | :---- | :---- | :---- | :---- |
| Toby | 2026-12-10 18:00:00 | Consulta por cojera | cancelada | Dr. Luis Herrera | NULL | NULL | NULL | NULL |
| Toby | 2026-12-02 10:00:00 | Refuerzo anual de vacunas | completada | Dra. Elena Castro | Vacuna séxtuple canina | vacuna | 1 | 420.00 |
| Toby | 2026-12-02 10:00:00 | Refuerzo anual de vacunas | completada | Dra. Elena Castro | Desparasitante oral | medicamento | 1 | 160.00 |

### Consulta 4\. Ingresos por veterinario

Cuánto dinero generó cada veterinario con sus citas **completadas**, separando consultas y tratamientos.

```sql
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
```

Cómo funciona:

- Los tratamientos se suman primero por cita en una **subconsulta** (`tt`) y luego se unen a `citas`.  
- Por qué la subconsulta: si se uniera `citas` directo con `tratamientos_cita`, el `costo_consulta` se repetiría una vez por cada tratamiento y el total saldría inflado.  
- `WHERE c.estado = 'completada'` ignora citas programadas o canceladas (no son dinero cobrado).

**Resultado con los datos de ejemplo:**

| id\_veterinario | nombre | especialidad | citas\_atendidas | ingresos\_consultas | ingresos\_tratamientos | ingresos\_totales |
| :---- | :---- | :---- | :---- | :---- | :---- | :---- |
| 2 | Dr. Luis Herrera | Cirugía y urgencias | 2 | 1050.00 | 2630.00 | 3680.00 |
| 1 | Dra. Elena Castro | Medicina interna y vacunas | 2 | 700.00 | 1130.00 | 1830.00 |
| 4 | Dr. Jorge Ruiz | Animales exóticos | 1 | 300.00 | 130.00 | 430.00 |

### Consulta 5\. Mascotas por dueño

Cuántas mascotas tiene registradas cada dueño, incluidos los que todavía no tienen ninguna.

```sql
SELECT d.id_dueno, d.nombre, d.telefono, COUNT(m.id_mascota) AS total_mascotas
FROM duenos d
LEFT JOIN mascotas m ON d.id_dueno = m.id_dueno
GROUP BY d.id_dueno, d.nombre, d.telefono
ORDER BY total_mascotas DESC, d.nombre;
```

Cómo funciona:

- `LEFT JOIN` desde `duenos`: conserva a los dueños sin mascotas (Andrés Gómez, con 0).  
- `COUNT(m.id_mascota)` cuenta solo mascotas reales: si no hay, da 0 (con `COUNT(*)` saldría 1).

**Resultado con los datos de ejemplo:**

| id\_dueno | nombre | telefono | total\_mascotas |
| :---- | :---- | :---- | :---- |
| 2 | Carlos Mendoza | 9534445566 | 2 |
| 3 | Sofía Ramírez | 9537778899 | 2 |
| 1 | Valeria Morales | 9531112233 | 2 |
| 4 | Andrés Gómez | 9532223344 | 0 |

### Consulta 6\. Ingresos por tipo de tratamiento

Qué tipo de servicio (vacuna, medicamento, estudió, procedimiento) se aplica más y cuánto dinero deja.

```sql
SELECT tipo, COUNT(*) AS servicios_aplicados,
       SUM(cantidad) AS unidades_totales,
       SUM(cantidad * precio_unitario) AS ingresos_generados
FROM tratamientos_cita
GROUP BY tipo
ORDER BY ingresos_generados DESC;
```

Cómo funciona:

- `GROUP BY tipo` agrupa los renglones del detalle por categoría.  
- `COUNT(*)` \= veces aplicado, `SUM(cantidad)` \= unidades, `SUM(cantidad * precio_unitario)` \= dinero.  
- No necesita `JOIN`: toda la información está en una sola tabla.

**Resultado con los datos de ejemplo:**

| tipo | servicios\_aplicados | unidades\_totales | ingresos\_generados |
| :---- | :---- | :---- | :---- |
| procedimiento | 2 | 2 | 2080.00 |
| medicamento | 4 | 7 | 840.00 |
| estudio | 1 | 1 | 550.00 |
| vacuna | 1 | 1 | 420.00 |

### Consulta 7\. Pacientes por especie y sexo

Cuántos pacientes hay de cada especie y sexo, y qué edad promedio tienen.

```sql
SELECT especie, sexo, COUNT(*) AS total_mascotas,
       ROUND(AVG(TIMESTAMPDIFF(YEAR, fecha_nacimiento, CURDATE())), 1) AS edad_promedio_anios
FROM mascotas
GROUP BY especie, sexo
ORDER BY especie, sexo;
```

Cómo funciona:

- `GROUP BY especie, sexo` forma un grupo por cada combinación.  
- `TIMESTAMPDIFF(YEAR, fecha_nacimiento, CURDATE())` calcula la edad en años completos hasta hoy; `AVG` la promedia y `ROUND(..., 1)` deja un decimal.  
- La edad promedio cambia con la fecha en que se ejecute, por eso no se incluye en la tabla de ejemplo.

**Resultado con los datos de ejemplo:**

| especie | sexo | total\_mascotas |
| :---- | :---- | :---- |
| Ave | M | 1 |
| Gato | F | 2 |
| Perro | F | 1 |
| Perro | M | 2 |

### Consulta 8\. Gasto acumulado por dueño

Cuánto ha pagado cada dueño en total (todas las citas completadas de todas sus mascotas). Sirve para identificar a los mejores clientes.

```sql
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
```

Cómo funciona:

- Recorre `duenos` → `mascotas` → `citas` y suma los tratamientos con la misma subconsulta de la consulta 4\.  
- `JOIN` normal: solo aparecen dueños con citas completadas (Andrés no aparece).  
- `ORDER BY gasto_total DESC` va del que más gastó al que menos.

**Resultado con los datos de ejemplo:**

| id\_dueno | nombre | citas\_completadas | gasto\_total |
| :---- | :---- | :---- | :---- |
| 2 | Carlos Mendoza | 2 | 3680.00 |
| 1 | Valeria Morales | 2 | 1830.00 |
| 3 | Sofía Ramírez | 1 | 430.00 |

### Consulta 9\. Citas en un rango de fechas

Lista las citas de un periodo (aquí, diciembre de 2026): útil para el reporte mensual o la agenda de la semana.

```sql
SELECT c.id_cita, c.fecha_hora, m.nombre AS mascota, v.nombre AS veterinario, c.estado
FROM citas c
JOIN mascotas m ON c.id_mascota = m.id_mascota
JOIN veterinarios v ON c.id_veterinario = v.id_veterinario
WHERE c.fecha_hora >= '2026-12-01' AND c.fecha_hora < '2027-01-01'
ORDER BY c.fecha_hora ASC;
```

Cómo funciona:

- `fecha_hora >= '2026-12-01' AND fecha_hora < '2027-01-01'` incluye todo el último día del mes sin importar la hora.  
- En la API y en la web se usan los parámetros `desde` y `hasta` (ambos días incluidos).  
- Las citas de noviembre (ids 5 y 7\) quedan fuera.

**Resultado con los datos de ejemplo:**

| id\_cita | fecha\_hora | mascota | veterinario | estado |
| :---- | :---- | :---- | :---- | :---- |
| 1 | 2026-12-02 10:00:00 | Toby | Dra. Elena Castro | completada |
| 2 | 2026-12-05 12:30:00 | Mochi | Dra. Elena Castro | completada |
| 3 | 2026-12-08 16:00:00 | Rocky | Dr. Luis Herrera | completada |
| 8 | 2026-12-10 18:00:00 | Toby | Dr. Luis Herrera | cancelada |
| 4 | 2026-12-15 11:00:00 | Luna | Dra. Elena Castro | programada |
| 6 | 2026-12-18 17:00:00 | Nala | Dra. Elena Castro | programada |
| 9 | 2026-12-22 10:00:00 | Rocky | Dra. Elena Castro | programada |

### Consulta 10\. Carga de trabajo de veterinarios activos

Cuántas citas tiene asignadas cada veterinario activo, para repartir mejor el trabajo. Incluye a quien no tiene ninguna.

```sql
SELECT v.id_veterinario, v.nombre, v.cedula_profesional, COUNT(c.id_cita) AS total_citas
FROM veterinarios v
LEFT JOIN citas c ON v.id_veterinario = c.id_veterinario
WHERE v.activo = TRUE
GROUP BY v.id_veterinario, v.nombre, v.cedula_profesional
ORDER BY total_citas DESC, v.nombre;
```

Cómo funciona:

- `WHERE v.activo = TRUE` excluye al veterinario dado de baja (Dr. Ruiz).  
- `LEFT JOIN` con `citas`: la Dra. Soto aparece con 0 citas en lugar de desaparecer.  
- `COUNT(c.id_cita)` cuenta las citas de cualquier estado.

**Resultado con los datos de ejemplo:**

| id\_veterinario | nombre | cedula\_profesional | total\_citas |
| :---- | :---- | :---- | :---- |
| 1 | Dra. Elena Castro | CED-90812 | 5 |
| 2 | Dr. Luis Herrera | CED-74521 | 3 |
| 3 | Dra. Mariana Soto | CED-65033 | 0 |

&nbsp;

---

## &nbsp;Autores

* **\[Antonio Santos Helena y Jimenez Bazan Montserrat\]** — \[(https://github.com/jimenezbazanmontserrat-cmd/proyecto-veterinaria-bd.git)\]
