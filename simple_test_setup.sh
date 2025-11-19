#!/bin/bash
# Simple Test Setup - Works with existing CSV data
# This creates the database and adds test data via SQL instead of CSV

set -e

DB_NAME="${1:-mini_amazon}"
echo "🚀 Setting up test environment for: $DB_NAME"
echo ""

# Step 1: Create database with schema only (skip CSV loading)
echo "📦 Step 1: Creating database schema..."
cd "$(dirname "$0")/db"

# Drop and create database
dropdb --if-exists $DB_NAME
createdb $DB_NAME

# Load schema only
psql -af create.sql $DB_NAME

cd ..
echo "✅ Database schema created"
echo ""

# Step 2: Create test users directly via SQL
echo "👤 Step 2: Creating test users..."
psql $DB_NAME <<EOF
-- Create test seller user
INSERT INTO Users(email, password, firstname, lastname, address, balance, is_seller)
VALUES(
    'seller@test.com',
    'pbkdf2:sha256:600000\$salt\$hashvalue',
    'Test',
    'Seller',
    '123 Seller Street, Durham, NC 27701',
    100.00,
    TRUE
);

-- Create test buyer user  
INSERT INTO Users(email, password, firstname, lastname, address, balance, is_seller)
VALUES(
    'buyer@test.com',
    'pbkdf2:sha256:600000\$salt\$hashvalue',
    'Test',
    'Buyer',
    '456 Buyer Avenue, Raleigh, NC 27601',
    500.00,
    FALSE
);

SELECT 'Created users:' as message;
SELECT id, email, firstname, is_seller FROM Users;
EOF
echo "✅ Test users created"
echo ""

# Step 3: Create test products
echo "📦 Step 3: Creating test products..."
psql $DB_NAME <<EOF
INSERT INTO Products(name, description, price, image_url, available, creator_id)
VALUES
    ('Test Widget', 'A sample widget for testing seller features', 19.99, 'https://via.placeholder.com/150', TRUE, 1),
    ('Test Gadget', 'A sample gadget for testing inventory management', 29.99, 'https://via.placeholder.com/150', TRUE, 1),
    ('Test Gizmo', 'A sample gizmo available to add to inventory', 39.99, 'https://via.placeholder.com/150', TRUE, 1),
    ('Premium Widget', 'An advanced widget for testing', 59.99, NULL, TRUE, 1);

SELECT 'Created products:' as message;
SELECT id, name, price, creator_id FROM Products;
EOF
echo "✅ Test products created"
echo ""

# Step 4: Add sample inventory
echo "📊 Step 4: Adding sample inventory..."
psql $DB_NAME <<EOF
INSERT INTO Inventory(sid, pid, quantity, price)
VALUES
    (1, 1, 20, 22.99),  -- Seller has 20 Test Widgets at \$22.99
    (1, 2, 15, 35.00);  -- Seller has 15 Test Gadgets at \$35.00

SELECT 'Created inventory:' as message;
SELECT i.sid, u.email, p.name, i.quantity, i.price 
FROM Inventory i
JOIN Users u ON i.sid = u.id
JOIN Products p ON i.pid = p.id;
EOF
echo "✅ Sample inventory added"
echo ""

# Step 5: Create sample orders
echo "🛒 Step 5: Creating sample orders..."
psql $DB_NAME <<EOF
-- Create first order
INSERT INTO Orders(buyer_id, ship_name, ship_addr1, ship_city, ship_state, ship_postal, ship_country, status)
VALUES(2, 'John Doe', '123 Main Street', 'Durham', 'NC', '27701', 'US', 'pending')
RETURNING id;

-- Add line items for order 1
INSERT INTO OrderItems(order_id, line_no, seller_id, product_id, quantity, unit_price, status)
VALUES
    (1, 1, 1, 1, 2, 22.99, 'pending'),   -- 2 Test Widgets
    (1, 2, 1, 2, 1, 35.00, 'pending');   -- 1 Test Gadget

-- Deduct inventory for order 1
UPDATE Inventory SET quantity = quantity - 2 WHERE sid = 1 AND pid = 1;
UPDATE Inventory SET quantity = quantity - 1 WHERE sid = 1 AND pid = 2;

-- Create second order
INSERT INTO Orders(buyer_id, ship_name, ship_addr1, ship_city, ship_state, ship_postal, ship_country, status)
VALUES(2, 'Jane Smith', '456 Oak Avenue', 'Raleigh', 'NC', '27601', 'US', 'pending')
RETURNING id;

-- Add line items for order 2
INSERT INTO OrderItems(order_id, line_no, seller_id, product_id, quantity, unit_price, status)
VALUES
    (2, 1, 1, 1, 3, 22.99, 'pending');   -- 3 Test Widgets

-- Deduct inventory for order 2
UPDATE Inventory SET quantity = quantity - 3 WHERE sid = 1 AND pid = 1;

SELECT 'Created orders:' as message;
SELECT o.id, o.ship_name, COUNT(oi.line_no) as items
FROM Orders o
LEFT JOIN OrderItems oi ON o.id = oi.order_id
GROUP BY o.id, o.ship_name;
EOF
echo "✅ Sample orders created"
echo ""

# Step 6: Display summary
echo "📋 Final Summary:"
echo "=================="
psql $DB_NAME <<EOF
SELECT 'Users' as table_name, COUNT(*)::text as count FROM Users
UNION ALL
SELECT 'Sellers', COUNT(*)::text FROM Users WHERE is_seller = TRUE
UNION ALL
SELECT 'Products', COUNT(*)::text FROM Products
UNION ALL
SELECT 'Inventory Items', COUNT(*)::text FROM Inventory
UNION ALL
SELECT 'Orders', COUNT(*)::text FROM Orders
UNION ALL
SELECT 'Order Line Items', COUNT(*)::text FROM OrderItems;

SELECT '';
SELECT '📊 Current Inventory:' as info;
SELECT 
    u.email as seller,
    p.name as product,
    i.quantity as qty,
    '\$' || i.price::text as seller_price
FROM Inventory i
JOIN Users u ON i.sid = u.id
JOIN Products p ON i.pid = p.id;
EOF
echo ""

echo "✅ Test environment setup complete!"
echo ""
echo "📝 Test Credentials:"
echo "===================="
echo "🔑 Seller Account:"
echo "   Email: seller@test.com"
echo "   Password: password (you'll need to use the web UI to register first,"
echo "            or update the password hash in the database)"
echo ""
echo "🔑 Buyer Account:"
echo "   Email: buyer@test.com" 
echo "   Password: password"
echo ""
echo "🚀 Next Steps:"
echo "=============="
echo "1. Option A - Register via web UI:"
echo "   python3 amazon.py"
echo "   Go to http://localhost:5000/users/register"
echo "   Register with email: seller@test.com"
echo "   Then mark as seller:"
echo "   psql $DB_NAME -c \"UPDATE Users SET is_seller = TRUE WHERE email = 'seller@test.com';\""
echo ""
echo "2. Option B - Use existing test data:"
echo "   python3 amazon.py"
echo "   (Note: You'll need to hash a real password or use registration)"
echo ""
echo "3. Test the features:"
echo "   http://localhost:5000/seller/inventory"
echo "   http://localhost:5000/seller/orders"
echo ""
echo "🎉 Database ready for testing!"
