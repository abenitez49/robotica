import sqlite3

DB_NAME = "robotica.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # Recrear tabla de playeros sin columna de saldo y con estado de tarjeta
    cursor.execute("DROP TABLE IF EXISTS usuarios")
    cursor.execute('''
        CREATE TABLE usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            uid TEXT UNIQUE,
            nombre TEXT NOT NULL,
            estado TEXT NOT NULL DEFAULT 'HABILITADO'
        )
    ''')

    # Tabla de Despachos de Combustible
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS transacciones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            uid TEXT NOT NULL,
            monto INTEGER NOT NULL,
            categoria TEXT NOT NULL,
            timestamp DATETIME NOT NULL,
            estado TEXT NOT NULL
        )
    ''')

    # Limpiar registros viejos de prueba del comedor universitario
    cursor.execute("DELETE FROM transacciones WHERE categoria LIKE '%Comedor%'")

    # Los 3 playeros exactos sin paréntesis ni saldos
    playeros = [
        ("791BBC23", "Moisés Zárate", "HABILITADO"),
        ("4D273BD9", "Alexis Benitez", "BLOQUEADO"),
        (None, "Carlos Alcaraz", "SIN_TARJETA"),
    ]

    cursor.executemany('''
        INSERT INTO usuarios (uid, nombre, estado) VALUES (?, ?, ?)
    ''', playeros)

    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Base de datos actualizada con Moisés Zárate (Habilitada), Alexis Benitez (Bloqueada) y Carlos Alcaraz (Sin tarjeta).")