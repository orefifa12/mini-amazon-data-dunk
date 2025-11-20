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

\COPY Feedback FROM 'Feedback.csv' WITH DELIMITER ',' NULL '' CSV;
SELECT pg_catalog.setval('public.feedback_id_seq',
                         (SELECT COALESCE(MAX(id)+1, 1) FROM Feedback),
                         false);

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
