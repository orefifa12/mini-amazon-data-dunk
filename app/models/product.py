from flask import current_app as app


class Product:
    def __init__(
        self,
        id,
        name,
        price=None,
        quantity=None,
        category_name=None,
        cid=None,
        description=None,
        available=None,
        creator_id=None,
        image_links=None,
    ):
        self.id = id
        self.name = name
        self.price = price
        self.quantity = quantity
        self.category_name = category_name
        self.cid = cid
        self.description = description
        self.available = available
        self.creator_id = creator_id
        self.image_links = image_links or []

    @staticmethod
    def _attach_images(rows):
        """Attach ordered image links for each product row."""
        products = []
        for row in rows:
            pid = row[0]
            image_rows = app.db.execute(
                """
                SELECT image_link
                FROM ProductImages
                WHERE pid = :pid
                ORDER BY order_index
                """,
                pid=pid,
            )
            raw_links = [r[0] for r in image_rows]
            # Accept hosted URLs or local filenames with an extension
            image_links = []
            for l in raw_links:
                if not l:
                    continue
                if l.startswith("http://") or l.startswith("https://"):
                    image_links.append(l)
                elif "." in l:
                    image_links.append(l)
            products.append(Product(*row, image_links))
        return products

    @staticmethod
    def _clean_image_link(link):
        if not link:
            return None
        link = link.strip()
        if not link:
            return None
        if link.startswith("http://") or link.startswith("https://"):
            return link
        if "." in link:  # simple extension check for static filenames
            return link
        return None

    @staticmethod
    def _add_image_links(pid, image_links):
        """Insert multiple image links into ProductImages with incremental order, skipping invalid/dupes."""
        if not image_links:
            return
        # Determine next order index once
        next_idx_rows = app.db.execute(
            """
            SELECT COALESCE(MAX(order_index)+1, 0) FROM ProductImages WHERE pid = :pid
            """,
            pid=pid,
        )
        next_idx = next_idx_rows[0][0] if next_idx_rows else 0
        for link in image_links:
            cleaned = Product._clean_image_link(link)
            if not cleaned:
                continue
            app.db.execute(
                """
                INSERT INTO ProductImages (pid, image_link, order_index)
                VALUES (:pid, :link, :idx)
                ON CONFLICT (pid, image_link) DO NOTHING
                """,
                pid=pid,
                link=cleaned,
                idx=next_idx,
            )
            next_idx += 1

    @staticmethod
    def _base_select(where_clause="", extra_params=None, order_clause="ORDER BY p.name"):
        """Reusable select for fetching product metadata and seller details."""
        params = extra_params or {}
        rows = app.db.execute(
            f"""
            SELECT
                p.id,
                p.name,
                COALESCE(i.price, p.price) AS display_price,
                COALESCE(i.quantity, 0) AS quantity,
                c.name AS category_name,
                p.cid,
                p.description,
                p.available,
                p.creator_id
            FROM Products p
            LEFT JOIN Categories c ON p.cid = c.id
            LEFT JOIN Inventory i
                ON p.id = i.pid AND (
                    (p.main_sid IS NOT NULL AND i.sid = p.main_sid)
                    OR (p.main_sid IS NULL AND i.sid = p.creator_id)
                )
            {where_clause}
            {order_clause}
            """,
            **params,
        )
        return rows

    @staticmethod
    def get(id):
        """
        Retrieve a single product by ID including its images and metadata.
        """
        rows = Product._base_select("WHERE p.id = :id", {"id": id}, order_clause="")
        products = Product._attach_images(rows)
        return products[0] if products else None

    @staticmethod
    def get_all(available=True):
        """
        Retrieve all products, optionally filtered by availability.
        """
        where = []
        params = {}
        if available is not None:
            where.append("p.available = :available")
            params["available"] = available
        where_sql = f"WHERE {' AND '.join(where)}" if where else ""
        rows = Product._base_select(
            where_sql,
            params,
            order_clause="ORDER BY p.name",
        )
        return Product._attach_images(rows)

    @staticmethod
    def search(search):
        """
        Search by product name (case-insensitive).
        """
        formatted = f"%{search}%"
        rows = Product._base_select(
            "WHERE p.name ILIKE :search",
            {"search": formatted},
            order_clause="ORDER BY p.name",
        )
        return Product._attach_images(rows)

    @staticmethod
    def get_highest_k(k):
        """
        Get the top-k highest priced products.
        """
        rows = Product._base_select(
            "",
            {"k": k},
            order_clause="ORDER BY display_price DESC NULLS LAST LIMIT :k",
        )
        return [
            {
                "id": r[0],
                "name": r[1],
                "price": r[2],
                "available": r[8],
                "category_name": r[4],
            }
            for r in rows
        ]

    @staticmethod
    def create(
        name,
        description,
        price,
        creator_id,
        image_url=None,
        image_urls=None,
        available=True,
        cid=None,
        main_sid=None,
    ):
        """
        Create a new product entry. Only the creator can edit later.
        """
        if not name or not name.strip():
            raise ValueError("Product name is required")
        if price is None or float(price) < 0:
            raise ValueError("Price must be >= 0")
        if cid is None:
            raise ValueError("Category is required")

        # Default main seller to creator if not provided
        if main_sid is None:
            main_sid = creator_id

        try:
            rows = app.db.execute(
                """
                INSERT INTO Products
                    (name, description, price, available, creator_id, cid, main_sid)
                VALUES
                    (:name, :description, :price, :available, :creator_id, :cid, :main_sid)
                RETURNING id
                """,
                name=name.strip(),
                description=description.strip() if description else None,
                price=float(price),
                available=available,
                creator_id=creator_id,
                cid=int(cid),
                main_sid=main_sid,
            )
            new_id = rows[0][0]
            # Store images into ProductImages
            links = []
            if image_url:
                links.append(image_url)
            if image_urls:
                links.extend(image_urls)
            Product._add_image_links(new_id, links)
            return Product.get(new_id)
        except Exception as e:
            if "unique" in str(e).lower() or "duplicate" in str(e).lower():
                raise ValueError(f"Product name '{name}' already exists")
            raise

    @staticmethod
    def update(
        product_id,
        creator_id,
        name=None,
        description=None,
        price=None,
        image_url=None,
        image_urls=None,
        available=None,
        cid=None,
        main_sid=None,
    ):
        """
        Update product fields. Only the creator can update.
        """
        product = Product.get(product_id)
        if not product:
            raise ValueError("Product not found")
        if product.creator_id != creator_id:
            raise PermissionError("Only the product creator can edit this product")

        updates = []
        params = {"id": product_id}

        def add_update(column, value_key, value):
            updates.append(f"{column} = :{value_key}")
            params[value_key] = value

        if name is not None:
            add_update("name", "name", name.strip())
        if description is not None:
            add_update("description", "description", description.strip())
        if price is not None:
            add_update("price", "price", float(price))
        if image_url is not None:
            add_update("image_url", "image_url", image_url.strip() if image_url else None)
        if available is not None:
            add_update("available", "available", available)
        if cid is not None:
            add_update("cid", "cid", cid)
        if main_sid is not None:
            add_update("main_sid", "main_sid", main_sid)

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
        # Also add new image links if provided
        links = []
        if image_url:
            links.append(image_url)
        if image_urls:
            links.extend(image_urls)
        Product._add_image_links(product_id, links)
        return Product.get(product_id)

    @staticmethod
    def list_categories():
        """Return all categories as (id, name) tuples."""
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
