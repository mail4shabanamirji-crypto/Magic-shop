from flask import Flask, render_template, request, redirect, session, flash, g
from database import get_db, init_db
from werkzeug.security import generate_password_hash, check_password_hash
import random

app = Flask(__name__)
app.secret_key = "secret123"

# ================= DB CLOSE =================
@app.teardown_appcontext
def close_db(exception):
    db = g.pop('db', None)
    if db is not None:
        db.close()

# ================= INIT DB =================
with app.app_context():
    init_db()
# ================= HOME =================


@app.route('/')
def home():

    db = get_db()

    # GET FILTER VALUES
    category = request.args.get('category', '').strip().lower()
    artist = request.args.get('artist', '').strip().lower()
    search = request.args.get('search', '').strip().lower()

    # BASE QUERY
    query = "SELECT * FROM products WHERE 1=1"
    params = []

    # ARTIST FILTER
    if artist:
        query += " AND LOWER(artist)=?"
        params.append(artist)

    # CATEGORY FILTER
    if category:
        query += " AND LOWER(category)=?"
        params.append(category)

    # SEARCH FILTER
    if search:
        query += """
            AND (
                LOWER(name) LIKE ?
                OR LOWER(artist) LIKE ?
                OR LOWER(category) LIKE ?
            )
        """

        search_term = f"%{search}%"
        params.extend([search_term, search_term, search_term])

    # FETCH PRODUCTS
    products = db.execute(query, params).fetchall()
    products = list(products)

    # SHUFFLE ONLY WHEN NO FILTER
    if not category and not artist and not search:
        random.shuffle(products)

    # RENDER
    return render_template(
        "index.html",
        products=products
    )

# ================= REGISTER =================
@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        db = get_db()

        name = request.form['name']
        email = request.form['email']

        password = request.form['password']
        confirm_password = request.form['confirm_password']

        if password != confirm_password:
            flash("Passwords do not match!")
            return redirect('/register')

        hashed_password = generate_password_hash(password)

        try:

            db.execute(
                "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                (name, email, hashed_password)
            )

            db.commit()

            flash("Account created successfully!")

            return redirect('/login')

        except Exception as e:

            flash("Error: " + str(e))

            return redirect('/register')

    return render_template('register.html')
# ================= LOGIN =================
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        db = get_db()

        email = request.form['email']
        password = request.form['password']

        user = db.execute(
            "SELECT * FROM users WHERE email=?",
            (email,)
        ).fetchone()

        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['name']
            return redirect('/')

        flash("Invalid credentials")

    return render_template('login.html')

# ================= LOGOUT =================
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

# ================= PRODUCT PAGE =================
@app.route('/product/<int:product_id>')
def product(product_id):

    db = get_db()

    product = db.execute(
        "SELECT * FROM products WHERE id=?",
        (product_id,)
    ).fetchone()

    if not product:
        return "Product not found"

    # RECOMMENDED PRODUCTS

    recommended = db.execute(
        "SELECT * FROM products WHERE id != ? LIMIT 4",
        (product_id,)
    ).fetchall()

    return render_template(
        'product.html',
        product=product,
        recommended=recommended
    )
# ================= CART =================
@app.route('/cart')
def cart():
    cart_items = session.get('cart', [])

    subtotal = sum(i['price'] * i['quantity'] for i in cart_items)
    delivery = 50 if cart_items else 0
    total = subtotal + delivery

    return render_template(
        'cart.html',
        cart_items=cart_items,
        subtotal=subtotal,
        delivery=delivery,
        total=total
    )

# ================= ADD TO CART =================
@app.route('/add_to_cart/<int:id>', methods=['POST'])
def add_to_cart(id):
    db = get_db()

    product = db.execute(
        "SELECT * FROM products WHERE id=?",
        (id,)
    ).fetchone()

    if not product:
        return redirect('/')

    cart = session.get('cart', [])

    for item in cart:
        if item['id'] == id:
            item['quantity'] += 1
            break
    else:
        cart.append({
            'id': id,
            'name': product['name'],
            'price': product['price'],
            'image': product['image'],
            'quantity': 1
        })

    session['cart'] = cart
    flash("Added to cart!")

    return redirect('/cart')

# ================= CHECKOUT =================
@app.route('/checkout')
def checkout():

    if 'user_id' not in session:
        flash("Please login first!")
        return redirect('/login')

    cart_items = session.get('cart', [])

    if not cart_items:
        return redirect('/')

    subtotal = sum(i['price'] * i['quantity'] for i in cart_items)

    delivery = 50

    total = subtotal + delivery

    return render_template(
        'checkout.html',
        cart_items=cart_items,
        subtotal=subtotal,
        delivery=delivery,
        total=total
    )
# ================= ADMIN ADD PRODUCT =================
@app.route('/admin/add_product', methods=['GET', 'POST'])
def add_product():

    db = get_db()

    if request.method == 'POST':

        db.execute("""
            INSERT INTO products
            (name, artist, category, price, image, description, stock)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            request.form['name'],
            request.form['artist'],
            request.form['category'].strip().lower(),
            request.form['price'],
            request.form['image'],
            request.form['description'],
            request.form['stock']
        ))

        db.commit()

        flash("Product added successfully!")

        return redirect('/admin/add_product')

    products = db.execute(
        "SELECT * FROM products"
    ).fetchall()

    return render_template(
        'add_product.html',
        products=products
    )

# ================= EDIT PRODUCT =================
@app.route('/edit_product/<int:id>', methods=['GET', 'POST'])
def edit_product(id):

    db = get_db()

    product = db.execute(
        "SELECT * FROM products WHERE id=?",
        (id,)
    ).fetchone()

    if not product:
        return "Product not found"

    if request.method == 'POST':

        db.execute("""
            UPDATE products
            SET
                name=?,
                artist=?,
                category=?,
                price=?,
                image=?,
                description=?,
                stock=?
            WHERE id=?
        """, (
            request.form['name'],
            request.form['artist'],
            request.form['category'].strip().lower(),
            request.form['price'],
            request.form['image'],
            request.form['description'],
            request.form['stock'],
            id
        ))

        db.commit()

        flash("Product updated successfully!")

        return redirect('/admin/add_product')

    return render_template(
        'edit_product.html',
        product=product
    )

# ================= INCREASE QUANTITY =================
@app.route('/increase/<int:id>')
def increase(id):

    for item in session.get('cart', []):

        if item['id'] == id:
            item['quantity'] += 1

    session.modified = True

    return redirect('/cart')


# ================= DECREASE QUANTITY =================
@app.route('/decrease/<int:id>')
def decrease(id):

    for item in session.get('cart', []):

        if item['id'] == id and item['quantity'] > 1:
            item['quantity'] -= 1

    session.modified = True

    return redirect('/cart')


# ================= REMOVE ITEM =================
@app.route('/remove/<int:id>')
def remove(id):

    session['cart'] = [
        item for item in session.get('cart', [])
        if item['id'] != id
    ]

    return redirect('/cart')


# ================= PLACE ORDER =================
@app.route('/place_order', methods=['POST'])
def place_order():

    if 'user_id' not in session:
        return redirect('/login')

    db = get_db()

    cart_items = session.get('cart', [])

    if not cart_items:
        return redirect('/')

    total = sum(
        item['price'] * item['quantity']
        for item in cart_items
    )

    cursor = db.execute("""
        INSERT INTO orders (user_id, address, total, status)
        VALUES (?, ?, ?, ?)
    """, (
        session['user_id'],
        request.form['address'],
        total,
        "Pending"
    ))

    order_id = cursor.lastrowid

    for item in cart_items:

        db.execute("""
            INSERT INTO order_items
            (order_id, name, price, quantity, image)
            VALUES (?, ?, ?, ?, ?)
        """, (
            order_id,
            item['name'],
            item['price'],
            item['quantity'],
            item['image']
        ))

    db.commit()

    session['cart'] = []

    flash("Order placed successfully!")

    return redirect('/orders')


# ================= ORDERS PAGE =================
@app.route('/orders')
def orders_page():

    if 'user_id' not in session:
        return redirect('/login')

    db = get_db()

    orders = db.execute(
        "SELECT * FROM orders WHERE user_id=?",
        (session['user_id'],)
    ).fetchall()

    full_orders = []

    for order in orders:

        items = db.execute(
            "SELECT * FROM order_items WHERE order_id=?",
            (order['id'],)
        ).fetchall()

        full_orders.append({
            'id': order['id'],
            'address': order['address'],
            'total': order['total'],
            'status': order['status'],
            'order_items': items
        })

    return render_template(
        'orders.html',
        orders=full_orders
    )


# ================= DELETE PRODUCT =================
@app.route('/delete_product/<int:product_id>', methods=['POST'])
def delete_product(product_id):

    db = get_db()

    db.execute(
        "DELETE FROM products WHERE id=?",
        (product_id,)
    )

    db.commit()

    flash("Product deleted successfully!")

    return redirect('/admin/add_product')


# ================= FORGOT PASSWORD =================
@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():

    if request.method == 'POST':

        email = request.form.get('email')
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')

        if new_password != confirm_password:
            flash("Passwords do not match!")
            return redirect('/forgot_password')

        db = get_db()

        user = db.execute(
            "SELECT * FROM users WHERE email=?",
            (email,)
        ).fetchone()

        if not user:
            flash("Email not found!")
            return redirect('/forgot_password')

        hashed_password = generate_password_hash(new_password)

        db.execute(
            "UPDATE users SET password=? WHERE email=?",
            (hashed_password, email)
        )

        db.commit()

        flash("Password updated successfully!")

        return redirect('/login')

    return render_template('forgot_password.html')

# ================= CANCEL ORDER =================

@app.route('/cancel_order/<int:order_id>', methods=['POST'])
def cancel_order(order_id):

    if 'user_id' not in session:
        return redirect('/login')

    db = get_db()

    db.execute(
        "DELETE FROM order_items WHERE order_id=?",
        (order_id,)
    )

    db.execute(
        "DELETE FROM orders WHERE id=? AND user_id=?",
        (order_id, session['user_id'])
    )

    db.commit()

    flash("Order cancelled successfully!")

    return redirect('/orders')


# ================= CANCEL SINGLE PRODUCT =================

@app.route('/cancel_item/<int:item_id>', methods=['POST'])
def cancel_item(item_id):

    if 'user_id' not in session:
        return redirect('/login')

    db = get_db()

    db.execute(
        "DELETE FROM order_items WHERE id=?",
        (item_id,)
    )

    db.commit()

    flash("Product cancelled successfully!")

    return redirect('/orders')
# ================= RUN =================
if __name__ == '__main__':
    app.run(debug=True)