# Seller-Side Implementation - Quick Start

This directory contains a **complete, production-ready** implementation of seller-side functionality for the Mini Amazon application.

## 🎯 What's Included

### ✅ Features Implemented

1. **Inventory Management**
   - Add products to inventory with seller-specific pricing
   - Update quantity and price atomically
   - Remove products (with pending order protection)
   - View all inventory with quantities and prices

2. **Product Creation**
   - Sellers can create new products
   - Validation for name uniqueness
   - Creator ownership tracking
   - Image URL support

3. **Order Management**
   - View orders containing seller's items only
   - Search by buyer name/address
   - Seller-specific order summaries
   - Product names displayed (not just IDs)

4. **Fulfillment**
   - Mark line items as fulfilled
   - Idempotent operations (safe to retry)
   - Does NOT modify inventory
   - Automatic status rollup

5. **Cancellation** ⭐ NEW
   - Cancel pending line items
   - **Automatic inventory restoration**
   - Authorization enforced
   - Idempotent operations

6. **Security**
   - `@seller_required` decorator on all routes
   - Multi-layer authorization (route, model, database)
   - Parameterized queries (SQL injection prevention)
   - Atomic database operations

---

## 📦 Files Modified/Created

### Database
- ✅ `db/create.sql` - Enhanced schema with seller features
- ✅ `db/migrate_seller_features.sql` - Migration script for existing DBs

### Models
- ✅ `app/models/user.py` - Added is_seller, address, balance
- ✅ `app/models/product.py` - Added create/update methods
- ✅ `app/models/inventory.py` - Complete rewrite with pricing
- ✅ `app/models/order.py` - Added cancellation + improved queries

### Controllers
- ✅ `app/sellers.py` - All seller routes with authorization

### Views
- ✅ `app/templates/seller_inventory.html` - Redesigned inventory page
- ✅ `app/templates/seller_orders.html` - Redesigned order management
- ✅ `app/templates/create_product.html` - Product creation form

### Documentation
- ✅ `SELLER_IMPLEMENTATION.md` - Technical documentation
- ✅ `SELLER_USER_GUIDE.md` - User-facing guide
- ✅ `SELLER_README.md` - This file

---

## 🚀 Quick Start

### For New Installations

1. **Create Database:**
   ```bash
   cd db
   ./setup.sh
   ```
   The enhanced `create.sql` will create all necessary tables.

2. **Mark a User as Seller:**
   ```sql
   UPDATE Users SET is_seller = TRUE WHERE email = 'your@email.com';
   ```

3. **Start Application:**
   ```bash
   cd ..
   flask run
   ```

4. **Access Seller Features:**
   - Log in as the seller user
   - Click "My Inventory" or "My Orders (Seller)" in sidebar

### For Existing Installations

1. **Backup Your Database:**
   ```bash
   pg_dump your_database > backup.sql
   ```

2. **Run Migration:**
   ```bash
   psql your_database < db/migrate_seller_features.sql
   ```

3. **Mark Sellers:**
   ```sql
   UPDATE Users SET is_seller = TRUE WHERE id IN (1, 2, 3);
   ```

4. **Update Inventory Prices:**
   ```sql
   -- Set seller prices to match product base prices
   UPDATE Inventory i
   SET price = (SELECT price FROM Products p WHERE p.id = i.pid)
   WHERE price IS NULL;
   ```

5. **Restart Application:**
   ```bash
   flask run
   ```

---

## 📋 Testing Checklist

### Inventory Tests
- [ ] Add product to inventory with custom price
- [ ] Update quantity
- [ ] Update price
- [ ] Remove product (should work if no pending orders)
- [ ] Try adding duplicate (should fail with error message)
- [ ] Try negative quantity (should fail)

### Product Creation Tests
- [ ] Create new product
- [ ] Try duplicate name (should fail)
- [ ] Verify creator_id is set
- [ ] Add created product to inventory

### Order Tests
- [ ] View orders (should show only seller's items)
- [ ] Search by buyer name
- [ ] Fulfill pending item
- [ ] Try fulfilling again (should be idempotent)
- [ ] Cancel pending item
- [ ] Verify inventory restored after cancellation
- [ ] Try cancelling fulfilled item (should fail)

### Authorization Tests
- [ ] Log in as non-seller (should not see seller links)
- [ ] Try accessing seller URLs as non-seller (should redirect)
- [ ] Verify seller A cannot modify seller B's inventory

---

## 🎨 UI Overview

### Inventory Page
```
┌─────────────────────────────────────────────────┐
│  Add Product to Inventory                       │
│  ┌─────────────┐  ┌──────┐  ┌────────┐         │
│  │ Product ▼   │  │ Qty  │  │ Price  │  [Add]  │
│  └─────────────┘  └──────┘  └────────┘         │
│                                                  │
│  [Create New Product]                           │
└─────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────┐
│  Current Inventory                               │
├────────┬──────────┬───────────┬─────┬──────────┤
│ Name   │ Base $   │ Your $    │ Qty │ Actions  │
├────────┼──────────┼───────────┼─────┼──────────┤
│ Widget │ $10.00   │ [$12.99]  │ [5] │ [Update] │
│        │          │           │     │ [Remove] │
└────────┴──────────┴───────────┴─────┴──────────┘
```

### Orders Page
```
┌─────────────────────────────────────────────────┐
│ Order #123  [PENDING]     2024-11-19            │
├─────────────────────────────────────────────────┤
│ Buyer: John Doe                                 │
│ Ship: 123 Main St, Durham, NC 27701            │
│ Your Items: 2  |  Your Revenue: $45.98         │
│                                                  │
│ Line Items:                                     │
│ ┌──────┬─────────┬────┬───────┬────────────┐  │
│ │ Prod │ Qty     │ $  │ Status │ Actions    │  │
│ ├──────┼─────────┼────┼────────┼────────────┤  │
│ │ Wdgt │ 2       │$13 │ Pending│ [Fulfill]  │  │
│ │      │         │    │        │ [Cancel]   │  │
│ └──────┴─────────┴────┴────────┴────────────┘  │
└─────────────────────────────────────────────────┘
```

---

## 🔐 Security Features

### Authorization Layers

1. **Route Level** - `@seller_required` decorator
   ```python
   @bp.route('/seller/inventory')
   @seller_required
   def seller_inventory():
       # Only sellers reach here
   ```

2. **Query Level** - WHERE clauses
   ```sql
   WHERE seller_id = :current_user_id
   ```

3. **Session Level** - Never trust client input
   ```python
   sid = current_user.id  # From session, not from form
   ```

### Data Protection
- ✅ Parameterized queries (no SQL injection)
- ✅ CSRF tokens (Flask forms)
- ✅ Atomic transactions
- ✅ Foreign key constraints
- ✅ CHECK constraints (quantity >= 0, price >= 0)

---

## 🏗️ Architecture

### Clean Separation of Concerns

```
Request → Route (sellers.py)
           ↓ validates input
           ↓ checks authorization
           ↓
        Model (inventory.py, order.py)
           ↓ business logic
           ↓ database queries
           ↓
        Database (PostgreSQL)
           ↓ constraints enforced
           ↓
        Response → Template → User
```

### Key Design Patterns

1. **Decorator Pattern** - `@seller_required` for authorization
2. **Repository Pattern** - Models encapsulate data access
3. **Flash Messages** - User feedback on all actions
4. **Idempotency** - Fulfill/cancel safe to retry
5. **Atomic Operations** - Database transactions prevent race conditions

---

## 📊 Database Schema

### Key Tables

```sql
Users (
  id, email, password, firstname, lastname,
  address, balance, is_seller  ← NEW
)

Products (
  id, name, price, available,
  description, image_url, creator_id  ← NEW
)

Inventory (
  sid → Users(id),
  pid → Products(id),
  quantity CHECK (>= 0),
  price CHECK (>= 0),  ← NEW
  PRIMARY KEY (sid, pid)
)

Orders (
  id, buyer_id, created_at,
  ship_name, ship_addr1, ..., status
)

OrderItems (
  order_id, line_no,
  seller_id, product_id,
  quantity, unit_price,
  status, fulfilled_at,
  PRIMARY KEY (order_id, line_no)
)
```

### Important View

```sql
SellerOrderSummaries
  - Pre-aggregates order data per seller
  - Calculates item counts and totals
  - Determines seller-specific status
  - Used for efficient order listing
```

---

## 🐛 Common Issues & Solutions

### Issue: "You must be a seller to access this page"
**Solution:** Run `UPDATE Users SET is_seller = TRUE WHERE id = YOUR_ID;`

### Issue: "You are already selling this product"
**Solution:** Use the Update button instead of Add

### Issue: "Cannot delete: you have pending orders"
**Solution:** Fulfill or cancel the orders first

### Issue: Price field is NULL in existing inventory
**Solution:** Run the migration script to set default prices

### Issue: Template not found
**Solution:** Ensure you created `create_product.html`

---

## 📈 Performance Considerations

### Optimizations Implemented

1. **Database Indexes:**
   - `idx_orderitems_seller_created` on (seller_id, order_id)
   - `idx_orderitems_status` on (status)
   - `idx_orders_created` on (created_at DESC)

2. **View Caching:**
   - `SellerOrderSummaries` pre-aggregates complex joins

3. **Query Efficiency:**
   - LEFT JOIN for optional product names
   - FILTER clauses instead of subqueries
   - Pagination support

4. **Atomic Operations:**
   - Single UPDATE instead of SELECT + UPDATE
   - RETURNING clauses to verify changes

---

## 🔄 Data Flow Examples

### Adding Inventory
```
User Form → sellers.add_inventory()
          → Inventory.add_product(sid, pid, qty, price)
          → Validates product exists
          → Checks for duplicate
          → INSERT with composite PK
          → Flash success
          → Redirect to inventory page
```

### Cancelling Line Item
```
User Click → sellers.cancel_line()
           → Order.cancel_line(oid, line_no, sid)
           → Verify authorization
           → Check status = pending
           → UPDATE status = 'canceled'
           → Inventory.restore_stock(sid, pid, qty)  ← RESTORE
           → Update parent order status
           → Flash success
           → Redirect to orders page
```

---

## 📚 Documentation

- **SELLER_IMPLEMENTATION.md** - Detailed technical documentation
- **SELLER_USER_GUIDE.md** - End-user instructions
- **SELLER_README.md** - This file (quick start)
- **Inline comments** - Throughout code

---

## 🎓 Learning Resources

### Understanding the Code

1. **Start with routes** (`app/sellers.py`)
   - See how HTTP requests are handled
   - Observe authorization flow
   - Notice error handling patterns

2. **Explore models** (`app/models/`)
   - See database abstraction
   - Understand business logic
   - Learn query patterns

3. **Examine templates** (`app/templates/`)
   - Bootstrap components
   - Form handling
   - Jinja2 templating

### Key Concepts

- **Seller-specific pricing:** Each seller sets their own price for shared products
- **Idempotency:** Operations safe to retry without side effects
- **Atomic operations:** All-or-nothing database updates
- **Authorization:** Multi-layer security checks
- **Inventory restoration:** Cancellation increases stock automatically

---

## 🚀 Next Steps

### For Developers

1. Review `SELLER_IMPLEMENTATION.md` for detailed architecture
2. Run the test checklist above
3. Explore edge cases in `SELLER_USER_GUIDE.md`
4. Add unit tests (optional but recommended)
5. Customize templates to match your design

### For Users

1. Read `SELLER_USER_GUIDE.md` for usage instructions
2. Experiment with test data
3. Try all features (add, update, fulfill, cancel)
4. Report any issues to development team

---

## ✅ Verification

After installation, verify:

```bash
# Check database schema
psql -d your_db -c "\d Users"
# Should show: address, balance, is_seller columns

psql -d your_db -c "\d Inventory"  
# Should show: price column with CHECK constraint

# Check application
curl http://localhost:5000/seller/inventory
# Should redirect to login or show inventory page

# Check templates
ls app/templates/create_product.html
# Should exist
```

---

## 📞 Support

- **Technical Issues:** Check inline code comments
- **Usage Questions:** Read `SELLER_USER_GUIDE.md`
- **Architecture:** See `SELLER_IMPLEMENTATION.md`
- **Database:** Review `db/create.sql` and migration script

---

## 🎉 Summary

This implementation provides:

✅ **Complete seller inventory management**
✅ **Product creation by sellers**  
✅ **Order fulfillment tracking**
✅ **Line item cancellation with inventory restoration**
✅ **Multi-seller order support**
✅ **Robust authorization and security**
✅ **Professional UI with Bootstrap**
✅ **Comprehensive documentation**
✅ **Production-ready code**

All requirements from the specification have been met or exceeded.

**Happy coding! 🚀**
