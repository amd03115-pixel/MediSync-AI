import sqlite3
import hashlib
import os

DATABASE = os.path.join(os.path.dirname(__file__), 'database', 'medisync.db')


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


def _column_exists(db, table, column):
    rows = db.execute(f"PRAGMA table_info({table})").fetchall()
    return any(r['name'] == column for r in rows)


def init_db():
    os.makedirs(os.path.dirname(DATABASE), exist_ok=True)
    db = get_db()

    # ── Core tables ────────────────────────────────────────────────────────
    db.executescript('''
        CREATE TABLE IF NOT EXISTS users (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            name             TEXT    NOT NULL,
            email            TEXT    NOT NULL UNIQUE,
            password         TEXT    NOT NULL,
            role             TEXT    NOT NULL DEFAULT 'patient',
            age              TEXT,
            gender           TEXT,
            specialization   TEXT
        );

        CREATE TABLE IF NOT EXISTS appointments (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id  INTEGER NOT NULL,
            doctor_id   INTEGER NOT NULL,
            date        TEXT    NOT NULL,
            time        TEXT    NOT NULL,
            reason      TEXT,
            status      TEXT    NOT NULL DEFAULT 'Pending',
            FOREIGN KEY (patient_id) REFERENCES users(id),
            FOREIGN KEY (doctor_id)  REFERENCES users(id)
        );
    ''')

    # ── Safe migrations (add columns only if missing) ──────────────────────
    migrations = [
        # users
        ("users", "blood_group",        "ALTER TABLE users ADD COLUMN blood_group TEXT"),
        ("users", "allergies",          "ALTER TABLE users ADD COLUMN allergies TEXT"),
        ("users", "emergency_contact",  "ALTER TABLE users ADD COLUMN emergency_contact TEXT"),
        ("users", "phone",              "ALTER TABLE users ADD COLUMN phone TEXT"),
        ("users", "address",            "ALTER TABLE users ADD COLUMN address TEXT"),
        # appointments
        ("appointments", "notes",       "ALTER TABLE appointments ADD COLUMN notes TEXT"),
        ("appointments", "prescription","ALTER TABLE appointments ADD COLUMN prescription TEXT"),
    ]

    for table, col, sql in migrations:
        if not _column_exists(db, table, col):
            db.execute(sql)

    db.commit()

    # ── Seed default doctors ───────────────────────────────────────────────
    doctors_exist = db.execute("SELECT COUNT(*) FROM users WHERE role='doctor'").fetchone()[0]
    if doctors_exist == 0:
        seed = [
            ('Dr. Aisha Patel',  'dr.aisha@medisync.com',  'Cardiologist'),
            ('Dr. Rohan Mehta',  'dr.rohan@medisync.com',  'Neurologist'),
            ('Dr. Priya Sharma', 'dr.priya@medisync.com',  'General Physician'),
            ('Dr. James Wilson', 'dr.james@medisync.com',  'Orthopedic'),
            ('Dr. Sarah Connor', 'dr.sarah@medisync.com',  'Dermatologist'),
        ]
        for name, email, spec in seed:
            db.execute(
                'INSERT INTO users (name, email, password, role, specialization) VALUES (?, ?, ?, ?, ?)',
                (name, email, hash_password('doctor123'), 'doctor', spec)
            )

    db.commit()
    db.close()
    print("✅  Database initialised.")
