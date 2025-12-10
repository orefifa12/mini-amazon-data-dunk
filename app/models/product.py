from flask import current_app as app
import math

class Product:
    def __init__(
        self, id, name, price=None,
        quantity=None,
        category_name=None,
        category_id=None,
        description=None,
        main_sid=None,
        inventory_id=None,
        review_count=None,
        review_score=None,
        image_links=None,
    ):
        self.id = id
        self.name = name
        self.price = price
        self.quantity = quantity
        self.category_name = category_name
        self.category_id = category_id
        self.description = description
        self.main_sid = main_sid
        self.inventory_id = inventory_id
        self.review_count = review_count
        self.review_score = review_score
        self.image_links = image_links or []

    @staticmethod
    def _add_images(rows):
        """Attach ordered image links for each product row."""
        result = []
        for row in rows:
            pid = row[0]
            image_links = app.db.execute(
                """
                SELECT image_link
                FROM ProductImages
                WHERE pid = :pid
                ORDER BY order_index
                """,
                pid=pid,
            )
            image_links = [r[0] for r in image_links]
            result.append(Product(*row, image_links))
        return result

    @staticmethod
    def get(id):
        """
        Retrieve a single product by ID including its images and metadata.
        """
        rows = app.db.execute(
            """
            SELECT
                Products.id,
                Products.name AS name,
                Inventory.price AS price,
                Inventory.quantity AS quantity,
                Categories.name as category_name,
                Categories.id as category_id,
                description,
                main_sid,
                Inventory.id AS inventory_id,
                review_count,
                review_score
            FROM Products
            LEFT JOIN Categories ON Products.cid = Categories.id
            LEFT JOIN Inventory ON Products.id = Inventory.pid
                                AND Products.main_sid = Inventory.sid
            WHERE Products.id = :id
            """,
            id=id
        )
        products = Product._add_images(rows)
        return products[0] if products else None

    @staticmethod
    def get_all():
        """
        Retrieve all products.
        """
        rows = app.db.execute(
            """
            SELECT
                Products.id,
                Products.name AS name,
                Inventory.price AS price,
                Inventory.quantity AS quantity,
                Categories.name as category_name,
                Categories.id as category_id,
                description,
                main_sid,
                Inventory.id AS inventory_id,
                review_count,
                review_score
            FROM Products
            LEFT JOIN Categories ON Products.cid = Categories.id
            LEFT JOIN Inventory ON Products.id = Inventory.pid
                                AND Products.main_sid = Inventory.sid
            ORDER BY Products.name
            """,
        )
        return Product._add_images(rows)

    @staticmethod
    def get_all_available():
        """
        Retrieve all products.
        """
        rows = app.db.execute(
            """
            SELECT
                Products.id,
                Products.name AS name,
                Inventory.price AS price,
                Inventory.quantity AS quantity,
                Categories.name as category_name,
                Categories.id as category_id,
                description,
                main_sid,
                Inventory.id AS inventory_id,
                review_count,
                review_score
            FROM Products
            LEFT JOIN Categories ON Products.cid = Categories.id
            LEFT JOIN Inventory ON Products.id = Inventory.pid
                                AND Products.main_sid = Inventory.sid
            WHERE Inventory.quantity > 0
            ORDER BY Products.name
            """
        )
        return Product._add_images(rows)

    @staticmethod
    def search(search, search_cid='All', sortby='alphabetical', page=1):
        """
        Search by product name (case-insensitive).
        """
        # determine the category
        if search_cid in (None, "", "All"):
            search_cid = None
        else:
            search_cid = int(search_cid)

        # determine the sort_option
        order_clause = ''

        match (sortby):
            case 'alphabetical':
                order_clause = 'ORDER BY Products.name'
            case 'alphabetical-reversed':
                order_clause = 'ORDER BY Products.name DESC'
            case 'price':
                order_clause = 'ORDER BY Inventory.price'
            case 'price-reversed':
                order_clause = 'ORDER BY Inventory.price DESC'
            case 'avg-reviews':
                order_clause = 'ORDER BY (review_score::float / NULLIF(review_count, 0)) DESC NULLS LAST'
            case _:
                order_clause = 'ORDER BY Products.name'

        formatted_search = f"%{search}%"

        # Determine offset
        offset = (page - 1) * 50
        limit = 50

        rows = app.db.execute(
            f"""
            SELECT
                Products.id,
                Products.name AS name,
                Inventory.price AS price,
                Inventory.quantity AS quantity,
                Categories.name as category_name,
                Categories.id as category_id,
                description,
                main_sid,
                Inventory.id AS inventory_id,
                review_count,
                review_score
            FROM Products
            LEFT JOIN Categories ON Products.cid = Categories.id
            LEFT JOIN Inventory ON Products.id = Inventory.pid
                                AND Products.main_sid = Inventory.sid
            WHERE (Products.name ILIKE :search OR Products.description ILIKE :search)
                AND (:cid is NULL  OR Products.cid = :cid) 
            {order_clause}
            LIMIT :limit OFFSET :offset

            """,
            search=formatted_search,
            cid=search_cid,
            limit=limit,
            offset=offset
        )
        return Product._add_images(rows)

    @staticmethod
    def get_highest_k(k):
        """
        Get the top-k highest priced products.
        """
        rows = app.db.execute(
            """
            SELECT
                Products.id,
                Products.name AS name,
                Inventory.price AS price,
                Inventory.quantity AS quantity,
                Categories.name as category_name,
                Categories.id as category_id,
                description,
                main_sid,
                Inventory.id AS inventory_id,
                review_count,
                review_score
            FROM Products
            LEFT JOIN Categories ON Products.cid = Categories.id
            LEFT JOIN Inventory ON Products.id = Inventory.pid
                                AND Products.main_sid = Inventory.sid
            ORDER BY price DESC NULLS LAST LIMIT :k
            """,
            k=k
        )
        return [
            {
                "id": r[0],
                "name": r[1],
                "price": r[2],
                "available": r[3],
                "category_name": r[4],
            }
            for r in rows
        ]
    
    @staticmethod
    def get_total_product_count(search, search_cid="All"):
        # determine the category
        if search_cid in (None, "", "All"):
            search_cid = None
        else:
            search_cid = int(search_cid)
        
        formatted_search = f"%{search}%"

        total = app.db.execute(
            """
            SELECT COUNT(*)
            FROM Products
            WHERE (Products.name ILIKE :search OR Products.description ILIKE :search)
                AND (:cid is NULL  OR Products.cid = :cid)
            """,
            search=formatted_search,
            cid=search_cid
        )[0][0]

        return total

    @staticmethod
    def create(
        name,
        description,
        price,
        image_urls=None,
        quantity=0,
        cid=None,
        main_sid=None,
    ):
        """
        Create a new product entry.
        """
        if not name or not name.strip():
            raise ValueError("Product name is required")
        if description is None or not description.strip():
            raise ValueError("Product description is required")
        if cid is None:
            raise ValueError("Category is required")
        if len(image_urls) > 5:
            raise ValueError("Product can ony have up to 5 photos") 
        if main_sid is None:
            raise ValueError("Seller is required")
        if price is None or float(price) < 0:
            raise ValueError("Price must be >= 0")
        if quantity is None or quantity < 0:
            raise ValueError("Quanaity must be >= 0")

        try:
            rows = app.db.execute(
                """
                INSERT INTO Products
                    (name, description, cid, main_sid)
                VALUES
                    (:name, :description, :cid, :main_sid)
                RETURNING id
                """,
                name=name.strip(),
                description=description.strip() if description else None,
                cid=int(cid),
                main_sid=main_sid,
            )
            new_id = rows[0][0]

            inventory = app.db.execute(
                """
                INSERT INTO Inventory
                    (sid, pid, quantity, price)
                VALUES
                    (:sid, :pid, :quantity, :price)
                """,
                sid=main_sid,
                pid=new_id,
                quantity=int(quantity),
                price=float(price)
            )

            # TODO: logic to add images when creating
            # Need to add on seller's page first

            return Product.get(new_id)
        except Exception as e:
            if "unique" in str(e).lower() or "duplicate" in str(e).lower():
                raise ValueError(f"Product with name '{name}' already exists")
            raise

    @staticmethod
    def update(
        product_id,
        user_id,
        name=None,
        description=None,
        image_urls=None,
        cid=None,
        main_sid=None,
    ):
        """
        Update product fields. Only the creator can update.
        """
        product = Product.get(product_id)
        if not product:
            raise ValueError("Product not found")
        if product.main_sid != user_id:
            raise PermissionError("Only the product creator can edit this product")

        updates = []
        params = {"id": product_id}

        def _add_update(column, value_key, value):
            updates.append(f"{column} = :{value_key}")
            params[value_key] = value

        if name is not None:
            _add_update("name", "name", name.strip())
        if description is not None:
            _add_update("description", "description", description.strip())
        if cid is not None:
            _add_update("cid", "cid", cid)
        if main_sid is not None:
            _add_update("main_sid", "main_sid", main_sid)

        if not updates:
            return product

        app.db.execute(
            f"""
            UPDATE Products
            SET {', '.join(updates)}
            WHERE id = :id
            """,
            **params,
        )
        # TODO: function to add images when uploaded
        return Product.get(product_id)

    @staticmethod
    def list_categories():
        """Return all categories' id and name."""
        rows = app.db.execute(
            """
            SELECT id, name
            FROM Categories
            ORDER BY name
            """
        )
        return rows

    @staticmethod
    def get_one_products_feedback(pid):
        """Get all feedback for a product."""
        rows = app.db.execute(
            """
            SELECT *
            FROM ProductFeedback
            WHERE pid = :pid
            """,
            pid=pid,
        )
        return rows
