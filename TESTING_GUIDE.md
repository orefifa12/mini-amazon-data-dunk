# 🧪 Seller Functionality Testing Guide

This guide will walk you through testing all seller features step-by-step.

---

## Prerequisites

### 1. Database Setup

First, ensure your database is set up with the new schema:

```bash
cd /home/ubuntu/mini-amazon-skeleton-data-dunk/db
./setup.sh
```

This will create/recreate your database with all the enhanced tables.

### 2. Create a Seller User

You need at least one user marked as a seller:

```bash
# Connect to your database
psql mini_amazon  # or whatever your database name is

# In psql, run:
-- First, check if you have any users
SELECT id, email, firstname, is_seller FROM Users;

-- If you have users, make one a seller:
UPDATE Users SET is_seller = TRUE WHERE id = 1;

-- If you need to create a test seller:
INSERT INTO Users(email, password, firstname, lastname, is_seller)
VALUES('seller@test.com', 'pbkdf2:sha256:...', 'Test', 'Seller', TRUE);
-- Note: You'll need a properly hashed password. It's easier to register via the web UI first.

-- Verify:
SELECT id, email, firstname, is_seller FROM Users WHERE is_seller = TRUE;

\q
```

**Easier method:** Register a user via the web interface, then mark them as seller:
```bash
psql mini_amazon -c "UPDATE Users SET is_seller = TRUE WHERE email = 'your@email.com';"
```

### 3. Start the Application

```bash
cd /home/ubuntu/mini-amazon-skeleton-data-dunk
python3 amazon.py
# or
flask run
```

The application should start on `http://localhost:5000`

---

## 🧪 Test Suite

### Test 1: Access Control (Authorization)

**Goal:** Verify non-sellers cannot access seller pages.

1. **Register a normal user** (not marked as seller)
   - Go to http://localhost:5000
   - Click "Register" or navigate to `/users/register`
   - Create account with email: `buyer@test.com`

2. **Try accessing seller pages**
   - Navigate to: http://localhost:5000/seller/inventory
   - **Expected:** Redirect to home page with error message: "You must be a seller to access this page"

3. **Mark user as seller**
   ```bash
   psql mini_amazon -c "UPDATE Users SET is_seller = TRUE WHERE email = 'buyer@test.com';"
   ```

4. **Try again**
   - Refresh http://localhost:5000/seller/inventory
   - **Expected:** Page loads successfully, showing empty inventory

**✅ PASS if:** Non-sellers are blocked, sellers can access

---

### Test 2: Product Creation

**Goal:** Sellers can create new products.

1. **Navigate to Product Creation**
   - Go to http://localhost:5000/seller/inventory
   - Click "Create New Product" button
   - **Expected:** Form loads at `/seller/products/create`

2. **Create a valid product**
   - Name: `Test Widget`
   - Description: `A test product for verification`
   - Price: `19.99`
   - Image URL: `https://via.placeholder.com/150` (optional)
   - Click "Create Product"
   - **Expected:** 
     - Success message: "Product 'Test Widget' created successfully!"
     - Redirect to inventory page
     - Product appears in "Add Product to Inventory" dropdown

3. **Try creating duplicate product**
   - Click "Create New Product" again
   - Name: `Test Widget` (same name)
   - Price: `25.00`
   - Click "Create Product"
   - **Expected:** Error message: "Product name 'Test Widget' already exists"

4. **Create another product**
   - Name: `Test Gadget`
   - Description: `Another test product`
   - Price: `29.99`
   - Click "Create Product"
   - **Expected:** Success, now have 2 products in dropdown

**✅ PASS if:** Products created successfully, duplicates rejected

---

### Test 3: Add Product to Inventory

**Goal:** Add products to seller's inventory with custom pricing.

1. **Add first product**
   - On inventory page, in "Add Product to Inventory" section:
   - Select: `Test Widget`
   - Quantity: `10`
   - Your Selling Price: `22.99` (different from base price of 19.99)
   - Click "Add to Inventory"
   - **Expected:**
     - Success message: "Product added to your inventory successfully!"
     - Product appears in "Current Inventory" table
     - Shows Base Price: $19.99, Your Price: $22.99, Quantity: 10

2. **Try adding duplicate**
   - Try adding `Test Widget` again
   - **Expected:** Error message: "You are already selling 'Test Widget'. Use update instead."

3. **Add second product**
   - Select: `Test Gadget`
   - Quantity: `5`
   - Your Selling Price: `35.00`
   - Click "Add to Inventory"
   - **Expected:** Success, now have 2 products in inventory table

4. **Try negative quantity**
   - Select any available product
   - Quantity: `-5`
   - Click "Add to Inventory"
   - **Expected:** Browser validation prevents submission or error message

**✅ PASS if:** Products added with custom prices, duplicates rejected, validation works

---

### Test 4: Update Inventory

**Goal:** Update quantities and prices.

1. **Update quantity**
   - Find `Test Widget` in inventory table
   - Change quantity from `10` to `15`
   - Click "Update" button next to quantity
   - **Expected:** Success message, quantity updated to 15

2. **Update price**
   - Find `Test Widget` in inventory table
   - Change "Your Price" from `$22.99` to `$24.99`
   - Click the update button in that row
   - **Expected:** Success message, price updated to $24.99

3. **Set quantity to 0**
   - Change quantity to `0`
   - Click "Update"
   - **Expected:** Success, quantity is 0 (out of stock but not deleted)

4. **Try negative quantity**
   - Try setting quantity to `-1`
   - **Expected:** Browser validation or error message

**✅ PASS if:** Updates work, negative values rejected, zero allowed

---

### Test 5: Delete Inventory (Without Orders)

**Goal:** Remove products from inventory when no orders exist.

1. **Delete a product**
   - Find `Test Gadget` in inventory
   - Click "Remove" button
   - Confirm the dialog
   - **Expected:**
     - Success message: "Product removed from your inventory."
     - Product disappears from inventory table
     - Product reappears in "Add Product" dropdown

2. **Re-add the product**
   - Add `Test Gadget` back to inventory
   - Quantity: `3`, Price: `30.00`
   - **Expected:** Success

**✅ PASS if:** Deletion works, product can be re-added

---

### Test 6: Create Test Order (Buyer Side)

**Goal:** Create an order to test fulfillment/cancellation.

This requires buyer-side functionality. If your buyer team has implemented ordering:

1. **Create/login as buyer user** (different from seller)
2. **Add items to cart** (from seller's inventory)
3. **Checkout** to create an order

**Alternative: Manual SQL Insert (for testing)**

```bash
psql mini_amazon
```

```sql
-- Get your seller ID and product ID
SELECT id FROM Users WHERE is_seller = TRUE LIMIT 1;  -- Note this ID
SELECT id FROM Products WHERE name = 'Test Widget';   -- Note this ID

-- Create a test order (replace IDs as needed)
INSERT INTO Orders(buyer_id, ship_name, ship_addr1, ship_city, ship_state, ship_postal)
VALUES(1, 'John Doe', '123 Main St', 'Durham', 'NC', '27701')
RETURNING id;  -- Note the order ID

-- Create order line items (replace order_id, seller_id, product_id)
INSERT INTO OrderItems(order_id, line_no, seller_id, product_id, quantity, unit_price, status)
VALUES(1, 1, 1, 1, 2, 22.99, 'pending');  -- Adjust IDs

INSERT INTO OrderItems(order_id, line_no, seller_id, product_id, quantity, unit_price, status)
VALUES(1, 2, 1, 2, 1, 35.00, 'pending');  -- Second item

-- Deduct inventory (simulate buyer checkout)
UPDATE Inventory SET quantity = quantity - 2 WHERE sid = 1 AND pid = 1;
UPDATE Inventory SET quantity = quantity - 1 WHERE sid = 1 AND pid = 2;

\q
```

**✅ PASS if:** Order created successfully

---

### Test 7: View Orders

**Goal:** Seller can see their orders.

1. **Navigate to Orders**
   - Click "My Orders (Seller)" in sidebar
   - Or go to http://localhost:5000/seller/orders
   - **Expected:**
     - See order #1 created above
     - Shows buyer name: "John Doe"
     - Shows shipping address
     - Shows your items: 2 line items
     - Shows your revenue: $80.98 (2×$22.99 + 1×$35.00)
     - Status: "pending"

2. **Check order details**
   - Verify line items table shows:
     - Line 1: Test Widget, Qty 2, $22.99, Status: Pending
     - Line 2: Test Gadget, Qty 1, $35.00, Status: Pending
   - Both have "Fulfill" and "Cancel" buttons

3. **Search functionality**
   - Enter "John" in search box, click Search
   - **Expected:** Order appears
   - Enter "Durham" in search box
   - **Expected:** Order appears
   - Enter "27701" in search box
   - **Expected:** Order appears

**✅ PASS if:** Order displayed correctly with all details, search works

---

### Test 8: Fulfill Line Item

**Goal:** Mark items as fulfilled (idempotent).

1. **Fulfill first item**
   - Find order in "My Orders (Seller)"
   - Locate Line 1 (Test Widget)
   - Click "Fulfill" button
   - Confirm if prompted
   - **Expected:**
     - Success message: "Line item marked as fulfilled."
     - Line 1 status changes to "Fulfilled" with timestamp
     - "Fulfill" button disappears for that line
     - Order status changes to "partial" (not all items fulfilled)

2. **Check inventory**
   - Go back to "My Inventory"
   - **Expected:** Quantity of Test Widget is UNCHANGED (was already deducted at order time)

3. **Try fulfilling again** (test idempotency)
   - Go back to orders
   - Try clicking where "Fulfill" button was
   - **Expected:** Button is gone (already fulfilled), safe state

4. **Fulfill second item**
   - Click "Fulfill" on Line 2 (Test Gadget)
   - **Expected:**
     - Success message
     - Line 2 status → "Fulfilled"
     - Order overall status → "fulfilled" (all items done)

**✅ PASS if:** Fulfillment works, inventory unchanged, idempotent, status updates

---

### Test 9: Cancel Line Item with Inventory Restoration

**Goal:** Cancel items and verify inventory is restored.

1. **Create another test order** (via SQL or buyer flow)
   ```sql
   INSERT INTO Orders(buyer_id, ship_name, ship_addr1, ship_city, ship_state, ship_postal)
   VALUES(1, 'Jane Smith', '456 Oak Ave', 'Raleigh', 'NC', '27601')
   RETURNING id;  -- Note order ID

   -- Add line item (replace IDs)
   INSERT INTO OrderItems(order_id, line_no, seller_id, product_id, quantity, unit_price, status)
   VALUES(2, 1, 1, 1, 3, 24.99, 'pending');

   -- Deduct inventory
   UPDATE Inventory SET quantity = quantity - 3 WHERE sid = 1 AND pid = 1;
   ```

2. **Check current inventory**
   - Go to "My Inventory"
   - Note current quantity of Test Widget (should be reduced)
   - Example: If it was 15, and you deducted 3, it's now 12

3. **Cancel the line item**
   - Go to "My Orders (Seller)"
   - Find the new order (Jane Smith)
   - Click "Cancel" button on the line item
   - Confirm: "Cancel this item? Inventory will be restored."
   - **Expected:**
     - Success message: "Line item cancelled and inventory restored."
     - Line status changes to "Cancelled"
     - Order status updates accordingly

4. **Verify inventory restored**
   - Go back to "My Inventory"
   - Check quantity of Test Widget
   - **Expected:** Quantity increased by 3 (back to 15)
   - **This is the critical test!**

5. **Try cancelling again** (test idempotency)
   - Go back to orders
   - Try clicking where "Cancel" button was
   - **Expected:** Button is gone, status already "Cancelled"

6. **Try cancelling fulfilled item**
   - Go to first order (where you fulfilled items)
   - **Expected:** No "Cancel" button on fulfilled items (only on pending)

**✅ PASS if:** Cancellation works, inventory restored by exact amount, idempotent

---

### Test 10: Delete Inventory with Pending Orders

**Goal:** Verify deletion is blocked when orders exist.

1. **Try deleting product with pending order**
   - Go to "My Inventory"
   - Find Test Widget (which has a pending order from test 9)
   - Click "Remove"
   - Confirm deletion
   - **Expected:** Error message: "Cannot delete: you have pending orders for this product"

2. **Cancel the order's line items first**
   - Go to "My Orders (Seller)"
   - Cancel all pending line items for Test Widget
   - Go back to inventory

3. **Try deleting again**
   - Click "Remove" on Test Widget
   - **Expected:** Success (no more pending orders)

**✅ PASS if:** Deletion blocked with pending orders, allowed after cancellation

---

### Test 11: Edge Cases

**Test negative values:**
- Try quantity: -1 → Should be rejected
- Try price: -5.00 → Should be rejected

**Test duplicate prevention:**
- Try adding same product twice → Should fail

**Test missing product:**
- Manually try accessing `/seller/inventory/add` with invalid product ID
- **Expected:** Error message

**Test authorization:**
- Create second seller account
- Verify Seller A cannot see Seller B's inventory
- Verify Seller A cannot see Seller B's orders

**Test concurrent updates:**
- Open two browser tabs as same seller
- Update same product's quantity in both
- **Expected:** Both succeed (last write wins)

**✅ PASS if:** All edge cases handled gracefully

---

## 🎯 Quick Testing Checklist

Use this checklist to verify all features:

### Authorization
- [ ] Non-seller cannot access seller pages
- [ ] Seller can access all seller pages
- [ ] Seller A cannot modify Seller B's data

### Product Creation
- [ ] Can create new product
- [ ] Duplicate name rejected
- [ ] Missing fields rejected
- [ ] Product appears in dropdown

### Inventory Management
- [ ] Add product with custom price
- [ ] Duplicate add rejected
- [ ] Update quantity works
- [ ] Update price works
- [ ] Zero quantity allowed
- [ ] Negative values rejected
- [ ] Delete works (no orders)
- [ ] Delete blocked (pending orders)

### Order Management
- [ ] View only seller's orders
- [ ] Search by buyer name works
- [ ] Search by address works
- [ ] Product names displayed
- [ ] Totals calculated correctly

### Fulfillment
- [ ] Fulfill pending item works
- [ ] Inventory unchanged after fulfill
- [ ] Can fulfill multiple times (idempotent)
- [ ] Cannot fulfill cancelled item
- [ ] Order status updates correctly

### Cancellation
- [ ] Cancel pending item works
- [ ] **Inventory restored correctly** ⭐
- [ ] Can cancel multiple times (idempotent)
- [ ] Cannot cancel fulfilled item
- [ ] Order status updates correctly

---

## 🐛 Common Issues & Solutions

### "Module not found" errors
```bash
cd /home/ubuntu/mini-amazon-skeleton-data-dunk
pip install -r requirements.txt
```

### Database connection errors
```bash
# Check if PostgreSQL is running
sudo systemctl status postgresql

# Check database exists
psql -l | grep mini_amazon
```

### "Table does not exist"
```bash
cd db
./setup.sh
```

### "You must be a seller"
```bash
psql mini_amazon -c "UPDATE Users SET is_seller = TRUE WHERE email = 'your@email.com';"
```

### Templates not rendering
```bash
# Check templates directory
ls app/templates/seller*.html
ls app/templates/create_product.html
```

### Static files not loading
```bash
# Ensure Flask can find static files
# In browser console, check for 404 errors
```

---

## 📊 Expected Test Results

After running all tests, you should have:

✅ Multiple products created  
✅ Inventory entries with custom prices  
✅ Orders with various statuses  
✅ Some fulfilled items  
✅ Some cancelled items (with inventory restored)  
✅ No errors in browser console  
✅ All flash messages working  
✅ All authorization checks passing  

---

## 🎓 Manual Testing Script

Run this complete test in order:

```bash
# 1. Setup
cd /home/ubuntu/mini-amazon-skeleton-data-dunk/db
./setup.sh

# 2. Create seller
psql mini_amazon -c "INSERT INTO Users(email, password, firstname, lastname, is_seller) VALUES('seller@test.com', 'pbkdf2:sha256:600000\$test\$hashhere', 'Test', 'Seller', TRUE);"

# 3. Start app
cd ..
python3 amazon.py
```

Then in browser:
1. Go to http://localhost:5000
2. Register or login as seller@test.com
3. Navigate through all pages in order
4. Follow Test 1-11 above

---

## ✅ Success Criteria

Your implementation passes if:

1. ✅ All authorization checks work
2. ✅ Products can be created
3. ✅ Inventory can be added/updated/deleted
4. ✅ Orders display correctly
5. ✅ Fulfillment works and is idempotent
6. ✅ **Cancellation restores inventory** ⭐ (Critical!)
7. ✅ All edge cases handled gracefully
8. ✅ No Python errors in terminal
9. ✅ No JavaScript errors in browser console
10. ✅ All flash messages display correctly

---

## 🎉 You're Done!

If all tests pass, your seller functionality is working perfectly!

For issues, check:
- Browser console (F12) for JavaScript errors
- Terminal for Python errors
- Database logs for SQL errors
- Flash messages for user-friendly error explanations
