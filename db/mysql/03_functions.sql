USE ecommerce;

DELIMITER $$

DROP FUNCTION IF EXISTS get_cart_total$$
CREATE FUNCTION get_cart_total(p_cart_id BIGINT) RETURNS DECIMAL(14,2)
READS SQL DATA
BEGIN
    RETURN IFNULL((
        SELECT SUM(ci.quantity * p.price)
          FROM cart_item ci
          JOIN product p ON ci.product_id = p.product_id
         WHERE ci.cart_id = p_cart_id
    ), 0);
END$$

DROP FUNCTION IF EXISTS check_stock_availability$$
CREATE FUNCTION check_stock_availability(p_product_id BIGINT, p_qty INT) RETURNS VARCHAR(20)
READS SQL DATA
BEGIN
    DECLARE v_stock INT;
    SELECT quantity_in_stock INTO v_stock FROM inventory WHERE product_id = p_product_id LIMIT 1;
    IF v_stock IS NULL THEN RETURN 'NOT_FOUND'; END IF;
    IF v_stock >= p_qty THEN RETURN 'AVAILABLE'; ELSE RETURN 'INSUFFICIENT'; END IF;
END$$

DELIMITER ;
