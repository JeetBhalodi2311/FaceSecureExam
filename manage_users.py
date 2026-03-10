import sqlite3
import os

DB_NAME = "exam_system.db"

def get_connection():
    return sqlite3.connect(DB_NAME)

def list_users():
    if not os.path.exists(DB_NAME):
        print("Database not found.")
        return

    conn = get_connection()
    c = conn.cursor()
    try:
        c.execute("SELECT id, username, full_name, password FROM users")
        users = c.fetchall()
        print("\n--- Registered Users ---")
        if not users:
            print("No users found.")
        else:
            print(f"{'ID':<5} {'Username':<30} {'Full Name':<30} {'Type'}")
            print("-" * 75)
            for row in users:
                user_id, username, full_name, password = row
                auth_type = "Google" if password is None else "Password"
                print(f"{user_id:<5} {username:<30} {full_name:<30} {auth_type}")
        print("-" * 75)
    except Exception as e:
        print(f"Error listing users: {e}")
    finally:
        conn.close()

def delete_user():
    user_id_input = input("\nEnter USER ID to delete: ").strip()
    if not user_id_input:
        print("Operation cancelled.")
        return
        
    if not user_id_input.isdigit():
        print("Invalid ID. Please enter a number.")
        return

    user_id = int(user_id_input)

    conn = get_connection()
    c = conn.cursor()
    try:
        # Check if user exists first
        c.execute("SELECT username FROM users WHERE id=?", (user_id,))
        user = c.fetchone()
        
        if not user:
            print(f"User with ID '{user_id}' not found.")
            return

        username = user[0]

        # Delete related exam results first (Foreign Key constraint)
        c.execute("DELETE FROM exam_results WHERE user_id=?", (user_id,))
        
        # Delete user
        c.execute("DELETE FROM users WHERE id=?", (user_id,))
        conn.commit()
        print(f"User '{username}' (ID: {user_id}) and their results have been DELETED.")
        
    except Exception as e:
        print(f"Error deleting user: {e}")
    finally:
        conn.close()

def reset_database():
    confirm = input("\nWARNING: This will delete ALL users and exam results. Type 'YES' to confirm: ")
    if confirm == "YES":
        if os.path.exists(DB_NAME):
            os.remove(DB_NAME)
            print("Database file deleted. Restart 'app.py' to recreate it.")
        else:
            print("Database file does not exist.")
    else:
        print("Reset cancelled.")

def main():
    while True:
        print("\n--- User Management Tool ---")
        print("1. List Users")
        print("2. Delete User")
        print("3. Reset Entire Database")
        print("4. Exit")
        
        choice = input("Enter choice (1-4): ")
        
        if choice == '1':
            list_users()
        elif choice == '2':
            delete_user()
        elif choice == '3':
            reset_database()
        elif choice == '4':
            break
        else:
            print("Invalid choice.")

if __name__ == "__main__":
    main()
