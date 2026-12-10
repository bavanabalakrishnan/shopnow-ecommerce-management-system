USE ecommerce;

DELIMITER $$

DROP PROCEDURE IF EXISTS add_to_cart$$
CREATE PROCEDURE add_to_cart(IN p_customer_id BIGINT, IN p_product_id BIGINT, IN p_quantity INT)
BEGIN
    DECLARE v_cart_id BIGINT;
    DECLARE v_chk VARCHAR(20);
    SET v_chk = check_stock_availability(p_product_id, p_quantity);
    IF v_chk <> 'AVAILABLE' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Insufficient stock for product';
    END IF;
    SET v_cart_id = (SELECT cart_id FROM cart WHERE customer_id = p_customer_id LIMIT 1);
    IF v_cart_id IS NULL THEN
        INSERT INTO cart (customer_id) VALUES (p_customer_id);
        SET v_cart_id = LAST_INSERT_ID();
    END IF;
    INSERT INTO cart_item (cart_id, product_id, quantity)
    VALUES (v_cart_id, p_product_id, p_quantity)
    ON DUPLICATE KEY UPDATE quantity = quantity + p_quantity;
    COMMIT;
END$$

DROP PROCEDURE IF EXISTS remove_from_cart$$
CREATE PROCEDURE remove_from_cart(IN p_customer_id BIGINT, IN p_product_id BIGINT)
BEGIN
    DELETE ci FROM cart_item ci
    INNER JOIN cart c ON c.cart_id = ci.cart_id
    WHERE c.customer_id = p_customer_id AND ci.product_id = p_product_id;
    COMMIT;
END$$

DROP PROCEDURE IF EXISTS place_order$$
CREATE PROCEDURE place_order(IN p_customer_id BIGINT, IN p_shipping VARCHAR(500), OUT p_order_id BIGINT)
BEGIN
    DECLARE v_cart_id BIGINT DEFAULT NULL;
    DECLARE v_item_count INT;
    DECLARE v_pid BIGINT;
    DECLARE v_qty INT;
    DECLARE v_price DECIMAL(10,2);
    DECLARE v_stock INT;
    DECLARE done INT DEFAULT FALSE;
    DECLARE c_cart CURSOR FOR
        SELECT ci.product_id, ci.quantity, p.price
          FROM cart_item ci
          JOIN product p ON ci.product_id = p.product_id
         WHERE ci.cart_id = v_cart_id;
    DECLARE CONTINUE HANDLER FOR NOT FOUND SET done = TRUE;

    SET v_cart_id = (SELECT cart_id FROM cart WHERE customer_id = p_customer_id LIMIT 1);
    IF v_cart_id IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'No cart found for this customer';
    END IF;

    SELECT COUNT(*) INTO v_item_count FROM cart_item WHERE cart_id = v_cart_id;
    IF v_item_count = 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Cart is empty. Add items before placing an order.';
    END IF;

    START TRANSACTION;
    INSERT INTO orders (customer_id, status, total_amount, shipping_address)
    VALUES (p_customer_id, 'PENDING', 0, p_shipping);
    SET p_order_id = LAST_INSERT_ID();

    SET done = FALSE;
    OPEN c_cart;
    read_loop: LOOP
        FETCH c_cart INTO v_pid, v_qty, v_price;
        IF done THEN LEAVE read_loop; END IF;
        SELECT quantity_in_stock INTO v_stock FROM inventory WHERE product_id = v_pid LIMIT 1;
        IF v_stock < v_qty THEN
            CLOSE c_cart;
            ROLLBACK;
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Insufficient stock for product';
        END IF;
        INSERT INTO order_item (order_id, product_id, quantity, unit_price)
        VALUES (p_order_id, v_pid, v_qty, v_price);
        UPDATE inventory SET quantity_in_stock = quantity_in_stock - v_qty WHERE product_id = v_pid;
    END LOOP read_loop;
    CLOSE c_cart;

    DELETE FROM cart_item WHERE cart_id = v_cart_id;
    COMMIT;
END$$

DROP PROCEDURE IF EXISTS cancel_order$$
CREATE PROCEDURE cancel_order(IN p_order_id BIGINT)
BEGIN
    DECLARE v_status VARCHAR(30);
    DECLARE v_cnt INT DEFAULT 0;
    SELECT COUNT(*) INTO v_cnt FROM orders WHERE order_id = p_order_id;
    IF v_cnt = 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Order not found';
    END IF;
    SELECT status INTO v_status FROM orders WHERE order_id = p_order_id LIMIT 1;
    IF v_status IN ('SHIPPED', 'DELIVERED') THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Cannot cancel this order';
    END IF;
    IF v_status = 'CANCELLED' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Order is already cancelled';
    END IF;
    UPDATE inventory i
    JOIN (
        SELECT product_id, SUM(quantity) AS qty_sum
          FROM order_item
         WHERE order_id = p_order_id
         GROUP BY product_id
    ) x ON x.product_id = i.product_id
       SET i.quantity_in_stock = i.quantity_in_stock + x.qty_sum;
    UPDATE orders SET status = 'CANCELLED' WHERE order_id = p_order_id;
    COMMIT;
END$$

DROP PROCEDURE IF EXISTS process_payment$$
CREATE PROCEDURE process_payment(IN p_order_id BIGINT, IN p_method VARCHAR(30), IN p_transaction_id VARCHAR(100))
BEGIN
    DECLARE v_amount DECIMAL(12,2);
    DECLARE v_status VARCHAR(30);
    DECLARE v_cnt INT;
    SELECT COUNT(*) INTO v_cnt FROM orders WHERE order_id = p_order_id;
    IF v_cnt = 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Order not found';
    END IF;
    SELECT total_amount, status INTO v_amount, v_status FROM orders WHERE order_id = p_order_id LIMIT 1;
    IF v_status = 'CANCELLED' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Cannot pay for a cancelled order';
    END IF;
    INSERT INTO payment (order_id, amount, method, status, transaction_id)
    VALUES (p_order_id, v_amount, p_method, 'COMPLETED', p_transaction_id);
    UPDATE orders SET status = 'CONFIRMED' WHERE order_id = p_order_id;
    COMMIT;
END$$

DROP PROCEDURE IF EXISTS update_shipment$$
CREATE PROCEDURE update_shipment(
    IN p_order_id BIGINT,
    IN p_tracking_number VARCHAR(100),
    IN p_carrier VARCHAR(100),
    IN p_est_delivery DATETIME
)
BEGIN
    DECLARE v_count INT;
    SELECT COUNT(*) INTO v_count FROM shipment WHERE order_id = p_order_id;
    IF v_count > 0 THEN
        UPDATE shipment
           SET tracking_number = p_tracking_number,
               carrier = p_carrier,
               estimated_delivery = p_est_delivery,
               shipped_date = NOW(),
               status = 'SHIPPED'
         WHERE order_id = p_order_id;
    ELSE
        INSERT INTO shipment (order_id, shipped_date, estimated_delivery, tracking_number, carrier, status)
        VALUES (p_order_id, NOW(), p_est_delivery, p_tracking_number, p_carrier, 'SHIPPED');
    END IF;
    UPDATE orders SET status = 'SHIPPED' WHERE order_id = p_order_id;
    COMMIT;
END$$

DROP PROCEDURE IF EXISTS request_return$$
CREATE PROCEDURE request_return(IN p_order_id BIGINT, IN p_order_item_id BIGINT, IN p_reason VARCHAR(500))
BEGIN
    DECLARE v_status VARCHAR(30);
    DECLARE v_cnt INT;
    SELECT COUNT(*) INTO v_cnt FROM orders WHERE order_id = p_order_id;
    IF v_cnt = 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Order not found';
    END IF;
    SELECT status INTO v_status FROM orders WHERE order_id = p_order_id LIMIT 1;
    IF v_status NOT IN ('DELIVERED', 'CONFIRMED', 'SHIPPED') THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Returns can only be requested for eligible orders';
    END IF;
    INSERT INTO return_request (order_id, order_item_id, reason, status)
    VALUES (p_order_id, p_order_item_id, p_reason, 'PENDING');
    COMMIT;
END$$

DROP PROCEDURE IF EXISTS add_customer$$
CREATE PROCEDURE add_customer(
    IN p_full_name VARCHAR(100),
    IN p_email VARCHAR(150),
    IN p_password_hash VARCHAR(255),
    IN p_phone VARCHAR(20),
    IN p_address VARCHAR(500),
    OUT p_customer_id BIGINT
)
BEGIN
    INSERT INTO customer (full_name, email, password_hash, phone, address)
    VALUES (p_full_name, p_email, p_password_hash, p_phone, p_address);
    SET p_customer_id = LAST_INSERT_ID();
    INSERT INTO cart (customer_id) VALUES (p_customer_id);
    COMMIT;
END$$

DROP PROCEDURE IF EXISTS update_stock$$
CREATE PROCEDURE update_stock(IN p_product_id BIGINT, IN p_new_qty INT)
BEGIN
    UPDATE inventory SET quantity_in_stock = p_new_qty WHERE product_id = p_product_id;
    IF ROW_COUNT() = 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Inventory record not found for product';
    END IF;
    COMMIT;
END$$

DROP PROCEDURE IF EXISTS inv_add_product$$
CREATE PROCEDURE inv_add_product(
    IN p_name VARCHAR(200),
    IN p_description VARCHAR(1000),
    IN p_price DECIMAL(10,2),
    IN p_category_id BIGINT,
    IN p_supplier_id BIGINT,
    IN p_image_url VARCHAR(500),
    IN p_initial_stock INT,
    IN p_reorder_level INT,
    OUT p_product_id BIGINT
)
BEGIN
    INSERT INTO product (name, description, price, category_id, supplier_id, image_url)
    VALUES (p_name, p_description, p_price, p_category_id, p_supplier_id, p_image_url);
    SET p_product_id = LAST_INSERT_ID();
    INSERT INTO inventory (product_id, quantity_in_stock, reorder_level)
    VALUES (p_product_id, p_initial_stock, p_reorder_level);
    COMMIT;
END$$

DROP PROCEDURE IF EXISTS inv_update_product$$
CREATE PROCEDURE inv_update_product(
    IN p_product_id BIGINT,
    IN p_name VARCHAR(200),
    IN p_price DECIMAL(10,2),
    IN p_description VARCHAR(1000)
)
BEGIN
    UPDATE product
       SET name = p_name, price = p_price, description = p_description
     WHERE product_id = p_product_id;
    IF ROW_COUNT() = 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Product not found';
    END IF;
    COMMIT;
END$$

DELIMITER ;
