USE ecommerce;

DELIMITER $$

DROP TRIGGER IF EXISTS trg_inventory_bu$$
CREATE TRIGGER trg_inventory_bu
BEFORE UPDATE ON inventory
FOR EACH ROW
BEGIN
    IF NEW.quantity_in_stock < 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Stock cannot go negative for this product';
    END IF;
    SET NEW.last_updated = NOW();
END$$

DROP TRIGGER IF EXISTS trg_order_item_subtotal_bi$$
CREATE TRIGGER trg_order_item_subtotal_bi
BEFORE INSERT ON order_item
FOR EACH ROW
BEGIN
    SET NEW.subtotal = NEW.quantity * NEW.unit_price;
END$$

DROP TRIGGER IF EXISTS trg_order_item_subtotal_bu$$
CREATE TRIGGER trg_order_item_subtotal_bu
BEFORE UPDATE ON order_item
FOR EACH ROW
BEGIN
    SET NEW.subtotal = NEW.quantity * NEW.unit_price;
END$$

DROP TRIGGER IF EXISTS trg_oi_total_ai$$
CREATE TRIGGER trg_oi_total_ai
AFTER INSERT ON order_item
FOR EACH ROW
BEGIN
    UPDATE orders
       SET total_amount = IFNULL((SELECT SUM(subtotal) FROM order_item WHERE order_id = NEW.order_id), 0)
     WHERE order_id = NEW.order_id;
END$$

DROP TRIGGER IF EXISTS trg_oi_total_au$$
CREATE TRIGGER trg_oi_total_au
AFTER UPDATE ON order_item
FOR EACH ROW
BEGIN
    UPDATE orders
       SET total_amount = IFNULL((SELECT SUM(subtotal) FROM order_item WHERE order_id = NEW.order_id), 0)
     WHERE order_id = NEW.order_id;
    IF OLD.order_id <> NEW.order_id THEN
        UPDATE orders
           SET total_amount = IFNULL((SELECT SUM(subtotal) FROM order_item WHERE order_id = OLD.order_id), 0)
         WHERE order_id = OLD.order_id;
    END IF;
END$$

DROP TRIGGER IF EXISTS trg_oi_total_ad$$
CREATE TRIGGER trg_oi_total_ad
AFTER DELETE ON order_item
FOR EACH ROW
BEGIN
    UPDATE orders
       SET total_amount = IFNULL((SELECT SUM(subtotal) FROM order_item WHERE order_id = OLD.order_id), 0)
     WHERE order_id = OLD.order_id;
END$$

DROP TRIGGER IF EXISTS trg_return_inventory_restore$$
CREATE TRIGGER trg_return_inventory_restore
AFTER UPDATE ON return_request
FOR EACH ROW
BEGIN
    IF NEW.status = 'APPROVED' AND OLD.status <> 'APPROVED' THEN
        UPDATE inventory i
        INNER JOIN order_item oi
            ON oi.product_id = i.product_id AND oi.order_item_id = NEW.order_item_id
           SET i.quantity_in_stock = i.quantity_in_stock + oi.quantity;
    END IF;
END$$

DELIMITER ;
