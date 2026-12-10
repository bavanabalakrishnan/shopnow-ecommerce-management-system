"""routes/cart.py - Cart management via stored procedures."""
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from db.connection import get_connection
from utils.decorators import login_required

cart_bp = Blueprint('cart', __name__)


def _consume_stored_results(cur):
    try:
        for r in cur.stored_results():
            r.fetchall()
    except Exception:
        pass


@cart_bp.route('/cart')
@login_required
def view_cart():
    customer_id = session['user_id']
    cart_items  = []
    cart_total  = 0

    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT cart_id FROM cart WHERE customer_id = %s", (customer_id,))
        row = cur.fetchone()

        if row:
            cart_id = row[0]
            cur.execute("""
                SELECT ci.cart_item_id, p.product_id, p.name, p.price,
                       ci.quantity, ci.quantity * p.price AS subtotal,
                       i.quantity_in_stock, p.image_url
                  FROM cart_item ci
                  JOIN product   p ON ci.product_id = p.product_id
                  JOIN inventory i ON p.product_id  = i.product_id
                 WHERE ci.cart_id = %s
            """, (cart_id,))
            cart_items = cur.fetchall()

            cur.execute("SELECT get_cart_total(%s) AS t", (cart_id,))
            cart_total = cur.fetchone()[0] or 0

    return render_template('cart.html', cart_items=cart_items, cart_total=cart_total)


@cart_bp.route('/cart/add', methods=['POST'])
@login_required
def add_to_cart():
    product_id  = request.form.get('product_id', type=int)
    quantity    = request.form.get('quantity', 1, type=int)
    customer_id = session['user_id']

    with get_connection() as conn:
        cur = conn.cursor()
        try:
            cur.callproc('add_to_cart', [customer_id, product_id, quantity])
            _consume_stored_results(cur)
            conn.commit()
            flash('Item added to cart!', 'success')
        except Exception as e:
            conn.rollback()
            msg = str(e)
            if 'Insufficient' in msg or 'stock' in msg.lower():
                flash('Sorry, insufficient stock.', 'error')
            else:
                flash(f'Could not add to cart: {msg}', 'error')

    return redirect(request.referrer or url_for('products.list_products'))


@cart_bp.route('/cart/remove', methods=['POST'])
@login_required
def remove_from_cart():
    product_id  = request.form.get('product_id', type=int)
    customer_id = session['user_id']

    with get_connection() as conn:
        cur = conn.cursor()
        try:
            cur.callproc('remove_from_cart', [customer_id, product_id])
            _consume_stored_results(cur)
            conn.commit()
            flash('Item removed from cart.', 'info')
        except Exception as e:
            conn.rollback()
            flash(f'Error: {str(e)}', 'error')

    return redirect(url_for('cart.view_cart'))


@cart_bp.route('/cart/update', methods=['POST'])
@login_required
def update_quantity():
    product_id  = request.form.get('product_id', type=int)
    quantity    = request.form.get('quantity', type=int)
    customer_id = session['user_id']

    if quantity and quantity < 1:
        flash('Quantity must be at least 1.', 'error')
        return redirect(url_for('cart.view_cart'))

    with get_connection() as conn:
        cur = conn.cursor()
        try:
            cur.execute("""
                UPDATE cart_item
                   SET quantity = %s
                 WHERE cart_id = (SELECT cart_id FROM cart WHERE customer_id = %s)
                   AND product_id = %s
            """, (quantity, customer_id, product_id))
            conn.commit()
            flash('Cart updated.', 'success')
        except Exception as e:
            conn.rollback()
            flash(f'Update failed: {str(e)}', 'error')

    return redirect(url_for('cart.view_cart'))
