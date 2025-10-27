\COPY Users FROM 'data/Users.csv' WITH DELIMITER ',' NULL '' CSV
-- since id is auto-generated; we need the next command to adjust the counter
-- for auto-generation so next INSERT will not clash with ids loaded above:
SELECT pg_catalog.setval('public.users_id_seq',
                         (SELECT MAX(id)+1 FROM Users),
                         false);

\COPY Products FROM 'data/Products.csv' WITH DELIMITER ',' NULL '' CSV
SELECT pg_catalog.setval('public.products_id_seq',
                         (SELECT MAX(id)+1 FROM Products),
                         false);

\COPY Purchases FROM 'data/Purchases.csv' WITH DELIMITER ',' NULL '' CSV
SELECT pg_catalog.setval('public.purchases_id_seq',
                         (SELECT MAX(id)+1 FROM Purchases),
                         false);
\COPY Feedback FROM 'data/Feedback.csv' WITH DELIMITER ',' NULL '' CSV
SELECT pg_catalog.setval('public.feedback_id_seq',
                         (SELECT MAX(id)+1 FROM Feedback),
                         false);
\COPY Inventory FROM 'Inventory.csv' WITH DELIMITER ',' NULL '' CSV
