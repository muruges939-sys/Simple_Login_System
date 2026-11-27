import os
import sys

import mysql.connector
from mysql.connector import Error
from werkzeug.security import generate_password_hash

# Keep these defaults aligned with app.py. Environment variables override them.
DB_CONFIG = {
    "host": os.environ.get("MYSQL_HOST", "localhost"),
    "user": os.environ.get("MYSQL_USER", "root"),
    "password": os.environ.get("MYSQL_PASSWORD", "741878"),
    "database": os.environ.get("MYSQL_DATABASE", "user_authentication_db"),
}

ADMIN_USERNAME = "admin"
ADMIN_EMAIL = "admin@example.com"
ADMIN_PASSWORD = "Admin@123"


def create_default_admin():
    """Insert the demo admin once; do not overwrite an existing account."""
    connection = None
    cursor = None
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        cursor = connection.cursor()
        cursor.execute(
            "SELECT id FROM users WHERE username = %s OR email = %s",
            (ADMIN_USERNAME, ADMIN_EMAIL),
        )
        if cursor.fetchone() is not None:
            print("An account already uses the default admin username or email; no changes made.")
            return

        cursor.execute(
            """
            INSERT INTO users (username, email, password, role)
            VALUES (%s, %s, %s, %s)
            """,
            (
                ADMIN_USERNAME,
                ADMIN_EMAIL,
                generate_password_hash(ADMIN_PASSWORD),
                "admin",
            ),
        )
        connection.commit()
        print("Default admin account created.")
    except Error as error:
        print("Could not create the admin account: {}".format(error), file=sys.stderr)
        raise SystemExit(1) from error
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()


if __name__ == "__main__":
    create_default_admin()
