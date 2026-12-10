"""routes/admin.py - Admin dashboard, product/inventory/order/report management."""
from datetime import datetime, timedelta
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from db.connection import get_connection
from utils.decorators import admin_required

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


def _consume_stored_results(cur):
    try:
        for r in cur.stored_results():
            r.fetchall()
    except Exception:
        pass


def _constraint_type_short(mysql_type):
    return {
        "PRIMARY KEY": "P",
        "FOREIGN KEY": "R",
        "UNIQUE": "U",
        "CHECK": "C",
    }.get(mysql_type, mysql_type[:1] if mysql_type else "?")


def _load_mysql_explorer_data(cur, live_counts=True):
    cur.execute("""
        SELECT TABLE_NAME, TABLE_ROWS, UPDATE_TIME, CREATE_TIME
          FROM information_schema.TABLES
         WHERE TABLE_SCHEMA = DATABASE() AND TABLE_TYPE = 'BASE TABLE'
         ORDER BY TABLE_NAME
    """)
    tables_raw = cur.fetchall()
    tables = []
    for row in tables_raw:
        tname = row[0]
        live = 0
        if live_counts:
            try:
                cur.execute(f"SELECT COUNT(*) FROM `{tname}`")
                live = cur.fetchone()[0]
            except Exception:
                live = 0
        tables.append((tname, row[1], row[2], "VALID", row[3], row[2], live))

    cur.execute("""
        SELECT TABLE_NAME, COLUMN_NAME, DATA_TYPE,
               CHARACTER_MAXIMUM_LENGTH, NUMERIC_PRECISION, NUMERIC_SCALE,
               IS_NULLABLE, COLUMN_DEFAULT, ORDINAL_POSITION
          FROM information_schema.COLUMNS
         WHERE TABLE_SCHEMA = DATABASE()
         ORDER BY TABLE_NAME, ORDINAL_POSITION
    """)
    cols_raw = cur.fetchall()
    columns = {}
    for c in cols_raw:
        nullable = "Y" if (c[6] or "").upper() == "YES" else "N"
        col = (c[0], c[1], c[2], c[3], c[4], c[5], nullable, c[7], c[8])
        columns.setdefault(c[0], []).append(col)

    cur.execute("""
        SELECT tc.TABLE_NAME, tc.CONSTRAINT_NAME, tc.CONSTRAINT_TYPE,
               kcu.COLUMN_NAME, NULL, NULL, 'ENABLED'
          FROM information_schema.TABLE_CONSTRAINTS tc
          JOIN information_schema.KEY_COLUMN_USAGE kcu
            ON tc.CONSTRAINT_SCHEMA = kcu.CONSTRAINT_SCHEMA
           AND tc.CONSTRAINT_NAME = kcu.CONSTRAINT_NAME
           AND tc.TABLE_NAME = kcu.TABLE_NAME
         WHERE tc.TABLE_SCHEMA = DATABASE()
         ORDER BY tc.TABLE_NAME, tc.CONSTRAINT_TYPE, tc.CONSTRAINT_NAME, kcu.ORDINAL_POSITION
    """)
    cons_raw = cur.fetchall()
    constraints = {}
    for c in cons_raw:
        ct = _constraint_type_short(c[2])
        row = (c[0], c[1], ct, c[3], c[4], c[5], c[6])
        constraints.setdefault(c[0], []).append(row)

    plsql_objects = []

    cur.execute("""
        SELECT ROUTINE_NAME, ROUTINE_TYPE, 'VALID', CREATED, LAST_ALTERED
          FROM information_schema.ROUTINES
         WHERE ROUTINE_SCHEMA = DATABASE()
         ORDER BY ROUTINE_TYPE, ROUTINE_NAME
    """)
    for r in cur.fetchall():
        plsql_objects.append((r[0], r[1], r[2], r[3], r[4]))

    cur.execute("""
        SELECT TRIGGER_NAME, 'TRIGGER', 'VALID', CREATED, NULL
          FROM information_schema.TRIGGERS
         WHERE TRIGGER_SCHEMA = DATABASE()
         ORDER BY TRIGGER_NAME
    """)
    for r in cur.fetchall():
        plsql_objects.append((r[0], r[1], r[2], r[3], r[4]))

    plsql_objects.sort(key=lambda x: (x[1], x[0]))

    cur.execute("""
        SELECT CONCAT(TABLE_NAME, '.', 'AUTO_INCREMENT') AS seq_name,
               1 AS min_v, NULL AS max_v, 1 AS inc_v, AUTO_INCREMENT AS last_v, '—' AS cache_v
          FROM information_schema.TABLES
         WHERE TABLE_SCHEMA = DATABASE() AND AUTO_INCREMENT IS NOT NULL
         ORDER BY TABLE_NAME
    """)
    sequences = cur.fetchall()

    cur.execute("SELECT VERSION()")
    db_version = cur.fetchone()[0]
    cur.execute("SELECT DATABASE()")
    db_name = cur.fetchone()[0] or ""
    cur.execute("SELECT USER()")
    schema_user = cur.fetchone()[0] or ""

    return {
        "tables": tables,
        "columns": columns,
        "constraints": constraints,
        "plsql_objects": plsql_objects,
        "sequences": sequences,
        "db_version": db_version,
        "db_name": db_name,
        "schema_user": schema_user,
    }


@admin_bp.route('/')
@admin_bp.route('/dashboard')
@admin_required
def dashboard():
    with get_connection() as conn:
        cur = conn.cursor()

        cur.execute("SELECT COUNT(*) FROM customer")
        total_customers = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM orders WHERE status NOT IN ('CANCELLED')")
        total_orders = cur.fetchone()[0]

        cur.execute("SELECT IFNULL(SUM(total_amount),0) FROM orders WHERE status NOT IN ('CANCELLED')")
        total_revenue = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM product")
        total_products = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM inventory WHERE quantity_in_stock <= reorder_level")
        low_stock_count = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM return_request WHERE status = 'PENDING'")
        pending_returns = cur.fetchone()[0]

        cur.execute("""
            SELECT o.order_id, c.full_name, o.order_date, o.status, o.total_amount
              FROM orders o
              JOIN customer c ON o.customer_id = c.customer_id
             ORDER BY o.order_date DESC
             LIMIT 8
        """)
        recent_orders = cur.fetchall()

    stats = dict(
        total_customers=total_customers,
        total_orders=total_orders,
        total_revenue=total_revenue,
        total_products=total_products,
        low_stock_count=low_stock_count,
        pending_returns=pending_returns
    )
    return render_template('admin/dashboard.html', stats=stats, recent_orders=recent_orders)


@admin_bp.route('/products', methods=['GET'])
@admin_required
def manage_products():
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            SELECT p.product_id, p.name, p.price, c.name AS category,
                   s.name AS supplier, i.quantity_in_stock, p.description
              FROM product p
              JOIN category  c ON p.category_id = c.category_id
              JOIN supplier  s ON p.supplier_id  = s.supplier_id
              JOIN inventory i ON p.product_id   = i.product_id
             ORDER BY p.product_id DESC
        """)
        products = cur.fetchall()
        cur.execute("SELECT category_id, name FROM category ORDER BY name")
        categories = cur.fetchall()
        cur.execute("SELECT supplier_id, name FROM supplier ORDER BY name")
        suppliers = cur.fetchall()

    return render_template('admin/products.html',
                           products=products, categories=categories, suppliers=suppliers)


@admin_bp.route('/products/add', methods=['POST'])
@admin_required
def add_product():
    name          = request.form.get('name', '').strip()
    description   = request.form.get('description', '').strip()
    price         = request.form.get('price', type=float)
    category_id   = request.form.get('category_id', type=int)
    supplier_id   = request.form.get('supplier_id', type=int)
    image_url     = request.form.get('image_url', '').strip()
    initial_stock = request.form.get('initial_stock', 0, type=int)
    reorder_level = request.form.get('reorder_level', 10, type=int)

    if not all([name, price, category_id, supplier_id]):
        flash('Name, price, category and supplier are required.', 'error')
        return redirect(url_for('admin.manage_products'))

    with get_connection() as conn:
        cur = conn.cursor()
        try:
            args = [name, description, price, category_id, supplier_id,
                    image_url, initial_stock, reorder_level, 0]
            result = cur.callproc('inv_add_product', args)
            _consume_stored_results(cur)
            conn.commit()
            flash(f'Product added (ID: {int(result[8])}).', 'success')
        except Exception as e:
            conn.rollback()
            flash(f'Failed to add product: {str(e)}', 'error')

    return redirect(url_for('admin.manage_products'))


@admin_bp.route('/products/edit/<int:product_id>', methods=['POST'])
@admin_required
def edit_product(product_id):
    name        = request.form.get('name', '').strip()
    price       = request.form.get('price', type=float)
    description = request.form.get('description', '').strip()

    with get_connection() as conn:
        cur = conn.cursor()
        try:
            cur.callproc('inv_update_product', [product_id, name, price, description])
            _consume_stored_results(cur)
            conn.commit()
            flash('Product updated.', 'success')
        except Exception as e:
            conn.rollback()
            flash(f'Update failed: {str(e)}', 'error')

    return redirect(url_for('admin.manage_products'))


@admin_bp.route('/inventory')
@admin_required
def manage_inventory():
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            SELECT p.product_id, p.name, i.quantity_in_stock, i.reorder_level,
                   i.last_updated, c.name AS category,
                   CASE WHEN i.quantity_in_stock <= i.reorder_level THEN 'LOW' ELSE 'OK' END AS stock_status
              FROM inventory i
              JOIN product  p ON i.product_id  = p.product_id
              JOIN category c ON p.category_id = c.category_id
             ORDER BY i.quantity_in_stock ASC
        """)
        inventory = cur.fetchall()

        cur.execute("""
            SELECT p.product_id, p.name AS product_name, i.quantity_in_stock, i.reorder_level,
                   (i.reorder_level - i.quantity_in_stock) AS units_needed,
                   c.name AS category_name, s.name AS supplier_name,
                   s.email AS supplier_email, s.phone AS supplier_phone
              FROM inventory i
              JOIN product  p ON i.product_id   = p.product_id
              JOIN category c ON p.category_id  = c.category_id
              JOIN supplier s ON p.supplier_id  = s.supplier_id
             WHERE i.quantity_in_stock <= %s
             ORDER BY i.quantity_in_stock ASC
        """, (20,))
        low_stock = cur.fetchall()

    return render_template('admin/inventory.html', inventory=inventory, low_stock=low_stock)


@admin_bp.route('/inventory/update', methods=['POST'])
@admin_required
def update_stock():
    product_id = request.form.get('product_id', type=int)
    new_qty    = request.form.get('new_qty', type=int)

    with get_connection() as conn:
        cur = conn.cursor()
        try:
            cur.callproc('update_stock', [product_id, new_qty])
            _consume_stored_results(cur)
            conn.commit()
            flash('Stock updated.', 'success')
        except Exception as e:
            conn.rollback()
            flash(f'Update failed: {str(e)}', 'error')

    return redirect(url_for('admin.manage_inventory'))


@admin_bp.route('/orders')
@admin_required
def manage_orders():
    status_filter = request.args.get('status', '')

    with get_connection() as conn:
        cur = conn.cursor()
        query = """
            SELECT o.order_id, c.full_name, o.order_date, o.status,
                   o.total_amount, o.shipping_address,
                   IFNULL(p.method,'—') AS pay_method,
                   IFNULL(s.tracking_number,'—') AS tracking
              FROM orders o
              JOIN customer c ON o.customer_id = c.customer_id
              LEFT JOIN payment  p ON o.order_id = p.order_id
              LEFT JOIN shipment s ON o.order_id = s.order_id
        """
        params = []
        if status_filter:
            query += " WHERE o.status = %s"
            params.append(status_filter)
        query += " ORDER BY o.order_date DESC"
        cur.execute(query, params)
        orders = cur.fetchall()

    statuses = ['PENDING','CONFIRMED','PROCESSING','SHIPPED','DELIVERED','CANCELLED','RETURNED']
    return render_template('admin/orders.html', orders=orders,
                           statuses=statuses, status_filter=status_filter)


@admin_bp.route('/orders/ship/<int:order_id>', methods=['POST'])
@admin_required
def ship_order(order_id):
    tracking   = request.form.get('tracking_number', '').strip()
    carrier    = request.form.get('carrier', '').strip()
    est_days   = request.form.get('est_days', 5, type=int)
    est_delivery = datetime.now() + timedelta(days=est_days)

    with get_connection() as conn:
        cur = conn.cursor()
        try:
            cur.callproc('update_shipment', [order_id, tracking, carrier, est_delivery])
            _consume_stored_results(cur)
            conn.commit()
            flash(f'Order #{order_id} marked as shipped.', 'success')
        except Exception as e:
            conn.rollback()
            flash(f'Shipment update failed: {str(e)}', 'error')

    return redirect(url_for('admin.manage_orders'))


@admin_bp.route('/orders/deliver/<int:order_id>', methods=['POST'])
@admin_required
def mark_delivered(order_id):
    with get_connection() as conn:
        cur = conn.cursor()
        try:
            cur.execute("UPDATE orders SET status='DELIVERED' WHERE order_id=%s", (order_id,))
            cur.execute("UPDATE shipment SET status='DELIVERED' WHERE order_id=%s", (order_id,))
            conn.commit()
            flash(f'Order #{order_id} marked as delivered.', 'success')
        except Exception as e:
            conn.rollback()
            flash(f'Failed: {str(e)}', 'error')

    return redirect(url_for('admin.manage_orders'))


@admin_bp.route('/returns')
@admin_required
def manage_returns():
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            SELECT rr.return_id, c.full_name, rr.order_id,
                   p.name AS product_name, rr.reason, rr.request_date, rr.status
              FROM return_request rr
              JOIN order_item oi ON rr.order_item_id = oi.order_item_id
              JOIN product    p  ON oi.product_id     = p.product_id
              JOIN orders     o  ON rr.order_id        = o.order_id
              JOIN customer   c  ON o.customer_id      = c.customer_id
             ORDER BY rr.request_date DESC
        """)
        returns = cur.fetchall()
    return render_template('admin/returns.html', returns=returns)


@admin_bp.route('/returns/<int:return_id>/approve', methods=['POST'])
@admin_required
def approve_return(return_id):
    with get_connection() as conn:
        cur = conn.cursor()
        try:
            cur.execute("""
                UPDATE return_request
                   SET status='APPROVED', approved_date=NOW()
                 WHERE return_id=%s
            """, (return_id,))
            conn.commit()
            flash('Return approved. Inventory restored automatically.', 'success')
        except Exception as e:
            conn.rollback()
            flash(f'Approval failed: {str(e)}', 'error')
    return redirect(url_for('admin.manage_returns'))


@admin_bp.route('/returns/<int:return_id>/reject', methods=['POST'])
@admin_required
def reject_return(return_id):
    with get_connection() as conn:
        cur = conn.cursor()
        try:
            cur.execute("UPDATE return_request SET status='REJECTED' WHERE return_id=%s", (return_id,))
            conn.commit()
            flash('Return rejected.', 'info')
        except Exception as e:
            conn.rollback()
            flash(f'Failed: {str(e)}', 'error')
    return redirect(url_for('admin.manage_returns'))


@admin_bp.route('/reports', methods=['GET', 'POST'])
@admin_required
def reports():
    sales_data  = []
    low_stock   = []
    from_date   = request.form.get('from_date', (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d'))
    to_date     = request.form.get('to_date', datetime.now().strftime('%Y-%m-%d'))

    with get_connection() as conn:
        cur = conn.cursor()

        try:
            f_dt = datetime.strptime(from_date, '%Y-%m-%d').date()
            t_dt = datetime.strptime(to_date, '%Y-%m-%d').date()
            cur.execute("""
                SELECT c.name AS category,
                       COUNT(DISTINCT o.order_id) AS total_orders,
                       SUM(oi.quantity) AS total_units_sold,
                       SUM(oi.subtotal) AS total_revenue,
                       ROUND(AVG(oi.unit_price), 2) AS avg_unit_price
                  FROM order_item oi
                  JOIN product  p ON oi.product_id  = p.product_id
                  JOIN category c ON p.category_id  = c.category_id
                  JOIN orders   o ON oi.order_id    = o.order_id
                 WHERE DATE(o.order_date) BETWEEN %s AND %s
                   AND o.status NOT IN ('CANCELLED')
                 GROUP BY c.name
                 ORDER BY total_revenue DESC
            """, (f_dt, t_dt))
            sales_data = cur.fetchall()
        except Exception:
            pass

        cur.execute("""
            SELECT p.product_id, p.name AS product_name, i.quantity_in_stock, i.reorder_level,
                   (i.reorder_level - i.quantity_in_stock) AS units_needed,
                   c.name AS category_name, s.name AS supplier_name,
                   s.email AS supplier_email, s.phone AS supplier_phone
              FROM inventory i
              JOIN product  p ON i.product_id   = p.product_id
              JOIN category c ON p.category_id  = c.category_id
              JOIN supplier s ON p.supplier_id  = s.supplier_id
             WHERE i.quantity_in_stock <= %s
             ORDER BY i.quantity_in_stock ASC
        """, (10,))
        low_stock = cur.fetchall()

    return render_template('admin/reports.html',
                           sales_data=sales_data, low_stock=low_stock,
                           from_date=from_date, to_date=to_date)


@admin_bp.route('/db-explorer')
@admin_required
def db_explorer():
    with get_connection() as conn:
        cur = conn.cursor()
        meta = _load_mysql_explorer_data(cur)

    return render_template(
        'admin/db_explorer.html',
        tables=meta["tables"],
        columns=meta["columns"],
        constraints=meta["constraints"],
        plsql_objects=meta["plsql_objects"],
        sequences=meta["sequences"],
        db_version=meta["db_version"],
        db_name=meta["db_name"],
        schema_user=meta["schema_user"],
        selected_table=None,
        table_rows=None,
        table_col_names=None,
    )


@admin_bp.route('/db-explorer/<string:table_name>')
@admin_required
def db_explorer_table(table_name):
    tkey = table_name.lower()

    with get_connection() as conn:
        cur = conn.cursor()

        cur.execute("""
            SELECT COUNT(*) FROM information_schema.TABLES
             WHERE TABLE_SCHEMA = DATABASE() AND LOWER(TABLE_NAME) = %s
        """, (tkey,))
        if cur.fetchone()[0] == 0:
            flash(f'Table {table_name} not found.', 'error')
            return redirect(url_for('admin.db_explorer'))

        cur.execute("""
            SELECT TABLE_NAME FROM information_schema.TABLES
             WHERE TABLE_SCHEMA = DATABASE() AND LOWER(TABLE_NAME) = %s
             LIMIT 1
        """, (tkey,))
        canonical = cur.fetchone()[0]

        cur.execute("""
            SELECT COLUMN_NAME FROM information_schema.COLUMNS
             WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = %s
             ORDER BY ORDINAL_POSITION
        """, (canonical,))
        table_col_names = [r[0] for r in cur.fetchall()]

        cur.execute(f"SELECT * FROM `{canonical}` LIMIT 200")
        table_rows = cur.fetchall()

        meta = _load_mysql_explorer_data(cur)

    return render_template(
        'admin/db_explorer.html',
        tables=meta["tables"],
        columns=meta["columns"],
        constraints=meta["constraints"],
        plsql_objects=meta["plsql_objects"],
        sequences=meta["sequences"],
        db_version=meta["db_version"],
        db_name=meta["db_name"],
        schema_user=meta["schema_user"],
        selected_table=canonical,
        table_rows=table_rows,
        table_col_names=table_col_names,
    )
