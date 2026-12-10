"""routes/payments.py - Payment processing via stored procedure."""
import uuid
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from db.connection import get_connection
from utils.decorators import login_required

payments_bp = Blueprint('payments', __name__)

PAYMENT_METHODS = ['UPI', 'CREDIT_CARD', 'DEBIT_CARD', 'NET_BANKING', 'WALLET', 'COD']


def _consume_stored_results(cur):
    try:
        for r in cur.stored_results():
            r.fetchall()
    except Exception:
        pass


@payments_bp.route('/payment/<int:order_id>', methods=['GET'])
@login_required
def payment_form(order_id):
    customer_id = session['user_id']

    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            SELECT o.order_id, o.total_amount, o.status, o.shipping_address
              FROM orders o
             WHERE o.order_id = %s AND o.customer_id = %s
        """, (order_id, customer_id))
        order = cur.fetchone()

        if not order:
            flash('Order not found.', 'error')
            return redirect(url_for('orders.order_history'))

        if order[2] in ('CONFIRMED', 'SHIPPED', 'DELIVERED'):
            flash('This order has already been paid.', 'info')
            return redirect(url_for('orders.order_detail', order_id=order_id))

        if order[2] == 'CANCELLED':
            flash('This order has been cancelled.', 'error')
            return redirect(url_for('orders.order_history'))

    return render_template('payment.html', order=order, methods=PAYMENT_METHODS)


@payments_bp.route('/payment/<int:order_id>', methods=['POST'])
@login_required
def process_payment(order_id):
    customer_id = session['user_id']
    method      = request.form.get('method', '')

    if method not in PAYMENT_METHODS:
        flash('Invalid payment method.', 'error')
        return redirect(url_for('payments.payment_form', order_id=order_id))

    txn_id = f"TXN{uuid.uuid4().hex[:12].upper()}"

    with get_connection() as conn:
        cur = conn.cursor()

        cur.execute("SELECT customer_id FROM orders WHERE order_id = %s", (order_id,))
        row = cur.fetchone()
        if not row or row[0] != customer_id:
            flash('Order not found.', 'error')
            return redirect(url_for('orders.order_history'))

        try:
            cur.callproc('process_payment', [order_id, method, txn_id])
            _consume_stored_results(cur)
            conn.commit()
            flash(f'Payment successful! Transaction ID: {txn_id}', 'success')
            return redirect(url_for('orders.order_detail', order_id=order_id))
        except Exception as e:
            conn.rollback()
            flash(f'Payment failed: {str(e)}', 'error')
            return redirect(url_for('payments.payment_form', order_id=order_id))
