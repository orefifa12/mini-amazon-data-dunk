from flask import current_app as app, jsonify

class Product:
    def __init__(self, id, name, price, available, description=None, image_url=None, creator_id=None):
        self.id = id
        self.name = name
        self.price = price
        self.available = available
        self.description = description
        self.image_url = image_url
        self.creator_id = creator_id

    @staticmethod
    def get(id):
        """
        Retrieve a single product by ID.
        """
        rows = app.db.execute(
            """
            SELECT id, name, price, available, description, image_url, creator_id
            FROM Products
            WHERE id = :id
            """,
            id=id
        )

        return Product(*rows[0]) if rows else None

    @staticmethod
    def get_all(available=True):
        """
        Retrieve all products, filtered by availability.
        """
        rows = app.db.execute(
            """
            SELECT id, name, price, available, description, image_url, creator_id
            FROM Products
            WHERE available = :available
            ORDER BY name
            """,
            available=available
        )

        return [Product(*row) for row in rows]
    
    @staticmethod
    def get_highest_k(k):
        """
        Get the inputted # of higheest cost products.
        """
        rows = app.db.execute(
            """
            SELECT id, name, price, available
            FROM Products
            WHERE True
            ORDER BY Price DESC
            LIMIT :k
            """,
            k=k
        )
        # Update to allow for jsonifying files
        res = [
            {"id": r[0], "name": r[1], "price": r[2], "available": r[3]}
            for r in rows
        ]
        return res
    
    @staticmethod
    def create(name, description, price, creator_id, image_url=None):
        """
        Create a new product. Only the creator can edit it later.
        Validates name uniqueness.
        """
        if not name or not name.strip():
            raise ValueError("Product name is required")
        if price is None or float(price) < 0:
            raise ValueError("Price must be >= 0")
        
        try:
            rows = app.db.execute(
                """
                INSERT INTO Products(name, description, price, image_url, creator_id, available)
                VALUES(:name, :description, :price, :image_url, :creator_id, TRUE)
                RETURNING id, name, price, available, description, image_url, creator_id
                """,
                name=name.strip(),
                description=description.strip() if description else None,
                price=float(price),
                image_url=image_url.strip() if image_url else None,
                creator_id=creator_id
            )
            return Product(*rows[0]) if rows else None
        except Exception as e:
            # Handle duplicate name constraint
            if 'unique' in str(e).lower() or 'duplicate' in str(e).lower():
                raise ValueError(f"Product name '{name}' already exists")
            raise
    
    @staticmethod
    def update(product_id, creator_id, name=None, description=None, price=None, image_url=None, available=None):
        """
        Update product fields. Only creator can update.
        """
        # Verify creator ownership
        product = Product.get(product_id)
        if not product:
            raise ValueError("Product not found")
        if product.creator_id != creator_id:
            raise PermissionError("Only the product creator can edit this product")
        
        updates = []
        params = {'id': product_id}
        
        if name is not None:
            updates.append("name = :name")
            params['name'] = name.strip()
        if description is not None:
            updates.append("description = :description")
            params['description'] = description.strip()
        if price is not None:
            updates.append("price = :price")
            params['price'] = float(price)
        if image_url is not None:
            updates.append("image_url = :image_url")
            params['image_url'] = image_url.strip() if image_url else None
        if available is not None:
            updates.append("available = :available")
            params['available'] = available
        
        if not updates:
            return product
        
        app.db.execute(
            f"""
            UPDATE Products
            SET {', '.join(updates)}
            WHERE id = :id
            """,
            **params
        )
        return Product.get(product_id)


