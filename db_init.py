# db_init.py
import sqlite3
import os

DB_DIR = 'instance'
DB_PATH = os.path.join(DB_DIR, 'files.db')

os.makedirs(DB_DIR, exist_ok=True)

conn = sqlite3.connect(DB_PATH)
c = conn.cursor()
c.execute('''
CREATE TABLE IF NOT EXISTS files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT UNIQUE NOT NULL,
    stored_name TEXT NOT NULL,
    content_type TEXT,
    size INTEGER,
    downloads INTEGER DEFAULT 0,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
''')
conn.commit()
conn.close()

print("Banco inicializado:", DB_PATH)
