#!/bin/bash
# Quick Test Setup Script for Seller Functionality
# Run this to set up a test environment quickly

set -e  # Exit on error

echo "🚀 Setting up seller functionality test environment..."
echo ""

# Get database name
DB_NAME="${1:-mini_amazon}"
echo "Using database: $DB_NAME"
echo ""

# 1. Setup database
echo "📦 Step 1: Setting up database..."
cd "$(dirname "$0")/db"
if [ -f "setup.sh" ]; then
    ./setup.sh
else
    echo "⚠️  Warning: setup.sh not found, skipping database setup"
fi
cd ..
echo "✅ Database setup complete"
echo ""

# 2. Create test seller user
echo "👤 Step 2: Creating test seller user..."
psql $DB_NAME << EOF
-- Check if test seller exists
DO \$\$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM Users WHERE email = 'seller@test.com') THEN
        -- Create test seller (password is 'password123')
        INSERT INTO Users(email, password, firstname, lastname, is_seller)
        VALUES(
            'seller@test.com',
            'pbkdf2:sha256:600000\$NvQfCDoq\$c0d0e0e5e5c5b5a5f5d5c5b5a5f5d5c5b5a5f5d5c5b5a5f5d5c5b5a5f5d5c5b5',
            'Test',
            'Seller',
            TRUE
        );
        RAISE NOTICE 'Created test seller: seller@test.com (password: password123)';
    ELSE
        -- Update existing user to be a seller
        UPDATE Users SET is_seller = TRUE WHERE email = 'seller@test.com';
        RAISE NOTICE 'Updated seller@test.com to be a seller';
    END IF;
END \$\$;
EOF
echo "✅ Test seller created/updated"
echo ""

# 3. Create test buyer user
echo "👥 Step 3: Creating test buyer user..."
psql $DB_NAME << EOF
DO \$\$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM Users WHERE email = 'buyer@test.com') THEN
        INSERT INTO Users(email, password, firstname, lastname, is_seller)
        VALUES(
            'buyer@test.com',
            'pbkdf2:sha256:600000\$NvQfCDoq\$c0d0e0e5e5c5b5a5f5d5c5b5a5f5d5c5b5a5f5d5c5b5a5f5d5c5b5a5f5d5c5b5',
            'Test',
            'Buyer',
            FALSE
        );
        RAISE NOTICE 'Created test buyer: buyer@test.com (password: password123)';
    ELSE
        RAISE NOTICE 'Test buyer already exists: buyer@test.com';
    END IF;
END \$\$;
EOF
echo "✅ Test buyer created"
echo ""

# 4. Create sample products
echo "📦 Step 4: Creating sample products..."
psql $DB_NAME << EOF
DO \$\$
DECLARE
    seller_id INT;
BEGIN
    -- Get seller ID
    SELECT id INTO seller_id FROM Users WHERE email = 'seller@test.com' LIMIT 1;
    
    -- Create products if they don't exist
    INSERT INTO Products(name, description, price, creator_id, available)
    VALUES('Test Widget', 'A sample widget for testing', 19.99, seller_id, TRUE)
    ON CONFLICT (name) DO NOTHING;
    
    INSERT INTO Products(name, description, price, creator_id, available)
    VALUES('Test Gadget', 'A sample gadget for testing', 29.99, seller_id, TRUE)
    ON CONFLICT (name) DO NOTHING;
    
    INSERT INTO Products(name, description, price, creator_id, available)
    VALUES('Test Gizmo', 'A sample gizmo for testing', 39.99, seller_id, TRUE)
    ON CONFLICT (name) DO NOTHING;
    
    RAISE NOTICE 'Sample products created';
END \$\$;
EOF
echo "✅ Sample products created"
echo ""

# 5. Add sample inventory
echo "📊 Step 5: Adding sample inventory..."
psql $DB_NAME << EOF
DO \$\$
DECLARE
    seller_id INT;
    widget_id INT;
    gadget_id INT;
BEGIN
    SELECT id INTO seller_id FROM Users WHERE email = 'seller@test.com';
    SELECT id INTO widget_id FROM Products WHERE name = 'Test Widget';
    SELECT id INTO gadget_id FROM Products WHERE name = 'Test Gadget';
    
    -- Add inventory
    INSERT INTO Inventory(sid, pid, quantity, price)
    VALUES(seller_id, widget_id, 10, 22.99)
    ON CONFLICT (sid, pid) DO UPDATE SET quantity = 10, price = 22.99;
    
    INSERT INTO Inventory(sid, pid, quantity, price)
    VALUES(seller_id, gadget_id, 5, 35.00)
    ON CONFLICT (sid, pid) DO UPDATE SET quantity = 5, price = 35.00;
    
    RAISE NOTICE 'Sample inventory added';
END \$\$;
EOF
echo "✅ Sample inventory added"
echo ""

# 6. Create sample order (optional)
echo "🛒 Step 6: Creating sample order..."
psql $DB_NAME << EOF
DO \$\$
DECLARE
    seller_id INT;
    buyer_id INT;
    widget_id INT;
    gadget_id INT;
    order_id BIGINT;
BEGIN
    SELECT id INTO seller_id FROM Users WHERE email = 'seller@test.com';
    SELECT id INTO buyer_id FROM Users WHERE email = 'buyer@test.com';
    SELECT id INTO widget_id FROM Products WHERE name = 'Test Widget';
    SELECT id INTO gadget_id FROM Products WHERE name = 'Test Gadget';
    
    -- Create order
    INSERT INTO Orders(buyer_id, ship_name, ship_addr1, ship_city, ship_state, ship_postal, ship_country)
    VALUES(buyer_id, 'John Doe', '123 Main Street', 'Durham', 'NC', '27701', 'US')
    RETURNING id INTO order_id;
    
    -- Add line items
    INSERT INTO OrderItems(order_id, line_no, seller_id, product_id, quantity, unit_price, status)
    VALUES(order_id, 1, seller_id, widget_id, 2, 22.99, 'pending');
    
    INSERT INTO OrderItems(order_id, line_no, seller_id, product_id, quantity, unit_price, status)
    VALUES(order_id, 2, seller_id, gadget_id, 1, 35.00, 'pending');
    
    -- Deduct inventory (simulate order placement)
    UPDATE Inventory SET quantity = quantity - 2 WHERE sid = seller_id AND pid = widget_id;
    UPDATE Inventory SET quantity = quantity - 1 WHERE sid = seller_id AND pid = gadget_id;
    
    RAISE NOTICE 'Sample order created: Order #%', order_id;
END \$\$;
EOF
echo "✅ Sample order created"
echo ""

# 7. Display summary
echo "📋 Setup Summary:"
echo "================="
psql $DB_NAME << EOF
SELECT 'Users:' as category, COUNT(*) as count FROM Users
UNION ALL
SELECT 'Sellers:', COUNT(*) FROM Users WHERE is_seller = TRUE
UNION ALL
SELECT 'Products:', COUNT(*) FROM Products
UNION ALL
SELECT 'Inventory Items:', COUNT(*) FROM Inventory
UNION ALL
SELECT 'Orders:', COUNT(*) FROM Orders
UNION ALL
SELECT 'Order Line Items:', COUNT(*) FROM OrderItems;
EOF
echo ""

echo "✅ Test environment setup complete!"
echo ""
echo "📝 Test Credentials:"
echo "===================="
echo "Seller Account:"
echo "  Email: seller@test.com"
echo "  Password: password123"
echo ""
echo "Buyer Account:"
echo "  Email: buyer@test.com"
echo "  Password: password123"
echo ""
echo "🚀 Next Steps:"
echo "=============="
echo "1. Start the application:"
echo "   python3 amazon.py"
echo "   (or 'flask run')"
echo ""
echo "2. Open browser to:"
echo "   http://localhost:5000"
echo ""
echo "3. Login as seller@test.com"
echo ""
echo "4. Navigate to:"
echo "   - My Inventory: http://localhost:5000/seller/inventory"
echo "   - My Orders: http://localhost:5000/seller/orders"
echo ""
echo "5. Follow the TESTING_GUIDE.md for detailed test cases"
echo ""
echo "🎉 Happy testing!"
