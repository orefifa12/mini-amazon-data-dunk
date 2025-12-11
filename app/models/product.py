from flask import current_app as app
import math
from werkzeug.utils import secure_filename
import os
import uuid

"""
Model: Product
Purpose:
    - Represents product entities and handles all database interactions related
      to products, categories, images, tags, pricing, and inventory.
    - Provides search, filtering, image management, tag management, creation,
      and update operations.
    - Contains SQL helpers used by route handlers and templates.

Notes:
    - This class abstracts DB queries and ensures consistent product hydration
      (images, tags, inventory price, review data).
"""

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
        tags=None,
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
        self.tags = tags or []

    @staticmethod
    def _base_select():
        # Shared SELECT/JOIN clause used by many queries to avoid duplication
        return """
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
        """

    @staticmethod
    def _add_images_and_rows(rows):
        """Attach ordered image links and tags for each product row.
           Uses batched lookups to avoid N+1 queries.
        """
        result = []
        pids = [r[0] for r in rows]
        image_map = {}
        tag_map = {}

        if pids:
            image_rows = app.db.execute(
                """
                SELECT pid, image_link
                FROM ProductImages
                WHERE pid = ANY(:pids)
                ORDER BY pid, order_index
                """,
                pids=pids,
            )
            for pid, link in image_rows:
                if link is None:
                    continue
                image_map.setdefault(pid, []).append(link)

            tag_rows = app.db.execute(
                """
                SELECT pid, tag_name
                FROM ProductTags
                WHERE pid = ANY(:pids)
                """,
                pids=pids,
            )
            for pid, tag in tag_rows:
                if tag is None:
                    continue
                tag_map.setdefault(pid, []).append(tag)

        for row in rows:
            pid = row[0]
            result.append(Product(*row, image_map.get(pid, []), tag_map.get(pid, [])))
        return result

    @staticmethod
    def _create_filter_components(filters):
        """ Internal method to generally create filtering clauses and params """
        where_clause_additions = ''
        where_params = {}
        # Build WHERE clause components based on dynamic filters
        # Minimum price filter
        if 'min_price' in filters and filters['min_price']:
            where_clause_additions += " AND price >= :min_price"
            where_params['min_price'] = float(filters['min_price'])
        # Maximum price filter
        if 'max_price' in filters and filters['max_price']:
            where_clause_additions += " AND price <= :max_price"
            where_params['max_price'] = float(filters['max_price'])
        # Minimum average rating filter
        if 'reviews' in filters and filters['reviews']:
            where_clause_additions += (  
                " AND review_count > 0 "
                " AND (review_score::float / review_count) >= :reviews"
            )
            where_params['reviews'] = float(filters['reviews'])
        # Minimum total number of reviews
        if 'review_count' in filters and filters['review_count']:
            where_clause_additions += " AND review_count >= :review_count"
            where_params['review_count'] = int(filters['review_count'])
        # Tag-based filtering (products having any of the selected tags)
        if 'tags' in filters and filters['tags']:
            tags = filters['tags']
            where_clause_additions += " AND Products.id IN ("
            where_clause_additions += """
                    SELECT pid FROM ProductTags
                    WHERE tag_name IN :tag_list
                )
            """
            where_params['tag_list'] = tuple(tags)
        return {
            "clause": where_clause_additions,
            "params": where_params
        }

    @staticmethod
    def get(id):
        """
        Retrieve a single product by ID including its images and metadata.
        """
        rows = app.db.execute(
            Product._base_select() + " WHERE Products.id = :id",
            id=id
        )
        products = Product._add_images_and_rows(rows)
        return products[0] if products else None

    @staticmethod
    def get_all():
        """
        Retrieve all products.
        """
        rows = app.db.execute(
            Product._base_select() + " ORDER BY Products.name",
        )
        return Product._add_images_and_rows(rows)

    @staticmethod
    def get_all_available():
        """
        Retrieve all products.
        """
        rows = app.db.execute(
            Product._base_select() + " WHERE Inventory.quantity > 0 ORDER BY Products.name"
        )
        return Product._add_images_and_rows(rows)

    @staticmethod
    def get_all_available_basic():
        """
        Lightweight fetch of available products (no images/tags hydration).
        Used for seller inventory add-dropdown to avoid extra queries.
        """
        rows = app.db.execute(
            """
            SELECT
                p.id,
                p.name,
                i.price,
                COALESCE(i.quantity, 0) AS quantity
            FROM Products p
            LEFT JOIN Inventory i
                ON i.pid = p.id AND i.sid = p.main_sid
            ORDER BY p.name
            """
        )
        return [
            {
                "id": r[0],
                "name": r[1],
                "price": r[2],
                "available": (r[3] or 0) > 0,
            }
            for r in rows
        ]

    @staticmethod
    def search_available_basic(query, limit=20, exclude_pids=None):
        """
        Lightweight search for products (id, name, price, available).
        Used by seller inventory typeahead to avoid loading all products.
        """
        try:
            limit = max(1, min(int(limit), 50))
        except Exception:
            limit = 20

        pattern = f"%{query.strip()}%" if query else "%"
        params = {"pattern": pattern, "limit": limit}

        exclude_clause = ""
        if exclude_pids:
            exclude_clause = "AND p.id <> ALL(:exclude_pids)"
            params["exclude_pids"] = list(exclude_pids)

        rows = app.db.execute(
            f"""
            SELECT
                p.id,
                p.name,
                i.price,
                COALESCE(i.quantity, 0) AS quantity
            FROM Products p
            LEFT JOIN Inventory i
                ON i.pid = p.id AND i.sid = p.main_sid
            WHERE p.name ILIKE :pattern
            {exclude_clause}
            ORDER BY p.name
            LIMIT :limit
            """,
            **params,
        )
        return [
            {
                "id": r[0],
                "name": r[1],
                "price": float(r[2]) if r[2] is not None else None,
                "available": (r[3] or 0) > 0,
            }
            for r in rows
        ]

    @staticmethod
    def search(search, search_cid='All', sortby='alphabetical', page=1, filters={}):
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

        # Wrap search term for ILIKE matching
        formatted_search = f"%{search}%"

        # Determine offset
        offset = (page - 1) * 50
        limit = 50

        # Determine filters
        where_obj = Product._create_filter_components(filters)
        where_clause_additions = where_obj["clause"]
        where_params = where_obj["params"]
        # Run full search query with filters, pagination, and sorting
        rows = app.db.execute(
            f"""{Product._base_select()}
            WHERE (Products.name ILIKE :search OR Products.description ILIKE :search)
                AND (:cid is NULL  OR Products.cid = :cid)
                {where_clause_additions}
            {order_clause}
            LIMIT :limit OFFSET :offset
            """,
            search=formatted_search,
            cid=search_cid,
            limit=limit,
            offset=offset,
            **where_params
        )
        return Product._add_images_and_rows(rows)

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
    def get_total_product_count(search, search_cid="All", filters={}):
        # determine the category
        if search_cid in (None, "", "All"):
            search_cid = None
        else:
            search_cid = int(search_cid)
        
        # Get filters
        where = Product._create_filter_components(filters)
        where_clause_additions = where['clause']
        where_params = where["params"]

        formatted_search = f"%{search}%"

        where_clause_additions_outer = where_clause_additions.replace("Products.id", "id")

        # Count total matches (used for pagination calculations)
        total = app.db.execute(
            f"""
            SELECT COUNT(*)
            FROM (
                {Product._base_select()} 
            ) AS Base
            WHERE (name ILIKE :search OR description ILIKE :search)
                AND (:cid is NULL  OR category_id = :cid)
                {where_clause_additions_outer}
            """,
            search=formatted_search,
            cid=search_cid,
            **where_params
        )[0][0]

        return total

    @staticmethod
    def create(name, description, price, image_urls=None, quantity=0, cid=None, main_sid=None, tags=[]):

        if not name.strip():
            raise ValueError("Product name is required")
        if not description.strip():
            raise ValueError("Product description is required")
        if cid is None:
            raise ValueError("Category is required")
        if main_sid is None:
            raise ValueError("Seller is required")
        if float(price) < 0:
            raise ValueError("Price must be >= 0")
        if quantity < 0:
            raise ValueError("Quantity must be >= 0")
        # Count actual uploaded images (ignore empty file inputs)
        real_images = [img for img in image_urls if img and img.filename]
        if len(real_images) < 1:
            raise ValueError("Must have at least 1 image")
        if len(real_images) > 4:
            raise ValueError("Must have less than 4 images")
        if len(tags) > 5:
            raise ValueError("Must have less less than 6 tags")

        # 1. Insert base product information
        row = app.db.execute(
            """
            INSERT INTO Products (name, description, cid, main_sid)
            VALUES (:name, :description, :cid, :main_sid)
            RETURNING id
            """,
            name=name.strip(),
            description=description.strip(),
            cid=int(cid),
            main_sid=main_sid
        )
        new_id = row[0][0]

        # Save uploaded images to filesystem
        UPLOAD_FOLDER = os.path.join(app.root_path, "static", "product-images")
        saved_filenames = []

        for img in real_images:
            if img and img.filename:
                ext = os.path.splitext(img.filename)[1]
                fname = f"{uuid.uuid4().hex}{ext}"
                path = os.path.join(UPLOAD_FOLDER, fname)
                img.save(path)
                saved_filenames.append(fname)

        for i, fname in enumerate(saved_filenames):
            app.db.execute(
                """
                INSERT INTO ProductImages (pid, image_link, order_index)
                VALUES (:pid, :link, :i)
                """,
                pid=new_id,
                link=fname,
                i=i
            )

        # Insert product tags
        for tag in tags:
            app.db.execute(
                """
                INSERT INTO ProductTags (pid, tag_name)
                VALUES (:pid, :name)
                """,
                pid=new_id,
                name=tag
            )

        # Insert initial seller inventory entry
        app.db.execute(
            """
            INSERT INTO Inventory (sid, pid, quantity, price)
            VALUES (:sid, :pid, :quantity, :price)
            """,
            sid=main_sid,
            pid=new_id,
            quantity=int(quantity),
            price=float(price)
        )

        return Product.get(new_id)
    
    @staticmethod
    def update(
        product_id,
        user_id,
        name='',
        description='',
        image_urls=[],
        cid=None,
        main_sid=None,
        price=None,
        tags=[],
        delete_images=[]
    ):
        """
        Update product fields. Only the creator can update.
        """
        product = Product.get(product_id)
        if not product:
            raise ValueError("Product not found")
        if product.main_sid != user_id:
            raise PermissionError("Only the product creator can edit this product")
        if not name or not name.strip():
            raise ValueError("Product name is required")
        if not description.strip():
            raise ValueError("Product description is required")
        if cid is None:
            raise ValueError("Category is required")
        if not price or float(price) < 0:
            raise ValueError("Price must be >= 0")
        if len(tags) > 5:
            raise ValueError("Must have less less than 6 tags")

        # Determine which existing images remain after deletions
        existing_remaining = [img for img in product.image_links if img not in delete_images]

        # Count number of newly uploaded images
        new_upload_count = sum(1 for img in image_urls if img and img.filename)

        # Validate combined total
        if len(existing_remaining) + new_upload_count < 1:
            raise ValueError("Must have at least 1 image")

        if len(existing_remaining) + new_upload_count > 4:
            raise ValueError("Must have less than or equal to 4 total images")

        updates = []
        params = {"id": product_id}

        def _add_update(column, value_key, value):
            updates.append(f"{column} = :{value_key}")
            params[value_key] = value

        if name is not None:
            _add_update("name", "name", name.strip())
        if description is not None and description != '':
            _add_update("description", "description", description.strip())
        if cid is not None:
            _add_update("cid", "cid", cid)
        if main_sid is not None:
            _add_update("main_sid", "main_sid", main_sid)
        if not updates:
            return product

        # Apply text field updates (name, description, category, seller)
        app.db.execute(
            f"""
            UPDATE Products
            SET {', '.join(updates)}
            WHERE id = :id
            """,
            **params,
        )
        # Update seller's inventory price
        app.db.execute(
            """
            UPDATE Inventory
            SET price = :price
            WHERE pid = :pid AND sid = :sid
            """,
            price=float(price),
            pid=product_id,
            sid=user_id
        )
        # Combine existing + new images
        # 1. Retrieve existing images that were NOT deleted
        kept_images = []
        for img in product.image_links:
            if img not in delete_images:
                kept_images.append(img)

        # 2. Save new uploaded images
        UPLOAD_FOLDER = os.path.join(app.root_path, "static", "product-images")
        new_files = []
        for img in image_urls:
            if img and img.filename:
                ext = os.path.splitext(img.filename)[1]
                fname = f"{uuid.uuid4().hex}{ext}"
                path = os.path.join(UPLOAD_FOLDER, fname)
                img.save(path)
                new_files.append(fname)

        # 3. Build final list
        final_images = kept_images + new_files

        if len(final_images) < 1 or len(final_images) > 4:
            raise ValueError("Total images must be between 1 and 4")

        # Replace all existing ProductImages entries with new order
        app.db.execute(
            """
            DELETE FROM ProductImages
            WHERE pid = :pid
            """,
            pid=product_id
        )

        for i, fname in enumerate(final_images):
            app.db.execute(
                """
                INSERT INTO ProductImages (pid, image_link, order_index)
                VALUES (:pid, :link, :i)
                """,
                pid=product_id,
                link=fname,
                i=i
            )

        # Replace all tags for this product
        app.db.execute(
            """
            DELETE FROM ProductTags
            WHERE pid = :pid
            """,
            pid=product_id
        )

        for tag in tags:
            app.db.execute(
                """
                INSERT INTO ProductTags (pid, tag_name)
                VALUES (:pid, :name)
                """,
                pid=product_id,
                name=tag
            )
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
    
    @staticmethod
    def get_tags_by_search(search = ''):
        """ Get all tags for products. """
        rows = app.db.execute(
            """
            SELECT DISTINCT tag_name
            FROM ProductTags
            WHERE tag_name ILIKE :q
            LIMIT 10
            """,
            q=f"%{search}%"
        )

        return rows
