-- ============================================================================
-- SELLER FUNCTIONALITY DATABASE MIGRATION
-- ============================================================================
-- This script migrates an existing mini-amazon database to support
-- the new seller-side functionality.
--
-- Run this ONLY if you already have a database created with the old schema.
-- For new installations, use db/create.sql directly.
--
-- BACKUP YOUR DATABASE BEFORE RUNNING THIS SCRIPT!
-- ============================================================================

BEGIN;

-- ============================================================================
-- 1. ALTER USERS TABLE
-- ============================================================================
-- Add seller role and account management fields

ALTER TABLE Users 
  ADD COLUMN IF NOT EXISTS address TEXT,
  ADD COLUMN IF NOT EXISTS balance DECIMAL(12,2) DEFAULT 0.00,
  ADD COLUMN IF NOT EXISTS is_seller BOOLEAN DEFAULT FALSE;

COMMENT ON COLUMN Users.address IS 'User shipping/billing address';
COMMENT ON COLUMN Users.balance IS 'Account balance for purchases';
COMMENT ON COLUMN Users.is_seller IS 'Flag indicating if user can sell products';

-- ============================================================================
-- 2. ALTER PRODUCTS TABLE
-- ============================================================================
-- Add product metadata and creator tracking

ALTER TABLE Products
  ADD COLUMN IF NOT EXISTS description TEXT,
  ADD COLUMN IF NOT EXISTS image_url VARCHAR(512),
  ADD COLUMN IF NOT EXISTS creator_id INT REFERENCES Users(id);

COMMENT ON COLUMN Products.description IS 'Detailed product description';
COMMENT ON COLUMN Products.image_url IS 'URL to product image';
COMMENT ON COLUMN Products.creator_id IS 'User who created this product (only they can edit)';

-- ============================================================================
-- 3. ALTER INVENTORY TABLE
-- ============================================================================
-- Add seller-specific pricing

-- First, add the column as nullable
ALTER TABLE Inventory
  ADD COLUMN IF NOT EXISTS price DECIMAL(12,2);

-- Set a default price for existing rows (use product base price)
UPDATE Inventory i
SET price = p.price
FROM Products p
WHERE i.pid = p.id AND i.price IS NULL;

-- Now make it NOT NULL
ALTER TABLE Inventory
  ALTER COLUMN price SET NOT NULL;

-- Add constraints if they don't exist
DO $$ 
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint 
    WHERE conname = 'inventory_price_check' 
    AND conrelid = 'Inventory'::regclass
  ) THEN
    ALTER TABLE Inventory ADD CONSTRAINT inventory_price_check CHECK (price >= 0);
  END IF;
  
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint 
    WHERE conname = 'inventory_quantity_check' 
    AND conrelid = 'Inventory'::regclass
  ) THEN
    ALTER TABLE Inventory ADD CONSTRAINT inventory_quantity_check CHECK (quantity >= 0);
  END IF;
END $$;

COMMENT ON COLUMN Inventory.price IS 'Seller-specific price for this product (can differ from Products.price)';

-- ============================================================================
-- 4. VERIFY ORDERS & ORDERITEMS TABLES
-- ============================================================================
-- These should already exist from create.sql
-- Just verify the structure is compatible

DO $$
BEGIN
  -- Check if Orders table exists with required columns
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.columns 
    WHERE table_name = 'orders' AND column_name = 'buyer_id'
  ) THEN
    RAISE EXCEPTION 'Orders table missing or incompatible. Please check create.sql';
  END IF;

  -- Check if OrderItems table exists with required columns
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.columns 
    WHERE table_name = 'orderitems' AND column_name = 'seller_id'
  ) THEN
    RAISE EXCEPTION 'OrderItems table missing seller_id column. Please check create.sql';
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM information_schema.columns 
    WHERE table_name = 'orderitems' AND column_name = 'fulfilled_at'
  ) THEN
    RAISE EXCEPTION 'OrderItems table missing fulfilled_at column. Please check create.sql';
  END IF;
END $$;

-- ============================================================================
-- 5. CREATE/RECREATE SELLER ORDER SUMMARIES VIEW
-- ============================================================================
-- This view provides pre-aggregated seller-specific order data

DROP VIEW IF EXISTS SellerOrderSummaries CASCADE;

CREATE OR REPLACE VIEW SellerOrderSummaries AS
SELECT
    oi.seller_id,
    o.id AS order_id,
    o.created_at,
    o.buyer_id,
    o.ship_name, o.ship_addr1, o.ship_addr2, o.ship_city, o.ship_state, o.ship_postal, o.ship_country,
    COUNT(*) FILTER (WHERE oi.status <> 'canceled') AS item_count,
    SUM(oi.unit_price * oi.quantity) FILTER (WHERE oi.status <> 'canceled') AS total_amount,
    CASE
        WHEN BOOL_AND(oi.status = 'fulfilled') THEN 'fulfilled'::order_status
        WHEN BOOL_OR(oi.status = 'fulfilled') THEN 'partial'::order_status
        ELSE 'pending'::order_status
    END AS seller_status
FROM OrderItems oi
JOIN Orders o ON o.id = oi.order_id
GROUP BY oi.seller_id, o.id, o.created_at, o.buyer_id,
         o.ship_name, o.ship_addr1, o.ship_addr2, o.ship_city, o.ship_state, o.ship_postal, o.ship_country;

COMMENT ON VIEW SellerOrderSummaries IS 'Aggregated order data per seller for efficient querying';

-- ============================================================================
-- 6. UPDATE SAMPLE DATA (OPTIONAL)
-- ============================================================================
-- Uncomment the following to create test data

-- -- Make first user a seller
-- UPDATE Users SET is_seller = TRUE WHERE id = 1;
-- 
-- -- Create a sample product (if none exist)
-- INSERT INTO Products(name, description, price, creator_id, available)
-- VALUES('Sample Product', 'For testing seller functionality', 19.99, 1, TRUE)
-- ON CONFLICT (name) DO NOTHING;
-- 
-- -- Add sample inventory entry
-- INSERT INTO Inventory(sid, pid, quantity, price)
-- SELECT 1, p.id, 10, 24.99
-- FROM Products p
-- WHERE p.name = 'Sample Product'
-- ON CONFLICT (sid, pid) DO NOTHING;

-- ============================================================================
-- 7. VALIDATION CHECKS
-- ============================================================================
-- Verify migration was successful

DO $$
DECLARE
  user_cols_ok BOOLEAN;
  product_cols_ok BOOLEAN;
  inventory_cols_ok BOOLEAN;
BEGIN
  -- Check Users columns
  SELECT COUNT(*) = 3 INTO user_cols_ok
  FROM information_schema.columns
  WHERE table_name = 'users' 
    AND column_name IN ('address', 'balance', 'is_seller');
  
  -- Check Products columns
  SELECT COUNT(*) = 3 INTO product_cols_ok
  FROM information_schema.columns
  WHERE table_name = 'products' 
    AND column_name IN ('description', 'image_url', 'creator_id');
  
  -- Check Inventory columns
  SELECT COUNT(*) = 1 INTO inventory_cols_ok
  FROM information_schema.columns
  WHERE table_name = 'inventory' 
    AND column_name = 'price';
  
  IF NOT user_cols_ok THEN
    RAISE WARNING 'Users table migration incomplete';
  END IF;
  
  IF NOT product_cols_ok THEN
    RAISE WARNING 'Products table migration incomplete';
  END IF;
  
  IF NOT inventory_cols_ok THEN
    RAISE WARNING 'Inventory table migration incomplete';
  END IF;
  
  IF user_cols_ok AND product_cols_ok AND inventory_cols_ok THEN
    RAISE NOTICE 'Migration successful! All required columns added.';
  END IF;
END $$;

COMMIT;

-- ============================================================================
-- POST-MIGRATION STEPS
-- ============================================================================
-- 
-- 1. Mark sellers:
--    UPDATE Users SET is_seller = TRUE WHERE email = 'seller@example.com';
--
-- 2. Set prices for existing inventory:
--    UPDATE Inventory SET price = (SELECT price FROM Products WHERE id = pid);
--
-- 3. Test seller routes:
--    - Login as a seller user
--    - Navigate to /seller/inventory
--    - Try adding a product
--    - Try creating a new product
--    - Check /seller/orders
--
-- 4. Verify constraints:
--    - Try inserting negative quantity (should fail)
--    - Try inserting negative price (should fail)
--    - Try duplicate inventory entry (should fail)
--
-- ============================================================================
