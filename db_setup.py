#!/usr/bin/env python3
"""
Database setup script for the DSA Social Network.
Run this once to initialize the database with all required tables.
"""

import mysql.connector
from mysql.connector import errorcode
from database.db_connection import connect_db

#!/usr/bin/env python3
"""
Database setup script for the DSA Social Network.
Run this once to initialize the database with all required tables.
"""

import mysql.connector
from mysql.connector import errorcode
from database.db_connection import connect_db

def setup_database():
    """Initialize the social_network database and all tables."""

    try:
        # Try to connect to the database directly
        conn = connect_db()
        cursor = conn.cursor()

        print("✓ Connected to database 'social_network'")

        # Create users table if it doesn't exist
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                username VARCHAR(255) PRIMARY KEY,
                password VARCHAR(255) NOT NULL,
                bio VARCHAR(500) DEFAULT '',
                interests VARCHAR(255) DEFAULT '',
                location VARCHAR(100) DEFAULT '',
                profile_picture VARCHAR(255) DEFAULT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        print("✓ Users table created")

        # Create friends table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS friends (
                user1 VARCHAR(255) NOT NULL,
                user2 VARCHAR(255) NOT NULL,
                PRIMARY KEY (user1, user2),
                FOREIGN KEY (user1) REFERENCES users(username) ON DELETE CASCADE,
                FOREIGN KEY (user2) REFERENCES users(username) ON DELETE CASCADE
            )
        """)
        print("✓ Friends table created")

        # Create posts table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS posts (
                id INT AUTO_INCREMENT PRIMARY KEY,
                author VARCHAR(255) NOT NULL,
                caption TEXT,
                image_url VARCHAR(255),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (author) REFERENCES users(username) ON DELETE CASCADE
            )
        """)
        print("✓ Posts table created")

        # Create follows table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS follows (
                follower VARCHAR(255) NOT NULL,
                followee VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (follower, followee),
                FOREIGN KEY (follower) REFERENCES users(username) ON DELETE CASCADE,
                FOREIGN KEY (followee) REFERENCES users(username) ON DELETE CASCADE
            )
        """)
        print("✓ Follows table created")

        # Create likes table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS likes (
                id INT AUTO_INCREMENT PRIMARY KEY,
                post_id INT NOT NULL,
                username VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE KEY unique_like (post_id, username),
                FOREIGN KEY (post_id) REFERENCES posts(id) ON DELETE CASCADE,
                FOREIGN KEY (username) REFERENCES users(username) ON DELETE CASCADE
            )
        """)
        print("✓ Likes table created")

        # Create activity_log table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS activity_log (
                id INT AUTO_INCREMENT PRIMARY KEY,
                action VARCHAR(50) NOT NULL,
                user1 VARCHAR(255),
                user2 VARCHAR(255),
                action_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user1) REFERENCES users(username) ON DELETE CASCADE,
                FOREIGN KEY (user2) REFERENCES users(username) ON DELETE CASCADE
            )
        """)
        print("✓ Activity log table created")

        # Create friend_requests table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS friend_requests (
                id INT AUTO_INCREMENT PRIMARY KEY,
                sender VARCHAR(255) NOT NULL,
                receiver VARCHAR(255) NOT NULL,
                status ENUM('pending', 'accepted', 'rejected') DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE KEY unique_request (sender, receiver),
                FOREIGN KEY (sender) REFERENCES users(username) ON DELETE CASCADE,
                FOREIGN KEY (receiver) REFERENCES users(username) ON DELETE CASCADE
            )
        """)
        print("✓ Friend requests table created")

        # Create indexes for better performance
        try:
            cursor.execute("CREATE INDEX idx_username ON users(username)")
            cursor.execute("CREATE INDEX idx_interests ON users(interests)")
            print("✓ Indexes created")
        except mysql.connector.Error as err:
            if err.errno == errorcode.ER_DUP_KEYNAME:
                print("✓ Indexes already exist")
            else:
                print(f"Warning: Could not create indexes: {err}")

        conn.commit()
        conn.close()

        print("\n🎉 Database setup complete!")
        print("You can now run: python3 app.py")

    except mysql.connector.Error as err:
        print(f"❌ Database error: {err}")
        print("Make sure MySQL is running and the database 'social_network' exists.")
        print("You may need to create the database manually:")
        print("  mysql -u social_user -p1234 -e 'CREATE DATABASE social_network;'")
        return False

    return True

def add_sample_data():
    """Add some sample users and posts for testing."""
    try:
        conn = connect_db()
        cursor = conn.cursor()

        # Sample users
        sample_users = [
            ("alice", "pass123", "Hi, I'm Alice!", "Python, AI", "New York"),
            ("bob", "pass123", "Bob here, love coding!", "JavaScript, React", "San Francisco"),
            ("charlie", "pass123", "Charlie - full stack dev", "Node.js, Vue", "London"),
            ("diana", "pass123", "Diana, data scientist", "Python, ML", "Berlin")
        ]

        for username, password, bio, interests, location in sample_users:
            cursor.execute(
                "INSERT INTO users (username, password, bio, interests, location) VALUES (%s, %s, %s, %s, %s) "
                "ON DUPLICATE KEY UPDATE password=VALUES(password), bio=VALUES(bio), interests=VALUES(interests), location=VALUES(location)",
                (username, password, bio, interests, location)
            )

        # Sample friendships
        friendships = [("alice", "bob"), ("alice", "charlie"), ("bob", "charlie"), ("charlie", "diana")]
        for u1, u2 in friendships:
            cursor.execute("INSERT IGNORE INTO friends (user1, user2) VALUES (%s, %s)", (u1, u2))
            cursor.execute("INSERT IGNORE INTO friends (user1, user2) VALUES (%s, %s)", (u2, u1))

        # Sample follows
        follows = [("alice", "bob"), ("bob", "alice"), ("charlie", "alice"), ("diana", "charlie")]
        for follower, followee in follows:
            cursor.execute("INSERT IGNORE INTO follows (follower, followee) VALUES (%s, %s)", (follower, followee))

        # Sample posts
        posts = [
            ("alice", "Hello world! Starting my coding journey.", "https://picsum.photos/400/300?random=1"),
            ("bob", "Just built an awesome React app!", "https://picsum.photos/400/300?random=2"),
            ("charlie", "Learning about graph algorithms today", "https://picsum.photos/400/300?random=3"),
            ("diana", "Data science is amazing!", "https://picsum.photos/400/300?random=4"),
            ("alice", "Beautiful sunset from my window", "https://picsum.photos/400/300?random=5")
        ]

        for author, caption, image_url in posts:
            cursor.execute(
                "INSERT INTO posts (author, caption, image_url) VALUES (%s, %s, %s)",
                (author, caption, image_url)
            )

        conn.commit()
        conn.close()

        print("✓ Sample data added!")
        print("Sample users: alice, bob, charlie, diana (password: pass123)")

    except mysql.connector.Error as err:
        print(f"❌ Error adding sample data: {err}")

if __name__ == "__main__":
    print("🚀 Setting up DSA Social Network database...")
    if setup_database():
        print("\n📝 Add sample data? (y/n): ", end="")
        response = input().strip().lower()
        if response in ['y', 'yes']:
            add_sample_data()
        else:
            print("✓ Setup complete. Run 'python3 app.py' to start the app.")