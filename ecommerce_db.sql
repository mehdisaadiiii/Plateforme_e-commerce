#Création des tables et de la bdd

USE ecommerce_db;

CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(150) NOT NULL UNIQUE,
    email VARCHAR(120) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    address VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

CREATE TABLE products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    price DECIMAL(10, 2) NOT NULL,
    stock INT NOT NULL,
    category VARCHAR(100),
    image_url VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

CREATE TABLE orders (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    total_amount DECIMAL(10, 2) NOT NULL,
    status ENUM('pending', 'processing', 'shipped', 'delivered', 'cancelled') DEFAULT 'pending',
    payment_status ENUM('pending', 'payée') DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE order_items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT,
    product_id INT,
    quantity INT NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders(id),
    FOREIGN KEY (product_id) REFERENCES products(id)
);

CREATE TABLE cart_items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    product_id INT,
    quantity INT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (product_id) REFERENCES products(id)
);

CREATE TABLE reviews (
    id INT AUTO_INCREMENT PRIMARY KEY,
    product_id INT,
    user_id INT,
    rating INT CHECK (rating >= 1 AND rating <= 5),
    comment TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id) REFERENCES products(id),
    FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE shipments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT,
    shipment_status ENUM('preparing', 'shipped', 'in_transit', 'delivered') DEFAULT 'preparing',
    tracking_number VARCHAR(100),
    shipping_address VARCHAR(255),
    shipping_date TIMESTAMP,
    delivery_date TIMESTAMP,
    FOREIGN KEY (order_id) REFERENCES orders(id)
);


ALTER TABLE users ADD COLUMN profile_picture VARCHAR(255);

INSERT INTO users (username, email, password, profile_picture) VALUES
('mehdi92', 'mehdi.saadi2003@gmail.com', 'Paris', 'images/user1.jpg'),
('tiago77', 'tiago@machado.com', 'Lisboa', 'images/user2.jpg'),
('virgil93', 'virgil@tbf.com', 'Romain', 'images/user3.jpg');

INSERT INTO products (name, description, price, stock, image_url) VALUES
('The Last of Us Part II', 'Jeu d\'action-aventure sur PlayStation 4, suite acclamée de The Last of Us.', 59.99, 100, 'images/the_last_of_us_part_2.jpg'),
('Cyberpunk 2077', 'Jeu d\'action-RPG futuriste se déroulant dans un monde ouvert dystopique.', 49.99, 150, 'images/cyberpunk_2077.jpg'),
('Red Dead Redemption 2', 'Jeu de tir à la troisième personne se déroulant dans l\'Ouest américain.', 69.99, 80, 'images/red_dead_redemption_2.jpg'),
('FIFA 23', 'Jeu de football le plus populaire, avec des graphismes améliorés et de nouveaux modes de jeu.', 59.99, 200, 'images/fifa_23.jpg');

UPDATE users 
SET profile_picture = REPLACE(profile_picture, 'static/', '') 
WHERE profile_picture LIKE 'static/%'; #retirer static pour que le site trouve les images


UPDATE products
SET category = 'Jeux Vidéo'
WHERE id = 4; 

INSERT INTO products (name, description, price, stock, category, image_url) 
VALUES ('Manette PS4', 'Manette de jeu sans fil pour PlayStation 4 avec design ergonomique.', 59.99, 150, 'Accessoires', 'images/manette-ps4.jpg');

SELECT * FROM orders;

ALTER TABLE orders MODIFY COLUMN status ENUM('pending', 'processing', 'shipped', 'delivered', 'cancelled', 'preparing') DEFAULT 'pending';

TRUNCATE TABLE orders;

DELETE FROM orders;

INSERT INTO products (name, description, price, stock, category, image_url) 
VALUES ('Hitman 2 PS4', 'Jeu vidéo d\'action furtive pour PlayStation 4 où vous incarnez l\'agent 47 dans des missions d\'assassinat à travers le monde.', 39.99, 200, 'Jeux vidéo', 'images/hitman2.jpg');

CREATE TABLE employees (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(100) NOT NULL UNIQUE,
    email VARCHAR(120) NOT NULL UNIQUE,
    password VARCHAR(100) NOT NULL,
    profile_picture VARCHAR(200)
);

INSERT INTO employees (username, email, password, profile_picture)
VALUES ('KylianMb7', 'kylian@gamestore.com', 'password', 'images/employee.jpg');

SELECT * FROM shipments;

DELIMITER $$

CREATE TRIGGER generate_tracking_number
BEFORE INSERT ON shipments
FOR EACH ROW
BEGIN
    IF NEW.tracking_number IS NULL OR NEW.tracking_number = '' THEN
        SET NEW.tracking_number = CONCAT('TRACK-', NEW.order_id, '-', UNIX_TIMESTAMP());
    END IF;
END $$

DELIMITER ;

SELECT * FROM users;

