-- Database Exploration Queries
-- Run these queries in psql to get familiar with the database structure
-- Usage: psql amazon -f explore.sql
-- Or copy/paste individual queries into psql

-- ============================================
-- 1. DATABASE STRUCTURE OVERVIEW
-- ============================================

-- List all tables
\dt

-- Show table schemas
\d Users
\d Products
\d Categories
\d Purchases
\d Wishes
\d Inventory
\d Feedback
\d Carts

-- ============================================
-- 2. BASIC DATA EXPLORATION
-- ============================================

-- Count records in each table
SELECT 'Users' as table_name, COUNT(*) as count FROM Users
UNION ALL
SELECT 'Products', COUNT(*) FROM Products
UNION ALL
SELECT 'Categories', COUNT(*) FROM Categories
UNION ALL
SELECT 'Purchases', COUNT(*) FROM Purchases
UNION ALL
SELECT 'Wishes', COUNT(*) FROM Wishes
UNION ALL
SELECT 'Inventory', COUNT(*) FROM Inventory
UNION ALL
SELECT 'Feedback', COUNT(*) FROM Feedback
UNION ALL
SELECT 'Carts', COUNT(*) FROM Carts;

-- ============================================
-- 3. USERS TABLE
-- ============================================

-- View all users (without passwords)
SELECT id, email, firstname, lastname FROM Users LIMIT 10;

-- Count total users
SELECT COUNT(*) as total_users FROM Users;

-- ============================================
-- 4. PRODUCTS & CATEGORIES
-- ============================================

-- View all categories
SELECT * FROM Categories;

-- View products with their categories
SELECT 
    p.id, 
    p.name, 
    c.name as category, 
    p.price, 
    p.available
FROM Products p
JOIN Categories c ON p.cid = c.id
ORDER BY p.price DESC
LIMIT 20;

-- Count products per category
SELECT 
    c.name as category,
    COUNT(p.id) as product_count,
    AVG(p.price) as avg_price
FROM Categories c
LEFT JOIN Products p ON c.id = p.cid
GROUP BY c.id, c.name
ORDER BY product_count DESC;

-- Available vs unavailable products
SELECT 
    available,
    COUNT(*) as count,
    AVG(price) as avg_price
FROM Products
GROUP BY available;

-- ============================================
-- 5. PURCHASES
-- ============================================

-- Recent purchases with user and product info
SELECT 
    pu.id,
    u.email,
    p.name as product_name,
    pu.time_purchased,
    pu.shipping_status,
    pu.delivery_date
FROM Purchases pu
JOIN Users u ON pu.uid = u.id
JOIN Products p ON pu.pid = p.id
ORDER BY pu.time_purchased DESC
LIMIT 10;

-- Purchases by user
SELECT 
    u.email,
    COUNT(pu.id) as purchase_count
FROM Users u
LEFT JOIN Purchases pu ON u.id = pu.uid
GROUP BY u.id, u.email
ORDER BY purchase_count DESC
LIMIT 10;

-- ============================================
-- 6. WISHLIST (Wishes)
-- ============================================

-- Wishlist items with user and product info
SELECT 
    w.id,
    u.email,
    p.name as product_name,
    p.price,
    w.time_added
FROM Wishes w
JOIN Users u ON w.uid = u.id
JOIN Products p ON w.pid = p.id
ORDER BY w.time_added DESC
LIMIT 10;

-- Users with most wishlist items
SELECT 
    u.email,
    COUNT(w.id) as wishlist_count
FROM Users u
LEFT JOIN Wishes w ON u.id = w.uid
GROUP BY u.id, u.email
ORDER BY wishlist_count DESC
LIMIT 10;

-- ============================================
-- 7. INVENTORY
-- ============================================

-- Inventory by seller
SELECT 
    u.email as seller_email,
    p.name as product_name,
    i.quantity
FROM Inventory i
JOIN Users u ON i.sid = u.id
JOIN Products p ON i.pid = p.id
ORDER BY i.quantity DESC
LIMIT 20;

-- Total inventory value by seller
SELECT 
    u.email as seller_email,
    COUNT(DISTINCT i.pid) as products_sold,
    SUM(i.quantity) as total_quantity,
    SUM(i.quantity * p.price) as total_value
FROM Inventory i
JOIN Users u ON i.sid = u.id
JOIN Products p ON i.pid = p.id
GROUP BY u.id, u.email
ORDER BY total_value DESC;

-- ============================================
-- 8. FEEDBACK/REVIEWS
-- ============================================

-- Recent reviews
SELECT 
    f.id,
    u.email,
    p.name as product_name,
    f.rating,
    f.review_text,
    f.time_submitted
FROM Feedback f
JOIN Users u ON f.uid = u.id
JOIN Products p ON f.pid = p.id
ORDER BY f.time_submitted DESC
LIMIT 10;

-- Average rating per product
SELECT 
    p.name,
    COUNT(f.id) as review_count,
    ROUND(AVG(f.rating), 2) as avg_rating
FROM Products p
LEFT JOIN Feedback f ON p.id = f.pid
GROUP BY p.id, p.name
HAVING COUNT(f.id) > 0
ORDER BY avg_rating DESC, review_count DESC
LIMIT 10;

-- ============================================
-- 9. CARTS
-- ============================================

-- Shopping carts with user and product info
SELECT 
    u.email,
    p.name as product_name,
    p.price,
    c.quantity,
    (p.price * c.quantity) as line_total
FROM Carts c
JOIN Users u ON c.uid = u.id
JOIN Products p ON c.pid = p.id
ORDER BY u.email
LIMIT 20;

-- Cart totals by user
SELECT 
    u.email,
    COUNT(c.pid) as items_in_cart,
    SUM(c.quantity) as total_quantity,
    SUM(p.price * c.quantity) as cart_total
FROM Carts c
JOIN Users u ON c.uid = u.id
JOIN Products p ON c.pid = p.id
GROUP BY u.id, u.email
ORDER BY cart_total DESC;

-- ============================================
-- 10. USEFUL RELATIONSHIPS
-- ============================================

-- Products that are in carts, wishlists, and have been purchased
SELECT 
    p.name,
    COUNT(DISTINCT c.uid) as in_carts,
    COUNT(DISTINCT w.uid) as in_wishlists,
    COUNT(DISTINCT pu.uid) as times_purchased
FROM Products p
LEFT JOIN Carts c ON p.id = c.pid
LEFT JOIN Wishes w ON p.id = w.pid
LEFT JOIN Purchases pu ON p.id = pu.pid
GROUP BY p.id, p.name
ORDER BY times_purchased DESC, in_carts DESC
LIMIT 10;

-- ============================================
-- 11. QUICK STATS SUMMARY
-- ============================================

SELECT 
    'Total Users' as metric,
    COUNT(*)::text as value
FROM Users
UNION ALL
SELECT 
    'Total Products',
    COUNT(*)::text
FROM Products
UNION ALL
SELECT 
    'Total Purchases',
    COUNT(*)::text
FROM Purchases
UNION ALL
SELECT 
    'Total Wishlist Items',
    COUNT(*)::text
FROM Wishes
UNION ALL
SELECT 
    'Total Reviews',
    COUNT(*)::text
FROM Feedback
UNION ALL
SELECT 
    'Avg Product Price',
    '$' || ROUND(AVG(price), 2)::text
FROM Products
UNION ALL
SELECT 
    'Avg Rating',
    ROUND(AVG(rating), 2)::text
FROM Feedback;

