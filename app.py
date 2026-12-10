"""
app.py  –  Flask entry point for the E-Commerce Order & Inventory Management System
"""
from flask import Flask, render_template
from db.connection import init_db_pool, close_db_pool
from routes.auth     import auth_bp
from routes.products import products_bp
from routes.cart     import cart_bp
from routes.orders   import orders_bp
from routes.payments import payments_bp
from routes.returns  import returns_bp
from routes.admin    import admin_bp
import config

app = Flask(__name__)
app.secret_key = config.SECRET_KEY

# ── Register blueprints ───────────────────────────────────────
app.register_blueprint(auth_bp)
app.register_blueprint(products_bp)
app.register_blueprint(cart_bp)
app.register_blueprint(orders_bp)
app.register_blueprint(payments_bp)
app.register_blueprint(returns_bp)
app.register_blueprint(admin_bp)


# ── Error handlers ────────────────────────────────────────────
@app.errorhandler(404)
def not_found(e):
    return render_template('errors/404.html'), 404


@app.errorhandler(500)
def server_error(e):
    return render_template('errors/500.html'), 500


# ── Template globals ──────────────────────────────────────────
@app.template_filter('currency')
def currency_filter(value):
    try:
        return f"₹{float(value):,.2f}"
    except (TypeError, ValueError):
        return value


@app.template_filter('datefmt')
def date_filter(value):
    if value is None:
        return 'N/A'
    try:
        return value.strftime('%d %b %Y')
    except Exception:
        return str(value)


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(line_buffering=True)
    init_db_pool()
    try:
        print("=" * 60, flush=True)
        print("  ShopNow E-Commerce System", flush=True)
        print(f"  Running at http://localhost:{config.PORT}", flush=True)
        print("  Press Ctrl+C to stop", flush=True)
        print("=" * 60, flush=True)
        app.run(debug=config.DEBUG, host=config.HOST, port=config.PORT)
    finally:
        close_db_pool()
