import sqlite3
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from functools import wraps
from datetime import date
# メール関連のライブラリは不要になったので削除

app = Flask(__name__)
app.secret_key = 'your_secret_key'

# (get_db_connection から customer master 関連のコードまでは変更なし)
# ... (省略) ...
def get_db_connection():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    return conn

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('logged_in'):
            flash('このページにアクセスするにはログインが必要です', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        conn.close()
        if user and user['password'] == password:
            session['logged_in'] = True
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect(url_for('index'))
        else:
            flash('ユーザー名またはパスワードが正しくありません', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('ログアウトしました', 'info')
    return redirect(url_for('login'))

@app.route('/')
@login_required
def index():
    return redirect(url_for('new_order'))

@app.route('/products')
@login_required
def list_products():
    conn = get_db_connection()
    products = conn.execute("SELECT p.*, s.supplier_name FROM products p LEFT JOIN suppliers s ON p.supplier_id = s.id ORDER BY p.product_code").fetchall()
    conn.close()
    return render_template('products.html', products=products)

@app.route('/products/add', methods=['GET', 'POST'])
@login_required
def add_product():
    conn = get_db_connection()
    if request.method == 'POST':
        stock_threshold = request.form.get('stock_threshold') or None
        reorder_amount = request.form.get('reorder_amount') or None
        supplier_id = request.form.get('supplier_id') or None
        conn.execute("INSERT INTO products (product_code, product_name, price, stock, stock_threshold, reorder_amount, supplier_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
                     (request.form['product_code'], request.form['product_name'], request.form['price'], request.form['stock'], stock_threshold, reorder_amount, supplier_id))
        conn.commit()
        conn.close()
        flash('商品が追加されました', 'success')
        return redirect(url_for('list_products'))
    suppliers = conn.execute('SELECT * FROM suppliers ORDER BY supplier_name').fetchall()
    conn.close()
    return render_template('product_form.html', product=None, suppliers=suppliers)

@app.route('/products/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_product(id):
    conn = get_db_connection()
    if request.method == 'POST':
        stock_threshold = request.form.get('stock_threshold') or None
        reorder_amount = request.form.get('reorder_amount') or None
        supplier_id = request.form.get('supplier_id') or None
        conn.execute("UPDATE products SET product_code = ?, product_name = ?, price = ?, stock = ?, stock_threshold = ?, reorder_amount = ?, supplier_id = ? WHERE id = ?",
                     (request.form['product_code'], request.form['product_name'], request.form['price'], request.form['stock'], stock_threshold, reorder_amount, supplier_id, id))
        conn.commit()
        conn.close()
        flash('商品情報が更新されました', 'success')
        return redirect(url_for('list_products'))
    product = conn.execute('SELECT * FROM products WHERE id = ?', (id,)).fetchone()
    suppliers = conn.execute('SELECT * FROM suppliers ORDER BY supplier_name').fetchall()
    conn.close()
    return render_template('product_form.html', product=product, suppliers=suppliers)

@app.route('/products/delete/<int:id>', methods=['POST'])
@login_required
def delete_product(id):
    conn = get_db_connection()
    conn.execute('DELETE FROM products WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    flash('商品が削除されました', 'success')
    return redirect(url_for('list_products'))

@app.route('/customers')
@login_required
def list_customers():
    conn = get_db_connection()
    customers = conn.execute('SELECT * FROM customers ORDER BY customer_code').fetchall()
    conn.close()
    return render_template('customers.html', customers=customers)

@app.route('/customers/add', methods=['GET', 'POST'])
@login_required
def add_customer():
    if request.method == 'POST':
        customer_code = request.form['customer_code']
        customer_name = request.form['customer_name']
        conn = get_db_connection()
        conn.execute('INSERT INTO customers (customer_code, customer_name) VALUES (?, ?)',
                     (customer_code, customer_name))
        conn.commit()
        conn.close()
        flash('取引先が追加されました', 'success')
        return redirect(url_for('list_customers'))
    return render_template('customer_form.html', customer=None)

@app.route('/customers/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_customer(id):
    conn = get_db_connection()
    customer = conn.execute('SELECT * FROM customers WHERE id = ?', (id,)).fetchone()
    if request.method == 'POST':
        customer_code = request.form['customer_code']
        customer_name = request.form['customer_name']
        conn.execute('UPDATE customers SET customer_code = ?, customer_name = ? WHERE id = ?',
                     (customer_code, customer_name, id))
        conn.commit()
        conn.close()
        flash('取引先情報が更新されました', 'success')
        return redirect(url_for('list_customers'))
    conn.close()
    return render_template('customer_form.html', customer=customer)

@app.route('/customers/delete/<int:id>', methods=['POST'])
@login_required
def delete_customer(id):
    conn = get_db_connection()
    conn.execute('DELETE FROM customers WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    flash('取引先が削除されました', 'success')
    return redirect(url_for('list_customers'))


@app.route('/order/new', methods=['GET', 'POST'])
@login_required
def new_order():
    conn = get_db_connection()
    if request.method == 'POST':
        customer_id = request.form.get('customer_code')
        product_ids = request.form.getlist('product_ids')
        quantities = request.form.getlist('quantities')

        if not customer_id or not product_ids:
            flash('取引先または商品が指定されていません。', 'warning')
            return redirect(url_for('new_order'))

        try:
            for i in range(len(product_ids)):
                product_id = product_ids[i]
                quantity = int(quantities[i])
                product = conn.execute('SELECT * FROM products WHERE id = ?', (product_id,)).fetchone()
                if product['stock'] < quantity:
                    raise ValueError(f"在庫不足です: {product['product_name']} (在庫: {product['stock']})")

            today = date.today().strftime("%Y-%m-%d")
            cursor = conn.cursor()
            cursor.execute('INSERT INTO orders (order_date, customer_id) VALUES (?, ?)', (today, customer_id))
            order_id = cursor.lastrowid

            for i in range(len(product_ids)):
                product_id = product_ids[i]
                quantity = int(quantities[i])
                conn.execute('INSERT INTO order_details (order_id, product_id, quantity) VALUES (?, ?, ?)',
                             (order_id, product_id, quantity))
                conn.execute('UPDATE products SET stock = stock - ? WHERE id = ?', (quantity, product_id))

            conn.commit()
            flash('受注を登録しました。', 'success')

            # --- ▼▼▼ 自動発注ロジックを更新 ▼▼▼ ---
            log_reorder_request(product_ids)

            return redirect(url_for('order_history'))
        except Exception as e:
            conn.rollback()
            flash(f'エラーが発生しました: {e}', 'danger')
        finally:
            conn.close()
        return redirect(url_for('new_order'))

    customers = conn.execute('SELECT * FROM customers ORDER BY customer_code').fetchall()
    conn.close()
    return render_template('order_form.html', customers=customers)

@app.route('/api/product/<string:code>')
@login_required
def get_product_by_code(code):
    conn = get_db_connection()
    product = conn.execute('SELECT * FROM products WHERE product_code = ?', (code,)).fetchone()
    conn.close()
    if product:
        return jsonify({'id': product['id'], 'name': product['product_name'], 'price': product['price'], 'stock': product['stock']})
    else:
        return jsonify({'error': 'Product not found'}), 404

@app.route('/orders')
@login_required
def order_history():
    conn = get_db_connection()
    query = "SELECT o.id as order_id, o.order_date, c.customer_name, p.product_name, od.quantity, p.price FROM orders o JOIN customers c ON o.customer_id = c.id JOIN order_details od ON o.id = od.order_id JOIN products p ON od.product_id = p.id ORDER BY o.id DESC"
    details = conn.execute(query).fetchall()
    conn.close()
    orders = {}
    for detail in details:
        order_id = detail['order_id']
        if order_id not in orders:
            orders[order_id] = {'order_date': detail['order_date'], 'customer_name': detail['customer_name'], 'details_list': [], 'total_amount': 0}
        orders[order_id]['details_list'].append(detail)
        orders[order_id]['total_amount'] += detail['price'] * detail['quantity']
    return render_template('order_history.html', orders=orders)


# --- ▼▼▼ メール送信関数を削除し、発注記録関数と発注リスト表示関数を新規追加 ▼▼▼ ---
def log_reorder_request(product_ids):
    conn = get_db_connection()
    today = date.today().strftime("%Y-%m-%d")
    for product_id in product_ids:
        product = conn.execute('SELECT * FROM products WHERE id = ?', (product_id,)).fetchone()
        
        # 既に同じ商品で「対応待ち」の発注があれば、何もしない
        existing_reorder = conn.execute("SELECT id FROM reorders WHERE product_id = ? AND status = '対応待ち'", (product_id,)).fetchone()
        if existing_reorder:
            continue

        if product and product['stock_threshold'] is not None and product['reorder_amount'] is not None and product['supplier_id'] is not None:
            if product['stock'] <= product['stock_threshold']:
                conn.execute("""
                    INSERT INTO reorders (reorder_date, product_id, supplier_id, quantity, status)
                    VALUES (?, ?, ?, ?, ?)
                """, (today, product_id, product['supplier_id'], product['reorder_amount'], '対応待ち'))
                conn.commit()
                
                product_info = conn.execute('SELECT product_name FROM products WHERE id = ?', (product_id,)).fetchone()
                flash(f"{product_info['product_name']}の在庫が閾値を下回ったため、発注リストに追加しました。", 'warning')
    conn.close()

@app.route('/reorders')
@login_required
def list_reorders():
    conn = get_db_connection()
    reorders = conn.execute("""
        SELECT r.*, p.product_code, p.product_name, s.supplier_name
        FROM reorders r
        JOIN products p ON r.product_id = p.id
        JOIN suppliers s ON r.supplier_id = s.id
        WHERE r.status = '対応待ち'
        ORDER BY r.id DESC
    """).fetchall()
    conn.close()
    return render_template('reorders.html', reorders=reorders)

# --- ▲▲▲ ここまで追加 ▲▲▲ ---

if __name__ == '__main__':
    app.run(debug=True)