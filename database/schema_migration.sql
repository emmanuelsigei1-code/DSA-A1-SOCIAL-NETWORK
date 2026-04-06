-- Database migration: Add user profiles support
-- Run this SQL script to update your schema with user profile fields

-- Alter users table to add profile fields
-- ALTER TABLE users ADD COLUMN  bio VARCHAR(500) DEFAULT '';
-- ALTER TABLE users ADD COLUMN  interests VARCHAR(255) DEFAULT '';
-- ALTER TABLE users ADD COLUMN  location VARCHAR(100) DEFAULT '';
-- ALTER TABLE users ADD COLUMN  profile_picture VARCHAR(255) DEFAULT NULL;
-- ALTER TABLE users ADD COLUMN  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP;

-- Create activity_log table to track user actions
CREATE TABLE IF NOT EXISTS activity_log (
    id INT AUTO_INCREMENT PRIMARY KEY,
    action VARCHAR(50) NOT NULL,
    user1 VARCHAR(255),
    user2 VARCHAR(255),
    action_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user1) REFERENCES users(username) ON DELETE CASCADE,
    FOREIGN KEY (user2) REFERENCES users(username) ON DELETE CASCADE
);

-- Create friend_requests table (optional, for future use)
CREATE TABLE IF NOT EXISTS friend_requests (
    id INT AUTO_INCREMENT PRIMARY KEY,
    sender VARCHAR(255) NOT NULL,
    receiver VARCHAR(255) NOT NULL,
    status ENUM('pending', 'accepted', 'rejected') DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_request (sender, receiver),
    FOREIGN KEY (sender) REFERENCES users(username) ON DELETE CASCADE,
    FOREIGN KEY (receiver) REFERENCES users(username) ON DELETE CASCADE
);

-- Create index for faster searches
-- Drop the index if it exists (manual check or safe drop)
ALTER TABLE users DROP INDEX idx_username;
-- Then create the index
CREATE INDEX idx_username ON users(username);
-- Create the index
CREATE INDEX idx_interests ON users(interests);

-- Create posts table for feed content
CREATE TABLE IF NOT EXISTS posts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    author VARCHAR(255) NOT NULL,
    caption TEXT,
    image_url VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (author) REFERENCES users(username) ON DELETE CASCADE
);

-- Create follows table for follow relationships
CREATE TABLE IF NOT EXISTS follows (
    follower VARCHAR(255) NOT NULL,
    followee VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (follower, followee),
    FOREIGN KEY (follower) REFERENCES users(username) ON DELETE CASCADE,
    FOREIGN KEY (followee) REFERENCES users(username) ON DELETE CASCADE
);

-- Create likes table for post likes
CREATE TABLE IF NOT EXISTS likes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    post_id INT NOT NULL,
    username VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_like (post_id, username),
    FOREIGN KEY (post_id) REFERENCES posts(id) ON DELETE CASCADE,
    FOREIGN KEY (username) REFERENCES users(username) ON DELETE CASCADE
);