# Social Network App

## Overview

This project is a Python-based social network prototype with both a Flask web interface and a terminal-based CLI interface. It uses MySQL for persistent storage and an in-memory graph representation for fast network operations.

The app supports:
- user registration and login
- posting and liking content
- following and unfollowing users
- searching users by username
- editing user profiles
- mutual friends and shortest path discovery
- friend recommendations
- network statistics and communities
- activity logs
- undoing friend actions
- deleting users

## Requirements

- Python 3.8+
- MySQL server
- `mysql-connector-python`
- `Flask`

Install dependencies:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Database Setup

Start MySQL and create the database and user:

```sql
CREATE DATABASE social_network;
CREATE USER 'social_user'@'localhost' IDENTIFIED BY '1234';
GRANT ALL PRIVILEGES ON social_network.* TO 'social_user'@'localhost';
FLUSH PRIVILEGES;
```

The app will automatically create and update the required schema when `FriendManager` initializes.

### Expected tables and columns

- `users`
  - `username` VARCHAR(255) PRIMARY KEY
  - `password` VARCHAR(255)
  - `bio` VARCHAR(500)
  - `interests` VARCHAR(255)
  - `location` VARCHAR(100)
  - `profile_picture` VARCHAR(255)
  - `created_at` TIMESTAMP

- `friends`
  - `user1` VARCHAR(255)
  - `user2` VARCHAR(255)

- `follows`
  - `follower` VARCHAR(255)
  - `followee` VARCHAR(255)

- `posts`
  - `id` INT AUTO_INCREMENT PRIMARY KEY
  - `author` VARCHAR(255)
  - `caption` TEXT
  - `image_url` VARCHAR(255)
  - `created_at` TIMESTAMP

- `likes`
  - `id` INT AUTO_INCREMENT PRIMARY KEY
  - `post_id` INT
  - `username` VARCHAR(255)

- `activity_log`
  - `id` INT AUTO_INCREMENT PRIMARY KEY
  - `action` VARCHAR(50)
  - `user1` VARCHAR(255)
  - `user2` VARCHAR(255)

- `friend_requests`
  - `id` INT AUTO_INCREMENT PRIMARY KEY
  - `sender` VARCHAR(255)
  - `receiver` VARCHAR(255)
  - `status` ENUM('pending', 'accepted', 'rejected')

## How to run

### Web interface

```bash
python3 app.py
```

Then visit:

```text
http://127.0.0.1:5000
```

### CLI interface

```bash
python3 main.py
```

## Project Structure

- `app.py` — Flask web application routes and UI behavior
- `main.py` — terminal CLI interface for core operations
- `database/db_connection.py` — MySQL connectivity helper
- `system/friend_manager.py` — main social graph, users, posts, follows, search, and analytics logic
- `system/recommendation_engine.py` — friend recommendation logic using friends-of-friends
- `templates/` — HTML views for the web app
- `static/style.css` — web UI styling

## Detailed Feature List

### Authentication
- Register a new account with username and password
- Login with existing credentials
- Logout and session management via Flask

### Social graph
- Accept friend requests and store friendships in `friends`
- Undo the most recent friendship formation
- Delete a user and remove all associated friendships, follows, and records

### Following and feed
- Follow and unfollow users
- Create posts with text caption and optional image URL
- View a personalized feed containing your posts and posts from users you follow
- Like and unlike posts

### Profiles and user discovery
- Search users by username substring
- View profile pages with bio, interests, location, friends count, follower count, and recent posts
- Edit current user profile fields: bio, interests, location, and profile picture URL
- Search users by shared interests

### Network analytics
- View overall network statistics including total users, friendships, average degree, density, and isolated users
- Discover connected communities in the graph
- Find the shortest friendship path between two users
- View mutual friends with another user
- Browse activity history for friend and follow actions

### Recommendations
- Suggest candidate friends using `system/recommendation_engine.py`
- Recommendation logic is based on friends-of-friends that are not already direct friends

## Core Implementation Notes

### `app.py`

The Flask app supports:
- `/login`, `/register`, `/logout`
- `/network` dashboard
- `/feed` and `/post/<post_id>/like`
- `/follow/<username>` and `/unfollow/<username>`
- `/send-request`, `/accept-request`
- `/recommendations`
- `/undo`
- `/delete-user`
- `/search`
- `/profile/<username>` and `/profile/edit`
- `/network-stats`
- `/mutual-friends/<other_user>`
- `/find-path/<target_user>`
- `/activity-log`
- `/users-by-interests/<interests_query>`

### `system/friend_manager.py`

Key responsibilities:
- connect to MySQL using `database.db_connection.connect_db()`
- create and migrate schema automatically
- maintain `self.network` as an adjacency list for friendships
- store `followers` and `following` relationships
- create and manage posts and likes
- search users and compute mutual friends
- find shortest paths using BFS
- compute network statistics and communities
- update user profiles and query by interests
- track action history for activity logs

### `system/recommendation_engine.py`

- Uses BFS out to two hops
- Scores second-degree connections
- Returns top recommendations prioritized by shared friend count

## Notes and Caveats

- Passwords are stored in plaintext in this prototype and should be hashed for production use.
- Friend request persistence is not fully implemented; sending a friend request currently logs the action and the acceptance route creates the friendship.
- The schema initializer in `FriendManager.ensure_schema()` will create missing tables and columns if needed.
- The app assumes a locally running MySQL server using the configured credentials.

## Dependencies

- Flask
- mysql-connector-python

## Quick start

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 app.py
```

Open `http://127.0.0.1:5000` and register a new user to begin.
  - `FriendManager.network` uses a Python dictionary for O(1) username lookups and adjacency mapping.
  - The database cursor also uses key-based lookup for user retrieval.
- **Stack**
  - `FriendManager.undo_stack` stores the last friendship action.
  - `undo()` pops from this stack to reverse the last action, demonstrating LIFO history behavior.
- **Queue / BFS**
  - `system/recommendation_engine.py` uses `collections.deque` to perform BFS over the graph.
  - The recommendation algorithm explores friends-of-friends using a queue.
- **Heap / priority queue**
  - `recommend_friends()` uses `heapq.nlargest()` to choose the top-k recommendations by score.
- **Graph**
  - The social network is modeled as an adjacency list graph in `FriendManager`.
  - Friendships are edges and users are nodes.
- **Sorting + searching**
  - Recommendations use `sorted()` or `heapq.nlargest()` which are O(n log n) operations.
  - Username membership checks use dictionary/key membership for fast search.
- **Complexity analysis**
  - Loading users and friendships into memory: O(U + F), where U is users and F is friendships.
  - `accept_request()` and `delete_user()` are O(1) for graph updates plus database insert/delete costs.
  - `recommend_friends()` is O(d + n log k), where d is the number of neighbors visited and k is the number of top recommendations.
  - `undo()` is O(1) plus the cost of deleting from the database.

This project is a good DSA example because it uses graph modeling, BFS traversal, heap-based top-k selection, hash-based lookup, stack undo behavior, and sorting/searching operations.

## Benchmark

A small benchmark script is included in `system/benchmark.py` to measure recommendation performance on synthetic graph data:

```bash
python3 system/benchmark.py
```

## Improvements

Potential future enhancements:

- Persist pending friend requests in the database.
- Replace plaintext password storage with hashed passwords.
- Add proper input validation and error handling.
- Implement tests under `tests/`.
