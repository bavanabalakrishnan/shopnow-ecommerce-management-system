"""routes/products.py - Product listing and detail pages."""
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from db.connection import get_connection
from utils.decorators import login_required

products_bp = Blueprint('products', __name__)


@products_bp.route('/products')
@login_required
def list_products():
    category_id = request.args.get('category', type=int)
    search      = request.args.get('search', '').strip()

    with get_connection() as conn:
        cur = conn.cursor()

        cur.execute("SELECT category_id, name FROM category ORDER BY name")
        categories = cur.fetchall()

        base = """
            SELECT p.product_id, p.name, p.description, p.price, p.image_url,
                   c.name AS category_name, i.quantity_in_stock
              FROM product p
              JOIN category  c ON p.category_id = c.category_id
              JOIN inventory i ON p.product_id  = i.product_id
             WHERE 1=1
        """
        params = []
        if category_id:
            base += " AND p.category_id = %s"
            params.append(category_id)
        if search:
            base += " AND UPPER(p.name) LIKE UPPER(CONCAT('%%', %s, '%%'))"
            params.append(search)
        base += " ORDER BY p.product_id"

        cur.execute(base, params)
        products = cur.fetchall()

    return render_template(
        'products/list.html',
        products=products, categories=categories,
        selected_category=category_id, search=search
    )


@products_bp.route('/products/<int:product_id>')
@login_required
def product_detail(product_id):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            SELECT p.product_id, p.name, p.description, p.price, p.image_url,
                   c.name AS category_name, s.name AS supplier_name,
                   i.quantity_in_stock
              FROM product p
              JOIN category  c ON p.category_id = c.category_id
              JOIN supplier  s ON p.supplier_id  = s.supplier_id
              JOIN inventory i ON p.product_id   = i.product_id
             WHERE p.product_id = %s
        """, (product_id,))
        product = cur.fetchone()

        if not product:
            flash('Product not found.', 'error')
            return redirect(url_for('products.list_products'))

        cur.execute("SELECT check_stock_availability(%s, 1) AS st", (product_id,))
        stock_status = cur.fetchone()[0]

    return render_template('products/detail.html', product=product, stock_status=stock_status)
