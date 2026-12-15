from datetime import date, datetime
from typing import Literal

import pymysql
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.db import get_connection

app = FastAPI(title="API Clínica Veterinaria")


# ---------------------------------------------------------------------
# Errores de la base de datos (claves foráneas, valores repetidos)
# Si MySQL rechaza algo, respondemos con un mensaje claro en vez de un 500.
# ---------------------------------------------------------------------
@app.exception_handler(pymysql.err.IntegrityError)
async def error_de_integridad(request: Request, exc: pymysql.err.IntegrityError):
    codigo = exc.args[0]
    if codigo == 1451:  # se intentó borrar algo que tiene registros relacionados
        return JSONResponse(status_code=409, content={
            "detail": "No se puede eliminar: tiene citas relacionadas"})
    if codigo == 1452:  # se usó un id que no existe en la otra tabla
        return JSONResponse(status_code=400, content={
            "detail": "El id de dueño, mascota, veterinario o cita no existe"})
    if codigo == 1062:  # correo o cédula repetidos
        return JSONResponse(status_code=409, content={
            "detail": "Ya existe un registro con ese correo o esa cédula"})
    return JSONResponse(status_code=400, content={"detail": "Error en la base de datos"})


# ---------------------------------------------------------------------
# Modelos: describen el JSON que se recibe en POST y PUT
# ---------------------------------------------------------------------
class DuenoIn(BaseModel):
    nombre: str
    telefono: str
    correo: str | None = None
    direccion: str | None = None


class MascotaIn(BaseModel):
    id_dueno: int
    nombre: str
    especie: str
    raza: str | None = None
    fecha_nacimiento: date | None = None
    sexo: Literal["M", "F"]


class VeterinarioIn(BaseModel):
    nombre: str
    especialidad: str
    cedula_profesional: str
    activo: bool = True


class CitaIn(BaseModel):
    id_mascota: int
    id_veterinario: int
    fecha_hora: datetime
    motivo: str
    estado: Literal["programada", "en_curso", "completada", "cancelada"] = "programada"
    costo_consulta: float = 0


class EstadoIn(BaseModel):
    estado: Literal["programada", "en_curso", "completada", "cancelada"]


class TratamientoIn(BaseModel):
    nombre_servicio: str
    tipo: Literal["vacuna", "medicamento", "estudio", "procedimiento"]
    cantidad: int = 1
    precio_unitario: float


@app.get("/")
def raiz():
    return {"mensaje": "API Clínica Veterinaria funcionando"}


# =====================================================================
# DUEÑOS  (tabla duenos)
# =====================================================================
@app.get("/duenos")
def listar_duenos():
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM duenos ORDER BY id_dueno")
            return cursor.fetchall()


@app.get("/duenos/{id_dueno}")
def obtener_dueno(id_dueno: int):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM duenos WHERE id_dueno = %s", (id_dueno,))
            dueno = cursor.fetchone()
            if dueno is None:
                raise HTTPException(status_code=404, detail="Dueño no encontrado")
            return dueno


@app.post("/duenos", status_code=201)
def crear_dueno(dueno: DuenoIn):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO duenos (nombre, telefono, correo, direccion) VALUES (%s, %s, %s, %s)",
                (dueno.nombre, dueno.telefono, dueno.correo, dueno.direccion),
            )
            conn.commit()
            return {"id_dueno": cursor.lastrowid, **dueno.model_dump()}


@app.put("/duenos/{id_dueno}")
def actualizar_dueno(id_dueno: int, dueno: DuenoIn):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id_dueno FROM duenos WHERE id_dueno = %s", (id_dueno,))
            if cursor.fetchone() is None:
                raise HTTPException(status_code=404, detail="Dueño no encontrado")
            cursor.execute(
                "UPDATE duenos SET nombre = %s, telefono = %s, correo = %s, direccion = %s "
                "WHERE id_dueno = %s",
                (dueno.nombre, dueno.telefono, dueno.correo, dueno.direccion, id_dueno),
            )
            conn.commit()
            return {"id_dueno": id_dueno, **dueno.model_dump()}


@app.delete("/duenos/{id_dueno}")
def eliminar_dueno(id_dueno: int):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id_dueno FROM duenos WHERE id_dueno = %s", (id_dueno,))
            if cursor.fetchone() is None:
                raise HTTPException(status_code=404, detail="Dueño no encontrado")
            cursor.execute("DELETE FROM duenos WHERE id_dueno = %s", (id_dueno,))
            conn.commit()
            return {"mensaje": "Dueño eliminado (y sus mascotas)"}


# =====================================================================
# MASCOTAS  (tabla mascotas)
# =====================================================================
@app.get("/mascotas")
def listar_mascotas():
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT m.*, d.nombre AS nombre_dueno "
                "FROM mascotas m JOIN duenos d ON m.id_dueno = d.id_dueno "
                "ORDER BY m.id_mascota"
            )
            return cursor.fetchall()


@app.get("/mascotas/{id_mascota}")
def obtener_mascota(id_mascota: int):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT m.*, d.nombre AS nombre_dueno "
                "FROM mascotas m JOIN duenos d ON m.id_dueno = d.id_dueno "
                "WHERE m.id_mascota = %s",
                (id_mascota,),
            )
            mascota = cursor.fetchone()
            if mascota is None:
                raise HTTPException(status_code=404, detail="Mascota no encontrada")
            return mascota


@app.post("/mascotas", status_code=201)
def crear_mascota(mascota: MascotaIn):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO mascotas (id_dueno, nombre, especie, raza, fecha_nacimiento, sexo) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (mascota.id_dueno, mascota.nombre, mascota.especie, mascota.raza,
                 mascota.fecha_nacimiento, mascota.sexo),
            )
            conn.commit()
            return {"id_mascota": cursor.lastrowid, **mascota.model_dump()}


@app.put("/mascotas/{id_mascota}")
def actualizar_mascota(id_mascota: int, mascota: MascotaIn):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id_mascota FROM mascotas WHERE id_mascota = %s", (id_mascota,))
            if cursor.fetchone() is None:
                raise HTTPException(status_code=404, detail="Mascota no encontrada")
            cursor.execute(
                "UPDATE mascotas SET id_dueno = %s, nombre = %s, especie = %s, raza = %s, "
                "fecha_nacimiento = %s, sexo = %s WHERE id_mascota = %s",
                (mascota.id_dueno, mascota.nombre, mascota.especie, mascota.raza,
                 mascota.fecha_nacimiento, mascota.sexo, id_mascota),
            )
            conn.commit()
            return {"id_mascota": id_mascota, **mascota.model_dump()}


@app.delete("/mascotas/{id_mascota}")
def eliminar_mascota(id_mascota: int):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id_mascota FROM mascotas WHERE id_mascota = %s", (id_mascota,))
            if cursor.fetchone() is None:
                raise HTTPException(status_code=404, detail="Mascota no encontrada")
            cursor.execute("DELETE FROM mascotas WHERE id_mascota = %s", (id_mascota,))
            conn.commit()
            return {"mensaje": "Mascota eliminada"}


# =====================================================================
# VETERINARIOS  (tabla veterinarios)
# =====================================================================
@app.get("/veterinarios")
def listar_veterinarios():
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM veterinarios ORDER BY id_veterinario")
            return cursor.fetchall()


@app.get("/veterinarios/{id_veterinario}")
def obtener_veterinario(id_veterinario: int):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT * FROM veterinarios WHERE id_veterinario = %s", (id_veterinario,)
            )
            veterinario = cursor.fetchone()
            if veterinario is None:
                raise HTTPException(status_code=404, detail="Veterinario no encontrado")
            return veterinario


@app.post("/veterinarios", status_code=201)
def crear_veterinario(veterinario: VeterinarioIn):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO veterinarios (nombre, especialidad, cedula_profesional, activo) "
                "VALUES (%s, %s, %s, %s)",
                (veterinario.nombre, veterinario.especialidad,
                 veterinario.cedula_profesional, veterinario.activo),
            )
            conn.commit()
            return {"id_veterinario": cursor.lastrowid, **veterinario.model_dump()}


@app.put("/veterinarios/{id_veterinario}")
def actualizar_veterinario(id_veterinario: int, veterinario: VeterinarioIn):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT id_veterinario FROM veterinarios WHERE id_veterinario = %s",
                (id_veterinario,),
            )
            if cursor.fetchone() is None:
                raise HTTPException(status_code=404, detail="Veterinario no encontrado")
            cursor.execute(
                "UPDATE veterinarios SET nombre = %s, especialidad = %s, "
                "cedula_profesional = %s, activo = %s WHERE id_veterinario = %s",
                (veterinario.nombre, veterinario.especialidad,
                 veterinario.cedula_profesional, veterinario.activo, id_veterinario),
            )
            conn.commit()
            return {"id_veterinario": id_veterinario, **veterinario.model_dump()}


@app.delete("/veterinarios/{id_veterinario}")
def eliminar_veterinario(id_veterinario: int):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT id_veterinario FROM veterinarios WHERE id_veterinario = %s",
                (id_veterinario,),
            )
            if cursor.fetchone() is None:
                raise HTTPException(status_code=404, detail="Veterinario no encontrado")
            cursor.execute("DELETE FROM veterinarios WHERE id_veterinario = %s", (id_veterinario,))
            conn.commit()
            return {"mensaje": "Veterinario eliminado"}


# =====================================================================
# CITAS  (tabla citas)
# =====================================================================
@app.get("/citas")
def listar_citas():
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT c.*, m.nombre AS mascota, d.nombre AS dueno, v.nombre AS veterinario "
                "FROM citas c "
                "JOIN mascotas m ON c.id_mascota = m.id_mascota "
                "JOIN duenos d ON m.id_dueno = d.id_dueno "
                "JOIN veterinarios v ON c.id_veterinario = v.id_veterinario "
                "ORDER BY c.fecha_hora DESC"
            )
            return cursor.fetchall()


@app.get("/citas/{id_cita}")
def obtener_cita(id_cita: int):
    """Una cita con sus tratamientos y el total a cobrar (como un ticket)."""
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT c.*, m.nombre AS mascota, d.nombre AS dueno, v.nombre AS veterinario "
                "FROM citas c "
                "JOIN mascotas m ON c.id_mascota = m.id_mascota "
                "JOIN duenos d ON m.id_dueno = d.id_dueno "
                "JOIN veterinarios v ON c.id_veterinario = v.id_veterinario "
                "WHERE c.id_cita = %s",
                (id_cita,),
            )
            cita = cursor.fetchone()
            if cita is None:
                raise HTTPException(status_code=404, detail="Cita no encontrada")
            cursor.execute(
                "SELECT * FROM tratamientos_cita WHERE id_cita = %s ORDER BY id_detalle",
                (id_cita,),
            )
            cita["tratamientos"] = cursor.fetchall()
            cursor.execute(
                "SELECT COALESCE(SUM(cantidad * precio_unitario), 0) AS total "
                "FROM tratamientos_cita WHERE id_cita = %s",
                (id_cita,),
            )
            cita["total_tratamientos"] = cursor.fetchone()["total"]
            cita["total_general"] = cita["costo_consulta"] + cita["total_tratamientos"]
            return cita


@app.post("/citas", status_code=201)
def crear_cita(cita: CitaIn):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO citas (id_mascota, id_veterinario, fecha_hora, motivo, estado, "
                "costo_consulta) VALUES (%s, %s, %s, %s, %s, %s)",
                (cita.id_mascota, cita.id_veterinario, cita.fecha_hora, cita.motivo,
                 cita.estado, cita.costo_consulta),
            )
            conn.commit()
            return {"id_cita": cursor.lastrowid, **cita.model_dump()}


@app.put("/citas/{id_cita}")
def actualizar_cita(id_cita: int, cita: CitaIn):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id_cita FROM citas WHERE id_cita = %s", (id_cita,))
            if cursor.fetchone() is None:
                raise HTTPException(status_code=404, detail="Cita no encontrada")
            cursor.execute(
                "UPDATE citas SET id_mascota = %s, id_veterinario = %s, fecha_hora = %s, "
                "motivo = %s, estado = %s, costo_consulta = %s WHERE id_cita = %s",
                (cita.id_mascota, cita.id_veterinario, cita.fecha_hora, cita.motivo,
                 cita.estado, cita.costo_consulta, id_cita),
            )
            conn.commit()
            return {"id_cita": id_cita, **cita.model_dump()}


@app.put("/citas/{id_cita}/estado")
def cambiar_estado_cita(id_cita: int, datos: EstadoIn):
    """Cambia SOLO el estado de la cita (programada, completada, cancelada...)."""
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id_cita FROM citas WHERE id_cita = %s", (id_cita,))
            if cursor.fetchone() is None:
                raise HTTPException(status_code=404, detail="Cita no encontrada")
            cursor.execute(
                "UPDATE citas SET estado = %s WHERE id_cita = %s", (datos.estado, id_cita)
            )
            conn.commit()
            return {"id_cita": id_cita, "estado": datos.estado}


@app.delete("/citas/{id_cita}")
def eliminar_cita(id_cita: int):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id_cita FROM citas WHERE id_cita = %s", (id_cita,))
            if cursor.fetchone() is None:
                raise HTTPException(status_code=404, detail="Cita no encontrada")
            cursor.execute("DELETE FROM citas WHERE id_cita = %s", (id_cita,))
            conn.commit()
            return {"mensaje": "Cita eliminada (y sus tratamientos)"}


# =====================================================================
# TRATAMIENTOS DE CADA CITA  (tabla tratamientos_cita)
# =====================================================================
@app.get("/citas/{id_cita}/tratamientos")
def listar_tratamientos(id_cita: int):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id_cita FROM citas WHERE id_cita = %s", (id_cita,))
            if cursor.fetchone() is None:
                raise HTTPException(status_code=404, detail="Cita no encontrada")
            cursor.execute(
                "SELECT * FROM tratamientos_cita WHERE id_cita = %s ORDER BY id_detalle",
                (id_cita,),
            )
            return cursor.fetchall()


@app.post("/citas/{id_cita}/tratamientos", status_code=201)
def crear_tratamiento(id_cita: int, tratamiento: TratamientoIn):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id_cita FROM citas WHERE id_cita = %s", (id_cita,))
            if cursor.fetchone() is None:
                raise HTTPException(status_code=404, detail="Cita no encontrada")
            cursor.execute(
                "INSERT INTO tratamientos_cita (id_cita, nombre_servicio, tipo, cantidad, "
                "precio_unitario) VALUES (%s, %s, %s, %s, %s)",
                (id_cita, tratamiento.nombre_servicio, tratamiento.tipo,
                 tratamiento.cantidad, tratamiento.precio_unitario),
            )
            conn.commit()
            return {"id_detalle": cursor.lastrowid, "id_cita": id_cita, **tratamiento.model_dump()}


@app.put("/tratamientos/{id_detalle}")
def actualizar_tratamiento(id_detalle: int, tratamiento: TratamientoIn):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT id_detalle FROM tratamientos_cita WHERE id_detalle = %s", (id_detalle,)
            )
            if cursor.fetchone() is None:
                raise HTTPException(status_code=404, detail="Tratamiento no encontrado")
            cursor.execute(
                "UPDATE tratamientos_cita SET nombre_servicio = %s, tipo = %s, cantidad = %s, "
                "precio_unitario = %s WHERE id_detalle = %s",
                (tratamiento.nombre_servicio, tratamiento.tipo, tratamiento.cantidad,
                 tratamiento.precio_unitario, id_detalle),
            )
            conn.commit()
            return {"id_detalle": id_detalle, **tratamiento.model_dump()}


@app.delete("/tratamientos/{id_detalle}")
def eliminar_tratamiento(id_detalle: int):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT id_detalle FROM tratamientos_cita WHERE id_detalle = %s", (id_detalle,)
            )
            if cursor.fetchone() is None:
                raise HTTPException(status_code=404, detail="Tratamiento no encontrado")
            cursor.execute("DELETE FROM tratamientos_cita WHERE id_detalle = %s", (id_detalle,))
            conn.commit()
            return {"mensaje": "Tratamiento eliminado"}


# =====================================================================
# LAS 10 CONSULTAS CLAVE  (el mismo SQL de consultas/consultas.sql)
# =====================================================================
@app.get("/consultas/agenda-programada")
def consulta_1_agenda_programada():
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT c.id_cita, c.fecha_hora, m.nombre AS mascota, m.especie, "
                "d.nombre AS dueno, d.telefono, v.nombre AS veterinario, c.motivo "
                "FROM citas c "
                "JOIN mascotas m ON c.id_mascota = m.id_mascota "
                "JOIN duenos d ON m.id_dueno = d.id_dueno "
                "JOIN veterinarios v ON c.id_veterinario = v.id_veterinario "
                "WHERE c.estado = 'programada' "
                "ORDER BY c.fecha_hora ASC"
            )
            return cursor.fetchall()


@app.get("/consultas/costo-por-cita")
def consulta_2_costo_por_cita():
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT c.id_cita, m.nombre AS mascota, c.fecha_hora, c.estado, c.costo_consulta, "
                "COALESCE(SUM(t.cantidad * t.precio_unitario), 0) AS total_tratamientos, "
                "c.costo_consulta + COALESCE(SUM(t.cantidad * t.precio_unitario), 0) AS total_general "
                "FROM citas c "
                "JOIN mascotas m ON c.id_mascota = m.id_mascota "
                "LEFT JOIN tratamientos_cita t ON c.id_cita = t.id_cita "
                "GROUP BY c.id_cita, m.nombre, c.fecha_hora, c.estado, c.costo_consulta "
                "ORDER BY c.fecha_hora"
            )
            return cursor.fetchall()


@app.get("/consultas/historial-mascota/{id_mascota}")
def consulta_3_historial_mascota(id_mascota: int):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id_mascota FROM mascotas WHERE id_mascota = %s", (id_mascota,))
            if cursor.fetchone() is None:
                raise HTTPException(status_code=404, detail="Mascota no encontrada")
            cursor.execute(
                "SELECT m.nombre AS mascota, c.fecha_hora, c.motivo, c.estado, "
                "v.nombre AS veterinario, t.nombre_servicio, t.tipo, t.cantidad, t.precio_unitario "
                "FROM mascotas m "
                "JOIN citas c ON m.id_mascota = c.id_mascota "
                "JOIN veterinarios v ON c.id_veterinario = v.id_veterinario "
                "LEFT JOIN tratamientos_cita t ON c.id_cita = t.id_cita "
                "WHERE m.id_mascota = %s "
                "ORDER BY c.fecha_hora DESC, t.id_detalle",
                (id_mascota,),
            )
            return cursor.fetchall()


@app.get("/consultas/ingresos-por-veterinario")
def consulta_4_ingresos_por_veterinario():
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT v.id_veterinario, v.nombre, v.especialidad, "
                "COUNT(c.id_cita) AS citas_atendidas, "
                "SUM(c.costo_consulta) AS ingresos_consultas, "
                "SUM(COALESCE(tt.total_tratamientos, 0)) AS ingresos_tratamientos, "
                "SUM(c.costo_consulta + COALESCE(tt.total_tratamientos, 0)) AS ingresos_totales "
                "FROM veterinarios v "
                "JOIN citas c ON v.id_veterinario = c.id_veterinario "
                "LEFT JOIN ( "
                "    SELECT id_cita, SUM(cantidad * precio_unitario) AS total_tratamientos "
                "    FROM tratamientos_cita GROUP BY id_cita "
                ") tt ON c.id_cita = tt.id_cita "
                "WHERE c.estado = 'completada' "
                "GROUP BY v.id_veterinario, v.nombre, v.especialidad "
                "ORDER BY ingresos_totales DESC"
            )
            return cursor.fetchall()


@app.get("/consultas/mascotas-por-dueno")
def consulta_5_mascotas_por_dueno():
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT d.id_dueno, d.nombre, d.telefono, COUNT(m.id_mascota) AS total_mascotas "
                "FROM duenos d "
                "LEFT JOIN mascotas m ON d.id_dueno = m.id_dueno "
                "GROUP BY d.id_dueno, d.nombre, d.telefono "
                "ORDER BY total_mascotas DESC, d.nombre"
            )
            return cursor.fetchall()


@app.get("/consultas/ingresos-por-tipo")
def consulta_6_ingresos_por_tipo():
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT tipo, COUNT(*) AS servicios_aplicados, "
                "SUM(cantidad) AS unidades_totales, "
                "SUM(cantidad * precio_unitario) AS ingresos_generados "
                "FROM tratamientos_cita "
                "GROUP BY tipo "
                "ORDER BY ingresos_generados DESC"
            )
            return cursor.fetchall()


@app.get("/consultas/distribucion-especie-sexo")
def consulta_7_distribucion_especie_sexo():
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT especie, sexo, COUNT(*) AS total_mascotas, "
                "ROUND(AVG(TIMESTAMPDIFF(YEAR, fecha_nacimiento, CURDATE())), 1) AS edad_promedio_anios "
                "FROM mascotas "
                "GROUP BY especie, sexo "
                "ORDER BY especie, sexo"
            )
            return cursor.fetchall()


@app.get("/consultas/gasto-por-dueno")
def consulta_8_gasto_por_dueno():
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT d.id_dueno, d.nombre, "
                "COUNT(c.id_cita) AS citas_completadas, "
                "SUM(c.costo_consulta + COALESCE(tt.total_tratamientos, 0)) AS gasto_total "
                "FROM duenos d "
                "JOIN mascotas m ON d.id_dueno = m.id_dueno "
                "JOIN citas c ON m.id_mascota = c.id_mascota "
                "LEFT JOIN ( "
                "    SELECT id_cita, SUM(cantidad * precio_unitario) AS total_tratamientos "
                "    FROM tratamientos_cita GROUP BY id_cita "
                ") tt ON c.id_cita = tt.id_cita "
                "WHERE c.estado = 'completada' "
                "GROUP BY d.id_dueno, d.nombre "
                "ORDER BY gasto_total DESC"
            )
            return cursor.fetchall()


@app.get("/consultas/citas-por-fecha")
def consulta_9_citas_por_fecha(
    desde: date = Query(default=date(2026, 12, 1)),
    hasta: date = Query(default=date(2026, 12, 31)),
):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT c.id_cita, c.fecha_hora, m.nombre AS mascota, v.nombre AS veterinario, c.estado "
                "FROM citas c "
                "JOIN mascotas m ON c.id_mascota = m.id_mascota "
                "JOIN veterinarios v ON c.id_veterinario = v.id_veterinario "
                "WHERE c.fecha_hora >= %s AND c.fecha_hora < DATE_ADD(%s, INTERVAL 1 DAY) "
                "ORDER BY c.fecha_hora ASC",
                (desde, hasta),
            )
            return cursor.fetchall()


@app.get("/consultas/carga-veterinarios")
def consulta_10_carga_veterinarios():
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT v.id_veterinario, v.nombre, v.cedula_profesional, COUNT(c.id_cita) AS total_citas "
                "FROM veterinarios v "
                "LEFT JOIN citas c ON v.id_veterinario = c.id_veterinario "
                "WHERE v.activo = TRUE "
                "GROUP BY v.id_veterinario, v.nombre, v.cedula_profesional "
                "ORDER BY total_citas DESC, v.nombre"
            )
            return cursor.fetchall()
