import re
from werkzeug.security import generate_password_hash


def create_account(connection, username, email, password, role, linked_id):
    username = (username or "").strip()
    email = (email or "").strip().lower()
    password = password or ""
    if not username:
        raise ValueError("A username is required to create a login account.")
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        raise ValueError("A valid email is required to create a login account.")
    if len(password) < 10:
        raise ValueError("Account passwords must be at least 10 characters.")
    if role not in ("administrator", "student", "lecturer"):
        raise ValueError("Invalid account role.")
    link_column = {
        "administrator": "administrator_id",
        "student": "student_id",
        "lecturer": "lecturer_id",
    }[role]
    connection.execute(
        "INSERT INTO user_accounts(username,email,password_hash,role," + link_column + ") "
        "VALUES (?,?,?,?,?)",
        (username, email, generate_password_hash(password), role, linked_id),
    )
