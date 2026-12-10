-- Seed data — passwords same as Oracle sample (SHA-256)
USE ecommerce;

INSERT INTO admin (username, password_hash, full_name, email) VALUES (
    'admin',
    '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9',
    'System Administrator', 'admin@shopnow.com'
);

INSERT INTO category (name, description) VALUES
    ('Electronics', 'Gadgets, devices & tech accessories'),
    ('Clothing', 'Fashion, apparel & footwear'),
    ('Books', 'Books, e-books & stationery'),
    ('Home & Kitchen', 'Appliances, cookware & decor'),
    ('Sports', 'Sports, fitness & outdoor gear');

INSERT INTO supplier (name, contact_person, phone, email, address) VALUES
    ('TechZone Pvt Ltd', 'Raj Kumar', '9876543210', 'raj@techzone.com', 'Mumbai, Maharashtra'),
    ('Fashion Hub India', 'Priya Singh', '8765432109', 'priya@fashionhub.com', 'New Delhi, Delhi'),
    ('Global Books Depot', 'Amit Sharma', '7654321098', 'amit@globalbooks.com', 'Bangalore, Karnataka');

INSERT INTO product (name, description, price, category_id, supplier_id, image_url) VALUES
    ('Samsung Galaxy S23', '6.1" AMOLED, 256GB, 8GB RAM, 50MP Camera', 74999, 1, 1, 'https://placehold.co/400x300/1a1a2e/7c3aed?text=Galaxy+S23'),
    ('Sony WH-1000XM5', 'Industry-leading noise cancelling wireless headphones', 29999, 1, 1, 'https://placehold.co/400x300/1a1a2e/7c3aed?text=Sony+XM5'),
    ('Apple iPad Air', '10.9" Retina, 256GB Wi-Fi, M1 Chip', 67900, 1, 1, 'https://placehold.co/400x300/1a1a2e/7c3aed?text=iPad+Air'),
    ('Slim Fit Formal Shirt', '100% Premium Cotton, sizes S-XXL', 1499, 2, 2, 'https://placehold.co/400x300/1a1a2e/7c3aed?text=Formal+Shirt'),
    ('Nike Air Max 270', 'Lightweight running shoes, sizes 6-12', 7999, 2, 2, 'https://placehold.co/400x300/1a1a2e/7c3aed?text=Nike+Air'),
    ('Clean Code - Robert Martin', 'A Handbook of Agile Software Craftsmanship', 599, 3, 3, 'https://placehold.co/400x300/1a1a2e/7c3aed?text=Clean+Code'),
    ('The Pragmatic Programmer', '20th Anniversary Edition by Hunt & Thomas', 799, 3, 3, 'https://placehold.co/400x300/1a1a2e/7c3aed?text=Pragmatic'),
    ('Instant Pot Duo 7-in-1', 'Electric pressure cooker, 6 Quart capacity', 8999, 4, 1, 'https://placehold.co/400x300/1a1a2e/7c3aed?text=Instant+Pot'),
    ('Premium Yoga Mat', 'Non-slip 6mm TPE mat with alignment lines', 1299, 5, 2, 'https://placehold.co/400x300/1a1a2e/7c3aed?text=Yoga+Mat'),
    ('Adjustable Laptop Stand', 'Aluminium ergonomic multi-angle stand', 2499, 4, 1, 'https://placehold.co/400x300/1a1a2e/7c3aed?text=Laptop+Stand');

INSERT INTO inventory (product_id, quantity_in_stock, reorder_level) VALUES
    (1, 50, 10), (2, 30, 5), (3, 20, 5), (4, 100, 20), (5, 75, 15),
    (6, 200, 30), (7, 150, 25), (8, 40, 8), (9, 60, 10), (10, 8, 10);

INSERT INTO customer (full_name, email, password_hash, phone, address) VALUES
    ('Arjun Mehta', 'arjun@email.com', 'dea26157fa355301663174eac368538cff8939f36681d6712dedba439ab98b70', '9876543001', '12 MG Road, Bangalore 560001'),
    ('Neha Gupta', 'neha@email.com', 'c8c7cb5b9e8f7a1b3d1d02602ada62327132391dbe0e8ee07913cd550eea1f3b', '9876543002', '45 Park Street, Kolkata 700016'),
    ('Vikram Singh', 'vikram@email.com', '18c5c9be898c65c5e5c51ac3e94feacff0b991f8463a3a18eb524e9f7e6131a8', '9876543003', '8 Connaught Place, New Delhi 110001');

INSERT INTO cart (customer_id) VALUES (1), (2), (3);

INSERT INTO orders (customer_id, order_date, status, total_amount, shipping_address) VALUES
    (1, DATE_SUB(NOW(), INTERVAL 5 DAY), 'DELIVERED', 104998, '12 MG Road, Bangalore 560001');

INSERT INTO order_item (order_id, product_id, quantity, unit_price) VALUES
    (1, 1, 1, 74999),
    (1, 2, 1, 29999);

UPDATE orders SET total_amount = (SELECT IFNULL(SUM(subtotal), 0) FROM order_item WHERE order_id = 1) WHERE order_id = 1;

INSERT INTO payment (order_id, payment_date, amount, method, status, transaction_id) VALUES
    (1, DATE_SUB(NOW(), INTERVAL 5 DAY), 104998, 'UPI', 'COMPLETED', 'TXN20240101ABC');

INSERT INTO shipment (order_id, shipped_date, estimated_delivery, tracking_number, carrier, status) VALUES
    (1, DATE_SUB(NOW(), INTERVAL 4 DAY), DATE_SUB(NOW(), INTERVAL 1 DAY), 'BLUEDART123456', 'BlueDart', 'DELIVERED');
