\COPY Users FROM 'Users.csv' WITH DELIMITER ',' NULL '' CSV
-- since id is auto-generated; we need the next command to adjust the counter
-- for auto-generation so next INSERT will not clash with ids loaded above:
SELECT pg_catalog.setval('public.users_id_seq',
                         (SELECT MAX(id)+1 FROM Users),
                         false);

\COPY Products FROM 'Products.csv' WITH DELIMITER ',' NULL '' CSV
SELECT pg_catalog.setval('public.products_id_seq',
                         (SELECT MAX(id)+1 FROM Products),
                         false);

-- Seed Orders and OrderItems (for seller orders feature)
\COPY Orders (id, buyer_id, created_at, ship_name, ship_addr1, ship_addr2, ship_city, ship_state, ship_postal, ship_country, status) FROM 'Orders.csv' WITH DELIMITER ',' NULL '' CSV;
SELECT pg_catalog.setval('public.orders_id_seq',
                         (SELECT COALESCE(MAX(id)+1, 1) FROM Orders),
                         false);

\COPY OrderItems (order_id, line_no, seller_id, product_id, quantity, unit_price, status, fulfilled_at) FROM 'OrderItems.csv' WITH DELIMITER ',' NULL '' CSV;

\COPY Purchases (id, uid, pid, time_purchased, shipping_status, delivery_date) FROM 'Purchases.csv' WITH DELIMITER ',' NULL '' CSV;
SELECT pg_catalog.setval('public.purchases_id_seq',
                         (SELECT MAX(id)+1 FROM Purchases),
                         false);

\COPY Feedback FROM 'Feedback.csv' WITH DELIMITER ',' NULL '' CSV;
SELECT pg_catalog.setval('public.feedback_id_seq',
                         (SELECT MAX(id)+1 FROM Feedback),
                         false);

\COPY Inventory FROM 'Inventory.csv' WITH DELIMITER ',' NULL '' CSV;

\COPY Carts FROM 'Carts.csv' WITH DELIMITER ',' NULL '' CSV