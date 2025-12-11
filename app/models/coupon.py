from flask import current_app as app
from datetime import datetime, UTC

class Coupon:
    """Model for managing coupon codes and discounts."""
    
    def __init__(self, code, description, discount_value, scope, 
                 scope_id, valid_from, valid_until,
                 usage_limit, usage_count, is_active, created_at, id=None):
        self.id = id
        self.code = code
        self.description = description
        self.discount_value = discount_value
        self.scope = scope  # 'cart', 'category', or 'product'
        self.scope_id = scope_id  # product_id or category_id, None for cart
        self.valid_from = valid_from
        self.valid_until = valid_until
        self.usage_limit = usage_limit
        self.usage_count = usage_count
        self.is_active = is_active
        self.created_at = created_at

    @staticmethod
    def _normalize_datetime(value):
        """
        Convert various datetime representations to timezone-aware UTC datetimes.
        Ensures comparisons are between offset-aware objects.
        """
        if not value:
            return None

        # Strings may come back without timezone info; treat them as UTC.
        if isinstance(value, str):
            value = datetime.fromisoformat(value.replace('Z', '+00:00'))

        if isinstance(value, datetime):
            if value.tzinfo is None:
                return value.replace(tzinfo=UTC)
            return value.astimezone(UTC)

        return value
    
    @staticmethod
    def get_by_code(code):
        """Retrieve a coupon by its code."""
        if not code:
            return None
        
        # Normalize the code
        code_normalized = code.strip().upper()
        
        rows = app.db.execute(
            """
            SELECT id, code, description, discount_value, scope, scope_id,
                   valid_from, valid_until, usage_limit,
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
        is_active_value = r[10]
        if isinstance(is_active_value, str):
            is_active_value = is_active_value.lower() in ('true', 't', '1', 'yes')
        elif is_active_value is None:
            is_active_value = True
        
        # Handle usage_limit: empty string should be None
        usage_limit_value = r[8]
        if usage_limit_value == '' or usage_limit_value is None:
            usage_limit_value = None
        else:
            usage_limit_value = int(usage_limit_value)
        
        # Handle scope_id: empty string should be None
        scope_id_value = r[5]
        if scope_id_value == '' or scope_id_value is None:
            scope_id_value = None
        else:
            scope_id_value = int(scope_id_value)
        
        valid_from_value = Coupon._normalize_datetime(r[6])
        valid_until_value = Coupon._normalize_datetime(r[7])
        created_at_value = Coupon._normalize_datetime(r[11])

        return Coupon(
            id=r[0],
            code=r[1],
            description=r[2],
            discount_value=float(r[3]) if r[3] else 0.0,
            scope=r[4],
            scope_id=scope_id_value,
            valid_from=valid_from_value,
            valid_until=valid_until_value,
            usage_limit=usage_limit_value,
            usage_count=int(r[9]) if r[9] else 0,
            is_active=is_active_value,
            created_at=created_at_value
        )
    
    def is_valid(self):
        """Check if the coupon is currently valid."""
        if not self.is_active:
            return False
        
        now = datetime.now(UTC)
        
        # Check valid_from
        if self.valid_from:
            valid_from_dt = Coupon._normalize_datetime(self.valid_from)
            if now < valid_from_dt:
                return False
        
        # Check valid_until
        if self.valid_until:
            valid_until_dt = Coupon._normalize_datetime(self.valid_until)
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
                # Calculate discount for this item (always percentage)
                item_discount = item_total * (coupon.discount_value / 100.0)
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

