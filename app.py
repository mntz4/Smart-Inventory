import os
import secrets
import sqlite3
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
# The secret key is read from the environment so it never lives in the repository.
# Without one, a random key is generated (sessions are lost when the app restarts).
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
)

DB_PATH = os.environ.get("DATABASE_PATH", "inventory.db")


# --- DATABASE LOGIC ---
def get_db_connection():
    conn = sqlite3.connect(DB_PATH, timeout=20)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA journal_mode=WAL;')
    return conn


def init_db():
    with get_db_connection() as conn:
        conn.executescript('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                qty INTEGER NOT NULL DEFAULT 0,
                min_limit INTEGER NOT NULL DEFAULT 5,
                buy_price REAL DEFAULT 0.0,
                sell_price REAL DEFAULT 0.0
            );
            CREATE TABLE IF NOT EXISTS logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_name TEXT,
                action TEXT,
                details TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            );
        ''')
        conn.commit()


init_db()


def log_action(conn, action, details):
    user = session.get('user', 'System')
    conn.execute('INSERT INTO logs (user_name, action, details) VALUES (?, ?, ?)',
                 (user, action, details))


def login_required(view):
    """Redirects to the login page (or returns 401 for JSON endpoints) when not logged in."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if 'user' not in session:
            if request.path.startswith('/get_item_details'):
                return jsonify({'error': 'Unauthorized'}), 401
            return redirect(url_for('login'))
        return view(*args, **kwargs)
    return wrapped


def parse_non_negative(value, cast, default):
    """Converts form input to a number; rejects text and negative values."""
    if value is None or value.strip() == '':
        return default
    number = cast(value)  # raises ValueError for invalid input
    if number < 0:
        raise ValueError("negative value")
    return number


# --- AUTH ROUTES ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        u = request.form.get('username', '').strip()
        p = request.form.get('password', '')
        with get_db_connection() as conn:
            user = conn.execute('SELECT * FROM users WHERE username = ?', (u,)).fetchone()
            if user and check_password_hash(user['password'], p):
                session.clear()
                session['user'] = u
                return redirect(url_for('index'))
        flash("Λάθος στοιχεία!")
    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        u = request.form.get('username', '').strip()
        p = request.form.get('password', '')
        if not u or len(p) < 6:
            flash("Το όνομα χρήστη είναι υποχρεωτικό και ο κωδικός θέλει τουλάχιστον 6 χαρακτήρες.")
            return render_template('register.html')
        with get_db_connection() as conn:
            try:
                conn.execute('INSERT INTO users (username, password) VALUES (?,?)',
                             (u, generate_password_hash(p)))
                conn.commit()
                return redirect(url_for('login'))
            except sqlite3.IntegrityError:
                flash("Ο χρήστης υπάρχει ήδη!")
    return render_template('register.html')


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


# --- MAIN INVENTORY ROUTES ---
@app.route('/')
@login_required
def index():
    with get_db_connection() as conn:
        items = conn.execute('SELECT * FROM items ORDER BY id DESC').fetchall()
        history = conn.execute('SELECT * FROM logs ORDER BY timestamp DESC').fetchall()
        total_val = conn.execute('SELECT SUM(qty * buy_price) FROM items').fetchone()[0] or 0
    return render_template('index.html', items=items, history=history, total_value=total_val)


@app.route('/update_stock', methods=['POST'])
@login_required
def update_stock():
    code = request.form.get('code', '').strip()
    name = request.form.get('item', '').strip()
    if not code or not name:
        flash("Το SKU και το όνομα προϊόντος είναι υποχρεωτικά.")
        return redirect(url_for('index'))
    try:
        qty = parse_non_negative(request.form.get('quantity'), int, 0)
        limit = parse_non_negative(request.form.get('min_limit'), int, 5)
        buy = parse_non_negative(request.form.get('buy_price'), float, 0.0)
        sell = parse_non_negative(request.form.get('sell_price'), float, 0.0)
    except ValueError:
        flash("Μη έγκυρες τιμές: οι ποσότητες και οι τιμές πρέπει να είναι μη αρνητικοί αριθμοί.")
        return redirect(url_for('index'))

    with get_db_connection() as conn:
        existing = conn.execute('SELECT id FROM items WHERE code = ?', (code,)).fetchone()
        if existing:
            conn.execute('UPDATE items SET name=?, qty=?, min_limit=?, buy_price=?, sell_price=? WHERE code=?',
                         (name, qty, limit, buy, sell, code))
            log_action(conn, "UPDATE", f"Προϊόν: {name}")
        else:
            conn.execute('INSERT INTO items (code, name, qty, min_limit, buy_price, sell_price) VALUES (?,?,?,?,?,?)',
                         (code, name, qty, limit, buy, sell))
            log_action(conn, "INSERT", f"Νέο Είδος: {name}")
        conn.commit()
    return redirect(url_for('index'))


# State-changing actions accept POST only, so they cannot be triggered by a simple link.
@app.route('/quick_update/<int:id>/<action>', methods=['POST'])
@login_required
def quick_update(id, action):
    with get_db_connection() as conn:
        item = conn.execute('SELECT name FROM items WHERE id = ?', (id,)).fetchone()
        if item is None:
            return redirect(url_for('index'))
        if action == 'add':
            conn.execute('UPDATE items SET qty = qty + 1 WHERE id = ?', (id,))
            log_action(conn, "STOCK +1", f"Προϊόν: {item['name']}")
        elif action == 'sub':
            conn.execute('UPDATE items SET qty = MAX(0, qty - 1) WHERE id = ?', (id,))
            log_action(conn, "STOCK -1", f"Προϊόν: {item['name']}")
        conn.commit()
    return redirect(url_for('index'))


@app.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete_item(id):
    with get_db_connection() as conn:
        item = conn.execute('SELECT name, code FROM items WHERE id = ?', (id,)).fetchone()
        if item:
            conn.execute('DELETE FROM items WHERE id = ?', (id,))
            log_action(conn, "DELETE", f"Προϊόν: {item['name']} (#{item['code']})")
            conn.commit()
    return redirect(url_for('index'))


@app.route('/get_item_details/<code>')
@login_required
def get_item_details(code):
    with get_db_connection() as conn:
        item = conn.execute('SELECT * FROM items WHERE code = ?', (code,)).fetchone()
        if item:
            return jsonify({'exists': True, 'name': item['name'], 'qty': item['qty'],
                            'min_limit': item['min_limit'], 'buy_price': item['buy_price'],
                            'sell_price': item['sell_price']})
    return jsonify({'exists': False})


if __name__ == '__main__':
    # Debug mode only when explicitly enabled: FLASK_DEBUG=1 python app.py
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
