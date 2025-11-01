-- Migration: Add messages table for storing user message history
-- This table maintains only the last 10 messages per user

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY,
    user_id INTEGER,
    message_content TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    channel TEXT,
    FOREIGN KEY (user_id) REFERENCES users (id)
);

-- Create an index on user_id and timestamp for better performance
CREATE INDEX IF NOT EXISTS idx_messages_user_timestamp ON messages(user_id, timestamp DESC);

-- Create an index on channel for faster channel-specific queries
CREATE INDEX IF NOT EXISTS idx_messages_channel ON messages(channel);
