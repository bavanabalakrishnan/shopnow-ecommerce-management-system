"""routes/auth.py - Login, Register, Logout."""
import hashlib
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from mysql.connector import errors as mysql_errors
from db.connection import get_connection

auth_bp = Blueprint('auth', __name__)


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def _consume_stored_results(cur):
    try:
        for r in cur.stored_results():
            r.fetchall()
    except Exception:
        pass


@auth_bp.route('/')
def index():
    return redirect(url_for('products.list_products'))


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('admin.dashboard') if session.get('is_admin') else url_for('products.list_products'))

    if request.method == 'POST':
        identifier = request.form.get('email', '').strip()
        password   = request.form.get('password', '')
        is_admin   = request.form.get('role') == 'admin'
        pwd_hash   = hash_password(password)

        with get_connection() as conn:
            cur = conn.cursor()
            if is_admin:
                cur.execute(
                    "SELECT admin_id, full_name FROM admin WHERE username=%s AND password_hash=%s",
                    (identifier, pwd_hash)
                )
                row = cur.fetchone()
                if row:
                    session['user_id']   = row[0]
                    session['user_name'] = row[1]
                    session['is_admin']  = True
                    flash(f'Welcome, {row[1]}!', 'success')
                    return redirect(url_for('admin.dashboard'))
            else:
                cur.execute(
                    "SELECT customer_id, full_name FROM customer WHERE email=%s AND password_hash=%s",
                    (identifier, pwd_hash)
                )
                row = cur.fetchone()
                if row:
                    session['user_id']   = row[0]
                    session['user_name'] = row[1]
                    session['is_admin']  = False
                    flash(f'Welcome back, {row[1]}!', 'success')
                    return redirect(url_for('products.list_products'))

        flash('Invalid credentials. Please try again.', 'error')

    return render_template('auth/login.html')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email     = request.form.get('email', '').strip()
        password  = request.form.get('password', '')
        phone     = request.form.get('phone', '').strip()
        address   = request.form.get('address', '').strip()

        if not all([full_name, email, password]):
            flash('Name, email and password are required.', 'error')
            return render_template('auth/register.html')

        pwd_hash = hash_password(password)

        with get_connection() as conn:
            cur = conn.cursor()
            try:
                args = [full_name, email, pwd_hash, phone, address, 0]
                cur.callproc('add_customer', args)
                _consume_stored_results(cur)
                conn.commit()
                flash('Registration successful! Please login.', 'success')
                return redirect(url_for('auth.login'))
            except mysql_errors.IntegrityError as e:
                conn.rollback()
                if e.errno == 1062:
                    flash('Email already registered. Please login.', 'error')
                else:
                    flash(f'Registration failed: {str(e)}', 'error')
            except Exception as e:
                conn.rollback()
                flash(f'Registration failed: {str(e)}', 'error')

    return render_template('auth/register.html')


@auth_bp.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('auth.login'))
