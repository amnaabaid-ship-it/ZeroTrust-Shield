
import hashlib
import hmac
import secrets
import time
import uuid

from contextlib import closing
import project_store as store


MAX_ATTEMPTS = 5
LOCK_SECONDS = 300
SESSION_SECONDS = 1800
HASH_ITERATIONS = 600000


# ==========================================
# DATABASE TABLES
# ==========================================

def initialize_access():

    with closing(store.connect()) as conn, conn:

        conn.executescript("""
        CREATE TABLE IF NOT EXISTS access_users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            role TEXT NOT NULL
                CHECK(role IN ('customer', 'admin')),
            failed_attempts INTEGER DEFAULT 0,
            locked_until REAL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS access_sessions (
            token_hash TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            expires_at REAL NOT NULL,
            revoked INTEGER DEFAULT 0,
            FOREIGN KEY(user_id)
                REFERENCES access_users(user_id)
        );

        CREATE TABLE IF NOT EXISTS order_ownership (
            order_id TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            FOREIGN KEY(order_id)
                REFERENCES orders(order_id),
            FOREIGN KEY(user_id)
                REFERENCES access_users(user_id)
        );
        """)


# ==========================================
# PASSWORD HASHING
# ==========================================

def hash_password(password, salt):

    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        HASH_ITERATIONS
    ).hex()


def hash_token(token):

    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


# ==========================================
# DEMO ACCOUNTS
# ==========================================

def create_demo_accounts():

    initialize_access()

    credentials = {}

    accounts = [
        ("admin", "admin"),
        ("customer1", "customer"),
        ("customer2", "customer")
    ]

    with closing(store.connect()) as conn, conn:

        for username, role in accounts:

            existing = conn.execute(
                """SELECT user_id FROM access_users
                   WHERE username = ?""",
                (username,)
            ).fetchone()

            if existing:
                continue

            password = secrets.token_urlsafe(12)
            salt = secrets.token_hex(16)

            conn.execute("""
                INSERT INTO access_users
                (username, password_hash, salt, role)
                VALUES (?, ?, ?, ?)
            """, (
                username,
                hash_password(password, salt),
                salt,
                role
            ))

            credentials[username] = password

        ownership = {
            "customer1": ["1234", "12345", "12346"],
            "customer2": ["12347", "12348", "12349"]
        }

        for username, orders in ownership.items():

            user = conn.execute("""
                SELECT user_id FROM access_users
                WHERE username = ?
            """, (username,)).fetchone()

            for order_id in orders:

                conn.execute("""
                    INSERT OR IGNORE INTO order_ownership
                    (order_id, user_id)
                    VALUES (?, ?)
                """, (order_id, user["user_id"]))

    return credentials


# ==========================================
# PERMANENT SECURITY AUDIT LOG
# ==========================================

def write_audit(
    request_id,
    sender,
    receiver,
    decision,
    trust_score,
    reason
):

    with closing(store.connect()) as conn, conn:

        conn.execute("""
            INSERT INTO audit_logs
            (
                request_id,
                sender,
                receiver,
                decision,
                trust_score,
                reason
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            request_id,
            sender,
            receiver,
            decision,
            trust_score,
            reason
        ))


# ==========================================
# SECURE LOGIN
# ==========================================

def login(username, password):

    username = username.strip().lower()
    now = time.time()

    token = None
    reason = "Invalid credentials"

    with closing(store.connect()) as conn, conn:

        conn.execute("BEGIN IMMEDIATE")
        ensure_session_activity(conn)

        user = conn.execute("""
            SELECT * FROM access_users
            WHERE username = ?
        """, (username,)).fetchone()

        if user is None:

            hash_password(password, "00" * 16)

        elif user["locked_until"] > now:

            reason = "Account temporarily locked"

        else:

            attempts = user["failed_attempts"]

            if 0 < user["locked_until"] <= now:
                attempts = 0

            supplied_hash = hash_password(
                password,
                user["salt"]
            )

            valid = hmac.compare_digest(
                supplied_hash,
                user["password_hash"]
            )

            if not valid:

                attempts += 1

                locked_until = (
                    now + LOCK_SECONDS
                    if attempts >= MAX_ATTEMPTS
                    else 0
                )

                conn.execute("""
                    UPDATE access_users
                    SET failed_attempts = ?,
                        locked_until = ?
                    WHERE user_id = ?
                """, (
                    attempts,
                    locked_until,
                    user["user_id"]
                ))

                if locked_until:
                    reason = "Failed attempts limit reached"

            else:

                conn.execute("""
                    UPDATE access_users
                    SET failed_attempts = 0,
                        locked_until = 0
                    WHERE user_id = ?
                """, (user["user_id"],))

                token = secrets.token_urlsafe(32)

                conn.execute("""
                    INSERT INTO access_sessions
                    (token_hash, user_id, expires_at, last_activity_at)
                    VALUES (?, ?, ?, ?)
                """, (
                    hash_token(token),
                    user["user_id"],
                    now + SESSION_SECONDS,
                    now
                ))

                reason = "Authentication successful"

    write_audit(
        uuid.uuid4().hex,
        username or "Unknown",
        "Authentication Gateway",
        "ALLOW" if token else "BLOCK",
        None,
        reason
    )

    return token


# ==========================================
# SESSION VERIFICATION
# ==========================================


IDLE_TIMEOUT_SECONDS = 600


def ensure_session_activity(conn):

    columns = {
        row[1]
        for row in conn.execute(
            "PRAGMA table_info(access_sessions)"
        )
    }

    if "last_activity_at" not in columns:

        conn.execute("""
            ALTER TABLE access_sessions
            ADD COLUMN last_activity_at
            REAL NOT NULL DEFAULT 0
        """)


def get_session(token, *, touch=True):

    if not token:
        return None

    with closing(store.connect()) as conn, conn:

        conn.execute("BEGIN IMMEDIATE")

        ensure_session_activity(conn)

        now = time.time()
        token_digest = hash_token(token)

        user = conn.execute("""
            SELECT
                u.user_id,
                u.username,
                u.role,
                s.expires_at,
                s.last_activity_at

            FROM access_sessions s

            JOIN access_users u
                ON s.user_id = u.user_id

            WHERE s.token_hash = ?
              AND s.revoked = 0
              AND s.expires_at > ?
              AND u.locked_until <= ?
              AND s.last_activity_at > ?
        """, (
            token_digest,
            now,
            now,
            now - IDLE_TIMEOUT_SECONDS
        )).fetchone()

        if user is None:
            return None

        result = dict(user)

        if touch:

            conn.execute("""
                UPDATE access_sessions
                SET last_activity_at = ?
                WHERE token_hash = ?
            """, (
                now,
                token_digest
            ))

            result["last_activity_at"] = now

        return result



def logout(token):

    if not token:
        return

    with closing(store.connect()) as conn, conn:

        conn.execute("""
            UPDATE access_sessions
            SET revoked = 1
            WHERE token_hash = ?
        """, (hash_token(token),))


# ==========================================
# ROLE-BASED ACCESS CONTROL
# ==========================================

def require_role(token, role):

    user = get_session(token)

    if not user:
        raise PermissionError(
            "Invalid or expired session"
        )

    if user["role"] != role:
        raise PermissionError(
            "Access denied by RBAC policy"
        )

    return user


# ==========================================
# ORDER OWNERSHIP VERIFICATION
# ==========================================

def authorize_order(token, order_id):

    user = require_role(token, "customer")

    with closing(store.connect()) as conn:

        result = conn.execute("""
            SELECT order_id
            FROM order_ownership
            WHERE order_id = ?
              AND user_id = ?
        """, (
            str(order_id),
            user["user_id"]
        )).fetchone()

        return result is not None


# ==========================================
# ADMIN INVENTORY MANAGEMENT
# ==========================================

def admin_add_product(token, name, stock, price):

    user = require_role(token, "admin")

    store.add_product(name, stock, price)

    write_audit(
        uuid.uuid4().hex,
        user["username"],
        "Inventory Management",
        "ALLOW",
        None,
        "Product added"
    )


def admin_update_product(token, name, stock, price):

    user = require_role(token, "admin")

    store.update_product(name, stock, price)

    write_audit(
        uuid.uuid4().hex,
        user["username"],
        "Inventory Management",
        "ALLOW",
        None,
        "Product updated"
    )


def read_audit_logs(token):

    require_role(token, "admin")

    with closing(store.connect()) as conn:

        rows = conn.execute("""
            SELECT * FROM audit_logs
            ORDER BY log_id DESC
        """).fetchall()

        return [dict(row) for row in rows]


# ==========================================
# INITIAL SETUP
# ==========================================

if __name__ == "__main__":

    accounts = create_demo_accounts()

    print("=" * 50)
    print("ZERO TRUST - AUTHENTICATION SYSTEM")
    print("=" * 50)

    for username, password in accounts.items():

        print("\nUsername:", username)
        print("Password:", password)

    if not accounts:
        print("Demo accounts already exist.")

    print("\nPassword Hashing: PBKDF2-SHA256")
    print("Brute Force Protection: Enabled")
    print("Maximum Failed Attempts:", MAX_ATTEMPTS)
    print("Account Lock Duration: 5 minutes")
    print("Session Expiry: 30 minutes")
    print("RBAC: Customer / Administrator")
    print("Order Ownership: Configured")
    print("Permanent Audit Logging: Enabled")

    print("\nSETUP COMPLETED SUCCESSFULLY")


def register_customer(username, password, confirm_password):

    import re

    username = username.strip().lower()

    if not re.fullmatch(r"[a-z0-9_]{3,32}", username):
        return False, "Use 3-32 letters, numbers or underscores."

    if username in {"admin", "customer1", "customer2"}:
        return False, "Username is unavailable."

    if len(password) < 12 or len(password) > 128:
        return False, "Password must contain 12-128 characters."

    if password != confirm_password:
        return False, "Passwords do not match."

    salt = secrets.token_hex(16)
    password_hash = hash_password(password, salt)

    with closing(store.connect()) as conn, conn:

        conn.execute("BEGIN IMMEDIATE")

        existing = conn.execute(
            "SELECT user_id FROM access_users WHERE username = ?",
            (username,)
        ).fetchone()

        if existing:
            return False, "Username is already registered."

        conn.execute(
            """
            INSERT INTO access_users
            (username, password_hash, salt, role)
            VALUES (?, ?, ?, 'customer')
            """,
            (username, password_hash, salt)
        )

        conn.execute(
            """
            INSERT INTO audit_logs
            (request_id, sender, receiver, decision,
             trust_score, reason)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                uuid.uuid4().hex,
                username,
                "Registration Gateway",
                "ALLOW",
                None,
                "Customer account registered"
            )
        )

    return True, "Account created successfully."



def start_demo_session(admin_token, username):

    admin = require_role(admin_token, "admin")

    if username not in ("customer1", "customer2"):
        raise PermissionError("Invalid demo identity")

    now = time.time()
    token = secrets.token_urlsafe(32)

    with closing(store.connect()) as conn, conn:

        conn.execute("BEGIN IMMEDIATE")
        ensure_session_activity(conn)

        user = conn.execute("""
            SELECT user_id FROM access_users
            WHERE username = ?
            AND role = 'customer'
            AND locked_until <= ?
        """, (username, now)).fetchone()

        if not user:
            raise PermissionError("Demo identity unavailable")

        conn.execute("""
            INSERT INTO access_sessions
            (token_hash, user_id, expires_at, last_activity_at)
            VALUES (?, ?, ?, ?)
        """, (
            hash_token(token),
            user["user_id"],
            min(now + 600, admin["expires_at"]),
            now
        ))

        conn.execute("""
            INSERT INTO audit_logs
            (request_id, sender, receiver,
             decision, trust_score, reason)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            uuid.uuid4().hex,
            admin["username"],
            "Demo Communication Gateway",
            "ALLOW",
            None,
            "Administrator started demo session: " + username
        ))

    return token
