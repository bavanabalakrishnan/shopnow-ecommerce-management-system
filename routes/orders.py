"""routes/orders.py - Checkout, order history, order detail, cancellation."""
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from db.connection import get_connection
from utils.decorators import login_required

orders_bp = Blueprint('orders', __name__)


def _consume_stored_results(cur):
    try:
        for r in cur.stored_results():
            r.fetchall()
    except Exception:
        pass


@orders_bp.route('/checkout', methods=['GET', 'POST'])
@login_required
def checkout():
    customer_id = session['user_id']

    if request.method == 'POST':
        shipping_address = request.form.get('shipping_address', '').strip()
        if not shipping_address:
            flash('Please provide a shipping address.', 'error')
            return redirect(url_for('orders.checkout'))

        with get_connection() as conn:
            cur = conn.cursor()
            try:
                args = [customer_id, shipping_address, 0]
                result = cur.callproc('place_order', args)
                _consume_stored_results(cur)
                conn.commit()
                order_id = int(result[2])
                flash(f'Order #{order_id} placed successfully!', 'success')
                return redirect(url_for('payments.payment_form', order_id=order_id))
            except Exception as e:
                conn.rollback()
                msg = str(e)
                if 'empty' in msg.lower() or 'Cart is empty' in msg:
                    flash('Your cart is empty.', 'error')
                elif 'Insufficient' in msg or 'stock' in msg.lower():
                    flash('One or more items have insufficient stock.', 'error')
                else:
                    flash(f'Order failed: {msg}', 'error')
                return redirect(url_for('cart.view_cart'))

    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT cart_id FROM cart WHERE customer_id = %s", (customer_id,))
        row = cur.fetchone()
        cart_items = []
        cart_total = 0

        if row:
            cart_id = row[0]
            cur.execute("""
                SELECT p.name, ci.quantity, p.price, ci.quantity * p.price AS subtotal
                  FROM cart_item ci
                  JOIN product p ON ci.product_id = p.product_id
                 WHERE ci.cart_id = %s
            """, (cart_id,))
            cart_items = cur.fetchall()
            cur.execute("SELECT get_cart_total(%s) AS t", (cart_id,))
            cart_total = cur.fetchone()[0] or 0

        cur.execute("SELECT address FROM customer WHERE customer_id = %s", (customer_id,))
        addr_row = cur.fetchone()
        default_address = addr_row[0] if addr_row and addr_row[0] else ''

    return render_template('checkout.html',
                           cart_items=cart_items,
                           cart_total=cart_total,
                           default_address=default_address)


@orders_bp.route('/orders')
@login_required
def order_history():
    customer_id = session['user_id']

    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            SELECT o.order_id, o.order_date, o.status, o.total_amount, o.shipping_address,
                   IFNULL(py.method, 'NOT PAID') AS payment_method,
                   IFNULL(py.status, 'PENDING') AS payment_status,
                   IFNULL(sh.tracking_number, 'N/A') AS tracking_number,
                   IFNULL(sh.status, 'N/A') AS shipment_status
              FROM orders o
              LEFT JOIN payment py ON o.order_id = py.order_id
              LEFT JOIN shipment sh ON o.order_id = sh.order_id
             WHERE o.customer_id = %s
             ORDER BY o.order_date DESC
        """, (customer_id,))
        orders = cur.fetchall()

    return render_template('orders/history.html', orders=orders)


@orders_bp.route('/orders/<int:order_id>')
@login_required
def order_detail(order_id):
    customer_id = session['user_id']

    with get_connection() as conn:
        cur = conn.cursor()

        cur.execute("SELECT customer_id FROM orders WHERE order_id = %s", (order_id,))
        row = cur.fetchone()
        if not row or row[0] != customer_id:
            flash('Order not found.', 'error')
            return redirect(url_for('orders.order_history'))

        cur.execute("""
            SELECT oi.order_item_id, p.name AS product_name, oi.quantity,
                   oi.unit_price, oi.subtotal, o.status, o.total_amount
              FROM order_item oi
              JOIN product p ON oi.product_id = p.product_id
              JOIN orders  o ON oi.order_id   = o.order_id
             WHERE oi.order_id = %s
             ORDER BY oi.order_item_id
        """, (order_id,))
        items = cur.fetchall()

        cur.execute("""
            SELECT o.order_id, o.order_date, o.status, o.total_amount, o.shipping_address,
                   p.method, p.status AS pay_status, p.transaction_id,
                   s.tracking_number, s.carrier, s.estimated_delivery, s.status AS ship_status
              FROM orders o
              LEFT JOIN payment  p ON o.order_id = p.order_id
              LEFT JOIN shipment s ON o.order_id = s.order_id
             WHERE o.order_id = %s
        """, (order_id,))
        order = cur.fetchone()

        cur.execute("""
            SELECT rr.return_id, rr.order_item_id, rr.reason, rr.request_date, rr.status
              FROM return_request rr WHERE rr.order_id = %s
        """, (order_id,))
        returns = cur.fetchall()

    return render_template('orders/detail.html', order=order, items=items, returns=returns)


@orders_bp.route('/orders/<int:order_id>/cancel', methods=['POST'])
@login_required
def cancel_order(order_id):
    customer_id = session['user_id']

    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT customer_id FROM orders WHERE order_id = %s", (order_id,))
        row = cur.fetchone()
        if not row or row[0] != customer_id:
            flash('Order not found.', 'error')
            return redirect(url_for('orders.order_history'))
        try:
            cur.callproc('cancel_order', [order_id])
            _consume_stored_results(cur)
            conn.commit()
            flash(f'Order #{order_id} has been cancelled.', 'info')
        except Exception as e:
            conn.rollback()
            flash(f'Cancellation failed: {str(e)}', 'error')

    return redirect(url_for('orders.order_detail', order_id=order_id))
