\COPY Users FROM 'Users.csv' WITH DELIMITER ',' NULL '' CSV
-- since id is auto-generated; we need the next command to adjust the counter
-- for auto-generation so next INSERT will not clash with ids loaded above:
SELECT pg_catalog.setval('public.users_id_seq',
                         (SELECT MAX(id)+1 FROM Users),
                         false);

--- For: Product Management ---
\COPY Categories FROM 'Categories.csv' WITH DELIMITER ',' NULL '' CSV
SELECT pg_catalog.setval('public.categories_id_seq',
                         (SELECT MAX(id)+1 FROM Categories),
                         false);

\COPY Products FROM 'Products.csv' WITH DELIMITER ',' NULL '' CSV
SELECT pg_catalog.setval('public.products_id_seq',
                         (SELECT MAX(id)+1 FROM Products),
                         false);

\COPY ProductImages FROM 'ProductImages.csv' WITH DELIMITER ',' NULL '' CSV
SELECT pg_catalog.setval('public.productimages_id_seq',
                         (SELECT MAX(id)+1 FROM ProductImages),
                         false);
--- End: Product Management ---

\COPY Wishes FROM 'Wishes.csv' WITH DELIMITER ',' NULL '' CSV
SELECT pg_catalog.setval('public.wishes_id_seq',
                         (SELECT MAX(id)+1 FROM Wishes),
                         false);

\COPY Purchases (id, uid, pid, time_purchased, shipping_status, delivery_date) FROM 'Purchases.csv' WITH DELIMITER ',' NULL '' CSV;
SELECT pg_catalog.setval('public.purchases_id_seq',
                         (SELECT MAX(id)+1 FROM Purchases),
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
                         (SELECT MAX(id)+1 FROM ProductFeedback),
                         false);

\COPY Inventory FROM 'Inventory.csv' WITH DELIMITER ',' NULL '' CSV;
SELECT pg_catalog.setval('public.inventory_id_seq',
                         (SELECT MAX(id)+1 FROM Inventory),
                         false);
 

\COPY Carts FROM 'Carts.csv' WITH DELIMITER ',' NULL '' CSV;