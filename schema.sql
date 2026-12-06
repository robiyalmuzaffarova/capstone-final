-- =====================================================================
-- Small Shop Inventory Management System
-- System Analysis and Design - 2nd Mini Project
-- Database schema and sample data (MySQL 8.4)
-- =====================================================================

DROP DATABASE IF EXISTS shop_inventory;
CREATE DATABASE shop_inventory
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_0900_ai_ci;
USE shop_inventory;

-- ---------------------------------------------------------------------
-- Table 1: supplier
-- Stores the companies that deliver goods to the shop.
-- ---------------------------------------------------------------------
CREATE TABLE supplier (
    supplier_id   INT AUTO_INCREMENT PRIMARY KEY,
    name          VARCHAR(100) NOT NULL,
    phone         VARCHAR(30),
    email         VARCHAR(100),
    address       VARCHAR(200)
);

-- ---------------------------------------------------------------------
-- Table 2: product
-- One row per item sold in the shop.
-- quantity      = units currently in stock
-- reorder_level = the threshold that triggers a low-stock warning
-- ---------------------------------------------------------------------
CREATE TABLE product (
    product_id    INT AUTO_INCREMENT PRIMARY KEY,
    name          VARCHAR(100) NOT NULL,
    category      VARCHAR(50)  NOT NULL,
    price         DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    quantity      INT NOT NULL DEFAULT 0,
    reorder_level INT NOT NULL DEFAULT 5,
    supplier_id   INT,
    CONSTRAINT fk_product_supplier
        FOREIGN KEY (supplier_id) REFERENCES supplier(supplier_id)
        ON DELETE SET NULL,
    CONSTRAINT chk_quantity_not_negative CHECK (quantity >= 0),
    CONSTRAINT chk_price_not_negative    CHECK (price >= 0)
);

-- ---------------------------------------------------------------------
-- Table 3: stock_movement
-- Audit trail. Every stock-in (delivery) and stock-out (sale) is logged
-- here, so the shop can see the history behind the current quantity.
-- ---------------------------------------------------------------------
CREATE TABLE stock_movement (
    movement_id   INT AUTO_INCREMENT PRIMARY KEY,
    product_id    INT NOT NULL,
    movement_type ENUM('IN','OUT') NOT NULL,
    quantity      INT NOT NULL,
    movement_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    note          VARCHAR(200),
    CONSTRAINT fk_movement_product
        FOREIGN KEY (product_id) REFERENCES product(product_id)
        ON DELETE CASCADE,
    CONSTRAINT chk_movement_qty_positive CHECK (quantity > 0)
);

-- ---------------------------------------------------------------------
-- Table 4: user
-- Staff accounts. There is no public registration: the shop owner
-- creates the accounts, so this table is only ever read at login.
-- password_hash holds 'salt$hash' produced by PBKDF2-HMAC-SHA256.
-- ---------------------------------------------------------------------
CREATE TABLE `user` (
    user_id       INT AUTO_INCREMENT PRIMARY KEY,
    username      VARCHAR(50)  NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name     VARCHAR(100) NOT NULL,
    role          ENUM('owner','staff') NOT NULL DEFAULT 'staff',
    is_active     BOOLEAN NOT NULL DEFAULT TRUE,
    created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_login    DATETIME NULL
);

CREATE INDEX idx_product_category  ON product(category);
CREATE INDEX idx_movement_product  ON stock_movement(product_id);
CREATE INDEX idx_movement_date     ON stock_movement(movement_date);

-- =====================================================================
-- Sample data
-- =====================================================================

-- Staff accounts.
--
-- Team accounts:   robiya / robiya123                    (owner - full access)
--                  muxabbat / muxabbat123                (staff)
--                  munisa / munisa123                    (staff)
--                  mushtariy / mushtariy123              (staff)
--
-- Spare demo accounts: owner / owner123   (owner)
--                      jisoo / staff123   (staff)
--
-- Only the salted PBKDF2 hash is stored - never the password itself.
-- The hashes below were produced by auth.hash_password().
INSERT INTO `user` (username, password_hash, full_name, role) VALUES
('robiya', '4c26472907a9f65227fdcffb552ed6f4$b018adc916f030cfbd17ffab1b85812a79259aa08cf9f526dcb8091d7ce0bfcf', 'Robiya Muzaffarova', 'owner'),
('muxabbat', '8aafa5d4fc77bdca148d4220ba302b53$cb66b290a623b41f434b89747140dd93eabc0e3ab1e29cbb2723634d459d35aa', 'Muxabbat Amankeldiyeva', 'staff'),
('munisa', '00a3ab2f37e5aec0055fea89d5bd078c$aa46b73d26c4d7924e58f1aed6616f4360ae9f36e12d204ff32a464ac5611509', 'Munisa Tojiboyeva', 'staff'),
('mushtariy', '0586390283545334f7135e931a6808cd$b70b1c97f74b695b0adb93de0178d703299f5552fe91c358e19646207b9eae23', 'Mushtariy Rustamova', 'staff'),
('owner', '5daa68a75fb355aad0fbf296ae545fc5$da150daf4e64641fb0cea5e5ca9c22f867780f0efbd1837c290da11124b9d2c8', 'Park Min-jun', 'owner'),
('jisoo', '533de082e5c75d60e0a3a6a277a14dcd$7c25e02f4e769b6290a08cd3dbd4cdc65ae324141cff7d2ea7d4ca43a9b3459d', 'Kim Ji-soo', 'staff');

INSERT INTO supplier (name, phone, email, address) VALUES
('Hanyang Stationery Co.', '02-555-1021', 'sales@hanyangstat.co.kr',  '45 Mapo-daero, Seoul'),
('Seoul Snack Distributors','02-555-7788', 'order@seoulsnack.co.kr',   '12 Gangnam-daero, Seoul'),
('Daehan Office Supplies',  '031-440-2200','contact@daehanoffice.kr',  '88 Jungang-ro, Suwon'),
('Green Life Trading',      '051-700-3344','info@greenlife.kr',        '210 Haeundae-ro, Busan');

INSERT INTO product (name, category, price, quantity, reorder_level, supplier_id) VALUES
('A4 Notebook 100p',     'Stationery', 3500.00,  48,  15, 1),
('Ballpoint Pen (Blue)', 'Stationery',  800.00, 120,  40, 1),
('Mechanical Pencil',    'Stationery', 2200.00,   9,  20, 1),   -- LOW
('Highlighter Set 5ea',  'Stationery', 6500.00,  27,  10, 1),
('Sticky Notes 3x3',     'Stationery', 1800.00,   6,  25, 3),   -- LOW
('A4 Copy Paper 500s',   'Office',     5900.00,  33,  12, 3),
('Stapler Medium',       'Office',     7800.00,  14,   5, 3),
('Printer Ink Black',    'Office',    24000.00,   3,   8, 3),   -- LOW
('Desk Organizer',       'Office',    12500.00,  11,   6, 3),
('Potato Chips 60g',     'Snack',      1500.00,  85,  30, 2),
('Chocolate Bar 40g',    'Snack',      1200.00,  18,  25, 2),   -- LOW
('Instant Coffee Stick', 'Snack',       400.00, 240,  60, 2),
('Bottled Water 500ml',  'Beverage',    900.00,  96,  48, 2),
('Orange Juice 350ml',   'Beverage',   2100.00,  22,  20, 2),
('Green Tea Bottle',     'Beverage',   1700.00,   7,  18, 4),   -- LOW
('Eco Tote Bag',         'Lifestyle',  8900.00,  16,   5, 4),
('Reusable Straw Set',   'Lifestyle',  4300.00,   4,  10, 4),   -- LOW
('Hand Sanitizer 50ml',  'Lifestyle',  3200.00,  41,  15, 4);

-- A short movement history so the Reports tab has something to show.
INSERT INTO stock_movement (product_id, movement_type, quantity, movement_date, note) VALUES
( 1, 'IN',  60, '2026-11-24 09:15:00', 'Opening delivery'),
( 1, 'OUT', 12, '2026-11-26 14:02:00', 'Counter sales'),
( 2, 'IN', 150, '2026-11-24 09:15:00', 'Opening delivery'),
( 2, 'OUT', 30, '2026-11-27 17:40:00', 'Bulk order - school'),
( 3, 'IN',  40, '2026-11-24 09:20:00', 'Opening delivery'),
( 3, 'OUT', 31, '2026-11-28 11:25:00', 'Counter sales'),
( 5, 'IN',  30, '2026-11-25 10:05:00', 'Restock'),
( 5, 'OUT', 24, '2026-11-29 16:10:00', 'Counter sales'),
( 6, 'IN',  40, '2026-11-25 10:05:00', 'Restock'),
( 6, 'OUT',  7, '2026-11-30 12:30:00', 'Office order'),
( 8, 'IN',  10, '2026-11-25 10:10:00', 'Restock'),
( 8, 'OUT',  7, '2026-11-30 15:45:00', 'Office order'),
(10, 'IN', 100, '2026-11-26 08:50:00', 'Weekly snack delivery'),
(10, 'OUT', 15, '2026-12-01 13:20:00', 'Counter sales'),
(11, 'IN',  40, '2026-11-26 08:50:00', 'Weekly snack delivery'),
(11, 'OUT', 22, '2026-12-01 13:25:00', 'Counter sales'),
(12, 'IN', 300, '2026-11-26 08:55:00', 'Weekly snack delivery'),
(12, 'OUT', 60, '2026-12-01 13:30:00', 'Counter sales'),
(13, 'IN', 120, '2026-11-27 09:00:00', 'Beverage delivery'),
(13, 'OUT', 24, '2026-12-01 18:05:00', 'Counter sales'),
(15, 'IN',  30, '2026-11-27 09:00:00', 'Beverage delivery'),
(15, 'OUT', 23, '2026-12-01 18:10:00', 'Counter sales'),
(17, 'IN',  20, '2026-11-28 10:30:00', 'Eco product launch'),
(17, 'OUT', 16, '2026-12-01 19:00:00', 'Promotion sales');
