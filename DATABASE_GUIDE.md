# Database Exploration Guide

This guide will help you get familiar with the database structure and data.

## Quick Start

### 1. Connect to the Database

Open a terminal and run:
```bash
psql amazon
```

This will connect you to the PostgreSQL database. You'll see a prompt like:
```
amazon=#
```

### 2. Basic psql Commands

Once connected, here are some essential commands:

```sql
-- List all tables
\dt

-- Describe a table structure
\d Users
\d Products
\d Purchases

-- Show all columns of a table
\d+ Users

-- Exit psql
\q

-- Get help
\?
```

### 3. Run Exploration Queries

You can run the pre-made exploration queries in two ways:

**Option A: Run the entire file**
```bash
psql amazon -f db/explore.sql
```

**Option B: Copy/paste individual queries**
1. Open `db/explore.sql` in an editor
2. Copy a query section
3. Paste it into your `psql` session

## Database Schema Overview

The database has 8 main tables:

1. **Users** - User accounts (id, email, password, firstname, lastname)
2. **Categories** - Product categories (id, name)
3. **Products** - Product catalog (id, name, cid, price, available)
4. **Purchases** - Purchase history (id, uid, pid, time_purchased, shipping_status, delivery_date)
5. **Wishes** - Wishlist items (id, uid, pid, time_added)
6. **Inventory** - Seller inventory (sid, pid, quantity)
7. **Feedback** - Product reviews (id, uid, pid, rating, review_text, time_submitted)
8. **Carts** - Shopping carts (uid, pid, quantity)

## Quick Queries to Try

### See what data you have
```sql
-- Count records in each table
SELECT 'Users' as table_name, COUNT(*) FROM Users
UNION ALL SELECT 'Products', COUNT(*) FROM Products
UNION ALL SELECT 'Purchases', COUNT(*) FROM Purchases;
```

### View sample products
```sql
SELECT p.id, p.name, c.name as category, p.price, p.available
FROM Products p
JOIN Categories c ON p.cid = c.id
LIMIT 10;
```

### See recent purchases
```sql
SELECT u.email, p.name, pu.time_purchased, pu.shipping_status
FROM Purchases pu
JOIN Users u ON pu.uid = u.id
JOIN Products p ON pu.pid = p.id
ORDER BY pu.time_purchased DESC
LIMIT 10;
```

## Using the Database in Python Code

The application uses SQLAlchemy to interact with the database. See `app/models/` for examples:

- `app/models/user.py` - User authentication and registration
- `app/models/product.py` - Product queries
- `app/models/wishlist.py` - Wishlist operations
- `app/models/carts.py` - Shopping cart operations

### Example: Query from Python

```python
from flask import current_app as app

# Get all products
rows = app.db.execute("""
    SELECT id, name, price, available
    FROM Products
    WHERE available = :available
""", available=True)

for row in rows:
    print(f"Product {row[0]}: {row[1]} - ${row[2]}")
```

## Resetting the Database

If you need to reset the database to its initial state:

```bash
# Make sure Flask is NOT running
db/setup.sh
```

This will:
1. Drop the existing database
2. Create a new one
3. Load the schema from `db/create.sql`
4. Load data from `db/data/*.csv`

## Tips

1. **Keep psql open in a separate terminal** while developing - you can check the database state after each action
2. **Use transactions** - If you're testing queries that modify data, wrap them:
   ```sql
   BEGIN;
   -- your queries here
   ROLLBACK;  -- to undo
   -- or COMMIT; to save
   ```
3. **Check the models** - The model files in `app/models/` show how the app queries the database
4. **Use LIMIT** - When exploring, always use `LIMIT` to avoid huge result sets

## Common Tasks

### Find a specific user
```sql
SELECT * FROM Users WHERE email = 'user@example.com';
```

### See what's in a user's cart
```sql
SELECT p.name, c.quantity, p.price
FROM Carts c
JOIN Products p ON c.pid = p.id
WHERE c.uid = 1;
```

### Check product availability
```sql
SELECT p.name, p.available, 
       COALESCE(SUM(i.quantity), 0) as total_inventory
FROM Products p
LEFT JOIN Inventory i ON p.id = i.pid
GROUP BY p.id, p.name, p.available;
```

