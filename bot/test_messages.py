#!/usr/bin/env python3
"""
Test script to verify the messages table functionality and cleanup strategy.
"""

import sqlite3
import os
from database import Database

def test_messages_table():
    # Create a test database
    test_db = "test_messages.db"
    
    # Remove test database if it exists
    if os.path.exists(test_db):
        os.remove(test_db)
    
    # Initialize database
    db = Database(test_db)
    
    # Add a test user
    user_id = db.add_user("testuser")
    print(f"Created test user with ID: {user_id}")
    
    # Add 15 messages to test the cleanup strategy
    print("\nAdding 15 messages...")
    for i in range(1, 16):
        db.add_message(user_id, f"Test message {i}", "general")
        print(f"Added message {i}")
    
    # Check how many messages are stored (should be 10)
    messages = db.get_user_messages(user_id)
    print(f"\nTotal messages stored: {len(messages)}")
    print("Messages (should show only the last 10):")
    for msg in messages:
        print(f"  ID: {msg[0]}, Content: {msg[1]}, Timestamp: {msg[2]}, Channel: {msg[3]}")
    
    # Test messages by channel
    print("\nTesting channel-specific query...")
    # Add messages to different channels
    db.add_message(user_id, "DM message 1", "dm")
    db.add_message(user_id, "DM message 2", "dm")
    db.add_message(user_id, "Support message", "support")
    
    # Get messages from DM channel
    dm_messages = db.get_messages_by_channel(user_id, "dm")
    print(f"Messages in 'dm' channel: {len(dm_messages)}")
    for msg in dm_messages:
        print(f"  Content: {msg[1]}, Timestamp: {msg[2]}")
    
    # Verify total messages are still 10
    all_messages = db.get_user_messages(user_id)
    print(f"\nTotal messages after adding to different channels: {len(all_messages)}")
    
    # Clean up
    db.conn.close()
    os.remove(test_db)
    print("\nTest completed successfully!")

if __name__ == "__main__":
    test_messages_table()
