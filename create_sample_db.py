"""Create a sample SQLite database for testing."""
import sqlite3
import os
from datetime import datetime, timedelta

# Create sample database
db_path = "mastercard.db"
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Create tables
cursor.execute("""
    CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        transaction_id TEXT UNIQUE NOT NULL,
        user_id INTEGER NOT NULL,
        amount DECIMAL(10, 2) NOT NULL,
        merchant_name TEXT,
        transaction_date TIMESTAMP NOT NULL,
        category TEXT,
        status TEXT DEFAULT 'completed'
    )
""")

cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER UNIQUE NOT NULL,
        name TEXT NOT NULL,
        email TEXT,
        registration_date TIMESTAMP,
        country TEXT
    )
""")

cursor.execute("""
    CREATE TABLE IF NOT EXISTS merchants (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        merchant_id TEXT UNIQUE NOT NULL,
        merchant_name TEXT NOT NULL,
        category TEXT,
        country TEXT
    )
""")

# Insert sample data
users_data = [
    (1001, "John Doe", "john@example.com", "2023-01-15", "USA"),
    (1002, "Jane Smith", "jane@example.com", "2023-02-20", "USA"),
    (1003, "Bob Johnson", "bob@example.com", "2023-03-10", "Canada"),
    (1004, "Alice Brown", "alice@example.com", "2023-04-05", "UK"),
    (1005, "Charlie Wilson", "charlie@example.com", "2023-05-12", "USA"),
]

cursor.executemany("""
    INSERT OR REPLACE INTO users (user_id, name, email, registration_date, country)
    VALUES (?, ?, ?, ?, ?)
""", users_data)

# Generate sample transactions
base_date = datetime.now() - timedelta(days=90)
merchants = [
    ("M001", "Amazon", "Retail", "USA"),
    ("M002", "Starbucks", "Food & Beverage", "USA"),
    ("M003", "Shell", "Gas Station", "USA"),
    ("M004", "Walmart", "Retail", "USA"),
    ("M005", "Uber", "Transportation", "USA"),
]

cursor.executemany("""
    INSERT OR REPLACE INTO merchants (merchant_id, merchant_name, category, country)
    VALUES (?, ?, ?, ?)
""", merchants)

# Generate transactions
import random
transactions = []
for i in range(1, 101):
    transaction_date = base_date + timedelta(days=random.randint(0, 90))
    user_id = random.choice([1001, 1002, 1003, 1004, 1005])
    merchant = random.choice(merchants)
    amount = round(random.uniform(10.0, 500.0), 2)
    
    transactions.append((
        f"TXN{str(i).zfill(6)}",
        user_id,
        amount,
        merchant[1],
        transaction_date.strftime("%Y-%m-%d %H:%M:%S"),
        merchant[2],
        "completed"
    ))

cursor.executemany("""
    INSERT OR REPLACE INTO transactions 
    (transaction_id, user_id, amount, merchant_name, transaction_date, category, status)
    VALUES (?, ?, ?, ?, ?, ?, ?)
""", transactions)

conn.commit()
conn.close()

print(f"Sample database created: {db_path}")
print("Tables created:")
print("   - transactions (100 rows)")
print("   - users (5 rows)")
print("   - merchants (5 rows)")
print("\nUpdate your .env file:")
print("   DATABASE_TYPE=sqlite")
print("   DATABASE_NAME=mastercard.db")

