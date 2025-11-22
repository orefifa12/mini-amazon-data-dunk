from flask import current_app as app

class Wishlist:
    def __init__(self, id, uid, pid, time_added):
        self.id = id
        self.uid = uid
        self.pid = pid
        self.time_added = time_added

    @staticmethod
    def get(id):
        rows = app.db.execute(
            '''
            SELECT id, uid, pid, time_added
            FROM Wishes
            WHERE id = :id
            ''',
            id=id
          )
        return Wishlist(*(rows[0])) if rows else None
    
    @staticmethod
    def get_by_user_id(user_id):
        rows = app.db.execute(
            """
            SELECT *
            FROM Wishes
            WHERE uid = :user_id
            """,
            user_id=user_id
        )
        return [Wishlist(*row) for row in rows] if rows else []
    
    @staticmethod
    def add_wishlist_item(uid, pid, time_added):
        rows = app.db.execute(
            """
            INSERT INTO Wishes(uid, pid, time_added)
            VALUES(:uid, :pid, :time_added)
            RETURNING id
            """,
            uid=uid,
            pid=pid,
            time_added = time_added
        )
        id = rows[0][0]
        return Wishlist.get(id)