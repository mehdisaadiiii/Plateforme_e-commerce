import os
from flask import Flask, render_template, redirect, url_for, flash, request, session, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import FlaskForm
from forms import RegistrationForm, LoginForm
from wtforms import StringField, PasswordField, SubmitField, FileField
from wtforms.validators import DataRequired, Email, EqualTo
from flask_migrate import Migrate
from werkzeug.utils import secure_filename
from flask_wtf.csrf import CSRFProtect
from flask_login import current_user
from datetime import datetime
from sqlalchemy import and_
from sqlalchemy import or_
import requests
from forms import PaymentForm
from flask import jsonify
from sqlalchemy.exc import SQLAlchemyError
import stripe

# ----------- Initialisation de l'application Flask -----------

app = Flask(__name__)

# Configuration de la clé secrète et de la base de données
app.config['SECRET_KEY'] = 'b2363a234a4f3242fe719b04c5636c42'
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:Azerty123@localhost/ecommerce_db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'static/images'

# Activer la protection CSRF
csrf = CSRFProtect(app)

# Initialisation de SQLAlchemy avec Flask
db = SQLAlchemy(app)
migrate = Migrate(app, db)

# ----------- BDD CLASS -----------

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    profile_picture = db.Column(db.String(255), nullable=True)
    first_name = db.Column(db.String(100), nullable=True)
    last_name = db.Column(db.String(100), nullable=True)
    address = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<User {self.username}>"

class Product(db.Model):
    __tablename__ = 'products'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=True)
    price = db.Column(db.Float, nullable=False)
    stock = db.Column(db.Integer, nullable=False)
    category = db.Column(db.String(100), nullable=True)
    image_url = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    reviews = db.relationship('Review', backref='product', lazy=True)

    def __repr__(self):
        return f"<Product {self.name}>"

class Review(db.Model):
    __tablename__ = 'reviews'
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref='user_reviews', lazy=True)

    def __repr__(self):
        return f"<Review {self.rating} stars for product {self.product_id}>"

class Order(db.Model):
    __tablename__ = 'orders'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    total_amount = db.Column(db.Numeric(10, 2), nullable=False)
    status = db.Column(db.Enum('pending', 'processing', 'shipped', 'delivered', 'cancelled', name="order_status_enum"), default='pending')
    payment_status = db.Column(db.Enum('pending', 'payée', name="payment_status_enum"), default='pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relation vers User
    user = db.relationship('User', backref='orders', lazy=True)

    # Relation vers OrderItems
    items = db.relationship('OrderItem', backref='order', lazy=True)

    # Relation vers Shipments
    shipment = db.relationship('Shipment', backref='order', uselist=False, lazy=True)  # 1-to-1 relation with Shipment

    def __repr__(self):
        return f"<Order {self.id} - Status: {self.status}>"

class OrderItem(db.Model):
    __tablename__ = 'order_items'

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Numeric(10, 2), nullable=False)

    # Relation vers Product
    product = db.relationship('Product', backref='order_items', lazy=True)

    def __repr__(self):
        return f"<OrderItem {self.id} - Product: {self.product_id}, Quantity: {self.quantity}>"

class Shipment(db.Model):
    __tablename__ = 'shipments'

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    shipment_status = db.Column(db.Enum('preparing', 'shipped', 'in_transit', 'delivered', name="shipment_status_enum"), default='preparing')
    tracking_number = db.Column(db.String(100), nullable=True)
    shipping_address = db.Column(db.String(255), nullable=False)
    shipping_date = db.Column(db.DateTime, nullable=True)
    delivery_date = db.Column(db.DateTime, nullable=True)

    def __repr__(self):
        return f"<Shipment {self.id} - Status: {self.shipment_status}>"

class Employee(db.Model):
    __tablename__ = 'employees'  # Nom de la table dans MySQL
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    profile_picture = db.Column(db.String(200), nullable=True)  # Optionnel pour la photo de profil

    def __repr__(self):
        return f"<Employee {self.username}>"


# ----------- FORMULAIRES -----------




# Formulaire de connexion
class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Mot de passe', validators=[DataRequired()])
    submit = SubmitField('Se connecter')

# Formulaire d'enregistrement
class RegisterForm(FlaskForm):
    username = StringField('Nom d\'utilisateur', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Mot de passe', validators=[DataRequired()])
    confirm_password = PasswordField('Confirmer mot de passe', validators=[DataRequired(), EqualTo('password')])
    profile_picture = FileField('Photo de profil (facultatif)')
    submit = SubmitField('S\'enregistrer')

#Formulaire modification du profil
class ModifyProfileForm(FlaskForm):
    first_name = StringField('Prénom', validators=[DataRequired()])
    last_name = StringField('Nom de famille', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    address = StringField('Adresse')
    password = PasswordField('Nouveau mot de passe (laisser vide pour ne pas changer)')
    confirm_password = PasswordField('Confirmer mot de passe', validators=[EqualTo('password')])
    profile_picture = FileField('Photo de profil')
    submit = SubmitField('Enregistrer les modifications')





# ----------- PAGE D'ACCUEIL -----------



# Route de la page d'accueil (après connexion)
@app.route('/')
@app.route('/')
#page d'accueil du site
def home():
    if 'user_id' in session:
        return redirect(url_for('products'))  # Rediriger vers les produits si l'utilisateur est connecté
    return render_template('home.html')  # Afficher la page de bienvenue si l'utilisateur n'est pas connecté



# Route pour la page de login avec API de connexion 

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        # Vérification des utilisateurs normaux
        user = User.query.filter_by(email=form.email.data).first()
        if user and user.password == form.password.data:  # Comparaison du mot de passe
            session['user_id'] = user.id
            flash('Connecté avec succès!', 'success')
            return redirect(url_for('products'))  # Redirection pour les utilisateurs normaux
        
        # Vérification des employés
        employee = Employee.query.filter_by(email=form.email.data).first()
        if employee and employee.password == form.password.data:  # Comparaison du mot de passe
            session['employee_id'] = employee.id
            flash('Connexion employé réussie!', 'success')
            return redirect(url_for('employee_dashboard'))  # Redirection vers le tableau de bord employé

        # Si ni l'utilisateur ni l'employé n'est trouvé
        flash('Echec de la connexion. Vérifiez vos informations.', 'danger')
    
    return render_template('login.html', form=form)

# Route pour la page d'enregistrement

@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegistrationForm()
    if form.validate_on_submit():
        profile_picture_path = None
        if form.profile_picture.data:
            picture_file = secure_filename(form.profile_picture.data.filename)
            form.profile_picture.data.save(os.path.join(app.config['UPLOAD_FOLDER'], picture_file))
            profile_picture_path = os.path.join('images', picture_file)
        
        new_user = User(
            username=form.username.data,
            email=form.email.data,
            password=form.password.data,
            profile_picture=profile_picture_path
        )
        db.session.add(new_user)
        db.session.commit()
        flash('Compte créé avec succès!', 'success')
        return redirect(url_for('login'))
    return render_template('register.html', form=form)

# Route pour déconnecter un utilisateur

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('cart', None)
    flash('Vous êtes déconnecté.', 'info')
    return redirect(url_for('login'))




# ----------- EMPLOYÉ -----------


# ----------- TABLEAU DE BORD EMPLOYÉ -----------

@app.route('/employee/dashboard')
def employee_dashboard():
    if 'employee_id' not in session:
        flash('Accès non autorisé. Veuillez vous connecter en tant qu\'employé.', 'danger')
        return redirect(url_for('login'))
    
    # Récupérer les informations de l'employé connecté
    employee = Employee.query.get(session['employee_id'])

    # Calculer le nombre de commandes non livrées
    non_delivered_orders_count = Order.query.filter(and_(Order.status != 'delivered', Order.status != 'cancelled')).count()
    
    if not employee:
        flash('Erreur : Employé non trouvé.', 'danger')
        return redirect(url_for('login'))

    # Récupérer le nombre d'avis inappropriés
    inappropriate_keywords = ["mauvais", "bof", "pas ouf", "éclaté", "horrible", "nul", "décevant", "pas terrible", "nulle"]
    
    inappropriate_reviews_count = Review.query.filter(
        or_(
            Review.rating == 1,
            *[Review.comment.ilike(f"%{keyword}%") for keyword in inappropriate_keywords]
        )
    ).count()

    # Récupérer les produits dont le stock est inférieur à 10
    low_stock_products = Product.query.filter(Product.stock < 10).all()

    # Calculer le nombre total de produits
    total_products_count = Product.query.count()

    # Calculer le nombre total de clients
    total_clients_count = User.query.count()

    # Passer les variables au template
    return render_template('employee_dashboard.html', 
                           employee=employee, 
                           non_delivered_orders_count=non_delivered_orders_count,
                           inappropriate_reviews_count=inappropriate_reviews_count,
                           low_stock_products=low_stock_products,
                           total_products_count=total_products_count,  # Nombre total de produits
                           total_clients_count=total_clients_count)    # Nombre total de clients

#Affichage de la page profil du client avec API GET

@app.route('/employee/profile', methods=['GET'])
def employee_profile():
    if 'employee_id' not in session:
        return redirect(url_for('login'))  # Assurer que l'employé est connecté

    employee = Employee.query.get(session['employee_id'])
    if not employee:
        flash('Employé non trouvé.', 'danger')
        return redirect(url_for('login'))

    return render_template('employee_profile.html', employee=employee)




# ----------- GESTION DES PRODUITS -----------



#API pour obtenir la liste de tous les produits

@app.route('/api/employee/products', methods=['GET'])
def api_employee_get_products():
    if 'employee_id' not in session:
        return jsonify({'error': 'Unauthorized access'}), 401

    selected_category = request.args.get('category')

    if selected_category:
        products = Product.query.filter_by(category=selected_category).all()
    else:
        products = Product.query.all()

    product_list = []
    for product in products:
        product_data = {
            'id': product.id,
            'name': product.name,
            'description': product.description,
            'price': product.price,
            'stock': product.stock,
            'category': product.category,
            'image_url': product.image_url,
            'created_at': product.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'updated_at': product.updated_at.strftime('%Y-%m-%d %H:%M:%S')
        }
        product_list.append(product_data)

    return jsonify(product_list), 200

#Route pour affichage des produits (partie employé)

@app.route('/employee/products', methods=['GET'])
def employee_products_page():
    if 'employee_id' not in session:
        return redirect(url_for('login'))

    selected_category = request.args.get('category')
    categories = db.session.query(Product.category).distinct().all()
    categories = [category[0] for category in categories]

    if selected_category:
        products = Product.query.filter_by(category=selected_category).all()
    else:
        products = Product.query.all()

    employee = Employee.query.get(session['employee_id'])

    return render_template('employee_products.html', products=products, categories=categories, selected_category=selected_category, employee=employee)

#API POST pour ajouter un produit

@app.route('/api/employee/products', methods=['POST'])

def api_employee_add_product():
    if 'employee_id' not in session:
        return jsonify({'error': 'Unauthorized access'}), 401

    # Récupérer les données du formulaire (pas de JSON ici, mais multipart form-data)
    name = request.form.get('name')
    description = request.form.get('description')
    price = request.form.get('price')
    stock = request.form.get('stock')
    category = request.form.get('category')

    # Vérification des champs obligatoires
    if not name or not price or not stock:
        return jsonify({'error': 'Name, price, and stock are required fields'}), 400

    # Gérer l'image uploadée
    image_url = None
    if 'image' in request.files:
        image = request.files['image']
        if image and image.filename != '':
            # Sécuriser le nom du fichier
            image_filename = secure_filename(image.filename)
            image_path = os.path.join(app.config['UPLOAD_FOLDER'], image_filename)
            image.save(image_path)
            image_url = os.path.join('images', image_filename)  # Stocker le chemin relatif

    # Créer un nouveau produit
    new_product = Product(
        name=name,
        description=description,
        price=price,
        stock=stock,
        category=category,
        image_url=image_url  # Stocker le chemin de l'image dans la base de données
    )
    
    db.session.add(new_product)
    db.session.commit()

    return jsonify({'message': 'Product added successfully', 'product_id': new_product.id}), 201

#Route pour ajout de produits

@app.route('/employee/products/add', methods=['GET'])
def employee_add_product_page():
    if 'employee_id' not in session:
        return redirect(url_for('login'))

    employee = Employee.query.get(session['employee_id'])

    return render_template('employee_add_product.html', employee=employee)

#API PUT pour modifier un produit

@app.route('/api/employee/products/<int:product_id>', methods=['PUT'])
def api_employee_edit_product(product_id):
    if 'employee_id' not in session:
        return jsonify({'error': 'Unauthorized access'}), 401

    product = Product.query.get_or_404(product_id)
    data = request.get_json()  # Récupérer les données JSON

    # Mise à jour des champs si présents dans la requête
    product.name = data.get('name', product.name)
    product.description = data.get('description', product.description)
    product.price = data.get('price', product.price)
    product.stock = data.get('stock', product.stock)
    product.category = data.get('category', product.category)
    product.image_url = data.get('image_url', product.image_url)

    # Gérer les fichiers (si tu veux gérer les images de produit)
    if 'image_url' in request.files:
        image_file = request.files['image_url']
        if image_file:
            image_filename = secure_filename(image_file.filename)
            image_file.save(os.path.join(app.config['UPLOAD_FOLDER'], image_filename))
            product.image_url = os.path.join('images', image_filename)

    db.session.commit()

    return jsonify({'message': 'Product updated successfully'}), 200

#Route pour modification de produit

@app.route('/employee/products/edit/<int:product_id>', methods=['GET'])
def employee_edit_product_page(product_id):
    if 'employee_id' not in session:
        return redirect(url_for('login'))

    product = Product.query.get_or_404(product_id)
    employee = Employee.query.get(session['employee_id'])

    return render_template('employee_edit_product.html', product=product, employee=employee)

#API DELETE pour supprimer un produit

@app.route('/api/employee/products/<int:product_id>', methods=['DELETE'])
@csrf.exempt
def api_employee_delete_product(product_id):
    if 'employee_id' not in session:
        return jsonify({'error': 'Vous devez être connecté en tant qu\'employé pour supprimer un produit.'}), 401

    product = Product.query.get(product_id)
    if not product:
        return jsonify({'error': 'Produit non trouvé.'}), 404

    try:
        # Supprimer les avis associés au produit
        reviews = Review.query.filter_by(product_id=product_id).all()
        for review in reviews:
            db.session.delete(review)

        # Supprimer le produit
        db.session.delete(product)
        db.session.commit()

        return jsonify({'success': 'Produit supprimé avec succès.'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f"Erreur lors de la suppression du produit: {str(e)}"}), 500






# ----------- GESTION DES CLIENTS -----------




#API GET pour obtenir tous les clients

@app.route('/api/employee/clients', methods=['GET'])
def api_employee_get_clients():
    if 'employee_id' not in session:
        return jsonify({'error': 'Unauthorized access'}), 401

    # Récupérer tous les clients
    clients = User.query.all()

    # Formatage des données des clients
    client_list = []
    for client in clients:
        client_data = {
            'id': client.id,
            'first_name': client.first_name,
            'last_name': client.last_name,
            'username': client.username,
            'email': client.email,
            'created_at': client.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'profile_picture': client.profile_picture if client.profile_picture else 'default.jpg'
        }
        client_list.append(client_data)

    return jsonify(client_list), 200

#Route pour obtenir la liste des clients

@app.route('/employee/clients', methods=['GET'])
def employee_clients_page():
    if 'employee_id' not in session:
        return redirect(url_for('login'))

    # Récupérer tous les clients
    clients = User.query.all()

    employee = Employee.query.get(session['employee_id'])

    return render_template('employee_clients.html', clients=clients, employee=employee)

#API DELETE pour supprimer un client

@app.route('/api/employee/clients/<int:client_id>', methods=['DELETE'])
@csrf.exempt
def api_employee_delete_client(client_id):
    if 'employee_id' not in session:
        return jsonify({'error': 'Vous devez être connecté en tant qu\'employé pour supprimer un client.'}), 401

    client = User.query.get(client_id)
    if not client:
        return jsonify({'error': 'Client non trouvé.'}), 404

    try:
        # Suppression du client
        db.session.delete(client)
        db.session.commit()

        return jsonify({'success': 'Client supprimé avec succès.'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f"Erreur lors de la suppression du client: {str(e)}"}), 500

#Route pour afficher un client particulier

@app.route('/employee/clients/<int:client_id>', methods=['GET'])
@app.route('/employee/clients/<int:client_id>/orders/<int:order_id>', methods=['GET'])
def employee_view_client(client_id, order_id=None):
    if 'employee_id' not in session:
        return redirect(url_for('login'))

    client = User.query.get(client_id)
    if not client:
        flash('Client non trouvé.', 'danger')
        return redirect(url_for('employee_clients_page'))

    employee = Employee.query.get(session['employee_id'])

    # Calcul du mot de passe masqué (astérisques)
    masked_password = '*' * len(client.password)

    # Récupérer les commandes du client
    orders = Order.query.filter_by(user_id=client.id).all()

    # Si un order_id est fourni, afficher les détails de la commande
    order = None
    if order_id:
        order = Order.query.get_or_404(order_id)

    return render_template('employee_view_client.html', client=client, employee=employee, masked_password=masked_password, orders=orders, order=order)







# ----------- GESTION DES COMMANDES -----------





#API GET pour obtenir la liste de toutes les commandes

@app.route('/api/orders', methods=['GET'])
def get_all_orders():
    if 'employee_id' not in session:
        return jsonify({'error': 'Unauthorized access'}), 401

    orders = Order.query.all()

    order_list = []
    for order in orders:
        # Vérifier si la commande est terminée
        is_completed = (
            order.status == 'delivered' and
            order.payment_status == 'payée' and
            order.shipment and
            order.shipment.shipment_status == 'delivered'
        )

        order_data = {
            'id': order.id,
            'user_id': order.user_id,
            'username': order.user.username,
            'total_amount': str(order.total_amount),
            'status': order.status,
            'payment_status': order.payment_status,
            'shipment_status': order.shipment.shipment_status if order.shipment else 'No shipment info',
            'is_completed': is_completed  # Ajouter un indicateur de commande terminée
        }
        order_list.append(order_data)

    return jsonify(order_list), 200

#Route pour obtenir toutes les commandes

@app.route('/employee/orders', methods=['GET'])
def employee_orders():
    if 'employee_id' not in session:
        return redirect(url_for('login'))

    # Récupérer toutes les commandes
    orders = Order.query.all()

    return render_template('employee_orders.html', orders=orders)

#API PUT pour modifier une commande

@app.route('/api/employee/orders/<int:order_id>', methods=['PUT'])
def api_employee_edit_order(order_id):
    if 'employee_id' not in session:
        return jsonify({'error': 'Unauthorized access'}), 401

    order = Order.query.get_or_404(order_id)
    data = request.get_json()  # Récupérer les données JSON

    # Mise à jour des champs si présents dans la requête
    order.status = data.get('status', order.status)
    order.payment_status = data.get('payment_status', order.payment_status)
    
    # Mettre à jour l'expédition associée si elle existe
    if order.shipment:
        shipment_data = data.get('shipment', {})
        order.shipment.shipment_status = shipment_data.get('shipment_status', order.shipment.shipment_status)
        order.shipment.delivery_date = shipment_data.get('delivery_date', order.shipment.delivery_date)
        order.shipment.shipping_date = shipment_data.get('shipping_date', order.shipment.shipping_date)

        # Générer un numéro de suivi automatiquement si aucun n'existe
        if not order.shipment.tracking_number:
            order.shipment.tracking_number = f"TRACK-{order.id}-{int(datetime.utcnow().timestamp())}"

    db.session.commit()

    return jsonify({'message': 'Order updated successfully'}), 200

#Route pour la page de modification de la commande

@app.route('/employee/orders/edit/<int:order_id>', methods=['GET'])
def employee_edit_order_page(order_id):
    if 'employee_id' not in session:
        return redirect(url_for('login'))

    order = Order.query.get_or_404(order_id)
    employee = Employee.query.get(session['employee_id'])

    return render_template('employee_edit_order.html', order=order, employee=employee)







# ----------- GESTION DES AVIS -----------




#API pour récupérer les avis

@app.route('/api/employee/reviews', methods=['GET'])
def api_employee_get_reviews():
    if 'employee_id' not in session:
        return jsonify({'error': 'Unauthorized access'}), 401

    # Récupérer tous les avis
    reviews = Review.query.all()

    # Liste de mots clés pour détecter des avis inappropriés
    inappropriate_keywords = ["mauvais", "bof", "pas ouf", "éclaté", "horrible", "nul", "décevant", "pas terrible", "nulle"]

    # Formatage des avis pour l'affichage
    reviews_data = []
    inappropriate_reviews = []

    for review in reviews:
        # Vérification si l'utilisateur existe pour éviter l'erreur 'NoneType'
        if review.user:
            user_username = review.user.username
        else:
            user_username = "Utilisateur inconnu"

        review_data = {
            'id': review.id,
            'product_id': review.product_id,
            'product_name': review.product.name if review.product else "Produit inconnu",
            'user': user_username,
            'rating': review.rating,
            'comment': review.comment,
            'created_at': review.created_at.strftime('%Y-%m-%d %H:%M:%S'),
        }

        # Critères pour marquer un avis comme potentiellement inapproprié
        # Si un mot clé est trouvé dans le commentaire (insensible à la casse)
        if any(keyword in review.comment.lower() for keyword in inappropriate_keywords) or review.rating == 1:
            inappropriate_reviews.append(review_data)
        else:
            reviews_data.append(review_data)

    # Retourne directement les données JSON sans code de statut
    return {
        'all_reviews': reviews_data,
        'inappropriate_reviews': inappropriate_reviews
    }

#API pour supprimer un avis

@app.route('/api/employee/reviews/<int:review_id>', methods=['DELETE'])
@csrf.exempt  
def api_employee_delete_review(review_id):
    if 'employee_id' not in session:
        return jsonify({'error': 'Vous devez être connecté en tant qu\'employé pour supprimer un avis.'}), 401

    # Récupérer l'avis à supprimer
    review = Review.query.get(review_id)
    if not review:
        return jsonify({'error': 'Avis non trouvé.'}), 404

    try:
        # Supprimer l'avis de la base de données
        db.session.delete(review)
        db.session.commit()

        return jsonify({'success': 'Avis supprimé avec succès.'}), 200
    except Exception as e:
        # Rollback en cas d'erreur et renvoyer un message d'erreur explicite
        db.session.rollback()
        return jsonify({'error': f"Erreur lors de la suppression de l'avis: {str(e)}"}), 500

#route gestion des avis

@app.route('/employee/reviews')
def employee_reviews_page():
    if 'employee_id' not in session:
        flash('Accès non autorisé. Veuillez vous connecter en tant qu\'employé.', 'danger')
        return redirect(url_for('login'))
    
    # Appel à l'API interne pour obtenir les données sous forme de dictionnaire
    reviews_data = api_employee_get_reviews()

    all_reviews = reviews_data.get('all_reviews', [])
    inappropriate_reviews = reviews_data.get('inappropriate_reviews', [])

    return render_template('employee_reviews.html', 
                           all_reviews=all_reviews, 
                           inappropriate_reviews=inappropriate_reviews)


# ----------- PARTIE CLIENT -----------





# ----------- GESTION CLIENTS -----------




# API pour récupérer les infos utilisateur

@app.route('/api/user', methods=['GET'])
def get_user():
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    
    user = User.query.filter_by(id=session['user_id']).first()
    
    if not user:
        return jsonify({'error': 'User not found'}), 404

    user_data = {
        'id': user.id,
        'username': user.username,
        'first_name': user.first_name,
        'last_name': user.last_name,
        'email': user.email,
        'address': user.address,
        'profile_picture': user.profile_picture,
        'created_at': user.created_at
    }
    return jsonify(user_data), 200

#API GET pour récupérer les infos du profil 

@app.route('/api/profile', methods=['GET'])
def api_profile():
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'}), 401

    user = User.query.filter_by(id=session['user_id']).first()

    if not user:
        return jsonify({'error': 'User not found'}), 404

    # Retourner les informations du profil sous forme de JSON
    user_data = {
        'username': user.username,
        'first_name': user.first_name,
        'last_name': user.last_name,
        'email': user.email,
        'address': user.address,
        'profile_picture': user.profile_picture,
        'created_at': user.created_at.strftime('%Y-%m-%d %H:%M:%S'),
    }
    return jsonify(user_data), 200

#Route pour afficher le profil des clients

@app.route('/profile')
def profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    # Appeler l'API pour récupérer les informations de l'utilisateur
    try:
        response = requests.get(url_for('api_profile', _external=True), cookies=request.cookies)
        if response.status_code == 200:
            user_data = response.json()
        else:
            flash('Erreur lors de la récupération du profil via l\'API.', 'danger')
            return redirect(url_for('products'))
    except Exception as e:
        flash('Erreur de connexion à l\'API.', 'danger')
        return redirect(url_for('products'))

    return render_template('profile.html', user=user_data)

# API pour modifier le profil

@app.route('/api/profile', methods=['PUT'])
def api_update_profile():
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'}), 401

    user = User.query.filter_by(id=session['user_id']).first()

    if not user:
        return jsonify({'error': 'User not found'}), 404

    data = request.get_json()  # Récupérer les données JSON envoyées dans la requête
    
    user.first_name = data.get('first_name', user.first_name)
    user.last_name = data.get('last_name', user.last_name)
    user.email = data.get('email', user.email)
    user.address = data.get('address', user.address)

    if 'profile_picture' in request.files:
        picture_file = request.files['profile_picture']
        if picture_file:
            picture_filename = secure_filename(picture_file.filename)
            picture_file.save(os.path.join(app.config['UPLOAD_FOLDER'], picture_filename))
            user.profile_picture = os.path.join('images', picture_filename)
    
    db.session.commit()

    return jsonify({'message': 'Profile updated successfully'}), 200

# Route pour modifier le profil

@app.route('/modify_profile', methods=['GET', 'POST'])
def modify_profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    # Récupérer l'utilisateur
    user = User.query.filter_by(id=session['user_id']).first()

    form = ModifyProfileForm()

    if form.validate_on_submit():
        # Mettre à jour les champs seulement si remplis
        user.first_name = form.first_name.data
        user.last_name = form.last_name.data
        user.email = form.email.data
        user.address = form.address.data

        if form.password.data:
            user.password = form.password.data  # Ne pas hacher le mot de passe ici car c'est un exemple

        if form.profile_picture.data:
            picture_file = secure_filename(form.profile_picture.data.filename)
            form.profile_picture.data.save(os.path.join(app.config['UPLOAD_FOLDER'], picture_file))
            user.profile_picture = os.path.join('images', picture_file)

        db.session.commit()
        flash('Profil mis à jour avec succès', 'success')
        return redirect(url_for('profile'))

    # Pré-remplir le formulaire avec les données existantes de l'utilisateur
    form.first_name.data = user.first_name
    form.last_name.data = user.last_name
    form.email.data = user.email
    form.address.data = user.address

    return render_template('modify_profile.html', form=form, user=user)





# ----------- GESTION DES PRODUITS -----------




#API GET pour obtenir tous les produits pour le client

@app.route('/api/products', methods=['GET'])
def api_get_products():
    products = Product.query.all()
    product_list = []
    
    for product in products:
        product_data = {
            'id': product.id,
            'name': product.name,
            'description': product.description,
            'price': str(product.price),
            'stock': product.stock,
            'category': product.category,
            'image_url': product.image_url,
            'created_at': product.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'updated_at': product.updated_at.strftime('%Y-%m-%d %H:%M:%S')
        }
        product_list.append(product_data)

    return jsonify(product_list), 200

#API GET pour obtenir les catégories (afficher les produits selon une catégorie en particulier)

@app.route('/api/categories', methods=['GET'])
def api_get_categories():
    categories = db.session.query(Product.category).distinct().all()
    category_list = [category[0] for category in categories]
    return jsonify(category_list), 200

# Route pour afficher les produits

@app.route('/products', methods=['GET'])
def products():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    categories = db.session.query(Product.category).distinct().all()
    categories = [category[0] for category in categories]

    selected_category = request.args.get('category')

    if selected_category:
        products = Product.query.filter_by(category=selected_category).all()
    else:
        products = Product.query.all()

    user = User.query.filter_by(id=session['user_id']).first()

    # Calculate the cart item count from the session
    cart_items = session.get('cart', [])
    cart_item_count = sum(item['quantity'] for item in cart_items)

    return render_template('products.html', products=products, categories=categories, selected_category=selected_category, user=user, cart_item_count=cart_item_count)

# API pour récupérer les détails d'un produit

@app.route('/api/products/<int:product_id>', methods=['GET'])
def get_product(product_id):
    product = Product.query.get(product_id)

    if not product:
        return jsonify({'error': 'Product not found'}), 404

    product_data = {
        'id': product.id,
        'name': product.name,
        'description': product.description,
        'price': product.price,
        'stock': product.stock,
        'category': product.category,
        'image_url': product.image_url
    }

    return jsonify(product_data), 200

# API pour récupérer les avis associés à un produit

@app.route('/api/products/<int:product_id>/reviews', methods=['GET'])
def get_reviews(product_id):
    product = Product.query.get_or_404(product_id)  # Utilisation de product_reviews
    reviews = product.product_reviews

    reviews_data = []
    for review in reviews:
        reviews_data.append({
            'rating': review.rating,
            'comment': review.comment,
            'username': review.user.username,  # Utilisation de la relation user
            'created_at': review.created_at.strftime('%Y-%m-%d %H:%M:%S')
        })

    return jsonify(reviews_data), 200

# Page produit avec avis

@app.route('/products/<int:product_id>')
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    reviews = product.reviews  # Accès aux avis du produit

    return render_template('product_detail.html', product=product, reviews=reviews)





# ----------- GESTION DES AVIS -----------




# API pour ajouter un avis à un produit

@app.route('/api/products/<int:product_id>/reviews', methods=['POST'])
def add_review(product_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Vous devez être connecté pour laisser un avis.'}), 401

    product = Product.query.get_or_404(product_id)
    user = User.query.filter_by(id=session['user_id']).first()

    data = request.get_json()  # Récupérer les données JSON envoyées dans la requête
    rating = data.get('rating')
    comment = data.get('comment')

    if not rating or not comment:
        return jsonify({'error': 'Veuillez fournir une note et un commentaire.'}), 400

    new_review = Review(
        product_id=product.id,
        user_id=user.id,
        rating=rating,
        comment=comment
    )

    db.session.add(new_review)
    db.session.commit()

    return jsonify({'message': 'Votre avis a été ajouté avec succès.'}), 201






# ----------- GESTION DES COMMANDES/PANIER -----------






# Modèle CartItem pour gérer les articles du panier

class CartItem(db.Model):
    __tablename__ = 'cart_items'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)

    product = db.relationship('Product', backref='cart_items', lazy=True)
    user = db.relationship('User', backref='user_cart', lazy=True)

# API pour ajouter un produit au panier

@app.route('/api/cart', methods=['POST'])
def api_add_to_cart():
    if 'user_id' not in session:
        return jsonify({'error': 'Vous devez être connecté pour ajouter des produits au panier.'}), 401

    data = request.get_json()
    product_id = data.get('product_id')

    # Récupérer le produit par son ID
    product = Product.query.get(product_id)

    if not product:
        return jsonify({'error': 'Produit non trouvé.'}), 404

    # Initialiser le panier s'il n'existe pas encore dans la session
    if 'cart' not in session:
        session['cart'] = []

    cart = session['cart']

    # Vérifier si le produit est déjà dans le panier, si oui, augmenter la quantité
    product_in_cart = next((item for item in cart if item['product_id'] == product_id), None)
    if product_in_cart:
        product_in_cart['quantity'] += 1
    else:
        # Ajouter le produit au panier avec une quantité de 1 et inclure la catégorie et l'URL de l'image
        cart.append({
            'product_id': product_id,
            'name': product.name,
            'price': product.price,
            'quantity': 1,
            'category': product.category,  # Ajouter la catégorie du produit ici
            'image_url': product.image_url  # Ajouter l'URL de l'image ici
        })

    # Sauvegarder le panier mis à jour dans la session
    session['cart'] = cart

    return jsonify({'message': 'Produit ajouté au panier avec succès !'}), 200

# API pour récupérer les articles du panier

@app.route('/api/cart', methods=['GET'])
def api_get_cart():
    if 'user_id' not in session:
        return jsonify({'error': 'Vous devez être connecté pour voir votre panier.'}), 401

    cart = session.get('cart', [])
    if not cart:
        return jsonify({'error': 'Le panier est vide.'}), 400

    return jsonify(cart), 200

#API POST pour modifier le panier (supprimer des articles du panier, augemnter la quantité de produit...)

@app.route('/api/checkout', methods=['POST'])
def api_checkout():
    if 'user_id' not in session:
        return jsonify({'error': 'Vous devez être connecté pour passer la commande.'}), 401

    # Récupérer les éléments du panier depuis la session
    cart_items = session.get('cart', [])
    if not cart_items:
        return jsonify({'error': 'Votre panier est vide.'}), 400

    user_id = session['user_id']
    total_amount = sum(item['price'] * item['quantity'] for item in cart_items)

    try:
        # Créer la commande
        new_order = Order(
            user_id=user_id,
            total_amount=total_amount,
            status='processing',
            payment_status='payée'
        )
        db.session.add(new_order)
        db.session.commit()

        # Ajouter les articles du panier à la commande et mettre à jour le stock
        for item in cart_items:
            product = Product.query.get(item['product_id'])
            if product.stock < item['quantity']:
                return jsonify({'error': f"Stock insuffisant pour le produit {product.name}."}), 400

            order_item = OrderItem(
                order_id=new_order.id,
                product_id=item['product_id'],
                quantity=item['quantity'],
                price=item['price']
            )
            db.session.add(order_item)

            # Réduire le stock du produit
            product.stock -= item['quantity']

        # Créer un enregistrement pour la livraison
        shipment = Shipment(
            order_id=new_order.id,
            shipment_status='preparing',
            shipping_address="Adresse de l'utilisateur"
        )
        db.session.add(shipment)

        db.session.commit()

        # Vider le panier
        session.pop('cart', None)

        return jsonify({'message': 'Votre commande a été passée avec succès.'}), 201

    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({'error': f'Erreur SQLAlchemy : {str(e)}'}), 500
    except Exception as e:
        return jsonify({'error': f'Erreur inattendue : {str(e)}'}), 500

#Route pour afficher la page checkout 

@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    # Récupérer les éléments du panier
    cart_items = session.get('cart', [])
    
    # Si le panier est vide
    if not cart_items:
        flash("Votre panier est vide.", 'danger')
        return redirect(url_for('products'))
    
    # Calcul du total
    total_price = sum(item['price'] * item['quantity'] for item in cart_items)

    # Enregistrement de la commande avant paiement
    if request.method == 'POST':
        response = api_create_order()
        if response.status_code != 201:
            flash('Erreur lors de la création de la commande.', 'danger')
            return redirect(url_for('cart'))

        # Rediriger vers la page de paiement
        return redirect(url_for('payment'))

    return render_template('checkout.html', cart_items=cart_items, total_price=total_price)

# API pour mettre à jour la quantité d'un produit dans le panier

@app.route('/api/cart/update', methods=['PUT'])
def api_update_cart_quantity():
    if 'user_id' not in session:
        return jsonify({'error': 'Vous devez être connecté pour mettre à jour le panier.'}), 401

    data = request.get_json()
    product_id = data.get('product_id')
    new_quantity = data.get('quantity')

    # Vérifier que le produit est bien dans le panier
    cart = session.get('cart', [])
    product_in_cart = next((item for item in cart if item['product_id'] == product_id), None)

    if not product_in_cart:
        return jsonify({'error': 'Produit non trouvé dans le panier.'}), 404

    # Si la quantité est 0 ou moins, supprimer l'élément du panier
    if new_quantity <= 0:
        cart = [item for item in cart if item['product_id'] != product_id]
    else:
        # Mettre à jour la quantité
        product_in_cart['quantity'] = new_quantity

    # Sauvegarder le panier mis à jour dans la session
    session['cart'] = cart

    return jsonify({'message': 'Quantité mise à jour avec succès.'}), 200

# API pour supprimer un produit du panier

@app.route('/api/cart/remove', methods=['DELETE'])
def api_remove_from_cart():
    if 'user_id' not in session:
        return jsonify({'error': 'Vous devez être connecté pour supprimer des produits du panier.'}), 401

    data = request.get_json()
    product_id = data.get('product_id')

    # Vérifier que le produit est bien dans le panier
    cart = session.get('cart', [])
    cart = [item for item in cart if item['product_id'] != product_id]

    # Sauvegarder le panier mis à jour dans la session
    session['cart'] = cart

    return jsonify({'message': 'Produit supprimé du panier avec succès.'}), 200

#API pour supprimer une commande

@app.route('/api/orders/<int:order_id>', methods=['DELETE'])
def api_cancel_order(order_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Vous devez être connecté pour annuler une commande.'}), 401

    # Récupérer la commande par ID et vérifier qu'elle appartient bien à l'utilisateur connecté
    order = Order.query.filter_by(id=order_id, user_id=session['user_id']).first()

    if not order:
        return jsonify({'error': 'Commande non trouvée.'}), 404

    # Vérifier si la commande est déjà livrée (on ne peut pas annuler une commande livrée)
    if order.status == 'delivered':
        return jsonify({'error': 'Vous ne pouvez pas annuler une commande déjà livrée.'}), 400

    try:
        # Changer le statut de la commande à "cancelled"
        order.status = 'cancelled'
        db.session.commit()
        return jsonify({'success': 'Commande annulée avec succès.'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f"Erreur lors de l'annulation de la commande: {str(e)}"}), 500

# Route pour le panier avec recommandation de produits par rapprot aux catégories de produits acheter avec un GET 

@app.route('/cart', methods=['GET'])
def cart():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    # Récupérer les éléments du panier depuis la session (ou base de données)
    cart_items = session.get('cart', [])

    # Log pour voir le contenu des items du panier
    app.logger.info("Contenu du panier : %s", cart_items)

    if not cart_items:
        return render_template('cart.html', cart_items=[], total_price=0, recommended_products=[])

    # Calculer le total du panier
    total_price = sum(item['price'] * item['quantity'] for item in cart_items)

    # Extraire les catégories des produits dans le panier et leurs identifiants
    cart_categories = [item['category'] for item in cart_items if 'category' in item]
    cart_product_ids = [item['product_id'] for item in cart_items]

    # Log pour voir les catégories et les produits dans le panier
    app.logger.info("Catégories dans le panier : %s", cart_categories)
    app.logger.info("Produits dans le panier (IDs) : %s", cart_product_ids)

    # Recommandations de produits
    recommended_products = []

    # Vérifier si des consoles PS4 ou PS5 sont dans le panier pour recommandations spécifiques
    if 'Console PS4' in cart_categories:
        app.logger.info("Console PS4 détectée, récupération des jeux et manettes PS4.")
        recommended_products += Product.query.filter(Product.category == 'Jeux PS4', Product.id.notin_(cart_product_ids)).all() + \
                                Product.query.filter(Product.category == 'Manette PS4', Product.id.notin_(cart_product_ids)).all()
    elif 'Console PS5' in cart_categories:
        app.logger.info("Console PS5 détectée, récupération des jeux et manettes PS5.")
        recommended_products += Product.query.filter(Product.category == 'Jeux PS5', Product.id.notin_(cart_product_ids)).all() + \
                                Product.query.filter(Product.category == 'Manette PS5', Product.id.notin_(cart_product_ids)).all()
    
    # Vérifier si des manettes PS4 ou PS5 sont dans le panier et recommander consoles et jeux correspondants
    elif 'Manette PS4' in cart_categories:
        app.logger.info("Manette PS4 détectée, récupération des jeux et consoles PS4.")
        recommended_products += Product.query.filter(Product.category == 'Jeux PS4', Product.id.notin_(cart_product_ids)).all() + \
                                Product.query.filter(Product.category == 'Console PS4', Product.id.notin_(cart_product_ids)).all()
    elif 'Manette PS5' in cart_categories:
        app.logger.info("Manette PS5 détectée, récupération des jeux et consoles PS5.")
        recommended_products += Product.query.filter(Product.category == 'Jeux PS5', Product.id.notin_(cart_product_ids)).all() + \
                                Product.query.filter(Product.category == 'Console PS5', Product.id.notin_(cart_product_ids)).all()

    else:
        # Si des jeux PS4 ou PS5 sont dans le panier, recommander d'autres jeux de la même catégorie
        if 'Jeux PS4' in cart_categories:
            app.logger.info("Jeux PS4 détectés, récupération d'autres jeux PS4.")
            recommended_products += Product.query.filter(Product.category == 'Jeux PS4', Product.id.notin_(cart_product_ids)).all()
        if 'Jeux PS5' in cart_categories:
            app.logger.info("Jeux PS5 détectés, récupération d'autres jeux PS5.")
            recommended_products += Product.query.filter(Product.category == 'Jeux PS5', Product.id.notin_(cart_product_ids)).all()
        
        # Recommander des produits basés sur les autres catégories du panier (hors produits déjà dans le panier)
        for category in cart_categories:
            app.logger.info("Catégorie trouvée dans le panier : %s", category)
            recommended_products += Product.query.filter(Product.category == category, Product.id.notin_(cart_product_ids)).limit(5).all()

    # Supprimer les doublons dans les produits recommandés
    recommended_products = list({p.id: p for p in recommended_products}.values())

    # Log pour voir les produits recommandés trouvés
    app.logger.info("Produits recommandés trouvés : %s", recommended_products)

    return render_template('cart.html', 
                           cart_items=cart_items, 
                           total_price=total_price, 
                           recommended_products=recommended_products)







# ----------- GESTION DU PAIEMENT -----------





#API GET POST pour obtenir créer une commande (order), mais également une expédition avec le choix de l'adresse de livraison

# Clé Stripe : définir la variable d'environnement STRIPE_SECRET_KEY (ex. sk_test_...)
stripe.api_key = os.environ.get('STRIPE_SECRET_KEY', '')

@app.route('/payment', methods=['GET', 'POST'])

def payment():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    # Récupérer les éléments du panier
    cart_items = session.get('cart', [])
    
    if not cart_items:
        flash('Votre panier est vide.', 'danger')
        return redirect(url_for('cart'))

    # Calcul du total
    total_price = sum(item['price'] * item['quantity'] for item in cart_items)

    # Instancier le formulaire de paiement
    form = PaymentForm()

    if request.method == 'POST' and form.validate_on_submit():
        # Récupérer l'adresse ou le point de retrait sélectionné
        shipping_address = form.shipping_address.data
        
        # Vérifier si l'adresse est valide
        if not shipping_address:
            flash('Veuillez sélectionner un point de retrait ou entrer une adresse de livraison.', 'danger')
            return redirect(url_for('payment'))

        # Stocker l'adresse dans la session pour la réutiliser après le paiement
        session['shipping_address'] = shipping_address

        try:
            # Créer une session Stripe de paiement
            session_stripe = stripe.checkout.Session.create(
                payment_method_types=['card'],
                line_items=[{
                    'price_data': {
                        'currency': 'eur',
                        'product_data': {
                            'name': 'Votre commande',
                        },
                        'unit_amount': int(total_price * 100),  # Stripe attend le montant en centimes
                    },
                    'quantity': 1,
                }],
                mode='payment',
                success_url=url_for('payment_success', _external=True) + '?session_id={CHECKOUT_SESSION_ID}',
                cancel_url=url_for('payment_cancel', _external=True),
            )
            
            # Retourner l'ID de la session Stripe au frontend
            return jsonify({'checkout_session_id': session_stripe.id})

        except stripe.error.StripeError as e:
            # Gérer les erreurs Stripe
            flash(f'Erreur Stripe : {str(e)}', 'danger')
            return redirect(url_for('payment'))

        except Exception as e:
            # Gérer les autres erreurs
            flash(f'Erreur lors de la création de la session de paiement : {str(e)}', 'danger')
            return redirect(url_for('payment'))

    return render_template('payment.html', total_price=total_price, form=form)


@app.route('/payment/success')
def payment_success():
    # Récupérer l'ID de la session Stripe depuis l'URL
    session_id = request.args.get('session_id')

    if not session_id:
        flash('Aucune session de paiement trouvée.', 'danger')
        return redirect(url_for('payment'))

    try:
        # Récupérer les détails de la session Stripe
        session_stripe = stripe.checkout.Session.retrieve(session_id)

        # Vérifier si le paiement a été complété avec succès
        if session_stripe.payment_status == 'paid':
            # Vérifier si l'utilisateur est bien connecté
            if 'user_id' not in session:
                flash('Vous devez être connecté pour valider votre commande.', 'danger')
                return redirect(url_for('login'))

            # Récupérer l'utilisateur connecté et les données du panier
            user_id = session['user_id']
            cart_items = session.get('cart', [])
            total_price = sum(item['price'] * item['quantity'] for item in cart_items)

            if not cart_items:
                flash('Votre panier est vide.', 'danger')
                return redirect(url_for('cart'))

            # Créer la commande avec l'état "payée"
            new_order = Order(
                user_id=user_id,
                total_amount=total_price,
                payment_status='payée',  # Statut du paiement à "payée"
            )
            db.session.add(new_order)
            db.session.commit()  # Commiter pour obtenir l'ID de l'ordre

            # Ajouter chaque produit dans la commande et mettre à jour le stock
            for item in cart_items:
                # Récupérer le produit correspondant depuis la base de données
                product = Product.query.get(item['product_id'])

                if product:
                    # Vérifier si la quantité en stock est suffisante
                    if product.stock >= item['quantity']:
                        # Mettre à jour le stock du produit
                        product.stock -= item['quantity']

                        # Créer un nouvel élément de commande
                        new_order_item = OrderItem(
                            order_id=new_order.id,
                            product_id=item['product_id'],  # ID du produit
                            quantity=item['quantity'],       # Quantité
                            price=item['price']              # Prix unitaire
                        )
                        db.session.add(new_order_item)
                    else:
                        flash(f'La quantité demandée pour {product.name} dépasse le stock disponible.', 'danger')
                        return redirect(url_for('cart'))

                else:
                    flash('Un des produits commandés est introuvable.', 'danger')
                    return redirect(url_for('cart'))

            # Récupérer l'adresse de livraison à partir de la session ou d'une autre source
            shipping_address = session.get('shipping_address', '')

            # Vérifier si l'adresse est disponible
            if not shipping_address:
                flash('Adresse de livraison manquante.', 'danger')
                return redirect(url_for('payment'))

            # Créer l'enregistrement de livraison
            new_shipment = Shipment(
                order_id=new_order.id,
                shipping_address=shipping_address
            )
            db.session.add(new_shipment)

            # Commiter toutes les modifications (inclus les mises à jour du stock)
            db.session.commit()

            # Vider le panier après la validation du paiement
            session.pop('cart', None)

            flash('Paiement effectué avec succès, votre commande est en cours de préparation.', 'success')
            return redirect(url_for('orders'))

        else:
            flash('Le paiement n\'a pas été validé.', 'danger')
            return redirect(url_for('payment'))

    except stripe.error.StripeError as e:
        # Gérer les erreurs Stripe
        flash(f'Erreur Stripe : {str(e)}', 'danger')
        return redirect(url_for('payment'))

    except Exception as e:
        # Gérer les autres exceptions
        flash(f'Erreur lors du traitement du paiement : {str(e)}', 'danger')
        return redirect(url_for('payment'))


@app.route('/payment/cancel')
def payment_cancel():
    # Flash message pour informer l'utilisateur que le paiement a été annulé
    flash('Le paiement a été annulé. Vous pouvez réessayer.', 'warning')

    # Rediriger l'utilisateur vers la page de paiement ou une autre page
    return redirect(url_for('payment'))


#changer l'adresse de livraison

@app.route('/orders/<int:order_id>/edit_shipping_address', methods=['GET', 'POST'])
def edit_shipping_address(order_id):
    # Récupérer la commande par ID
    order = Order.query.get_or_404(order_id)

    # Vérifier si la commande appartient à l'utilisateur connecté
    if 'user_id' not in session or order.user_id != session['user_id']:
        flash('Vous ne pouvez pas modifier cette commande.', 'danger')
        return redirect(url_for('orders'))

    # Instancier le formulaire de mise à jour de l'adresse de livraison
    form = PaymentForm()  # Utiliser PaymentForm ou un autre formulaire personnalisé si nécessaire

    if form.validate_on_submit():  # Cela va vérifier automatiquement le token CSRF
        # Récupérer la nouvelle adresse depuis le formulaire
        new_shipping_address = form.shipping_address.data
        
        # Vérifier si l'adresse est valide
        if not new_shipping_address:
            flash('Veuillez sélectionner un point de retrait ou entrer une nouvelle adresse de livraison.', 'danger')
            return redirect(url_for('edit_shipping_address', order_id=order.id))

        # Mettre à jour l'adresse de livraison dans la table Shipments
        order.shipment.shipping_address = new_shipping_address
        db.session.commit()

        flash('Adresse de livraison mise à jour avec succès.', 'success')
        return redirect(url_for('order_detail', order_id=order.id))

    # Afficher la page avec la carte OpenStreetMap et le formulaire
    return render_template('edit_shipping_address.html', order=order, form=form)







# ----------- GESTION DES COMMANDES -----------





# API pour traiter le paiement et enregistrer la commande

@app.route('/api/orders', methods=['POST'])
def api_create_order():
    if 'user_id' not in session:
        return jsonify({'error': 'Vous devez être connecté pour passer une commande.'}), 401

    cart_items = session.get('cart', [])
    if not cart_items:
        return jsonify({'error': 'Votre panier est vide.'}), 400

    user_id = session['user_id']
    total_amount = sum(item['price'] * item['quantity'] for item in cart_items)

    try:
        # Créer la commande
        new_order = Order(
            user_id=user_id,
            total_amount=total_amount,
            status='preparing',  # Statut initial
            payment_status='payée'
        )
        db.session.add(new_order)
        db.session.commit()  # Commit pour obtenir l'ID de la commande

        # Ajouter les articles au panier
        for item in cart_items:
            order_item = OrderItem(
                order_id=new_order.id,
                product_id=item['product_id'],
                quantity=item['quantity'],
                price=item['price']
            )
            db.session.add(order_item)

        # Créer un enregistrement pour la livraison
        shipment = Shipment(
            order_id=new_order.id,
            shipment_status='preparing',
            shipping_address="Adresse de l'utilisateur"
        )
        db.session.add(shipment)

        # Commit final
        db.session.commit()

        # Vider le panier
        session.pop('cart', None)

        return jsonify({'message': 'Votre commande a été enregistrée avec succès.'}), 201

    except SQLAlchemyError as e:
        db.session.rollback()  # Si erreur, annuler les modifications
        return jsonify({'error': str(e)}), 500

# API pour récupérer les commandes de l'utilisateur

@app.route('/api/orders', methods=['GET'])
def api_get_orders():
    if 'user_id' not in session:
        return jsonify({'error': 'Vous devez être connecté pour voir vos commandes.'}), 401

    user_id = session['user_id']
    orders = Order.query.filter_by(user_id=user_id).all()

    orders_data = []
    for order in orders:
        order_items = [
            {
                'product_id': item.product_id,
                'product_name': item.product.name,
                'quantity': item.quantity,
                'price': item.price
            } for item in order.items
        ]

        orders_data.append({
            'id': order.id,
            'total_amount': order.total_amount,
            'status': order.status,
            'payment_status': order.payment_status,
            'created_at': order.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'updated_at': order.updated_at.strftime('%Y-%m-%d %H:%M:%S'),
            'items': order_items  # Ajouter les détails des articles de la commande
        })

    return jsonify(orders_data), 200

# Route pour les commandes

@app.route('/orders')
def orders():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    # Récupérer l'utilisateur connecté
    user = User.query.filter_by(id=session['user_id']).first()

    if not user:
        flash("Utilisateur non trouvé.", "danger")
        return redirect(url_for('login'))

    # Récupérer les commandes actives (non annulées)
    active_orders = Order.query.filter_by(user_id=user.id).filter(Order.status != 'cancelled').all()

    # Récupérer les commandes annulées
    cancelled_orders = Order.query.filter_by(user_id=user.id, status='cancelled').all()

    # Rediriger vers la page des commandes avec les commandes récupérées
    return render_template('orders.html', active_orders=active_orders, cancelled_orders=cancelled_orders)

#Route pour afficher le détail d'un produit

@app.route('/orders/<int:order_id>')
def order_detail(order_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    order = Order.query.get_or_404(order_id)

    # Fonction pour calculer la classe CSS de progression
    def get_progress_class(shipment_status, order_status):
        if order_status == 'cancelled':
            return 'progress-cancelled'
        elif shipment_status == 'preparing':
            return 'progress-25'
        elif shipment_status == 'shipped':
            return 'progress-50'
        elif shipment_status == 'in_transit':
            return 'progress-75'
        elif shipment_status == 'delivered':
            return 'progress-100'
        else:
            return 'progress-0'

    # Calculer la classe de progression en fonction du statut de l'expédition
    progress_class = get_progress_class(order.shipment.shipment_status, order.status)

    return render_template('order_detail.html', order=order, progress_class=progress_class)






# Lancement de l'application Flask

if __name__ == '__main__':
    app.run(debug=True)