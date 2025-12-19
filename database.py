# db.py
import hashlib
from contextlib import contextmanager
from typing import Optional, Dict, Any, List
import threading

import pymysql
from pymysql.err import IntegrityError

DB_CONFIG = {
    "host": "localhost",
    "user": "root",        # sửa đúng user mysql của bạn
    "password": "",    # sửa đúng mật khẩu
    "database": "filesync",
    "charset": "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor,
}

# Simple connection pool (thread-safe)
_connection_pool = []
_pool_lock = threading.Lock()
_POOL_SIZE = 5  # Số connection tối đa trong pool

def _create_connection():
    """Tạo connection mới"""
    try:
        conn = pymysql.connect(**DB_CONFIG)
        return conn
    except pymysql.Error as e:
        print(f"[DB ERROR] Database connection error: {e}")
        raise

@contextmanager
def get_conn():
    """
    Get database connection with simple pooling.
    Tái sử dụng connection từ pool nếu có, tạo mới nếu không.
    """
    conn = None
    try:
        # Thử lấy connection từ pool
        with _pool_lock:
            if _connection_pool:
                conn = _connection_pool.pop()
            else:
                conn = _create_connection()
        
        # Kiểm tra connection còn sống không
        try:
            conn.ping(reconnect=True)
        except:
            # Connection chết, tạo mới
            try:
                conn.close()
            except:
                pass
            conn = _create_connection()
        
        yield conn
        
        # Trả connection về pool (nếu pool chưa đầy)
        with _pool_lock:
            if len(_connection_pool) < _POOL_SIZE:
                _connection_pool.append(conn)
                conn = None  # Không close, để trong pool
        
        # Nếu pool đầy, đóng connection
        if conn:
            try:
                conn.close()
            except:
                pass
                
    except pymysql.Error as e:
        print(f"[DB ERROR] Database error: {e}")
        # Đóng connection nếu lỗi
        if conn:
            try:
                conn.close()
            except:
                pass
        raise
    except Exception as e:
        print(f"[DB ERROR] Unexpected error: {e}")
        # Đóng connection nếu lỗi
        if conn:
            try:
                conn.close()
            except:
                pass
        raise

# =========================
# HASH MẬT KHẨU
# =========================
def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


# =========================
# USERS
# =========================
def create_user(username: str, password: str) -> bool:
    """
    Tạo user mới. Trả về True nếu OK, False nếu trùng username.
    """
    pwd_hash = hash_password(password)
    with get_conn() as conn:
        with conn.cursor() as cur:
            try:
                cur.execute(
                    """
                    INSERT INTO users (username, password_hash)
                    VALUES (%s, %s)
                    """,
                    (username, pwd_hash),
                )
                conn.commit()
                return True
            except IntegrityError:
                conn.rollback()
                return False


def verify_user(username: str, password: str) -> bool:
    """
    Kiểm tra username / password. Trả về True nếu đúng.
    """
    pwd_hash = hash_password(password)
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT password_hash FROM users WHERE username = %s",
                (username,),
            )
            row = cur.fetchone()
            if not row:
                return False
            return row["password_hash"] == pwd_hash


def get_user_info(username: str) -> Optional[Dict[str, Any]]:
    """
    Lấy thông tin user (id, username, created_at).
    """
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, username, created_at FROM users WHERE username = %s",
                (username,),
            )
            row = cur.fetchone()
            if not row:
                return None
            return {
                "id": row.get("id"),
                "username": row.get("username"),
                "created_at": row.get("created_at"),
            }

# =========================
# GHI LỊCH SỬ
# =========================
def insert_history(path, client_ip, event, size, username=None):
    """Insert history record vào database"""
    try:
        with get_conn() as conn, conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO history (path, client_ip, event, size, username)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (path, client_ip, event, size, username),
            )
            conn.commit()
            print(f"[DB] ✅ Inserted history: {event} - {path} from {client_ip}")
    except Exception as e:
        print(f"[DB] ❌ ERROR inserting history: {e}")
        print(f"[DB] Details: path={path}, client_ip={client_ip}, event={event}, size={size}")
        import traceback
        traceback.print_exc()
        raise


# =========================
# CẬP NHẬT FILE
# =========================
def update_file_metadata(path, size):
    """Cập nhật hoặc tạo metadata cho file"""
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO files (path, latest_size, latest_mtime)
            VALUES (%s, %s, NOW())
            ON DUPLICATE KEY UPDATE
                latest_size = VALUES(latest_size),
                latest_mtime = VALUES(latest_mtime)
            """,
            (path, size),
        )
        conn.commit()


def delete_file_metadata(path):
    """Xóa metadata của file khỏi bảng files"""
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            "DELETE FROM files WHERE path = %s",
            (path,)
        )
        conn.commit()


def rename_file_metadata(old_path, new_path, size):
    """Xóa metadata file cũ và tạo metadata file mới (rename)"""
    with get_conn() as conn, conn.cursor() as cur:
        # Xóa record file cũ
        cur.execute(
            "DELETE FROM files WHERE path = %s",
            (old_path,)
        )
        # Tạo record file mới
        cur.execute(
            """
            INSERT INTO files (path, latest_size, latest_mtime)
            VALUES (%s, %s, NOW())
            ON DUPLICATE KEY UPDATE
                latest_size = VALUES(latest_size),
                latest_mtime = VALUES(latest_mtime)
            """,
            (new_path, size),
        )
        conn.commit()


# =========================
# THỐNG KÊ CLIENT
# =========================
def stats_by_client():
    """
    Lấy thống kê theo client, bao gồm TẤT CẢ clients từ bảng clients
    (kể cả chưa có event nào trong history)
    """
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT
              c.ip_address AS client_ip,
              COALESCE(SUM(h.event = 'modified'), 0) AS modified,
              COALESCE(SUM(h.event = 'deleted'), 0) AS deleted,
              COALESCE(SUM(h.event NOT IN ('modified','deleted')), 0) AS other
            FROM clients c
            LEFT JOIN history h ON c.ip_address = h.client_ip
            GROUP BY c.ip_address
            ORDER BY c.ip_address
            """
        )
        return cur.fetchall()


# =========================
# LỊCH SỬ GẦN ĐÂY
# =========================
def load_recent_history(limit=50):
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT created_at, client_ip, event, path, size, username
            FROM history
            ORDER BY created_at DESC
            LIMIT %s
            """,
            (limit,),
        )
        return cur.fetchall()


# =========================
# QUẢN LÝ CLIENTS
# =========================
def add_or_update_client(ip_address: str, name: str = None) -> bool:
    """
    Tự động thêm client mới hoặc cập nhật last_seen nếu đã có.
    Trả về True nếu thành công.
    """
    with get_conn() as conn:
        with conn.cursor() as cur:
            try:
                # Kiểm tra client đã tồn tại chưa
                cur.execute(
                    "SELECT id FROM clients WHERE ip_address = %s",
                    (ip_address,)
                )
                existing = cur.fetchone()
                
                if existing:
                    # Cập nhật last_seen và name (nếu có)
                    if name:
                        cur.execute(
                            """
                            UPDATE clients 
                            SET last_seen = NOW(), name = %s
                            WHERE ip_address = %s
                            """,
                            (name, ip_address)
                        )
                    else:
                        cur.execute(
                            """
                            UPDATE clients 
                            SET last_seen = NOW() 
                            WHERE ip_address = %s
                            """,
                            (ip_address,)
                        )
                else:
                    # Thêm client mới với status='pending' (cần admin approve)
                    cur.execute(
                        """
                        INSERT INTO clients (ip_address, name, status, last_seen)
                        VALUES (%s, %s, 'pending', NOW())
                        """,
                        (ip_address, name or f"Client {ip_address}")
                    )
                conn.commit()
                return True
            except Exception as e:
                conn.rollback()
                print(f"[DB ERROR] add_or_update_client: {e}")
                return False


def get_all_clients(active_only: bool = False) -> List[Dict[str, Any]]:
    """
    Lấy danh sách tất cả clients.
    Nếu active_only=True, chỉ lấy clients có status='active'.
    """
    with get_conn() as conn:
        with conn.cursor() as cur:
            if active_only:
                cur.execute(
                    """
                    SELECT id, ip_address, name, status, last_seen, created_at, notes
                    FROM clients
                    WHERE status = 'active'
                    ORDER BY last_seen DESC, created_at DESC
                    """
                )
            else:
                cur.execute(
                    """
                    SELECT id, ip_address, name, status, last_seen, created_at, notes
                    FROM clients
                    ORDER BY last_seen DESC, created_at DESC
                    """
                )
            return cur.fetchall()


def get_client_by_ip(ip_address: str) -> Optional[Dict[str, Any]]:
    """Lấy thông tin client theo IP."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, ip_address, name, status, last_seen, created_at, notes
                FROM clients
                WHERE ip_address = %s
                """,
                (ip_address,)
            )
            return cur.fetchone()


def is_client_active(ip_address: str) -> bool:
    """Kiểm tra client có status='active' không (không bao gồm pending)."""
    client = get_client_by_ip(ip_address)
    return client is not None and client.get("status") == "active"


def is_client_pending(ip_address: str) -> bool:
    """Kiểm tra client có status='pending' không."""
    client = get_client_by_ip(ip_address)
    return client is not None and client.get("status") == "pending"


def update_client(ip_address: str, name: str = None, status: str = None, notes: str = None) -> bool:
    """
    Cập nhật thông tin client (tên, status, notes).
    Trả về True nếu thành công.
    """
    with get_conn() as conn:
        with conn.cursor() as cur:
            try:
                updates = []
                params = []
                
                if name is not None:
                    updates.append("name = %s")
                    params.append(name)
                
                if status is not None:
                    # Validate status
                    if status not in ['pending', 'active', 'inactive']:
                        return False
                    updates.append("status = %s")
                    params.append(status)
                    # Nếu approve (chuyển từ pending -> active), cập nhật last_seen
                    if status == 'active':
                        updates.append("last_seen = NOW()")
                
                if notes is not None:
                    updates.append("notes = %s")
                    params.append(notes)
                
                if not updates:
                    return True  # Không có gì để update
                
                params.append(ip_address)
                query = f"UPDATE clients SET {', '.join(updates)} WHERE ip_address = %s"
                cur.execute(query, params)
                conn.commit()
                return cur.rowcount > 0
            except Exception as e:
                conn.rollback()
                print(f"[DB ERROR] update_client: {e}")
                return False


def delete_client(ip_address: str) -> bool:
    """Xóa client khỏi database. Trả về True nếu thành công."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            try:
                cur.execute(
                    "DELETE FROM clients WHERE ip_address = %s",
                    (ip_address,)
                )
                conn.commit()
                return cur.rowcount > 0
            except Exception as e:
                conn.rollback()
                print(f"[DB ERROR] delete_client: {e}")
                return False


def add_client_manual(ip_address: str, name: str = None, notes: str = None) -> bool:
    """
    Thêm client thủ công qua web UI.
    Trả về True nếu thành công, False nếu IP đã tồn tại.
    """
    with get_conn() as conn:
        with conn.cursor() as cur:
            try:
                cur.execute(
                    """
                    INSERT INTO clients (ip_address, name, status, notes)
                    VALUES (%s, %s, 'active', %s)
                    """,
                    (ip_address, name or f"Client {ip_address}", notes)
                )
                conn.commit()
                return True
            except IntegrityError:
                conn.rollback()
                return False  # IP đã tồn tại
            except Exception as e:
                conn.rollback()
                print(f"[DB ERROR] add_client_manual: {e}")
                return False

# =========================
# SESSIONS (Lưu vào database thay vì memory)
# =========================
def create_session_db(username: str, token: str, expires_in_hours: int = 24) -> bool:
    """
    Tạo session mới trong database.
    expires_in_hours: Session hết hạn sau bao nhiêu giờ (mặc định 24h)
    """
    try:
        from datetime import datetime, timedelta
        expires_at = datetime.now() + timedelta(hours=expires_in_hours)
        
        with get_conn() as conn, conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO sessions (token, username, expires_at)
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    username = VALUES(username),
                    expires_at = VALUES(expires_at)
                """,
                (token, username, expires_at)
            )
            conn.commit()
            return True
    except Exception as e:
        print(f"[DB ERROR] create_session_db: {e}")
        return False

def get_username_from_token_db(token: str) -> Optional[str]:
    """
    Lấy username từ token. Trả về None nếu token không hợp lệ hoặc đã hết hạn.
    """
    try:
        from datetime import datetime
        
        with get_conn() as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT username FROM sessions
                WHERE token = %s AND expires_at > NOW()
                """,
                (token,)
            )
            result = cur.fetchone()
            if result:
                return result.get("username")
            return None
    except Exception as e:
        print(f"[DB ERROR] get_username_from_token_db: {e}")
        return None

def destroy_session_db(token: str) -> bool:
    """
    Xóa session khỏi database.
    """
    try:
        with get_conn() as conn, conn.cursor() as cur:
            cur.execute(
                "DELETE FROM sessions WHERE token = %s",
                (token,)
            )
            conn.commit()
            return True
    except Exception as e:
        print(f"[DB ERROR] destroy_session_db: {e}")
        return False

def cleanup_expired_sessions() -> int:
    """
    Xóa các session đã hết hạn. Trả về số lượng session đã xóa.
    """
    try:
        with get_conn() as conn, conn.cursor() as cur:
            cur.execute("DELETE FROM sessions WHERE expires_at <= NOW()")
            deleted = cur.rowcount
            conn.commit()
            if deleted > 0:
                print(f"[DB] Cleaned up {deleted} expired sessions")
            return deleted
    except Exception as e:
        print(f"[DB ERROR] cleanup_expired_sessions: {e}")
        return 0