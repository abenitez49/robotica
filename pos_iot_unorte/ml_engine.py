import sqlite3
import math
from collections import defaultdict
from datetime import datetime

DB_NAME = "robotica.db"

PRECIOS_COMBUSTIBLE = {
    "Nafta 88": 6690,
    "Nafta 93": 7190,
    "Nafta 97": 8690,
    "Diésel Común": 8690,
    "Diésel Aditivado/Premium": 11095,
}

def _regresion_lineal(valores):
    """Calcula pendiente (m), intercepto (b) y R^2 para una serie temporal simple."""
    n = len(valores)
    if n == 0:
        return 0.0, 0.0, 0.0
    if n == 1:
        return 0.0, float(valores[0]), 1.0

    xs = list(range(1, n + 1))
    mean_x = sum(xs) / n
    mean_y = sum(valores) / n

    num = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, valores))
    den_x = sum((x - mean_x) ** 2 for x in xs)
    den_y = sum((y - mean_y) ** 2 for y in valores)

    if den_x == 0:
        return 0.0, mean_y, 0.0

    m = num / den_x
    b = mean_y - m * mean_x
    r2 = (num ** 2) / (den_x * den_y) if den_y > 0 else 1.0
    return m, b, round(min(max(r2, 0.0), 1.0), 4)

def obtener_analitica_ia():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute('''
        SELECT t.id, t.uid, t.monto, t.categoria, t.timestamp, t.estado, u.nombre AS playero
        FROM transacciones t
        LEFT JOIN usuarios u ON t.uid = u.uid
        WHERE t.estado = 'APROBADO'
        ORDER BY t.id ASC
    ''')
    filas = [dict(r) for r in cursor.fetchall()]
    conn.close()

    total_ops = len(filas)
    if total_ops == 0:
        return {
            "total_operaciones": 0,
            "ticket_promedio_gs": 0,
            "litros_promedio_op": 0.0,
            "proyeccion_proximo_despacho_litros": 0.0,
            "proyeccion_10_despachos_gs": 0,
            "proyeccion_10_despachos_litros": 0.0,
            "r2_modelo": 0.0,
            "tendencia": "Sin datos suficientes",
            "combustible_estrella": "N/A",
            "autonomia_tanque_pct": 100.0,
            "serie_historica": [],
            "por_combustible": [],
            "por_playero": [],
            "anomalias": []
        }

    serie_litros = []
    serie_montos = []
    serie_historica = []

    acum_combustible = defaultdict(lambda: {"litros": 0.0, "monto": 0, "ops": 0})
    acum_playero = defaultdict(lambda: {"litros": 0.0, "monto": 0, "ops": 0})

    for idx, f in enumerate(filas, start=1):
        comb = f["categoria"] if f["categoria"] in PRECIOS_COMBUSTIBLE else "Nafta 93"
        precio_l = PRECIOS_COMBUSTIBLE[comb]
        litros = round(f["monto"] / precio_l, 2)
        playero = f["playero"] or f["uid"]

        serie_litros.append(litros)
        serie_montos.append(f["monto"])

        acum_combustible[comb]["litros"] += litros
        acum_combustible[comb]["monto"] += f["monto"]
        acum_combustible[comb]["ops"] += 1

        acum_playero[playero]["litros"] += litros
        acum_playero[playero]["monto"] += f["monto"]
        acum_playero[playero]["ops"] += 1

        serie_historica.append({
            "secuencia": idx,
            "id": f["id"],
            "timestamp": f["timestamp"],
            "combustible": comb,
            "litros": litros,
            "monto": f["monto"],
            "playero": playero
        })

    # 1. Regresión lineal sobre volumen de litros por despacho
    m_l, b_l, r2_l = _regresion_lineal(serie_litros)
    m_g, b_g, _ = _regresion_lineal(serie_montos)

    prox_litros = max(0.0, round(m_l * (total_ops + 1) + b_l, 2))
    # Proyección acumulada para los próximos 10 despachos
    proy_10_litros = sum(max(0.0, m_l * (total_ops + k) + b_l) for k in range(1, 11))
    proy_10_gs = sum(max(0.0, m_g * (total_ops + k) + b_g) for k in range(1, 11))

    # Agregar línea de tendencia ajustada a cada punto histórico
    for i, punto in enumerate(serie_historica, start=1):
        punto["tendencia_litros"] = max(0.0, round(m_l * i + b_l, 2))

    # 2. Detección estadística de despachos atípicos (Z-Score sobre monto)
    mean_monto = sum(serie_montos) / total_ops
    std_monto = math.sqrt(sum((x - mean_monto) ** 2 for x in serie_montos) / total_ops) if total_ops > 1 else 0.0

    anomalias = []
    for punto in serie_historica:
        z_score = ((punto["monto"] - mean_monto) / std_monto) if std_monto > 0 else 0.0
        es_anomalia = abs(z_score) >= 1.5 and total_ops >= 3
        anomalias.append({
            "id": punto["id"],
            "timestamp": punto["timestamp"],
            "playero": punto["playero"],
            "combustible": punto["combustible"],
            "litros": punto["litros"],
            "monto": punto["monto"],
            "z_score": round(z_score, 2),
            "clasificacion": "Atípico Alto" if z_score >= 1.5 else ("Atípico Bajo" if z_score <= -1.5 else "Normal"),
            "alerta": es_anomalia
        })

    # 3. Ranking por combustible y por playero
    lista_combustibles = []
    total_litros_global = sum(serie_litros)
    for comb, info in sorted(acum_combustible.items(), key=lambda x: x[1]["litros"], reverse=True):
        participacion = round((info["litros"] / total_litros_global) * 100, 1) if total_litros_global > 0 else 0.0
        lista_combustibles.append({
            "combustible": comb,
            "litros": round(info["litros"], 2),
            "monto": info["monto"],
            "operaciones": info["ops"],
            "participacion_pct": participacion
        })

    lista_playeros = []
    for p, info in sorted(acum_playero.items(), key=lambda x: x[1]["monto"], reverse=True):
        lista_playeros.append({
            "playero": p,
            "litros": round(info["litros"], 2),
            "monto": info["monto"],
            "operaciones": info["ops"],
            "ticket_promedio": round(info["monto"] / info["ops"]) if info["ops"] > 0 else 0
        })

    combustible_estrella = lista_combustibles[0]["combustible"] if lista_combustibles else "N/A"
    capacidad_tanque_ref = 5000.0  # Tanque subterráneo de referencia 5.000 L
    autonomia_pct = max(0.0, round(((capacidad_tanque_ref - total_litros_global) / capacidad_tanque_ref) * 100, 2))

    tendencia_texto = "Creciente ↑" if m_l > 0.15 else ("Decreciente ↓" if m_l < -0.15 else "Estable →")

    return {
        "total_operaciones": total_ops,
        "ticket_promedio_gs": round(mean_monto),
        "litros_promedio_op": round(sum(serie_litros) / total_ops, 2),
        "proyeccion_proximo_despacho_litros": prox_litros,
        "proyeccion_10_despachos_litros": round(proy_10_litros, 2),
        "proyeccion_10_despachos_gs": round(proy_10_gs),
        "r2_modelo": r2_l,
        "pendiente_litros": round(m_l, 3),
        "tendencia": tendencia_texto,
        "combustible_estrella": combustible_estrella,
        "autonomia_tanque_pct": autonomia_pct,
        "serie_historica": serie_historica[-30:],
        "por_combustible": lista_combustibles,
        "por_playero": lista_playeros,
        "anomalias": list(reversed(anomalias[-15:]))
    }