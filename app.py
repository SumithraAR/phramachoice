from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import mysql.connector
from functools import wraps
import hashlib
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'pharmachoice_secret_key_2024'

# ─── DB CONFIG ────────────────────────────────────────────────────────────────
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',        
    'database': 'pharmachoice',
}

def get_db():
    return mysql.connector.connect(**DB_CONFIG)

def hash_pw(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

# ─── AUTH DECORATORS ──────────────────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'admin':
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

# ─── AUTH ROUTES ──────────────────────────────────────────────────────────────
@app.route('/')
def index():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = hash_pw(request.form['password'])
        db = get_db(); cur = db.cursor(dictionary=True)
        cur.execute("SELECT * FROM users WHERE email=%s AND password=%s", (email, password))
        user = cur.fetchone()
        db.close()
        if user:
            session['user_id'] = user['id']
            session['name'] = user['name']
            session['role'] = user['role']
            session['cart'] = []
            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('customer_drugs'))
        flash('Invalid email or password', 'error')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        phone = request.form['phone']
        gender = request.form['gender']
        age = request.form['age']
        pincode = request.form['pincode']
        address = request.form['address']
        password = hash_pw(request.form['password'])
        db = get_db(); cur = db.cursor()
        try:
            cur.execute("""INSERT INTO users (name,email,phone,gender,age,pincode,address,password,role)
                           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,'customer')""",
                        (name, email, phone, gender, age, pincode, address, password))
            db.commit()
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        except mysql.connector.IntegrityError:
            flash('Email already registered.', 'error')
        finally:
            db.close()
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# ─── ADMIN ROUTES ─────────────────────────────────────────────────────────────
@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    db = get_db(); cur = db.cursor(dictionary=True)
    cur.execute("SELECT d.*, c.name as category_name FROM drugs d JOIN categories c ON d.category_id=c.id WHERE d.stock < 10")
    low_stock = cur.fetchall()
    db.close()
    return render_template('admin/dashboard.html', low_stock=low_stock)

@app.route('/admin/categories', methods=['GET', 'POST'])
@admin_required
def admin_categories():
    db = get_db(); cur = db.cursor(dictionary=True)
    if request.method == 'POST':
        name = request.form['name']
        cur.execute("INSERT INTO categories (name) VALUES (%s)", (name,))
        db.commit()
        flash('Category added successfully!', 'success')
    cur.execute("SELECT * FROM categories ORDER BY name")
    categories = cur.fetchall()
    db.close()
    return render_template('admin/categories.html', categories=categories)

@app.route('/admin/categories/delete/<int:cid>')
@admin_required
def delete_category(cid):
    db = get_db(); cur = db.cursor()
    cur.execute("DELETE FROM categories WHERE id=%s", (cid,))
    db.commit(); db.close()
    flash('Category deleted.', 'success')
    return redirect(url_for('admin_categories'))

@app.route('/admin/drugs', methods=['GET'])
@admin_required
def admin_drugs():
    db = get_db(); cur = db.cursor(dictionary=True)
    category_filter = request.args.get('category', '')
    drug_filter = request.args.get('drug', '')
    order_filter = request.args.get('order', 'name')
    query = """SELECT d.*, c.name as category_name,
               ROUND(d.price - (d.price * d.discount/100), 2) as discounted_price
               FROM drugs d JOIN categories c ON d.category_id=c.id WHERE 1=1"""
    params = []
    if category_filter:
        query += " AND c.name=%s"; params.append(category_filter)
    if drug_filter:
        query += " AND d.name LIKE %s"; params.append(f'%{drug_filter}%')
    allowed_orders = {'name': 'd.name', 'price': 'd.price', 'stock': 'd.stock'}
    query += f" ORDER BY {allowed_orders.get(order_filter, 'd.name')}"
    cur.execute(query, params)
    drugs = cur.fetchall()
    cur.execute("SELECT * FROM categories ORDER BY name")
    categories = cur.fetchall()
    db.close()
    return render_template('admin/drugs.html', drugs=drugs, categories=categories,
                           category_filter=category_filter, drug_filter=drug_filter, order_filter=order_filter)

@app.route('/admin/drugs/add', methods=['GET', 'POST'])
@admin_required
def add_drug():
    db = get_db(); cur = db.cursor(dictionary=True)
    if request.method == 'POST':
        name = request.form['name']
        category_id = request.form['category_id']
        price = float(request.form['price'])
        discount = float(request.form['discount'])
        stock = int(request.form['stock'])
        cur2 = db.cursor()
        cur2.execute("""INSERT INTO drugs (name, category_id, price, discount, stock, updated_at)
                        VALUES (%s,%s,%s,%s,%s,%s)""",
                     (name, category_id, price, discount, stock, datetime.now()))
        db.commit(); db.close()
        flash('Drug and stock added successfully!', 'success')
        return redirect(url_for('admin_drugs'))
    cur.execute("SELECT * FROM categories ORDER BY name")
    categories = cur.fetchall()
    db.close()
    return render_template('admin/add_drug.html', categories=categories)

@app.route('/admin/drugs/edit/<int:did>', methods=['GET', 'POST'])
@admin_required
def edit_drug(did):
    db = get_db(); cur = db.cursor(dictionary=True)
    if request.method == 'POST':
        name = request.form['name']
        category_id = request.form['category_id']
        price = float(request.form['price'])
        discount = float(request.form['discount'])
        stock = int(request.form['stock'])
        cur2 = db.cursor()
        cur2.execute("""UPDATE drugs SET name=%s, category_id=%s, price=%s, discount=%s,
                        stock=%s, updated_at=%s WHERE id=%s""",
                     (name, category_id, price, discount, stock, datetime.now(), did))
        db.commit(); db.close()
        flash('Drug updated successfully!', 'success')
        return redirect(url_for('admin_drugs'))
    cur.execute("SELECT * FROM drugs WHERE id=%s", (did,))
    drug = cur.fetchone()
    cur.execute("SELECT * FROM categories ORDER BY name")
    categories = cur.fetchall()
    db.close()
    return render_template('admin/add_drug.html', drug=drug, categories=categories)

@app.route('/admin/drugs/delete/<int:did>')
@admin_required
def delete_drug(did):
    db = get_db(); cur = db.cursor()
    cur.execute("DELETE FROM drugs WHERE id=%s", (did,))
    db.commit(); db.close()
    flash('Drug deleted.', 'success')
    return redirect(url_for('admin_drugs'))

@app.route('/admin/orders')
@admin_required
def admin_orders():
    db = get_db()
    cur = db.cursor(dictionary=True)
    cur.execute("""SELECT o.id, o.status, o.created_at, u.name as customer_name,
                   u.phone, u.address, u.pincode
                   FROM orders o JOIN users u ON o.user_id=u.id ORDER BY o.created_at DESC""")
    orders = cur.fetchall()
    cur2 = db.cursor(dictionary=True)
    for order in orders:
        cur2.execute("""SELECT oi.quantity, oi.price, d.name as drug_name
                        FROM order_items oi JOIN drugs d ON oi.drug_id=d.id
                        WHERE oi.order_id=%s""", (order['id'],))
        order['drugs'] = cur2.fetchall()
        order['total'] = sum(i['price'] * i['quantity'] for i in order['drugs'])
    db.close()
    return render_template('admin/orders.html', orders=orders)

@app.route('/admin/orders/update/<int:oid>', methods=['POST'])
@admin_required
def update_order_status(oid):
    status = request.form['status']
    db = get_db(); cur = db.cursor()
    cur.execute("UPDATE orders SET status=%s WHERE id=%s", (status, oid))
    db.commit(); db.close()
    flash('Order status updated.', 'success')
    return redirect(url_for('admin_orders'))

# ─── CUSTOMER ROUTES ──────────────────────────────────────────────────────────
@app.route('/customer/drugs')
@login_required
def customer_drugs():
    db = get_db(); cur = db.cursor(dictionary=True)
    category_filter = request.args.get('category', '')
    drug_filter = request.args.get('drug', '')
    query = """SELECT d.*, c.name as category_name,
               ROUND(d.price - (d.price * d.discount/100), 2) as discounted_price
               FROM drugs d JOIN categories c ON d.category_id=c.id WHERE d.stock > 0"""
    params = []
    if category_filter:
        query += " AND c.name=%s"; params.append(category_filter)
    if drug_filter:
        query += " AND d.name LIKE %s"; params.append(f'%{drug_filter}%')
    cur.execute(query, params)
    drugs = cur.fetchall()
    cur.execute("SELECT * FROM categories ORDER BY name")
    categories = cur.fetchall()
    db.close()
    return render_template('customer/drugs.html', drugs=drugs, categories=categories,
                           category_filter=category_filter, drug_filter=drug_filter)

@app.route('/customer/cart')
@login_required
def customer_cart():
    cart = session.get('cart', [])
    grand_total = sum(item['subtotal'] for item in cart)
    return render_template('customer/cart.html', cart=cart, grand_total=grand_total)

@app.route('/customer/cart/add', methods=['POST'])
@login_required
def add_to_cart():
    drug_id = int(request.form['drug_id'])
    qty = int(request.form['quantity'])
    db = get_db(); cur = db.cursor(dictionary=True)
    cur.execute("""SELECT d.*, c.name as category_name,
                   ROUND(d.price - (d.price * d.discount/100), 2) as discounted_price
                   FROM drugs d JOIN categories c ON d.category_id=c.id WHERE d.id=%s""", (drug_id,))
    drug = cur.fetchone()
    db.close()
    if not drug:
        flash('Drug not found.', 'error')
        return redirect(url_for('customer_drugs'))
    cart = session.get('cart', [])
    for item in cart:
        if item['drug_id'] == drug_id:
            item['quantity'] += qty
            item['subtotal'] = round(item['quantity'] * float(drug['discounted_price']), 2)
            session['cart'] = cart
            flash('Cart updated!', 'success')
            return redirect(url_for('customer_drugs'))
    cart.append({
        'drug_id': drug_id,
        'name': drug['name'],
        'price': float(drug['discounted_price']),
        'quantity': qty,
        'subtotal': round(qty * float(drug['discounted_price']), 2)
    })
    session['cart'] = cart
    flash('Added to cart!', 'success')
    return redirect(url_for('customer_drugs'))

@app.route('/customer/cart/update', methods=['POST'])
@login_required
def update_cart():
    drug_id = int(request.form['drug_id'])
    action = request.form['action']
    cart = session.get('cart', [])
    for item in cart:
        if item['drug_id'] == drug_id:
            if action == 'increase':
                item['quantity'] += 1
            elif action == 'decrease' and item['quantity'] > 1:
                item['quantity'] -= 1
            item['subtotal'] = round(item['quantity'] * item['price'], 2)
            break
    session['cart'] = cart
    return redirect(url_for('customer_cart'))

@app.route('/customer/cart/remove/<int:drug_id>')
@login_required
def remove_from_cart(drug_id):
    cart = session.get('cart', [])
    cart = [i for i in cart if i['drug_id'] != drug_id]
    session['cart'] = cart
    flash('Item removed.', 'success')
    return redirect(url_for('customer_cart'))

@app.route('/customer/cart/confirm', methods=['POST'])
@login_required
def confirm_order():
    cart = session.get('cart', [])
    if not cart:
        flash('Cart is empty!', 'error')
        return redirect(url_for('customer_cart'))
    db = get_db(); cur = db.cursor()
    cur.execute("INSERT INTO orders (user_id, status, created_at) VALUES (%s, 'Order Placed', %s)",
                (session['user_id'], datetime.now()))
    order_id = cur.lastrowid
    for item in cart:
        cur.execute("INSERT INTO order_items (order_id, drug_id, quantity, price) VALUES (%s,%s,%s,%s)",
                    (order_id, item['drug_id'], item['quantity'], item['price']))
        cur.execute("UPDATE drugs SET stock = stock - %s WHERE id=%s",
                    (item['quantity'], item['drug_id']))
    db.commit(); db.close()
    session['cart'] = []
    flash('Order placed successfully!', 'success')
    return redirect(url_for('customer_orders'))

@app.route('/customer/orders')
@login_required
def customer_orders():
    db = get_db()
    cur = db.cursor(dictionary=True)
    cur.execute("SELECT * FROM orders WHERE user_id=%s ORDER BY created_at DESC", (session['user_id'],))
    orders = cur.fetchall()
    cur2 = db.cursor(dictionary=True)
    for order in orders:
        cur2.execute("""SELECT oi.quantity, oi.price, d.name as drug_name
                        FROM order_items oi JOIN drugs d ON oi.drug_id=d.id
                        WHERE oi.order_id=%s""", (order['id'],))
        order['drugs'] = cur2.fetchall()
        order['total'] = sum(i['price'] * i['quantity'] for i in order['drugs'])
    db.close()
    return render_template('customer/orders.html', orders=orders)

@app.route('/customer/address')
@login_required
def customer_address():
    db = get_db(); cur = db.cursor(dictionary=True)
    cur.execute("SELECT * FROM users WHERE id=%s", (session['user_id'],))
    user = cur.fetchone()
    db.close()
    return render_template('customer/address.html', user=user)

if __name__ == '__main__':
    app.run(debug=True)
