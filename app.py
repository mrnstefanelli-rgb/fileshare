# app.py
import os
import sqlite3
from flask import Flask, request, jsonify, send_from_directory, render_template, url_for, abort
from werkzeug.utils import secure_filename

# --- Config ---
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
INSTANCE_DIR = os.path.join(BASE_DIR, 'instance')
DB_PATH = os.path.join(INSTANCE_DIR, 'files.db')

ALLOWED_EXTENSIONS = {'xlsx', 'xls', 'csv'}
MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(INSTANCE_DIR, exist_ok=True)

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_db_connection():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/files', methods=['GET'])
def list_files():
    conn = get_db_connection()
    cur = conn.execute('SELECT filename, stored_name, size, downloads, uploaded_at FROM files ORDER BY uploaded_at DESC')
    rows = cur.fetchall()
    files = [dict(row) for row in rows]
    conn.close()
    for f in files:
        f['download_url'] = url_for('download_file', filename=f['stored_name'], _external=True)
    return jsonify(files)

@app.route('/api/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({'error': 'Nenhum arquivo enviado'}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'Arquivo sem nome'}), 400
    if not allowed_file(file.filename):
        return jsonify({'error': 'Extensão não permitida'}), 400

    filename = secure_filename(file.filename)
    import time, uuid
    unique_suffix = str(int(time.time())) + '_' + uuid.uuid4().hex[:8]
    stored_name = f"{unique_suffix}_{filename}"
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], stored_name)

    file.save(filepath)
    size = os.path.getsize(filepath)
    content_type = file.mimetype

    conn = get_db_connection()
    try:
        conn.execute('BEGIN')
        conn.execute(
            'INSERT INTO files (filename, stored_name, content_type, size, downloads) VALUES (?, ?, ?, ?, ?)',
            (filename, stored_name, content_type, size, 0)
        )
        conn.execute('COMMIT')
    except sqlite3.IntegrityError:
        conn.execute('ROLLBACK')
        conn.close()
        return jsonify({'error': 'Arquivo já existe'}), 409
    conn.close()

    download_url = url_for('download_file', filename=stored_name, _external=True)
    return jsonify({'message': 'Upload realizado', 'download_url': download_url}), 201

@app.route('/download/<filename>')
def download_file(filename):
    conn = get_db_connection()
    cur = conn.execute('SELECT id, stored_name FROM files WHERE stored_name = ?', (filename,))
    row = cur.fetchone()
    if row is None:
        conn.close()
        abort(404)
    try:
        conn.execute('BEGIN')
        conn.execute('UPDATE files SET downloads = downloads + 1 WHERE id = ?', (row['id'],))
        conn.execute('COMMIT')
    except Exception:
        conn.execute('ROLLBACK')
    conn.close()
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename, as_attachment=True)

@app.route('/api/stats', methods=['GET'])
def stats():
    conn = get_db_connection()
    cur = conn.execute('SELECT filename, downloads FROM files ORDER BY downloads DESC')
    rows = cur.fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.errorhandler(413)
def request_entity_too_large(error):
    return 'Arquivo muito grande. Máx: {} bytes'.format(app.config['MAX_CONTENT_LENGTH']), 413

if __name__ == "__main__":
    app.run(debug=True, host='0.0.0.0', port=5000)
