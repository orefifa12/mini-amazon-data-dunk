# Seller Features Quick Reference Guide

## Getting Started

### Becoming a Seller
1. Register or log in to your account
2. An admin must set `is_seller = TRUE` in your Users record
3. After being marked as a seller, you'll see seller navigation buttons in the sidebar

---

## Inventory Management

### Adding Products to Your Inventory

**Option 1: Add Existing Product**
1. Navigate to "My Inventory"
2. In the "Add Product to Inventory" card:
   - Select a product from the dropdown
   - Enter initial quantity
   - **Set your selling price** (can differ from base price)
   - Click "Add to Inventory"

**Option 2: Create New Product**
1. Navigate to "My Inventory"
2. Click "Create New Product" button
3. Fill in:
   - Product name (must be unique)
   - Description (optional)
   - Base/reference price
   - Image URL (optional)
4. Click "Create Product"
5. The product is now available for all sellers to list
6. Add it to your inventory with your specific price

### Updating Inventory

**Update Quantity:**
- Edit the quantity field in the table
- Click the "Update" button next to it

**Update Price:**
- Edit the price field (shown in "Your Price" column)
- The form is inline - just change and update

**Both at once:**
- Currently requires two separate updates

### Removing Products

1. Click the "Remove" button for a product
2. Confirm the deletion
3. **Note:** You cannot remove products with pending orders

---

## Managing Orders

### Viewing Your Orders

1. Navigate to "My Orders (Seller)"
2. You'll see only orders containing items you're selling
3. Each order card shows:
   - Order ID and date
   - Buyer name and shipping address
   - Your items count and revenue
   - Overall status for your portion

### Search Orders

Use the search bar to find orders by:
- Buyer name
- City
- State
- Postal code

### Order Line Items

Each order shows a table of YOUR line items with:
- Line number
- Product name (not just ID)
- Quantity
- Unit price
- Subtotal
- Current status (pending/fulfilled/cancelled)
- Available actions

---

## Fulfillment Process

### Mark Item as Fulfilled

1. Find the order with pending items
2. Locate the line item you've shipped
3. Click the green "Fulfill" button
4. Confirm the action
5. The item status updates to "Fulfilled"

**Important Notes:**
- ✅ This does NOT change your inventory (stock was deducted when buyer ordered)
- ✅ You can click "Fulfill" multiple times safely (idempotent)
- ✅ Once fulfilled, the action cannot be undone
- ✅ When all your items in an order are fulfilled, the order status updates to "Fulfilled"

---

## Cancellation Process

### Cancel a Line Item

1. Find the order with the item to cancel
2. Locate the pending line item
3. Click the yellow "Cancel" button
4. Confirm the action (you'll be warned that inventory will be restored)
5. The item status updates to "Cancelled"

**What Happens When You Cancel:**
- ✅ Line item status → "Cancelled"
- ✅ Your inventory is RESTORED (quantity increases)
- ✅ Order total is recalculated
- ✅ Buyer-side team may need to process refund

**Restrictions:**
- ❌ Cannot cancel already fulfilled items
- ❌ Cannot cancel twice (but safe to try - idempotent)
- ✅ Only works on YOUR items (authorization enforced)

---

## Multi-Seller Orders

If a buyer's order contains items from multiple sellers:

- Each seller sees only THEIR portion of the order
- Each seller has independent fulfillment/cancellation
- Order status shows overall state:
  - **Pending** - No items fulfilled yet
  - **Partial** - Some items fulfilled
  - **Fulfilled** - All items fulfilled
  - **Canceled** - All items cancelled

Your view shows YOUR status for the order:
- "All fulfilled" - You've shipped everything
- "Pending items" - You haven't shipped anything
- "Partially fulfilled" - You've shipped some items

---

## Best Practices

### Inventory Management
- ✅ Set competitive prices for each product
- ✅ Keep quantity updated to avoid overselling
- ✅ Remove out-of-stock items or set quantity to 0
- ✅ Use descriptive product names when creating
- ✅ Add product images for better sales

### Order Fulfillment
- ✅ Check orders daily for new pending items
- ✅ Mark items as fulfilled promptly after shipping
- ✅ Use search to find specific orders quickly
- ✅ Cancel items you cannot fulfill as soon as possible
- ✅ Inventory is automatically restored on cancellation

### Product Creation
- ✅ Use unique, descriptive names
- ✅ Write clear product descriptions
- ✅ Set reasonable base prices (you can adjust your selling price later)
- ✅ Include image URLs when available
- ✅ Only you (creator) can edit product information later

---

## Common Scenarios

### Scenario 1: Out of Stock
**Situation:** You sold out of a product

**Options:**
1. Set quantity to 0 (keeps product in inventory)
2. Remove product entirely (only if no pending orders)

### Scenario 2: Price Change
**Situation:** You want to lower your price

**Action:**
1. Go to "My Inventory"
2. Edit the price in the "Your Price" column
3. Click update
4. **Note:** Only affects new orders, not existing ones

### Scenario 3: Cannot Fulfill
**Situation:** You can't ship an ordered item

**Action:**
1. Go to "My Orders (Seller)"
2. Find the order
3. Click "Cancel" for that line item
4. Inventory automatically restored
5. **Buyer team handles refund**

### Scenario 4: Duplicate Product
**Situation:** You try adding a product you already sell

**Result:**
- Error message: "You are already selling this product"
- Use "Update" instead to change quantity/price

### Scenario 5: Delete Product with Orders
**Situation:** You try removing a product with pending orders

**Result:**
- Error message: "Cannot delete: you have pending orders for this product"
- Wait until orders are fulfilled or cancelled

---

## Error Messages Explained

| Message | Meaning | Solution |
|---------|---------|----------|
| "You must be a seller to access this page" | Not marked as seller | Contact admin to set is_seller flag |
| "You are already selling this product" | Duplicate inventory entry | Use update instead of add |
| "Cannot delete: you have pending orders" | Orders reference this product | Fulfill or cancel orders first |
| "Quantity must be >= 0" | Negative quantity entered | Enter 0 or positive number |
| "Price must be >= 0" | Negative price entered | Enter 0 or positive number |
| "Product name already exists" | Duplicate product name | Choose different name |
| "Only the product creator can edit" | Trying to edit someone else's product | Only creator can modify |
| "Line item not found or you don't have permission" | Wrong order/line number or wrong seller | Verify order details |
| "Cannot fulfill a cancelled item" | Item already cancelled | No action needed |
| "Cannot cancel an already fulfilled item" | Item already shipped | Cannot reverse fulfillment |

---

## Tips & Tricks

### Inventory
- Use Ctrl+F to search within your inventory table
- Sort by product name to find items quickly
- Set quantity to 0 instead of deleting if you'll restock

### Orders
- Use the search bar to find orders by buyer location
- Check "pending" status orders daily
- Fulfill items as soon as they ship
- Cancel items ASAP if you can't fulfill

### Pricing
- You can price items differently than the base price
- Each seller sets their own price for the same product
- Update prices anytime (doesn't affect existing orders)

### Product Creation
- Create products once, list them in your inventory separately
- Use descriptive names (buyers see this)
- Add images to increase sales
- You control products you create

---

## Support

For issues or questions:
1. Check error messages for specific guidance
2. Review this guide
3. Contact system administrator
4. Check browser console for technical errors

---

## Summary

✅ **Inventory:** Add, update, remove products with custom pricing  
✅ **Products:** Create new products for all sellers to use  
✅ **Orders:** View only orders with your items  
✅ **Fulfillment:** Mark items shipped (inventory unchanged)  
✅ **Cancellation:** Cancel items (inventory restored)  
✅ **Authorization:** All operations secured to your account  
✅ **Search:** Find orders by buyer details  
✅ **Multi-seller:** Independent fulfillment per seller  

Happy selling! 🎉
