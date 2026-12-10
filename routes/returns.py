"""routes/returns.py - Return request submission and listing."""
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from db.connection import get_connection
from utils.decorators import login_required

returns_bp = Blueprint('returns', __name__)


def _consume_stored_results(cur):
    try:
        for r in cur.stored_results():
            r.fetchall()
    except Exception:
        pass


@returns_bp.route('/returns')
@login_required
def list_returns():
    customer_id = session['user_id']

    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            SELECT rr.return_id, rr.order_id, p.name AS product_name,
                   rr.reason, rr.request_date, rr.status, rr.approved_date
              FROM return_request rr
              JOIN order_item oi ON rr.order_item_id = oi.order_item_id
              JOIN product    p  ON oi.product_id     = p.product_id
              JOIN orders     o  ON rr.order_id        = o.order_id
             WHERE o.customer_id = %s
             ORDER BY rr.request_date DESC
        """, (customer_id,))
        returns = cur.fetchall()

    return render_template('returns/list.html', returns=returns)


@returns_bp.route('/returns/request', methods=['POST'])
@login_required
def request_return():
    customer_id   = session['user_id']
    order_id      = request.form.get('order_id', type=int)
    order_item_id = request.form.get('order_item_id', type=int)
    reason        = request.form.get('reason', '').strip()

    if not reason:
        flash('Please provide a reason for the return.', 'error')
        return redirect(url_for('orders.order_detail', order_id=order_id))

    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT customer_id FROM orders WHERE order_id = %s", (order_id,))
        row = cur.fetchone()
        if not row or row[0] != customer_id:
            flash('Order not found.', 'error')
            return redirect(url_for('orders.order_history'))

        try:
            cur.callproc('request_return', [order_id, order_item_id, reason])
            _consume_stored_results(cur)
            conn.commit()
            flash('Return request submitted successfully.', 'success')
        except Exception as e:
            conn.rollback()
            msg = str(e)
            if 'eligible' in msg.lower() or 'DELIVERED' in msg or 'Returns can' in msg:
                flash('Returns can only be requested for delivered orders.', 'error')
            else:
                flash(f'Return request failed: {msg}', 'error')

    return redirect(url_for('orders.order_detail', order_id=order_id))
