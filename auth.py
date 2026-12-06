"""
auth.py - Staff login and password handling.

Passwords are never stored as plain text. Each password is hashed with
PBKDF2-HMAC-SHA256 using a random salt, and only the salt and the hash
are written to the database. Checking a password means hashing the typed
value with the stored salt and comparing the results, so the original
password cannot be recovered from the database.

There is no registration screen by design: this system is used by the
staff of one shop, and accounts are created by the owner.
"""

import hashlib
import hmac
import os

import db

ITERATIONS = 200_000


# ---------------------------------------------------------------------
# Password hashing
# ---------------------------------------------------------------------
def hash_password(password, salt=None):
    """Return 'salt$hash', both hex encoded."""
    if salt is None:
        salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                                 salt, ITERATIONS)
    return salt.hex() + "$" + digest.hex()


def verify_password(password, stored):
    """Check a typed password against the stored 'salt$hash' value."""
    try:
        salt_hex, _ = stored.split("$", 1)
    except (ValueError, AttributeError):
        return False
    candidate = hash_password(password, bytes.fromhex(salt_hex))
    # compare_digest avoids leaking information through timing
    return hmac.compare_digest(candidate, stored)


# ---------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------
def authenticate(username, password):
    """
    Return (user_dict, None) on success or (None, message) on failure.

    The same message is shown whether the username or the password was
    wrong, so an attacker cannot use the error text to discover which
    usernames exist.
    """
    username = (username or "").strip()
    if not username or not password:
        return None, "Please enter both a username and a password."

    rows = db.run_query(
        "SELECT * FROM `user` WHERE username = %s", (username,))
    if not rows:
        return None, "Incorrect username or password."

    user = rows[0]
    if not user["is_active"]:
        return None, "This account has been deactivated. Contact the owner."

    if not verify_password(password, user["password_hash"]):
        return None, "Incorrect username or password."

    db.run_command(
        "UPDATE `user` SET last_login = NOW() WHERE user_id = %s",
        (user["user_id"],))

    user.pop("password_hash", None)   # never keep the hash in memory
    return user, None


# ---------------------------------------------------------------------
# Account management (used by the owner, not a public sign-up)
# ---------------------------------------------------------------------
def create_user(username, password, full_name, role="staff"):
    return db.run_command(
        """INSERT INTO `user` (username, password_hash, full_name, role)
           VALUES (%s, %s, %s, %s)""",
        (username, hash_password(password), full_name, role),
    )


def change_password(user_id, new_password):
    return db.run_command(
        "UPDATE `user` SET password_hash = %s WHERE user_id = %s",
        (hash_password(new_password), user_id),
    )


def get_users():
    return db.run_query(
        """SELECT user_id, username, full_name, role, is_active, last_login
           FROM `user` ORDER BY role, username"""
    )


def can_delete(user):
    """Only the owner may delete products or suppliers."""
    return bool(user) and user.get("role") == "owner"
