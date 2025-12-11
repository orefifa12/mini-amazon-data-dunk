from flask import current_app as app
from datetime import datetime, UTC

class Coupon:
    """Model for managing coupon codes and discounts."""
    
    def __init__(self, code, description, discount_type, discount_value, scope, 
                 scope_id, min_purchase, max_discount, valid_from, valid_until,
                 usage_limit, usage_count, is_active, created_at, id=None):
        self.id = id
        self.code = code
        self.description = description
        self.discount_type = discount_type  # 'percentage' or 'fixed'
        self.discount_value = discount_value
        self.scope = scope  # 'cart', 'category', or 'product'
        self.scope_id = scope_id  # product_id or category_id, None for cart
        self.min_purchase = min_purchase
        self.max_discount = max_discount
        self.valid_from = valid_from
        self.valid_until = valid_until
        self.usage_limit = usage_limit
        self.usage_count = usage_count
        self.is_active = is_active
        self.created_at = created_at
    
    @staticmethod
    def get_by_code(code):
        """Retrieve a coupon by its code."""
        if not code:
            return None
        
        # Normalize the code
        code_normalized = code.strip().upper()
        
        rows = app.db.execute(
            """
            SELECT id, code, description, discount_type, discount_value, scope, scope_id,
                   min_purchase, max_discount, valid_from, valid_until, usage_limit,
                   usage_count, is_active, created_at
            FROM Coupons
            WHERE UPPER(TRIM(code)) = :code
            """,
            code=code_normalized
        )
        
        if not rows:
            return None
        
        r = rows[0]
        # Handle is_active: convert string "true"/"false" to boolean, or use boolean value
        is_active_value = r[13]
        if isinstance(is_active_value, str):
            is_active_value = is_active_value.lower() in ('true', 't', '1', 'yes')
        elif is_active_value is None:
            is_active_value = True
        
        # Handle usage_limit: empty string should be None
        usage_limit_value = r[11]
        if usage_limit_value == '' or usage_limit_value is None:
            usage_limit_value = None
        else:
            usage_limit_value = int(usage_limit_value)
        
        # Handle scope_id: empty string should be None
        scope_id_value = r[6]
        if scope_id_value == '' or scope_id_value is None:
            scope_id_value = None
        else:
            scope_id_value = int(scope_id_value)
        
        return Coupon(
            id=r[0],
            code=r[1],
            description=r[2],
            discount_type=r[3],
            discount_value=float(r[4]) if r[4] else 0.0,
            scope=r[5],
            scope_id=scope_id_value,
            min_purchase=float(r[7]) if r[7] else 0.0,
            max_discount=float(r[8]) if r[8] else None,
            valid_from=r[9] if r[9] else None,
            valid_until=r[10] if r[10] else None,
            usage_limit=usage_limit_value,
            usage_count=int(r[12]) if r[12] else 0,
            is_active=is_active_value,
            created_at=r[14] if r[14] else None
        )
    
    def is_valid(self):
        """Check if the coupon is currently valid."""
        if not self.is_active:
            return False
        
        now = datetime.now(UTC)
        
        # Check valid_from
        if self.valid_from:
            valid_from_dt = self.valid_from
            if isinstance(valid_from_dt, str):
                valid_from_dt = datetime.fromisoformat(valid_from_dt.replace('Z', '+00:00'))
            if now < valid_from_dt:
                return False
        
        # Check valid_until
        if self.valid_until:
            valid_until_dt = self.valid_until
            if isinstance(valid_until_dt, str):
                valid_until_dt = datetime.fromisoformat(valid_until_dt.replace('Z', '+00:00'))
            if now > valid_until_dt:
                return False
        
        # Check usage limit
        if self.usage_limit is not None:
            if self.usage_count >= self.usage_limit:
                return False
        
        return True
    
    @staticmethod
    def apply_to_cart(cart, coupon_code):
        """
        Apply a coupon to cart items and return discounted items with discount info.
        Returns: (discounted_cart_items, total_discount_amount, coupon_info)
        """
        coupon = Coupon.get_by_code(coupon_code)
        
        if not coupon or not coupon.is_valid():
            return cart, 0.0, None
        
        discounted_items = []
        total_discount = 0.0
        
        for item in cart:
            item_price = float(item['price'])
            item_quantity = item['quantity']
            item_total = item_price * item_quantity
            
            discount = 0.0
            
            # Check if coupon applies to this item
            applies = False
            
            if coupon.scope == 'cart':
                applies = True
            elif coupon.scope == 'product':
                if coupon.scope_id and item.get('pid') == int(coupon.scope_id):
                    applies = True
            elif coupon.scope == 'category':
                # Need to check product category (cid in Products table)
                category_rows = app.db.execute(
                    """
                    SELECT cid FROM Products WHERE id = :pid
                    """,
                    pid=item.get('pid')
                )
                if category_rows and category_rows[0][0] and int(category_rows[0][0]) == int(coupon.scope_id):
                    applies = True
            
            if applies:
                # Calculate discount for this item
                if coupon.discount_type == 'percentage':
                    item_discount = item_total * (coupon.discount_value / 100.0)
                    # Apply max_discount if specified
                    if coupon.max_discount and item_discount > coupon.max_discount:
                        item_discount = coupon.max_discount
                else:  # fixed
                    item_discount = coupon.discount_value
                    # Can't discount more than item total
                    if item_discount > item_total:
                        item_discount = item_total
                
                discount = item_discount
            
            # Create discounted item entry
            discounted_item = item.copy()
            if discount > 0:
                discounted_price = item_total - discount
                discounted_item['discounted_price'] = discounted_price
                discounted_item['discount'] = discount
            else:
                discounted_item['discounted_price'] = item_total
                discounted_item['discount'] = 0.0
            
            discounted_items.append(discounted_item)
            total_discount += discount
        
        # Check minimum purchase requirement
        original_total = sum(float(item['price']) * item['quantity'] for item in cart)
        if original_total < coupon.min_purchase:
            return cart, 0.0, None
        
        return discounted_items, total_discount, coupon
    
    @staticmethod
    def increment_usage(coupon_code):
        """Increment the usage count for a coupon."""
        app.db.execute(
            """
            UPDATE Coupons
            SET usage_count = usage_count + 1
            WHERE UPPER(code) = UPPER(:code)
            """,
            code=coupon_code.strip().upper()
        )

