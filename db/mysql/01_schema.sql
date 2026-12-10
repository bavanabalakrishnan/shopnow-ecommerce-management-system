-- =============================================================
-- MySQL schema (InnoDB, utf8mb4) — mirrors Oracle logical model
-- =============================================================
CREATE DATABASE IF NOT EXISTS ecommerce CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE ecommerce;

SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS return_request;
DROP TABLE IF EXISTS shipment;
DROP TABLE IF EXISTS payment;
DROP TABLE IF EXISTS order_item;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS cart_item;
DROP TABLE IF EXISTS cart;
DROP TABLE IF EXISTS inventory;
DROP TABLE IF EXISTS product;
DROP TABLE IF EXISTS supplier;
DROP TABLE IF EXISTS category;
DROP TABLE IF EXISTS admin;
DROP TABLE IF EXISTS customer;
SET FOREIGN_KEY_CHECKS = 1;

CREATE TABLE customer (
    customer_id   BIGINT AUTO_INCREMENT PRIMARY KEY,
    full_name     VARCHAR(100) NOT NULL,
    email         VARCHAR(150) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    phone         VARCHAR(20),
    address       VARCHAR(500),
    created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_customer_email (email)
);

CREATE TABLE admin (
    admin_id      BIGINT AUTO_INCREMENT PRIMARY KEY,
    username      VARCHAR(50)  NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name     VARCHAR(100) NOT NULL,
    email         VARCHAR(150) NOT NULL,
    UNIQUE KEY uq_admin_username (username),
    UNIQUE KEY uq_admin_email (email)
);

CREATE TABLE category (
    category_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    description VARCHAR(500),
    UNIQUE KEY uq_category_name (name)
);

CREATE TABLE supplier (
    supplier_id    BIGINT AUTO_INCREMENT PRIMARY KEY,
    name           VARCHAR(150) NOT NULL,
    contact_person VARCHAR(100),
    phone          VARCHAR(20),
    email          VARCHAR(150),
    address        VARCHAR(500)
);

CREATE TABLE product (
    product_id   BIGINT AUTO_INCREMENT PRIMARY KEY,
    name         VARCHAR(200)  NOT NULL,
    description  VARCHAR(1000),
    price        DECIMAL(10, 2) NOT NULL,
    category_id  BIGINT NOT NULL,
    supplier_id  BIGINT NOT NULL,
    image_url    VARCHAR(500),
    created_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_prod_category FOREIGN KEY (category_id) REFERENCES category(category_id),
    CONSTRAINT fk_prod_supplier FOREIGN KEY (supplier_id) REFERENCES supplier(supplier_id),
    CONSTRAINT chk_prod_price CHECK (price > 0)
);

CREATE TABLE inventory (
    inventory_id      BIGINT AUTO_INCREMENT PRIMARY KEY,
    product_id        BIGINT NOT NULL,
    quantity_in_stock INT NOT NULL DEFAULT 0,
    reorder_level     INT NOT NULL DEFAULT 10,
    last_updated      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_inv_product FOREIGN KEY (product_id) REFERENCES product(product_id),
    UNIQUE KEY uq_inv_product (product_id),
    CONSTRAINT chk_inv_qty CHECK (quantity_in_stock >= 0)
);

CREATE TABLE cart (
    cart_id     BIGINT AUTO_INCREMENT PRIMARY KEY,
    customer_id BIGINT NOT NULL,
    created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_cart_customer FOREIGN KEY (customer_id) REFERENCES customer(customer_id),
    UNIQUE KEY uq_cart_customer (customer_id)
);

CREATE TABLE cart_item (
    cart_item_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    cart_id      BIGINT NOT NULL,
    product_id   BIGINT NOT NULL,
    quantity     INT NOT NULL,
    CONSTRAINT fk_ci_cart FOREIGN KEY (cart_id) REFERENCES cart(cart_id),
    CONSTRAINT fk_ci_product FOREIGN KEY (product_id) REFERENCES product(product_id),
    UNIQUE KEY uq_ci_cart_product (cart_id, product_id),
    CONSTRAINT chk_ci_qty CHECK (quantity > 0)
);

CREATE TABLE orders (
    order_id         BIGINT AUTO_INCREMENT PRIMARY KEY,
    customer_id      BIGINT NOT NULL,
    order_date       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status           VARCHAR(30) NOT NULL DEFAULT 'PENDING',
    total_amount     DECIMAL(12, 2) NOT NULL DEFAULT 0,
    shipping_address VARCHAR(500) NOT NULL,
    CONSTRAINT fk_ord_customer FOREIGN KEY (customer_id) REFERENCES customer(customer_id),
    CONSTRAINT chk_ord_status CHECK (status IN (
        'PENDING','CONFIRMED','PROCESSING','SHIPPED','DELIVERED','CANCELLED','RETURNED'
    ))
);

CREATE TABLE order_item (
    order_item_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    order_id      BIGINT NOT NULL,
    product_id    BIGINT NOT NULL,
    quantity      INT NOT NULL,
    unit_price    DECIMAL(10, 2) NOT NULL,
    subtotal      DECIMAL(12, 2) NOT NULL,
    CONSTRAINT fk_oi_order FOREIGN KEY (order_id) REFERENCES orders(order_id),
    CONSTRAINT fk_oi_product FOREIGN KEY (product_id) REFERENCES product(product_id),
    CONSTRAINT chk_oi_qty CHECK (quantity > 0)
);

CREATE TABLE payment (
    payment_id     BIGINT AUTO_INCREMENT PRIMARY KEY,
    order_id       BIGINT NOT NULL,
    payment_date   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    amount         DECIMAL(12, 2) NOT NULL,
    method         VARCHAR(30) NOT NULL,
    status         VARCHAR(20) NOT NULL DEFAULT 'PENDING',
    transaction_id VARCHAR(100),
    CONSTRAINT fk_pay_order FOREIGN KEY (order_id) REFERENCES orders(order_id),
    UNIQUE KEY uq_pay_order (order_id),
    CONSTRAINT chk_pay_amt CHECK (amount > 0),
    CONSTRAINT chk_pay_meth CHECK (method IN (
        'CREDIT_CARD','DEBIT_CARD','UPI','NET_BANKING','COD','WALLET'
    )),
    CONSTRAINT chk_pay_stat CHECK (status IN ('PENDING','COMPLETED','FAILED','REFUNDED'))
);

CREATE TABLE shipment (
    shipment_id        BIGINT AUTO_INCREMENT PRIMARY KEY,
    order_id           BIGINT NOT NULL,
    shipped_date       DATETIME,
    estimated_delivery DATETIME,
    tracking_number    VARCHAR(100),
    carrier            VARCHAR(100),
    status             VARCHAR(30) NOT NULL DEFAULT 'PROCESSING',
    CONSTRAINT fk_ship_order FOREIGN KEY (order_id) REFERENCES orders(order_id),
    UNIQUE KEY uq_ship_order (order_id),
    CONSTRAINT chk_ship_stat CHECK (status IN (
        'PROCESSING','PACKED','SHIPPED','IN_TRANSIT','DELIVERED','RETURNED'
    ))
);

CREATE TABLE return_request (
    return_id     BIGINT AUTO_INCREMENT PRIMARY KEY,
    order_id      BIGINT NOT NULL,
    order_item_id BIGINT NOT NULL,
    reason        VARCHAR(500) NOT NULL,
    request_date  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status        VARCHAR(20) NOT NULL DEFAULT 'PENDING',
    approved_date DATETIME,
    CONSTRAINT fk_ret_order FOREIGN KEY (order_id) REFERENCES orders(order_id),
    CONSTRAINT fk_ret_order_item FOREIGN KEY (order_item_id) REFERENCES order_item(order_item_id),
    CONSTRAINT chk_ret_stat CHECK (status IN ('PENDING','APPROVED','REJECTED','COMPLETED'))
);
