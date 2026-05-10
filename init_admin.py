"""
init_admin.py — Run this ONCE to create your admin account.

Usage:
    python init_admin.py
"""

from werkzeug.security import generate_password_hash
import database as db

db.init_db()

print("=== Create Admin Account ===")
username = input("Admin username: ").strip()
email    = input("Admin email: ").strip()
password = input("Admin password: ").strip()

if not username or not email or not password:
    print("All fields are required.")
else:
    try:
        db.create_user(username, email, generate_password_hash(password), is_admin=1)
        print(f"\nAdmin account '{username}' created successfully!")
        print("You can now log in at http://localhost:5000/login")
    except Exception as e:
        print(f"Error: {e}")
        print("Username or email may already be taken.")
