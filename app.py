from flask import Flask, render_template, session,url_for,redirect,flash,request
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os
from werkzeug.utils import secure_filename

app=Flask(__name__)
UPLOAD_FOLDER='static/images'
app.config['UPLOAD_FOLDER']=UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.secret_key = 'ecommerce_secret_key_123'

app.config['SQLALCHEMY_DATABASE_URI']='sqlite:///shop.dp'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS']=False
db=SQLAlchemy(app)

class Product(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    name=db.Column(db.String(100),nullable=False)
    price=db.Column(db.Integer,nullable=False)
    description=db.Column(db.Text,nullable=True)
    image_url= db.Column(db.String(200),nullable=True)
    category = db.Column(db.String(50), nullable=False, default="Components")

class Order(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    items_summary = db.Column(db.Text, nullable=False)
    total_price = db.Column(db.Integer, nullable=False) 
    status= db.Column(db.String(20), default="Pending")
    date_ordered = db.Column(db.DateTime, default=datetime.utcnow)

@app.route('/')
def home():
    selected_category = request.args.get('category','').strip()
    search_query=request.args.get('search','').strip()
    if selected_category:
        
        products = Product.query.filter_by(category=selected_category).all()
    else:
       
        products = Product.query.all()

    categories = ["Pre-Builts", "Laptops", "Keyboards", "Mice", "Audio", "Components"]

    cart= session.get('cart')
    if cart is None:
        cart={}

    cart_count=0
    if isinstance(cart, dict):
        cart_count = sum(cart.values())

    products_from_db = Product.query.all()
    
    if search_query:
        products = Product.query.filter( Product.name.ilike(f"%{search_query}%")).all()
    elif selected_category:
        products = Product.query.filter_by(category=selected_category).all()                         
    else:
          products = Product.query.all()
    
    return render_template('index.html', products=products, cart_count=cart_count,search_query=search_query,categories=categories,selected_category=selected_category)

@app.route('/admin/login', methods=['GET','POST'])
def admin_login():
    if request.method=='POST':
        username=request.form.get('username')
        password=request.form.get('password')

        if username == 'admin' and password == 'admin123':
            session['is_admin']=True
            return redirect('/admin')
        else:
            return "<h3>Username or password error!!</h3>" \
            "<a href='/admin/login'>try again</a>"
    return render_template('admin_login.html')

@app.route('/admin')
def admin_dashboard():
    if not session.get('is_admin'):
        return redirect('/admin/login')

    product_count=Product.query.count()
    order_count=Order.query.count()
    all_products=Product.query.all()

    return render_template('admin.html', product_count=product_count,order_count=order_count,products=all_products)

@app.route('/admin/add-product', methods=['POST'])
def add_product():
    if not session.get('is_admin'): return redirect('/admin/login')
    
    name = request.form.get('name')
    price = int(request.form.get('price'))
    description = request.form.get('description')
    category = request.form.get('category','').strip()
    
   
    file = request.files.get('image_file')
    
    if file and file.filename != '':
       
        filename = secure_filename(file.filename)
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        image_url = f"images/{filename}"  
    else:
        image_url = "images/default.jpg" 
        
    
    new_product = Product(name=name, price=price,category=category, description=description, image_url=image_url)
    db.session.add(new_product)
    db.session.commit()
    
    return redirect('/admin')

@app.route('/admin/edit_product/<int:product_id>',methods=['GET','POST'])
def edit_product(product_id):
    if not session.get('is_admin'): return redirect('/admin/login')

    product= Product.query.get(product_id)
    if request.method == 'POST':
        product.name =request.form.get('name')
        product.price=int(request.form.get('price'))
        product.description=request.form.get('descrition')
        product.category = request.form.get('category')
        file = request.files.get('image_file')
        if file and file.filename != '':
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            product.image_url = f"images/{filename}"
        db.session.commit()
        return redirect('/admin')
 
    return render_template('edit_product.html', product=product)

@app.route('/admin/delete-product/<int:product_id>')
def delete_product(product_id):
    if not session.get('is_admin'): return redirect('/admin/login')
    
    product = Product.query.get(product_id)
    if product:
        db.session.delete(product)
        db.session.commit()
        
    return redirect('/admin')

@app.route('/product/<int:product_id>')
def product_detail(product_id):

    product = Product.query.get_or_404(product_id)
    
    return render_template('detail.html', product=product)

@app.route('/add_to_cart/<int:product_id>')
def add_to_cart(product_id):
    if 'cart' not in session:
        session['cart'] = {}

    cart = session['cart']
    p_id = str(product_id)
    if p_id in cart:
        cart[p_id] += 1
    else:
        cart[p_id] = 1

    session['cart'] = cart

    flash("u alredy add 1 item")

    return redirect(url_for('home'))

@app.route('/admin/order/done/<int:order_id>')
def complete_order(order_id):
   
    order = Order.query.get(order_id)
    if order:
       order.status= "Done"
       db.session.commit()
    return redirect('/orders') 

@app.route('/admin/order/delete/<int:order_id>')
def delete_order(order_id):
   
    order = Order.query.get(order_id)
    if order:
        db.session.delete(order)   
        db.session.commit()       
    return redirect('/orders')  

@app.route('/cart')
def view_cart():
    if 'cart' not in session or not session['cart']:
        return redirect(url_for('home'))
        
    
    cart_items = []
    total_price = 0

    for p_id, quantity in session['cart'].items():
        product =Product.query.get(int(p_id))
        if product:
            item_total = product.price* quantity
            total_price += item_total
            cart_items.append({
                    'id': product.id,
                    'name' : product.name,
                     'price' : product.price,
                     'quantity' : quantity,
                     'total' : item_total
            })
    return render_template('cart.html', items=cart_items, grand_total=total_price)

@app.route('/increase_cart/<int:product_id>')
def increase_cart(product_id):
    if 'cart' in session:
        cart = session['cart']
        p_id = str(product_id)
        if p_id in cart:
            cart[p_id] += 1
            session['cart'] = cart
    return redirect(url_for('view_cart'))


@app.route('/decrease_cart/<int:product_id>')
def decrease_cart(product_id):
    if 'cart' in session:
        cart = session['cart']
        p_id = str(product_id)
        if p_id in cart:
            cart[p_id] -= 1
           
            if cart[p_id] <= 0:
                cart.pop(p_id)
            session['cart'] = cart
    return redirect(url_for('view_cart'))


@app.route('/remove_from_cart/<int:product_id>')
def remove_from_cart(product_id):
    if 'cart' in session:
        cart = session['cart']
        p_id = str(product_id)
        cart.pop(p_id, None) 
        session['cart'] = cart
    return redirect(url_for('view_cart'))

@app.route('/checkout',methods=['POST'])
def checkout():
    if 'cart' not in session or not session['cart']:
        return " <h1> your cart is empty! </h1> <a herf='/'>go shopping</a>"
    
    grand_total = 0
    summary_list=[]

    for p_id,quantity in session['cart'].items():
        product=Product.query.get(int(p_id))
        if product:
            grand_total += product.price*quantity
            summary_list.append(f"{product.name} (x{quantity})")

    items_summary = ",".join(summary_list)

    new_order = Order(items_summary=items_summary , total_price=grand_total)
    db.session.add(new_order)
    db.session.commit()

    session.pop('cart', None)

    return f"<h1>🎉 Order Placed Successfully!</h1><p>Total Paid: {grand_total} MMK</p><a href='/'>Back to Shop</a>"

@app.route('/orders')
def view_order():

    all_orders = Order.query.order_by(Order.date_ordered.desc()).all()
    return render_template('orders.html',orders=all_orders)



if __name__ == "__main__":
      
    with app.app_context():

          db.create_all()
    
   
          if not Product.query.first(): 
            p1 = Product(name="Mechanical Keyboard", price=45000, description="RGB lighting", category="Keyboards",image_url="images/p1.jfif")
            p2 = Product(name="Gaming Mouse", price=25000, description="High precision", category="Keyboards",image_url="images/p1.jfif")
            p3 = Product(name="Wireless Headset", price=60000, description="Noise cancelling wireless headset.",category="Keyboards", image_url="images/p1.jfif")
            db.session.add_all([p1, p2,p3])
            db.session.commit()
            print("🌟 done!")
          else:
            print("✅ already have")


app.run(debug=True)