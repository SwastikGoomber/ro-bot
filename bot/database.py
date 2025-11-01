import sqlite3

class Database:
    def __init__(self, db_file):
        self.conn = sqlite3.connect(db_file)
        self.cursor = self.conn.cursor()
        self.create_tables()

    def create_tables(self):
        """Create the necessary tables if they don't exist."""
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                username TEXT UNIQUE
            )
        """)
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS wishlists (
                id INTEGER PRIMARY KEY,
                wisher_id INTEGER,
                wished_id INTEGER,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (wisher_id) REFERENCES users (id),
                FOREIGN KEY (wished_id) REFERENCES users (id)
            )
        """)
        self.conn.commit()
        self.create_messages_table()

    def create_messages_table(self):
        """Create the messages table."""
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY,
                user_id INTEGER,
                message_content TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                channel TEXT,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        """)
        self.conn.commit()

    def add_message(self, user_id, message_content, channel):
        """Add a new message and ensure only the latest 10 messages per user are kept."""
        self.cursor.execute(
            """
            INSERT INTO messages (user_id, message_content, channel)
            VALUES (?, ?, ?)
            """,
            (user_id, message_content, channel)
        )
        self.conn.commit()
        
        # Delete older messages to keep only the last 10
        self.cursor.execute(
            """
            DELETE FROM messages
            WHERE id NOT IN (
                SELECT id FROM messages
                WHERE user_id = ?
                ORDER BY timestamp DESC
                LIMIT 10
            ) AND user_id = ?
            """,
            (user_id, user_id)
        )
        self.conn.commit()

    def get_user(self, username):
        """Get a user by their username."""
        self.cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
        return self.cursor.fetchone()

    def add_user(self, username):
        """Add a new user."""
        self.cursor.execute("INSERT INTO users (username) VALUES (?)", (username,))
        self.conn.commit()
        return self.cursor.lastrowid

    def add_wishlist(self, wisher_id, wished_id):
        """Add a new wishlist entry."""
        self.cursor.execute(
            "INSERT INTO wishlists (wisher_id, wished_id) VALUES (?, ?)",
            (wisher_id, wished_id)
        )
        self.conn.commit()

    def get_wishlist_count(self, wished_id):
        """Get the total number of times a user has been wishlisted."""
        self.cursor.execute("SELECT COUNT(*) FROM wishlists WHERE wished_id = ?", (wished_id,))
        return self.cursor.fetchone()[0]

    def get_wishlist_stats(self, wished_id):
        """Get the breakdown of who has wishlisted a user."""
        self.cursor.execute("""
            SELECT u.username, COUNT(*)
            FROM wishlists w
            JOIN users u ON w.wisher_id = u.id
            WHERE w.wished_id = ?
            GROUP BY u.username
            ORDER BY COUNT(*) DESC
        """, (wished_id,))
        return self.cursor.fetchall()

    def get_user_wishlist_count(self, wisher_id):
        """Get the number of times a user has wishlisted others."""
        self.cursor.execute("SELECT COUNT(*) FROM wishlists WHERE wisher_id = ?", (wisher_id,))
        return self.cursor.fetchone()[0]

    def get_user_messages(self, user_id, limit=10):
        """Get the latest messages for a user."""
        self.cursor.execute(
            """
            SELECT id, message_content, timestamp, channel
            FROM messages
            WHERE user_id = ?
            ORDER BY timestamp DESC
            LIMIT ?
            """,
            (user_id, limit)
        )
        return self.cursor.fetchall()

    def get_messages_by_channel(self, user_id, channel):
        """Get messages for a user in a specific channel."""
        self.cursor.execute(
            """
            SELECT id, message_content, timestamp
            FROM messages
            WHERE user_id = ? AND channel = ?
            ORDER BY timestamp DESC
            """,
            (user_id, channel)
        )
        return self.cursor.fetchall()

