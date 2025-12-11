\COPY Users FROM 'Users.csv' WITH DELIMITER ',' NULL '' CSV
SELECT pg_catalog.setval('public.users_id_seq',
                         (SELECT COALESCE(MAX(id)+1, 1) FROM Users),
                         false);

--- Product Management ---
\COPY Categories FROM 'Categories.csv' WITH DELIMITER ',' NULL '' CSV
SELECT pg_catalog.setval('public.categories_id_seq',
                         (SELECT COALESCE(MAX(id)+1, 1) FROM Categories),
                         false);

\COPY Products FROM 'Products.csv' WITH DELIMITER ',' NULL '' CSV
SELECT pg_catalog.setval('public.products_id_seq',
                         (SELECT COALESCE(MAX(id)+1, 1) FROM Products),
                         false);

\COPY ProductTags FROM 'ProductTags.csv' WITH DELIMITER ',' NULL '' CSV
SELECT pg_catalog.setval('public.producttags_id_seq',
                         (SELECT COALESCE(MAX(id)+1, 1) FROM ProductTags),
                         false);

\COPY ProductImages FROM 'ProductImages.csv' WITH DELIMITER ',' NULL '' CSV
SELECT pg_catalog.setval('public.productimages_id_seq',
                         (SELECT COALESCE(MAX(id)+1, 1) FROM ProductImages),
                         false);
--- End Product Management ---

\COPY Wishes FROM 'Wishes.csv' WITH DELIMITER ',' NULL '' CSV
SELECT pg_catalog.setval('public.wishes_id_seq',
                         (SELECT COALESCE(MAX(id)+1, 1) FROM Wishes),
                         false);

\COPY Purchases (id, uid, pid, time_purchased, shipping_status, delivery_date) FROM 'Purchases.csv' WITH DELIMITER ',' NULL '' CSV;
SELECT pg_catalog.setval('public.purchases_id_seq',
                         (SELECT COALESCE(MAX(id)+1, 1) FROM Purchases),
                         false);
-- Load ProductFeedback, keeping only the most recent review per user-product pair
CREATE TEMP TABLE temp_productfeedback (id INT, uid INT, pid INT, rating INT, review_text TEXT, time_submitted timestamp);
\COPY temp_productfeedback FROM 'ProductFeedback.csv' WITH DELIMITER ',' NULL '' CSV;

-- Insert only the most recent review per (uid, pid) combination
INSERT INTO ProductFeedback (uid, pid, rating, review_text, time_submitted)
SELECT DISTINCT ON (uid, pid) uid, pid, rating, review_text, time_submitted
FROM temp_productfeedback
ORDER BY uid, pid, time_submitted DESC;

DROP TABLE temp_productfeedback;

SELECT pg_catalog.setval('public.productfeedback_id_seq',
                         (SELECT COALESCE(MAX(id)+1, 1) FROM ProductFeedback),
                         false);

-- Load SellerFeedback, keeping only the most recent review per user-seller pair
CREATE TEMP TABLE temp_sellerfeedback (uid INT, sid INT, rating INT, review_text TEXT, time_submitted timestamp);
\COPY temp_sellerfeedback FROM 'SellerFeedback.csv' WITH DELIMITER ',' NULL '' CSV;

-- Insert most recent review per (uid, sid) combination to satisfy PK
INSERT INTO SellerFeedback (uid, sid, rating, review_text, time_submitted)
SELECT DISTINCT ON (uid, sid) uid, sid, rating, review_text, time_submitted
FROM temp_sellerfeedback
ORDER BY uid, sid, time_submitted DESC;

DROP TABLE temp_sellerfeedback;

\COPY Inventory FROM 'Inventory.csv' WITH DELIMITER ',' NULL '' CSV;
SELECT pg_catalog.setval('public.inventory_id_seq',
                         (SELECT COALESCE(MAX(id)+1, 1) FROM Inventory),
                         false);

\COPY Carts FROM 'Carts.csv' WITH DELIMITER ',' NULL '' CSV;

\COPY Orders (id, buyer_id, created_at, ship_name, ship_addr1, ship_addr2, ship_city, ship_state, ship_postal, ship_country, status) FROM 'Orders.csv' WITH DELIMITER ',' NULL '' CSV;
SELECT pg_catalog.setval('public.orders_id_seq',
                         (SELECT COALESCE(MAX(id)+1, 1) FROM Orders),
                         false);

\COPY OrderItems (order_id, line_no, seller_id, product_id, quantity, unit_price, status, fulfilled_at) FROM 'OrderItems.csv' WITH DELIMITER ',' NULL '' CSV;
\COPY Coupons (code, description, discount_type, discount_value, scope, scope_id, min_purchase, max_discount, valid_from, valid_until, usage_limit, usage_count, is_active, created_at) FROM 'Coupons.csv' WITH DELIMITER ',' NULL '' CSV;
SELECT pg_catalog.setval('public.coupons_id_seq',
                         (SELECT COALESCE(MAX(id)+1, 1) FROM Coupons),
                         false);
