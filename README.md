# Plateforme e-commerce – Projet Application WEB avec API

**Auteur :** Mehdi SAADI  
**Contexte :** Projet M1 S1 API – EFREI

Plateforme e-commerce complète (type GameStore) avec interface web Flask et API REST, base de données MySQL, gestion clients/employés, panier, commandes, paiement Stripe et livraisons.

---

## 📋 Description du projet

Cette application combine :

- **Application web** : site vitrine et espace client (Flask, templates Jinja2, CSS).
- **API REST** : endpoints pour produits, commandes, clients, avis, panier et profil (consommables depuis l’interface ou Postman).
- **Deux rôles** : **Client** (achats, profil, avis) et **Employé** (dashboard, produits, commandes, clients, avis).
- **Paiement** : intégration Stripe (checkout, succès/annulation).
- **Livraison** : suivi des expéditions (statuts, adresse, numéro de suivi).

La documentation détaillée du projet (cahier des charges, livrables) se trouve dans le dossier **Livrables** :  
`Livrables/Projet Application WEB avec API_Mehdi SAADI.pdf`.

---

## 🛠 Stack technique

| Composant      | Technologie        |
|----------------|--------------------|
| Backend Web    | Flask              |
| API REST       | Flask (routes `/api/...`) |
| Base de données| MySQL              |
| ORM            | SQLAlchemy (Flask-SQLAlchemy) |
| Formulaires    | Flask-WTF, WTForms |
| Paiement       | Stripe             |
| Frontend       | HTML, CSS, Jinja2  |

---

## 📁 Structure du projet

```
Projet_e-commerce/
├── flaskblog.py          # Application Flask principale (routes web + API)
├── main.py               # Exemple d’API FastAPI (démo)
├── forms.py              # Formulaires (inscription, connexion, paiement…)
├── models.py             # Modèles partagés (User, Product)
├── ecommerce_db.sql      # Script SQL (tables, données de base)
├── static/               # CSS, images, favicon
├── templates/            # Templates HTML (client + employé)
└── Livrables/            # Documentation et livrables
    ├── Projet Application WEB avec API_Mehdi SAADI.pdf
    ├── Architecture du projet.png
    ├── Diagramme de Classe.png
    └── Requêtes Postman/
        └── Projet_e-commerce.postman_collection.json
```

---

## 🚀 Installation et lancement

### Prérequis

- **Python 3.9+**
- **MySQL** (serveur local ou distant)
- Compte **Stripe** (clés test pour le paiement)

### 1. Cloner le dépôt

```bash
git clone https://github.com/mehdisaadiiii/Plateforme_e-commerce.git
cd Plateforme_e-commerce
```

### 2. Environnement virtuel et dépendances

```bash
python -m venv venv
source venv/bin/activate   # Linux/macOS
# ou : venv\Scripts\activate   # Windows

pip install -r requirements.txt
```

### 3. Base de données MySQL

- Créer une base `ecommerce_db`.
- Exécuter le script `ecommerce_db.sql` pour créer les tables et les données initiales.

Dans `flaskblog.py`, adapter la chaîne de connexion si besoin :

```python
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://USER:PASSWORD@HOST/ecommerce_db'
```

### 4. Stripe (optionnel pour paiement)

- Définir la variable d’environnement **`STRIPE_SECRET_KEY`** avec votre clé secrète Stripe (test, ex. `sk_test_...`) :
  ```bash
  export STRIPE_SECRET_KEY="sk_test_..."
  ```

### 5. Lancer l’application

```bash
python flaskblog.py
```

- **Application web :** http://localhost:5000  
- Connexion **client** : inscription puis login.  
- Connexion **employé** : utiliser un compte présent dans la table `employees` (ex. livrables / script SQL).

---

## 📡 API REST – Résumé

Les routes API sont définies dans `flaskblog.py`. Une collection Postman est fournie dans  
`Livrables/Requêtes Postman/Projet_e-commerce.postman_collection.json`.

### Produits

| Méthode | Route | Description |
|--------|--------|-------------|
| GET    | `/api/products`        | Liste des produits (client) |
| GET    | `/api/products/<id>`   | Détail d’un produit |
| GET    | `/api/categories`      | Liste des catégories |
| GET    | `/api/employee/products` | Liste produits (employé, filtrée par catégorie) |
| POST   | `/api/employee/products` | Ajout produit (employé, form-data) |
| PUT    | `/api/employee/products/<id>` | Modification produit (employé) |
| DELETE | `/api/employee/products/<id>` | Suppression produit (employé) |

### Panier

| Méthode | Route | Description |
|--------|--------|-------------|
| GET    | `/api/cart`     | Contenu du panier |
| POST   | `/api/cart`     | Ajouter au panier (JSON: `product_id`) |
| PUT    | `/api/cart/update` | Modifier quantité |
| DELETE | `/api/cart/remove` | Retirer un produit |

### Commandes

| Méthode | Route | Description |
|--------|--------|-------------|
| GET    | `/api/orders`        | Commandes de l’utilisateur connecté |
| GET    | `/api/orders` (employé) | Toutes les commandes |
| POST   | `/api/orders`        | Créer une commande (checkout) |
| PUT    | `/api/employee/orders/<id>` | Modifier une commande (employé) |
| DELETE | `/api/orders/<id>`   | Annuler une commande (client) |

### Utilisateur / Profil

| Méthode | Route | Description |
|--------|--------|-------------|
| GET    | `/api/profile` | Profil de l’utilisateur connecté |
| PUT    | `/api/profile` | Mise à jour du profil |

### Clients (employé)

| Méthode | Route | Description |
|--------|--------|-------------|
| GET    | `/api/employee/clients` | Liste des clients |
| DELETE | `/api/employee/clients/<id>` | Supprimer un client |

### Avis

| Méthode | Route | Description |
|--------|--------|-------------|
| GET    | `/api/products/<id>/reviews` | Avis d’un produit |
| GET    | `/api/employee/reviews`      | Tous les avis (employé) |
| POST   | `/api/products/<id>/reviews` | Ajouter un avis (client) |
| DELETE | `/api/employee/reviews/<id>` | Supprimer un avis (employé) |

L’authentification côté API repose sur la **session Flask** (cookies) ; pour Postman, il faut réutiliser les cookies après une connexion via l’interface web, ou adapter le code pour un token si besoin.

---

## 👤 Rôles et parcours

- **Client** : inscription, connexion, catalogue, fiche produit, avis, panier, checkout, paiement Stripe, commandes, profil, modification adresse de livraison.
- **Employé** : connexion dédiée, dashboard (commandes non livrées, avis à modérer, stock faible), gestion produits (CRUD), commandes, clients, avis (liste et suppression).

---

## 📄 Livrables et documentation

- **PDF projet :** `Livrables/Projet Application WEB avec API_Mehdi SAADI.pdf`  
- **Diagrammes :** `Architecture du projet.png`, `Diagramme de Classe.png`  
- **Postman :** `Livrables/Requêtes Postman/Projet_e-commerce.postman_collection.json`

---

## 📌 Licence et auteur

Projet réalisé par **Mehdi SAADI** dans le cadre du cours API (M1 S1) – EFREI.

Repository : [https://github.com/mehdisaadiiii/Plateforme_e-commerce](https://github.com/mehdisaadiiii/Plateforme_e-commerce)
