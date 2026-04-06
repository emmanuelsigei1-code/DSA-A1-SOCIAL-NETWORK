import mysql.connector
from mysql.connector import errorcode
from database.db_connection import connect_db
from collections import deque


class FriendManager:
    def __init__(self):
        try:
            self.conn = connect_db()
            print("✓ Database connection successful")
        except Exception as e:
            print(f"❌ Database connection failed: {e}")
            print("Make sure MySQL is running and the database 'social_network' exists.")
            raise

        self.network = {}
        self.undo_stack = []
        self.action_history = []  # Track all actions for activity log
        self.followers = {}
        self.following = {}

        try:
            self.ensure_schema()
            self.load_users()
            self.load_follows()
            print("✓ Database initialized successfully")
        except Exception as e:
            print(f"❌ Database initialization failed: {e}")
            raise

    def ensure_schema(self):
        cursor = self.conn.cursor()

        cursor.execute("SHOW TABLES LIKE 'users'")
        result = cursor.fetchone()
        cursor.close()

        if not result:
            cursor = self.conn.cursor()
            cursor.execute(
                """
                CREATE TABLE users (
                    username VARCHAR(255) PRIMARY KEY,
                    password VARCHAR(255) NOT NULL
                )
                """
            )
            self.conn.commit()
            cursor.close()

        user_columns = [
            ("bio", "VARCHAR(500) DEFAULT ''"),
            ("interests", "VARCHAR(255) DEFAULT ''"),
            ("location", "VARCHAR(100) DEFAULT ''"),
            ("profile_picture", "VARCHAR(255) DEFAULT NULL"),
            ("created_at", "TIMESTAMP DEFAULT CURRENT_TIMESTAMP")
        ]

        for column, definition in user_columns:
            cursor = self.conn.cursor()
            cursor.execute("SHOW COLUMNS FROM users LIKE %s", (column,))
            result = cursor.fetchone()
            cursor.close()

            if not result:
                cursor = self.conn.cursor()
                cursor.execute(f"ALTER TABLE users ADD COLUMN {column} {definition}")
                cursor.close()

        # Create other tables
        tables = [
            ("posts", """
                CREATE TABLE IF NOT EXISTS posts (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    author VARCHAR(255) NOT NULL,
                    caption TEXT,
                    image_url VARCHAR(255),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (author) REFERENCES users(username) ON DELETE CASCADE
                )
            """),
            ("follows", """
                CREATE TABLE IF NOT EXISTS follows (
                    follower VARCHAR(255) NOT NULL,
                    followee VARCHAR(255) NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (follower, followee),
                    FOREIGN KEY (follower) REFERENCES users(username) ON DELETE CASCADE,
                    FOREIGN KEY (followee) REFERENCES users(username) ON DELETE CASCADE
                )
            """),
            ("likes", """
                CREATE TABLE IF NOT EXISTS likes (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    post_id INT NOT NULL,
                    username VARCHAR(255) NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE KEY unique_like (post_id, username),
                    FOREIGN KEY (post_id) REFERENCES posts(id) ON DELETE CASCADE,
                    FOREIGN KEY (username) REFERENCES users(username) ON DELETE CASCADE
                )
            """),
            ("activity_log", """
                CREATE TABLE IF NOT EXISTS activity_log (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    action VARCHAR(50) NOT NULL,
                    user1 VARCHAR(255),
                    user2 VARCHAR(255),
                    action_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user1) REFERENCES users(username) ON DELETE CASCADE,
                    FOREIGN KEY (user2) REFERENCES users(username) ON DELETE CASCADE
                )
            """),
            ("friend_requests", """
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
        ]

        for table_name, create_sql in tables:
            cursor = self.conn.cursor()
            cursor.execute(create_sql)
            cursor.close()

        # Create indexes
        indexes = [
            ("CREATE INDEX idx_username ON users(username)"),
            ("CREATE INDEX idx_interests ON users(interests)")
        ]

        for index_sql in indexes:
            try:
                cursor = self.conn.cursor()
                cursor.execute(index_sql)
                cursor.close()
            except mysql.connector.Error as err:
                if err.errno == errorcode.ER_DUP_KEYNAME:
                    pass  # Index already exists
                else:
                    print(f"Warning: Could not create index: {err}")

        self.conn.commit()

    def load_users(self):
        cursor = self.conn.cursor()

        cursor.execute("SELECT username FROM users")
        users = cursor.fetchall()
        cursor.close()

        for user in users:
            self.network[user[0]] = []
            self.followers[user[0]] = []
            self.following[user[0]] = []

        cursor = self.conn.cursor()
        cursor.execute("SELECT user1, user2 FROM friends")
        friendships = cursor.fetchall()
        cursor.close()

        for u1, u2 in friendships:
            if u1 in self.network and u2 in self.network:
                self.network[u1].append(u2)
                self.network[u2].append(u1)

    def load_follows(self):
        cursor = self.conn.cursor()
        cursor.execute("SELECT follower, followee FROM follows")
        follow_rows = cursor.fetchall()
        cursor.close()

        for follower, followee in follow_rows:
            if follower in self.following:
                self.following[follower].append(followee)
            if followee in self.followers:
                self.followers[followee].append(follower)

    # ✅ UPDATED: create_user now includes password
    def create_user(self, username, password):
        if self.get_canonical_username(username):
            print(f"User {username} already exists")
            return False

        cursor = self.conn.cursor()

        cursor.execute("SELECT * FROM users WHERE username=%s", (username,))
        result = cursor.fetchone()
        cursor.close()

        if result:
            print(f"User {username} already exists")
            return False

        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT INTO users (username, password) VALUES (%s, %s)",
            (username, password)
        )
        self.conn.commit()
        cursor.close()

        self.network[username] = []
        self.followers[username] = []
        self.following[username] = []
        print(f"User {username} created successfully")
        return True

    def get_canonical_username(self, username):
        if username in self.network:
            return username
        lower_username = username.lower()
        for existing_username in self.network:
            if existing_username.lower() == lower_username:
                return existing_username
        return None

    # ✅ NEW: login method
    def login(self, username, password):
        cursor = self.conn.cursor()

        cursor.execute(
            "SELECT username FROM users WHERE username=%s AND password=%s",
            (username, password)
        )

        result = cursor.fetchone()
        cursor.close()

        if result:
            canonical_username = result[0]
            print(f"Login successful. Welcome {canonical_username}!")
            return canonical_username
        else:
            print("Invalid username or password")
            return None

    def send_request(self, sender, receiver):
        print(f"{sender} sent a request to {receiver}")

    def accept_request(self, sender, receiver):
        if sender not in self.network or receiver not in self.network:
            print("Invalid users for friendship")
            return

        self.network[sender].append(receiver)
        self.network[receiver].append(sender)

        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT INTO friends (user1, user2) VALUES (%s, %s)",
            (sender, receiver)
        )
        self.conn.commit()

        self.undo_stack.append(("remove_friendship", sender, receiver))
        self.action_history.append({
            "action": "add_friendship",
            "user1": sender,
            "user2": receiver
        })

        print(f"{receiver} accepted request from {sender}")

    def undo(self):
        if not self.undo_stack:
            print("Nothing to undo")
            return

        action = self.undo_stack.pop()

        if action[0] == "remove_friendship":
            u1, u2 = action[1], action[2]

            if u2 in self.network[u1]:
                self.network[u1].remove(u2)
            if u1 in self.network[u2]:
                self.network[u2].remove(u1)

            cursor = self.conn.cursor()
            cursor.execute(
                "DELETE FROM friends WHERE user1=%s AND user2=%s",
                (u1, u2)
            )
            self.conn.commit()

            print(f"Undo: Removed friendship between {u1} and {u2}")

    def display_network(self):
        for user in self.network:
            print(f"{user} -> {self.network[user]}")

    def delete_user(self, username):
        if username not in self.network:
            print(f"User {username} does not exist")
            return

        friends = list(self.network[username])
        for friend in friends:
            if username in self.network.get(friend, []):
                self.network[friend].remove(username)

        if username in self.followers:
            for follower in list(self.followers[username]):
                if username in self.following.get(follower, []):
                    self.following[follower].remove(username)

        if username in self.following:
            for followee in list(self.following[username]):
                if username in self.followers.get(followee, []):
                    self.followers[followee].remove(username)

        del self.network[username]
        self.followers.pop(username, None)
        self.following.pop(username, None)

        cursor = self.conn.cursor()
        cursor.execute(
            "DELETE FROM friends WHERE user1=%s OR user2=%s",
            (username, username)
        )
        cursor.execute(
            "DELETE FROM follows WHERE follower=%s OR followee=%s",
            (username, username)
        )
        cursor.execute(
            "DELETE FROM users WHERE username=%s",
            (username,)
        )
        self.conn.commit()
        cursor.close()

        print(f"User {username} deleted successfully")

    def follow_user(self, follower, followee):
        follower = self.get_canonical_username(follower) or follower
        followee = self.get_canonical_username(followee) or followee

        if follower == followee:
            print("Cannot follow yourself")
            return False
        if follower not in self.network or followee not in self.network:
            print("Invalid follower or followee")
            return False
        if followee in self.following.get(follower, []):
            print(f"{follower} already follows {followee}")
            return False

        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT IGNORE INTO follows (follower, followee) VALUES (%s, %s)",
            (follower, followee)
        )
        self.conn.commit()
        cursor.close()

        self.following[follower].append(followee)
        self.followers[followee].append(follower)
        self.action_history.append({
            "action": "follow",
            "user1": follower,
            "user2": followee
        })
        print(f"{follower} followed {followee}")
        return True

    def unfollow_user(self, follower, followee):
        follower = self.get_canonical_username(follower) or follower
        followee = self.get_canonical_username(followee) or followee

        if follower == followee:
            print("Cannot unfollow yourself")
            return False
        if followee not in self.following.get(follower, []):
            print(f"{follower} is not following {followee}")
            return False

        cursor = self.conn.cursor()
        cursor.execute(
            "DELETE FROM follows WHERE follower=%s AND followee=%s",
            (follower, followee)
        )
        self.conn.commit()
        cursor.close()

        self.following[follower].remove(followee)
        self.followers[followee].remove(follower)
        self.action_history.append({
            "action": "unfollow",
            "user1": follower,
            "user2": followee
        })
        print(f"{follower} unfollowed {followee}")
        return True

    def is_following(self, follower, followee):
        follower = self.get_canonical_username(follower)
        followee = self.get_canonical_username(followee)
        if not follower or not followee:
            return False
        return followee in self.following.get(follower, [])

    def create_post(self, author, caption, image_url=""):
        if author not in self.network:
            print(f"User {author} does not exist")
            return False

        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT INTO posts (author, caption, image_url) VALUES (%s, %s, %s)",
            (author, caption, image_url if image_url else None)
        )
        self.conn.commit()
        cursor.close()
        print(f"{author} created a new post")
        return True

    def toggle_like(self, post_id, username):
        if username not in self.network:
            print("Invalid user for like")
            return False

        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT id FROM likes WHERE post_id=%s AND username=%s",
            (post_id, username)
        )
        result = cursor.fetchone()
        cursor.close()

        cursor = self.conn.cursor()
        if result:
            cursor.execute(
                "DELETE FROM likes WHERE post_id=%s AND username=%s",
                (post_id, username)
            )
            self.conn.commit()
            cursor.close()
            print(f"{username} removed like from post {post_id}")
            return False

        cursor.execute(
            "INSERT INTO likes (post_id, username) VALUES (%s, %s)",
            (post_id, username)
        )
        self.conn.commit()
        cursor.close()
        print(f"{username} liked post {post_id}")
        return True

    def get_liked_post_ids(self, username):
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT post_id FROM likes WHERE username=%s",
            (username,)
        )
        result = cursor.fetchall()
        cursor.close()
        return {post_id for (post_id,) in result}

    def get_feed(self, username):
        authors = self.following.get(username, []) + [username]
        placeholders = ",".join(["%s"] * len(authors))
        cursor = self.conn.cursor()
        cursor.execute(
            f"SELECT p.id, p.author, p.caption, p.image_url, p.created_at, COUNT(l.id) AS likes "
            f"FROM posts p LEFT JOIN likes l ON p.id = l.post_id "
            f"WHERE p.author IN ({placeholders}) "
            f"GROUP BY p.id ORDER BY p.created_at DESC",
            tuple(authors)
        )

        result = cursor.fetchall()
        cursor.close()

        liked_posts = self.get_liked_post_ids(username)
        feed = []
        for post_id, author, caption, image_url, created_at, likes in result:
            feed.append({
                "id": post_id,
                "author": author,
                "caption": caption or "",
                "image_url": image_url or "",
                "created_at": str(created_at),
                "likes_count": likes,
                "liked": post_id in liked_posts
            })
        return feed

    def get_user_posts(self, username):
        username = self.get_canonical_username(username)
        if not username:
            return []

        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT p.id, p.author, p.caption, p.image_url, p.created_at, COUNT(l.id) AS likes "
            "FROM posts p LEFT JOIN likes l ON p.id = l.post_id "
            "WHERE p.author=%s "
            "GROUP BY p.id ORDER BY p.created_at DESC",
            (username,)
        )

        result = cursor.fetchall()
        cursor.close()

        liked_posts = self.get_liked_post_ids(username)
        return [
            {
                "id": post_id,
                "author": author,
                "caption": caption or "",
                "image_url": image_url or "",
                "created_at": str(created_at),
                "likes_count": likes,
                "liked": post_id in liked_posts
            }
            for post_id, author, caption, image_url, created_at, likes in result
        ]

    def get_mutual_friends(self, user1, user2):
        if user1 not in self.network or user2 not in self.network:
            return []

        friends_user1 = set(self.network[user1])
        friends_user2 = set(self.network[user2])

        mutual = list(friends_user1.intersection(friends_user2))
        return sorted(mutual)

    def search_users(self, query):
        query = query.lower()
        results = [user for user in self.network if query in user.lower()]
        return sorted(results)

    def find_path(self, start, end):
        if start not in self.network or end not in self.network:
            return None

        if start == end:
            return [start]

        visited = {start}
        queue = deque([(start, [start])])

        while queue:
            current, path = queue.popleft()
            for neighbor in self.network.get(current, []):
                if neighbor == end:
                    return path + [neighbor]
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append((neighbor, path + [neighbor]))

        return None

    def get_network_statistics(self):
        total_users = len(self.network)

        if total_users == 0:
            return {
                "total_users": 0,
                "total_friendships": 0,
                "average_degree": 0,
                "network_density": 0,
                "isolated_users": 0
            }

        total_edges = sum(len(friends) for friends in self.network.values()) // 2
        average_degree = sum(len(friends) for friends in self.network.values()) / total_users
        isolated_users = sum(1 for user in self.network if len(self.network[user]) == 0)
        max_edges = total_users * (total_users - 1) / 2
        density = total_edges / max_edges if max_edges > 0 else 0

        return {
            "total_users": total_users,
            "total_friendships": total_edges,
            "average_degree": average_degree,
            "network_density": density,
            "isolated_users": isolated_users
        }

    def find_communities(self):
        visited = set()
        communities = []

        def dfs(node, community):
            visited.add(node)
            community.append(node)
            for neighbor in self.network.get(node, []):
                if neighbor not in visited:
                    dfs(neighbor, community)

        for user in self.network:
            if user not in visited:
                community = []
                dfs(user, community)
                communities.append(sorted(community))

        return sorted(communities, key=len, reverse=True)

    def get_activity_history(self):
        return self.action_history.copy()

    def get_mutual_friends_count(self, user1, user2):
        mutual = self.get_mutual_friends(user1, user2)
        return len(mutual)

    def get_user_profile(self, username):
        username = self.get_canonical_username(username)
        if not username:
            return None

        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT username, bio, interests, location, created_at, profile_picture FROM users WHERE username=%s",
            (username,)
        )

        result = cursor.fetchone()
        if not result:
            cursor.close()
            return None

        profile_data = {
            "username": result[0],
            "bio": result[1] if result[1] else "",
            "interests": result[2] if result[2] else "",
            "location": result[3] if result[3] else "",
            "created_at": str(result[4]) if result[4] else "",
            "friends_count": len(self.network[username]),
            "followers_count": len(self.followers.get(username, [])),
            "following_count": len(self.following.get(username, [])),
            "profile_picture": result[5] if result[5] else "",
            "friends": self.network[username]
        }
        cursor.close()
        return profile_data

    def update_user_profile(self, username, bio="", interests="", location="", profile_picture=""):
        if username not in self.network:
            print(f"User {username} does not exist")
            return False

        cursor = self.conn.cursor()
        cursor.execute(
            "UPDATE users SET bio=%s, interests=%s, location=%s, profile_picture=%s WHERE username=%s",
            (bio, interests, location, profile_picture if profile_picture else None, username)
        )
        self.conn.commit()
        cursor.close()

        print(f"Profile updated for {username}")
        return True

    def get_users_by_interests(self, interests_query):
        cursor = self.conn.cursor()
        query = interests_query.lower()

        cursor.execute("SELECT username FROM users")
        users = cursor.fetchall()

        results = []
        for (user,) in users:
            cursor.execute(
                "SELECT interests FROM users WHERE username=%s",
                (user,)
            )
            interests = cursor.fetchone()
            if interests and interests[0] and query in interests[0].lower():
                results.append(user)

        cursor.close()
        return sorted(results)

    def get_most_connected_users(self, top_k=10):
        user_degrees = [(user, len(friends)) for user, friends in self.network.items()]
        user_degrees.sort(key=lambda x: x[1], reverse=True)

        return user_degrees[:top_k]