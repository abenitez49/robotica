from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import Optional, List
from pathlib import Path
import sqlite3
from datetime import datetime

from database import init_db, DB_NAME
from ml_engine import obtener_analitica_ia

app = FastAPI(title="Terminal IoT POS Surtidor")

init_db()

PRECIOS_COMBUSTIBLE = {
    "Nafta 88": 6690,
    "Nafta 93": 7190,
    "Nafta 97": 8690,
    "Diésel Común": 8690,
    "Diésel Aditivado/Premium": 11095,
}

orden_actual = {
    "combustible": "Nafta 93",
    "precio_litro": 7190,
    "monto": 50000,
    "litros": round(50000 / 7190, 2),
    "estado": "ESPERANDO_TARJETA",
    "mensaje": "Acerque tarjeta de playero para autorizar",
    "playero": None,
    "uid": None,
    "ultima_actualizacion": datetime.now().strftime("%H:%M:%S")
}

class TransaccionInput(BaseModel):
    uid: str
    monto: Optional[int] = None
    categoria: Optional[str] = None
    timestamp: Optional[str] = None

class OrdenSurtidorInput(BaseModel):
    combustible: str
    monto: int

class PlayeroInput(BaseModel):
    uid: Optional[str] = None
    nombre: str
    estado: str = "HABILITADO"

@app.post("/api/orden-surtidor")
def configurar_orden_surtidor(orden: OrdenSurtidorInput):
    precio = PRECIOS_COMBUSTIBLE.get(orden.combustible, 7190)
    litros = round(orden.monto / precio, 2) if orden.monto > 0 else 0.0
    orden_actual.update({
        "combustible": orden.combustible,
        "precio_litro": precio,
        "monto": orden.monto,
        "litros": litros,
        "estado": "ESPERANDO_TARJETA",
        "mensaje": "Orden lista. Acerque tarjeta de playero...",
        "playero": None,
        "uid": None,
        "ultima_actualizacion": datetime.now().strftime("%H:%M:%S")
    })
    return {"ok": True, "orden": orden_actual}

@app.get("/api/orden-surtidor/estado")
def obtener_estado_surtidor():
    return orden_actual

@app.post("/api/playeros")
def registrar_playero(playero: PlayeroInput):
    uid_clean = playero.uid.strip().upper() if playero.uid else None
    estado_clean = playero.estado.strip().upper()
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM usuarios WHERE nombre = ?", (playero.nombre.strip(),))
    existente = cursor.fetchone()
    if existente:
        cursor.execute(
            "UPDATE usuarios SET uid = ?, estado = ? WHERE id = ?",
            (uid_clean, estado_clean, existente[0])
        )
    else:
        cursor.execute(
            "INSERT INTO usuarios (uid, nombre, estado) VALUES (?, ?, ?)",
            (uid_clean, playero.nombre.strip(), estado_clean)
        )
    conn.commit()
    conn.close()
    return {"ok": True, "uid": uid_clean, "nombre": playero.nombre.strip(), "estado": estado_clean}

@app.post("/api/transaccion")
def registrar_consumo(tx: TransaccionInput):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    fecha_tx = tx.timestamp if tx.timestamp else datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    uid_clean = tx.uid.strip().upper()

    if tx.categoria and tx.categoria in PRECIOS_COMBUSTIBLE:
        combustible_tx = tx.categoria
    else:
        combustible_tx = orden_actual["combustible"]

    monto_tx = orden_actual["monto"]
    precio_litro = PRECIOS_COMBUSTIBLE.get(combustible_tx, 7190)
    litros_tx = round(monto_tx / precio_litro, 2) if monto_tx > 0 else 0.0

    cursor.execute("SELECT nombre, estado FROM usuarios WHERE uid = ?", (uid_clean,))
    playero = cursor.fetchone()

    # Caso 1: Tarjeta no registrada (sin nombre ni UID)
    if not playero:
        cursor.execute(
            "INSERT INTO transacciones (uid, monto, categoria, timestamp, estado) VALUES (?, ?, ?, ?, ?)",
            (uid_clean, monto_tx, combustible_tx, fecha_tx, "TARJETA_NO_REGISTRADA")
        )
        conn.commit()
        conn.close()

        orden_actual.update({
            "estado": "RECHAZADO",
            "mensaje": "Rechazada (No registrada)",
            "playero": None,
            "uid": None,
            "ultima_actualizacion": datetime.now().strftime("%H:%M:%S")
        })

        return {
            "aprobado": False,
            "lcd_linea1": "Rechazada",
            "lcd_linea2": "No registrada",
            "buzzer": "ERROR"
        }

    nombre_playero, estado_tarjeta = playero[0], playero[1]

    # Caso 2: Tarjeta bloqueada (sin nombre ni UID)
    if estado_tarjeta != "HABILITADO":
        cursor.execute(
            "INSERT INTO transacciones (uid, monto, categoria, timestamp, estado) VALUES (?, ?, ?, ?, ?)",
            (uid_clean, monto_tx, combustible_tx, fecha_tx, "TARJETA_BLOQUEADA")
        )
        conn.commit()
        conn.close()

        orden_actual.update({
            "estado": "RECHAZADO",
            "mensaje": "Rechazada (No registrada)",
            "playero": None,
            "uid": None,
            "ultima_actualizacion": datetime.now().strftime("%H:%M:%S")
        })

        return {
            "aprobado": False,
            "lcd_linea1": "Rechazada",
            "lcd_linea2": "No registrada",
            "buzzer": "ERROR"
        }

    # Caso 3: Tarjeta autorizada (muestra el nombre del playero)
    cursor.execute(
        "INSERT INTO transacciones (uid, monto, categoria, timestamp, estado) VALUES (?, ?, ?, ?, ?)",
        (uid_clean, monto_tx, combustible_tx, fecha_tx, "APROBADO")
    )
    conn.commit()
    conn.close()

    orden_actual.update({
        "estado": "APROBADO",
        "mensaje": f"Autorizada — {nombre_playero}",
        "playero": nombre_playero,
        "uid": None,
        "litros": litros_tx,
        "ultima_actualizacion": datetime.now().strftime("%H:%M:%S")
    })

    return {
        "aprobado": True,
        "usuario": nombre_playero,
        "monto_cobrado": monto_tx,
        "litros": litros_tx,
        "lcd_linea1": "Autorizada",
        "lcd_linea2": nombre_playero[:16],
        "buzzer": "OK"
    }

@app.post("/api/sincronizar_buffer")
def sincronizar_buffer(lote: List[TransaccionInput]):
    resultados = [registrar_consumo(tx) for tx in lote]
    return {"sincronizados": len(resultados), "detalles": resultados}

@app.get("/api/dashboard_data")
def dashboard_data():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute('''
        SELECT t.*, u.nombre AS playero
        FROM transacciones t 
        LEFT JOIN usuarios u ON t.uid = u.uid 
        ORDER BY t.id DESC LIMIT 50
    ''')
    filas = [dict(row) for row in cursor.fetchall()]

    historial = []
    for row in filas:
        comb = row["categoria"] if row["categoria"] in PRECIOS_COMBUSTIBLE else "Nafta 93"
        precio_l = PRECIOS_COMBUSTIBLE[comb]
        litros = round(row["monto"] / precio_l, 2) if row["monto"] > 0 else 0.0
        historial.append({
            "id": row["id"],
            "timestamp": row["timestamp"],
            "uid": row["uid"],
            "playero": row["playero"] if row["estado"] == "APROBADO" else "No registrada",
            "combustible": comb,
            "precio_litro": precio_l,
            "litros": litros,
            "monto": row["monto"],
            "estado": row["estado"]
        })

    cursor.execute("SELECT id, uid, nombre, estado FROM usuarios ORDER BY id ASC")
    usuarios = [dict(row) for row in cursor.fetchall()]
    conn.close()

    ia_data = obtener_analitica_ia()

    return {
        "ultima_transaccion": historial[0] if historial else None,
        "historial": historial,
        "usuarios": usuarios,
        "ia": ia_data
    }

@app.get("/", response_class=HTMLResponse)
def home():
    ruta_html = Path("templates/index.html")
    if not ruta_html.exists():
        return "<h3>No se encontró templates/index.html</h3>"
    return HTMLResponse(content=ruta_html.read_text(encoding="utf-8"))

@app.get("/surtidor", response_class=HTMLResponse)
def vista_surtidor():
    ruta_html = Path("templates/surtidor.html")
    if not ruta_html.exists():
        return "<h3>No se encontró templates/surtidor.html</h3>"
    return HTMLResponse(content=ruta_html.read_text(encoding="utf-8"))

@app.get("/ml", response_class=HTMLResponse)
def vista_machine_learning():
    ruta_html = Path("templates/ml.html")
    if not ruta_html.exists():
        return "<h3>No se encontró templates/ml.html</h3>"
    return HTMLResponse(content=ruta_html.read_text(encoding="utf-8"))

@app.get("/api/ml_metrics")
def api_ml_metrics():
    return obtener_analitica_ia()

@app.get("/api/marcaciones")
def listar_marcaciones():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM transacciones ORDER BY timestamp DESC")
    marcaciones = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return {"total": len(marcaciones), "datos": marcaciones}