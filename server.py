import socket
import threading
import json
import os
import time
import hashlib
import secrets
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, quote, unquote
from pathlib import Path

# Import MySQL database functions
from database import (
    create_user,
    verify_user,
    insert_history,
    update_file_metadata,
    delete_file_metadata,
    rename_file_metadata,
    load_recent_history,
    stats_by_client,
    add_or_update_client,
    get_all_clients,
    is_client_active,
    is_client_pending,
    add_client_manual,
    update_client,
    delete_client,
    create_session_db,
    get_username_from_token_db,
    destroy_session_db,
    cleanup_expired_sessions,
)

# =========================
# Server configuration
# =========================
REPORT_PORT = 4001
FILE_PORT = 4002
STORAGE_DIR = "./STORAGE/"
LOG_FILE = "./report.log"
# CLIENT_DB không dùng nữa (chuyển sang MySQL database)

# Template & Static directories
TEMPLATES_DIR = "./templates/"
STATIC_DIR = "./static/"

os.makedirs(STORAGE_DIR, exist_ok=True)
os.makedirs(TEMPLATES_DIR, exist_ok=True)
os.makedirs(STATIC_DIR, exist_ok=True)

# =========================
# Ignore temp files
# =========================
IGNORED_SUFFIXES = [".swp", ".swx", ".tmp", "~"]

def is_ignored_name(name: str) -> bool:
    if not name:
        return False
    for suf in IGNORED_SUFFIXES:
        if name.endswith(suf):
            return True
    return False

# =========================
# Template Engine (Simple)
# =========================
def load_template(template_name: str) -> str:
    """Load HTML template from templates/ directory"""
    try:
        template_path = os.path.join(TEMPLATES_DIR, template_name)
        with open(template_path, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return f"<html><body><h1>Template not found: {template_name}</h1></body></html>"
    except Exception as e:
        return f"<html><body><h1>Error loading template: {e}</h1></body></html>"

def render_template(template_name: str, context: dict = None) -> str:
    """Simple template rendering with {{variable}} replacement"""
    template = load_template(template_name)
    if context:
        for key, value in context.items():
            placeholder = "{{" + key + "}}"
            template = template.replace(placeholder, str(value))
    return template

# =========================
# Load client list from database
# =========================
def load_clients_from_db():
    """Load danh sách IP của các client có status='active' từ database."""
    try:
        all_clients = get_all_clients(active_only=True)
        ip_list = [c["ip_address"] for c in all_clients]
        print(f"[SERVER] Loaded {len(ip_list)} active clients from database: {ip_list}")
        return ip_list
    except Exception as e:
        print(f"[SERVER] Error loading clients from database: {e}")
        return []

clients = load_clients_from_db()
clients_lock = threading.Lock()

client_status = {}
status_lock = threading.Lock()

# =========================
# User accounts & sessions
# =========================
# Users và Sessions được lưu trong MySQL database (db.py)
# Sessions lưu vào database để không mất khi server restart

def create_session(username: str) -> str:
    """Tạo session mới và lưu vào database"""
    token = secrets.token_hex(16)
    if create_session_db(username, token, expires_in_hours=24):
        return token
    else:
        # Fallback: nếu database lỗi, vẫn tạo token (nhưng không lưu)
        write_log(f"[SESSION WARNING] Failed to save session to DB, but token created: {token}")
        return token

def destroy_session(token: str):
    """Xóa session khỏi database"""
    destroy_session_db(token)

def get_username_from_token(token: str):
    """Lấy username từ token (từ database)"""
    return get_username_from_token_db(token)

# =========================
# Utility functions
# =========================
def write_log(message: str, level: str = "INFO") -> None:
    """Ghi log vào file và in ra console với format đẹp"""
    timestamp = time.strftime('%Y-%m-%d %H:%M:%S')
    log_entry = f"{timestamp} {message}\n"
    
    # Ghi vào file
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(log_entry)
    
    # In ra console với màu sắc
    if "[ERROR]" in message or "ERROR" in message:
        print(f"\033[91m{message}\033[0m")  # Red
    elif "⚠️" in message or "BLOCKED" in message or "WARNING" in message:
        print(f"\033[93m{message}\033[0m")  # Yellow
    elif "✅" in message or "SUCCESS" in message:
        print(f"\033[92m{message}\033[0m")  # Green
    elif "[HELLO]" in message or "Heartbeat" in message:
        print(f"\033[96m{message}\033[0m")  # Cyan
    else:
        print(message)  # Default

def log_history(client_ip: str, event: str, filename: str, filesize: int, old_filename: str = None) -> None:
    """
    Ghi lịch sử vào MySQL (history table + cập nhật bảng files).
    - created: tạo metadata mới
    - modified: cập nhật metadata
    - deleted: xóa metadata (KHÔNG check ignore vì cần lưu lịch sử xóa)
    - renamed: xóa metadata file cũ, tạo metadata file mới, lưu format "old → new" vào history
    """
    # Với event "deleted", KHÔNG check ignore vì cần lưu lịch sử xóa file
    # Với các event khác, check ignore như bình thường
    if event != "deleted" and is_ignored_name(filename):
        write_log(f"[HISTORY] ⏭️  Skipping ignored file: {filename}")
        return
    
    try:
        # Với event "renamed", lưu format "old_filename → new_filename" vào path field
        if event == "renamed" and old_filename:
            history_path = f"{old_filename} → {filename}"
        else:
            history_path = filename
        
        write_log(f"[HISTORY] 📝 Attempting to log: event={event}, path={history_path}, client={client_ip}, size={filesize}")
        insert_history(history_path, client_ip, event, filesize, None)
        write_log(f"[HISTORY] ✅ Successfully logged {event} event: {history_path} from {client_ip}")
        
        if event == "created":
            # Tạo metadata mới
            update_file_metadata(filename, filesize)
        elif event == "modified":
            # Cập nhật metadata
            update_file_metadata(filename, filesize)
        elif event == "deleted":
            # Xóa metadata
            delete_file_metadata(filename)
        elif event == "renamed" and old_filename:
            # Rename: xóa metadata file cũ, tạo metadata file mới
            rename_file_metadata(old_filename, filename, filesize)
    except Exception as e:
        write_log(f"[HISTORY] ❌ ERROR writing history to MySQL: {e}")
        write_log(f"[HISTORY] Details: event={event}, filename={filename}, client_ip={client_ip}, filesize={filesize}")
        import traceback
        traceback.print_exc()
        # KHÔNG raise để không làm crash server, nhưng log đầy đủ để debug

def save_file(file_name: str, data_file: bytes) -> None:
    full_path = os.path.join(STORAGE_DIR, file_name)
    folder = os.path.dirname(full_path)
    if folder and not os.path.exists(folder):
        os.makedirs(folder, exist_ok=True)
    with open(full_path, "wb") as f:
        f.write(data_file)
    print(f"[SERVER] File saved: {full_path}")

def list_server_files():
    files = []
    for root, dirs, filenames in os.walk(STORAGE_DIR):
        for name in filenames:
            rel = os.path.relpath(os.path.join(root, name), STORAGE_DIR)
            rel_norm = rel.replace("\\", "/")
            if is_ignored_name(rel_norm):
                continue
            full = os.path.join(STORAGE_DIR, rel_norm)
            try:
                st = os.stat(full)
                files.append({
                    "name": rel_norm,
                    "size": st.st_size,
                    "mtime": st.st_mtime,
                })
            except OSError:
                continue
    # Sắp xếp theo thời gian thay đổi mới nhất lên đầu
    files.sort(key=lambda x: x["mtime"], reverse=True)
    return files

def format_size(n: int) -> str:
    try:
        n = int(n)
    except Exception:
        return str(n)
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if n < 1024:
            return f"{n} {unit}"
        n //= 1024
    return f"{n} PB"

def format_time_delta(ts: float, is_online: bool = False) -> str:
    """
    Format thời gian theo cơ chế Messenger/Facebook:
    - Online: "Active now"
    - Offline: "Last seen X minutes/hours/days ago" (không dùng "Active")
    """
    if ts is None:
        return "never"
    
    try:
        now = time.time()
        delta = now - ts
        
        # Nếu đang online, hiển thị "Active now"
        if is_online:
            return "Active now"
        
        # Nếu offline, dùng "Last seen" thay vì "Active"
        prefix = "Last seen"
        
        # Nếu delta < 0 (thời gian trong tương lai), coi như vừa mới
        if delta < 0:
            return f"{prefix} a moment ago"
        
        # < 60 giây: "Last seen a moment ago"
        if delta < 60:
            return f"{prefix} a moment ago"
        
        # < 3600 giây (1 giờ): "Last seen X minutes ago"
        if delta < 3600:
            minutes = int(delta / 60)
            if minutes == 1:
                return f"{prefix} 1 minute ago"
            return f"{prefix} {minutes} minutes ago"
        
        # < 86400 giây (24 giờ): "Last seen X hours ago"
        if delta < 86400:
            hours = int(delta / 3600)
            if hours == 1:
                return f"{prefix} 1 hour ago"
            return f"{prefix} {hours} hours ago"
        
        # < 604800 giây (7 ngày): "Last seen X days ago"
        if delta < 604800:
            days = int(delta / 86400)
            if days == 1:
                return f"{prefix} 1 day ago"
            return f"{prefix} {days} days ago"
        
        # >= 7 ngày: Hiển thị ngày giờ cụ thể
        from datetime import datetime
        dt = datetime.fromtimestamp(ts)
        # Format: "Last seen on Jan 15, 2024"
        return f"{prefix} on {dt.strftime('%b %d, %Y')}"
        
    except Exception as e:
        return "N/A"

def load_history(max_items: int = 200):
    """
    Load lịch sử từ MySQL database.
    """
    try:
        records = load_recent_history(max_items)
        # Convert database records to format compatible with old code
        result = []
        for rec in records:
            # Skip ignored files
            fname = rec.get("path", "")
            if is_ignored_name(fname):
                continue
            # Convert to old format for compatibility
            result.append({
                "time": rec.get("created_at"),
                "client_ip": rec.get("client_ip", "unknown"),
                "event": rec.get("event", "unknown"),
                "filename": fname,
                "filesize": rec.get("size", 0),
            })
        return result
    except Exception as e:
        write_log(f"[HISTORY] Error reading history from MySQL: {e}")
        return []

# =========================
# Report handling (unchanged)
# =========================
def send_file_to_client(event: str, other_ip: str, file_name: str, filesize: int, data_file: bytes) -> None:
    report = {
        "event": event,
        "filename": file_name,
        "filesize": filesize
    }
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(3.0)
        s.connect((other_ip, FILE_PORT))
        header = json.dumps(report).encode()
        s.sendall(header)
        if event == "deleted":
            s.close()
            return
        response = s.recv(1024).decode().strip()
        if response == "READY":
            s.sendall(data_file)
        else:
            write_log(f"[SERVER] Client {other_ip} not ready: {response}")
        s.close()
    except Exception as e:
        write_log(f"[SERVER] ERROR sending file to {other_ip}: {e}")

def recv_exact(conn: socket.socket, size: int) -> bytes:
    """
    Nhận dữ liệu vào memory (dùng cho file nhỏ hoặc khi cần data trong RAM).
    Với file lớn, nên dùng recv_to_file() để stream trực tiếp vào disk.
    """
    data = b""
    size = int(size) if isinstance(size, str) else size
    while len(data) < size:
        chunk = conn.recv(min(4096, size - len(data)))
        if not chunk:
            break
        data += chunk
    if len(data) != size:
        raise ValueError(f"recv_exact: expected {size} bytes, got {len(data)}")
    return data

def recv_to_file(conn: socket.socket, filepath: str, size: int) -> bool:
    """
    Stream file trực tiếp từ socket vào disk (không load vào RAM).
    Tối ưu cho file lớn (>10MB).
    Trả về True nếu thành công, False nếu lỗi.
    """
    size = int(size) if isinstance(size, str) else size
    
    # Tạo thư mục nếu chưa có
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    
    try:
        received = 0
        with open(filepath, 'wb') as f:
            while received < size:
                # Đọc chunk 64KB mỗi lần (tối ưu hơn 4KB)
                chunk_size = min(65536, size - received)
                chunk = conn.recv(chunk_size)
                if not chunk:
                    raise ValueError(f"Connection closed early: received {received}/{size} bytes")
                f.write(chunk)
                received += len(chunk)
        
        if received != size:
            # Xóa file nếu không nhận đủ
            if os.path.exists(filepath):
                os.remove(filepath)
            raise ValueError(f"recv_to_file: expected {size} bytes, got {received}")
        
        return True
    except Exception as e:
        write_log(f"[STREAM ERROR] Failed to stream file to {filepath}: {e}")
        if os.path.exists(filepath):
            try:
                os.remove(filepath)
            except:
                pass
        return False

def handle_report(conn: socket.socket, addr):
    global clients  # Khai báo global ở đầu hàm
    try:
        metadata = conn.recv(4096).decode().strip()
        if not metadata:
            return
        print(f"[DEBUG] Metadata from {addr}: {metadata}")
        data = json.loads(metadata)
        event = data.get("event")
        filename = data.get("filename", "")
        client_ip = data.get("ip", addr[0])
        if event == "deleted":
            filesize = 0
        else:
            try:
                filesize = int(data.get("filesize", 0))
            except (TypeError, ValueError):
                filesize = 0
        print(f"[SERVER] Report from {client_ip}: event={event}, filename={filename}, size={filesize}")
        
        # Xử lý event "hello" TRƯỚC (để cho phép client mới tự động thêm vào database)
        if event == "hello":
            # Lấy client name từ metadata (nếu có)
            client_name = data.get("name", "").strip()
            # Tự động thêm client vào database nếu chưa có (với status='pending'), hoặc cập nhật last_seen và name
            success = add_or_update_client(client_ip, name=client_name if client_name else None)
            if not success:
                write_log(f"[SERVER] ERROR: Failed to add/update client {client_ip} to database")
            
            # Reload danh sách clients từ database (để cập nhật nếu có client mới)
            with clients_lock:
                clients = load_clients_from_db()
            
            # Kiểm tra status của client
            resp = json.dumps({"missing": []})
            if is_client_pending(client_ip):
                write_log(f"[SERVER] ⚠️  New client {client_ip} is PENDING approval. Admin must approve in /clients page.")
                resp = json.dumps({"missing": [], "status": "pending", "message": "Waiting for admin approval"})
            elif is_client_active(client_ip):
                files = data.get("files")
                if isinstance(files, list):
                    server_files = {f["name"] for f in list_server_files()}
                    missing = [name for name in files if isinstance(name, str) and name not in server_files]
                    resp = json.dumps({"missing": missing})
                    try:
                        conn.sendall(resp.encode())
                    except Exception as e:
                        write_log(f"[SERVER] ERROR sending hello response to {client_ip}: {e}")
                    write_log(f"[SERVER] Initial sync from {client_ip}: {len(files)} files, {len(missing)} missing")
                else:
                    write_log(f"[SERVER] Heartbeat from {client_ip}")
            else:
                # Client inactive
                write_log(f"[SERVER] ⚠️  Client {client_ip} is INACTIVE. No sync allowed.")
                resp = json.dumps({"missing": [], "status": "inactive", "message": "Client is inactive"})
            
            try:
                conn.sendall(resp.encode())
            except:
                pass
            return
        
        # ⚠️ BẢO MẬT: Kiểm tra client có active không TRƯỚC KHI nhận file (chỉ cho modified/deleted)
        if not is_client_active(client_ip):
            write_log(f"[SERVER] ⚠️  BLOCKED: Client {client_ip} is not active. Ignoring {event} event for {filename}")
            conn.sendall(b"REJECTED: Client is not active")
            return
        
        if is_ignored_name(filename):
            write_log(f"[SERVER] Ignoring temp file event from {client_ip}: {filename}")
            return
        
        if event == "created":
            # Xử lý file mới được tạo
            conn.sendall(b"OK")
            full_path = os.path.join(STORAGE_DIR, filename)
            
            # Tối ưu: Với file lớn (>=10MB), stream trực tiếp vào disk
            # Với file nhỏ, load vào RAM để gửi nhanh cho client khác
            FILE_SIZE_THRESHOLD = 10 * 1024 * 1024  # 10MB
            
            if filesize >= FILE_SIZE_THRESHOLD:
                # File lớn: Stream vào disk
                if recv_to_file(conn, full_path, filesize):
                    write_log(f"[SERVER] Created new file (streamed): {filename} from {client_ip} ({filesize} bytes)")
                    log_history(client_ip, "created", filename, filesize)
                    # Đọc lại từ disk để gửi cho client khác
                    data_file = None  # Sẽ đọc khi cần
                else:
                    write_log(f"[SERVER] ERROR: Failed to stream file {filename}")
                    return
            else:
                # File nhỏ: Load vào RAM
                data_file = recv_exact(conn, filesize)
                save_file(filename, data_file)
                log_history(client_ip, "created", filename, filesize)
                write_log(f"[SERVER] Created new file: {filename} from {client_ip}")
            
            # Chỉ sync cho các client có status='active' và khác client hiện tại
            with clients_lock:
                targets = [ip for ip in clients if ip != client_ip and is_client_active(ip)]
            for other in targets:
                print(f"[DEBUG] Sending new file to {other}")
                if data_file is None:
                    # Đọc từ disk nếu chưa có trong RAM
                    with open(full_path, 'rb') as f:
                        data_file = f.read()
                send_file_to_client("modified", other, filename, filesize, data_file)
        elif event == "modified":
            conn.sendall(b"OK")
            full_path = os.path.join(STORAGE_DIR, filename)
            
            # Tối ưu: Với file lớn (>=10MB), stream trực tiếp vào disk
            FILE_SIZE_THRESHOLD = 10 * 1024 * 1024  # 10MB
            
            if filesize >= FILE_SIZE_THRESHOLD:
                # File lớn: Stream vào disk
                if recv_to_file(conn, full_path, filesize):
                    write_log(f"[SERVER] Modified file (streamed): {filename} from {client_ip} ({filesize} bytes)")
                    log_history(client_ip, "modified", filename, filesize)
                    data_file = None  # Sẽ đọc khi cần
                else:
                    write_log(f"[SERVER] ERROR: Failed to stream file {filename}")
                    return
            else:
                # File nhỏ: Load vào RAM
                data_file = recv_exact(conn, filesize)
                save_file(filename, data_file)
                log_history(client_ip, "modified", filename, filesize)
            
            # Chỉ sync cho các client có status='active' và khác client hiện tại
            with clients_lock:
                targets = [ip for ip in clients if ip != client_ip and is_client_active(ip)]
            for other in targets:
                print(f"[DEBUG] Sending file update to {other}")
                if data_file is None:
                    # Đọc từ disk nếu chưa có trong RAM
                    with open(full_path, 'rb') as f:
                        data_file = f.read()
                send_file_to_client(event, other, filename, filesize, data_file)
        elif event == "renamed":
            # Xử lý rename: xóa file cũ, tạo file mới, log history với event "renamed"
            old_filename = data.get("old_filename", "")
            if not old_filename:
                write_log(f"[SERVER] ERROR: renamed event missing old_filename from {client_ip}")
                conn.sendall(b"ERROR: missing old_filename")
                return
            
            conn.sendall(b"OK")
            full_path = os.path.join(STORAGE_DIR, filename)
            
            # Tối ưu: Với file lớn (>=10MB), stream trực tiếp vào disk
            FILE_SIZE_THRESHOLD = 10 * 1024 * 1024  # 10MB
            
            # Xóa file cũ
            old_full_path = os.path.join(STORAGE_DIR, old_filename)
            if os.path.exists(old_full_path):
                os.remove(old_full_path)
                write_log(f"[SERVER] Renamed: deleted old file {old_full_path}")
            
            if filesize >= FILE_SIZE_THRESHOLD:
                # File lớn: Stream vào disk
                if recv_to_file(conn, full_path, filesize):
                    write_log(f"[SERVER] Renamed: created new file (streamed) {filename}")
                    log_history(client_ip, "renamed", filename, filesize, old_filename=old_filename)
                    data_file = None  # Sẽ đọc khi cần
                else:
                    write_log(f"[SERVER] ERROR: Failed to stream renamed file {filename}")
                    return
            else:
                # File nhỏ: Load vào RAM
                data_file = recv_exact(conn, filesize)
                save_file(filename, data_file)
                write_log(f"[SERVER] Renamed: created new file {filename}")
                log_history(client_ip, "renamed", filename, filesize, old_filename=old_filename)
            
            # Sync cho clients khác: gửi deleted cho file cũ và modified cho file mới
            with clients_lock:
                targets = [ip for ip in clients if ip != client_ip and is_client_active(ip)]
            for other in targets:
                print(f"[DEBUG] Sending rename to {other}: delete {old_filename}, modify {filename}")
                # Gửi deleted cho file cũ
                send_file_to_client("deleted", other, old_filename, 0, b"")
                # Gửi modified cho file mới
                if data_file is None:
                    # Đọc từ disk nếu chưa có trong RAM
                    with open(full_path, 'rb') as f:
                        data_file = f.read()
                send_file_to_client("modified", other, filename, filesize, data_file)
        elif event == "deleted":
            full_path = os.path.join(STORAGE_DIR, filename)
            if os.path.exists(full_path):
                os.remove(full_path)
                write_log(f"[SERVER] Deleted file: {full_path}")
            log_history(client_ip, "deleted", filename, 0)
            # Chỉ sync cho các client có status='active' và khác client hiện tại
            with clients_lock:
                targets = [ip for ip in clients if ip != client_ip and is_client_active(ip)]
            for other in targets:
                print(f"[DEBUG] Sending delete to {other}")
                send_file_to_client(event, other, filename, 0, b"")
        else:
            write_log(f"[SERVER] Unknown event type from {client_ip}: {event}")
    except Exception as e:
        write_log(f"[SERVER] ERROR in handle_report from {addr}: {e}")
    finally:
        conn.close()

def report_server():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("0.0.0.0", REPORT_PORT))
    s.listen(5)
    write_log(f"\033[92m✅ [SERVER] Listening for reports on port {REPORT_PORT}\033[0m")
    print()
    print("\033[96m" + "=" * 70 + "\033[0m")
    print("\033[92m✅ Server is ready to accept client connections!\033[0m")
    print("\033[96m" + "=" * 70 + "\033[0m")
    print()
    while True:
        conn, addr = s.accept()
        threading.Thread(target=handle_report, args=(conn, addr), daemon=True).start()

def check_client_once(ip: str) -> bool:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(2.0)
        s.connect((ip, FILE_PORT))
        s.close()
        return True
    except Exception:
        return False

def probe_clients_loop():
    """Kiểm tra trạng thái clients và reload danh sách từ database định kỳ."""
    global clients  # Khai báo global ở đầu hàm
    while True:
        # Reload danh sách clients từ database mỗi 30 giây
        with clients_lock:
            clients = load_clients_from_db()
            current_clients = list(clients)
        
        for ip in current_clients:
            online = check_client_once(ip)
            current_time = time.time()
            with status_lock:
                old_info = client_status.get(ip)
                old_online = old_info.get("online", False) if old_info else False
                
                # Nếu client chuyển từ online sang offline, lưu thời điểm offline
                if old_online and not online:
                    # Client vừa mới offline
                    client_status[ip] = {
                        "online": online,
                        "last_checked": current_time,
                        "offline_since": current_time  # Lưu thời điểm offline
                    }
                elif not online and old_info and "offline_since" in old_info:
                    # Client đã offline từ trước, giữ nguyên offline_since
                    client_status[ip] = {
                        "online": online,
                        "last_checked": current_time,
                        "offline_since": old_info["offline_since"]
                    }
                else:
                    # Client online hoặc chưa có thông tin
                    client_status[ip] = {
                        "online": online,
                        "last_checked": current_time
                    }
        # Giảm thời gian sleep xuống 5 giây để cập nhật nhanh hơn
        time.sleep(5)

# =========================
# HTTP Handler with Templates
# =========================
class ClientStatusHandler(BaseHTTPRequestHandler):
    
    def get_session_token(self):
        cookie = self.headers.get("Cookie", "")
        if not cookie:
            return None
        parts = cookie.split(";")
        for part in parts:
            part = part.strip()
            if part.startswith("session="):
                return part.split("=", 1)[1]
        return None

    def get_current_user(self):
        token = self.get_session_token()
        if not token:
            return None
        username = get_username_from_token(token)
        if not username:
            return None
        return {"username": username}

    def redirect(self, location: str):
        self.send_response(302)
        self.send_header("Location", location)
        self.end_headers()

    def require_login(self):
        user = self.get_current_user()
        if not user:
            self.redirect("/login")
            return None
        return user

    def send_html(self, html: str, status=200):
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(html.encode("utf-8"))

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        # ========== STATIC FILES ==========
        if path.startswith("/static/"):
            self.serve_static_file(path)
            return

        # ========== AUTH PAGES ==========
        if path == "/login":
            try:
                user = self.get_current_user()
                if user:
                    self.redirect("/")
                    return
                html = render_template("login.html", {"error": ""})
                if not html or len(html.strip()) == 0:
                    self.send_response(500)
                    self.end_headers()
                    self.wfile.write(b"Error: Template is empty")
                    return
                self.send_html(html)
            except Exception as e:
                write_log(f"[ERROR] Login page error: {e}")
                self.send_response(500)
                self.end_headers()
                self.wfile.write(f"Error loading login page: {e}".encode("utf-8"))
            return

        if path == "/register":
            try:
                user = self.get_current_user()
                if user:
                    self.redirect("/")
                    return
                html = render_template("register.html", {"error": ""})
                if not html or len(html.strip()) == 0:
                    self.send_response(500)
                    self.end_headers()
                    self.wfile.write(b"Error: Template is empty")
                    return
                self.send_html(html)
            except Exception as e:
                write_log(f"[ERROR] Register page error: {e}")
                self.send_response(500)
                self.end_headers()
                self.wfile.write(f"Error loading register page: {e}".encode("utf-8"))
            return

        if path == "/logout":
            token = self.get_session_token()
            if token:
                destroy_session(token)
            self.send_response(302)
            self.send_header("Location", "/login")
            self.send_header("Set-Cookie", "session=; Max-Age=0; HttpOnly")
            self.end_headers()
            return

        # ========== PROTECTED ROUTES ==========
        protected_paths = ["/", "/history", "/clients", "/view", "/download", "/raw", "/api/clients", "/api/files", "/api/stats", "/api/history"]
        if any(path == p or path.startswith(p + "?") for p in protected_paths):
            user = self.require_login()
            if not user:
                return

        # ========== FILE OPERATIONS ==========
        if path == "/raw":
            self.serve_raw_file(parsed)
            return

        if path == "/download":
            self.serve_download_file(parsed)
            return

        if path == "/view":
            self.serve_view_file(parsed)
            return

        # ========== API ENDPOINTS ==========
        if path == "/api/clients":
            self.serve_api_clients()
            return

        if path == "/api/files":
            self.serve_api_files()
            return

        if path == "/api/stats":
            self.serve_api_stats()
            return

        if path == "/api/history":
            self.serve_api_history()
            return

        # ========== HISTORY PAGE ==========
        if path == "/history":
            self.serve_history_page()
            return

        # ========== CLIENTS MANAGEMENT PAGE ==========
        if path == "/clients":
            self.serve_clients_page()
            return

        # ========== DASHBOARD ==========
        if path == "/":
            self.serve_dashboard()
            return

        # ========== 404 ==========
        self.send_response(404)
        self.end_headers()
        self.wfile.write(b"Not found")

    def serve_static_file(self, path):
        """Serve CSS/JS files from static/ directory"""
        try:
            file_path = path.lstrip("/")
            full_path = os.path.join(".", file_path)
            
            if not os.path.isfile(full_path):
                self.send_response(404)
                self.end_headers()
                return

            # Determine content type
            if path.endswith(".css"):
                content_type = "text/css"
            elif path.endswith(".js"):
                content_type = "application/javascript"
            elif path.endswith(".png"):
                content_type = "image/png"
            elif path.endswith(".jpg") or path.endswith(".jpeg"):
                content_type = "image/jpeg"
            else:
                content_type = "text/plain"

            with open(full_path, "rb") as f:
                content = f.read()

            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.end_headers()
            self.wfile.write(content)
        except Exception as e:
            self.send_response(500)
            self.end_headers()
            self.wfile.write(f"Error: {e}".encode("utf-8"))

    def serve_raw_file(self, parsed):
        """Serve file content for inline display"""
        params = parse_qs(parsed.query)
        rel_name = params.get("file", [None])[0]
        if not rel_name:
            self.send_response(400)
            self.end_headers()
            self.wfile.write(b"Missing 'file' parameter")
            return
        
        rel_name = unquote(rel_name).lstrip("/\\")
        if is_ignored_name(rel_name):
            self.send_response(404)
            self.end_headers()
            return
        
        full_path = os.path.join(STORAGE_DIR, rel_name)
        if not os.path.isfile(full_path):
            self.send_response(404)
            self.end_headers()
            return

        ext = os.path.splitext(rel_name)[1].lower()
        mime_types = {
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".gif": "image/gif",
            ".mp4": "video/mp4",
            ".webm": "video/webm"
        }
        mime = mime_types.get(ext, "application/octet-stream")

        try:
            with open(full_path, "rb") as f:
                data = f.read()
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.end_headers()
            self.wfile.write(data)
        except Exception as e:
            self.send_response(500)
            self.end_headers()
            self.wfile.write(f"Error: {e}".encode("utf-8"))

    def serve_download_file(self, parsed):
        """Serve file as download attachment"""
        params = parse_qs(parsed.query)
        rel_name = params.get("file", [None])[0]
        if not rel_name:
            self.send_response(400)
            self.end_headers()
            return
        
        rel_name = unquote(rel_name).lstrip("/\\")
        if is_ignored_name(rel_name):
            self.send_response(404)
            self.end_headers()
            return
        
        full_path = os.path.join(STORAGE_DIR, rel_name)
        if not os.path.isfile(full_path):
            self.send_response(404)
            self.end_headers()
            return

        try:
            with open(full_path, "rb") as f:
                data = f.read()
            filename = os.path.basename(rel_name)
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            self.end_headers()
            self.wfile.write(data)
        except Exception as e:
            self.send_response(500)
            self.end_headers()
            self.wfile.write(f"Error: {e}".encode("utf-8"))

    def serve_view_file(self, parsed):
        """Serve file viewing page"""
        params = parse_qs(parsed.query)
        rel_name = params.get("file", [None])[0]
        if not rel_name:
            self.send_response(400)
            self.end_headers()
            return
        
        rel_name = unquote(rel_name).lstrip("/\\")
        if is_ignored_name(rel_name):
            self.send_response(404)
            self.end_headers()
            return
        
        full_path = os.path.join(STORAGE_DIR, rel_name)
        if not os.path.isfile(full_path):
            self.send_response(404)
            self.end_headers()
            return

        ext = os.path.splitext(rel_name)[1].lower()
        
        context = {
            "filename": rel_name,
            "download_url": f"/download?file={quote(rel_name)}",
            "raw_url": f"/raw?file={quote(rel_name)}"
        }

        # Image files
        if ext in [".png", ".jpg", ".jpeg", ".gif"]:
            context["file_type"] = "image"
            html = render_template("view_file.html", context)
            self.send_html(html)
            return

        # Video files
        if ext in [".mp4", ".webm"]:
            context["file_type"] = "video"
            html = render_template("view_file.html", context)
            self.send_html(html)
            return

        # Text files
        try:
            with open(full_path, "rb") as f:
                raw = f.read()
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                text = "[Binary file]\n\nFirst 256 bytes (hex):\n" + raw[:256].hex()
            
            context["file_type"] = "text"
            context["file_content"] = text
            html = render_template("view_file.html", context)
            self.send_html(html)
        except Exception as e:
            self.send_response(500)
            self.end_headers()
            self.wfile.write(f"Error: {e}".encode("utf-8"))

    def serve_api_clients(self):
        """API endpoint for client status data - lấy từ database"""
        # Lấy tất cả clients từ database
        db_clients = get_all_clients(active_only=False)
        
        client_data = []
        with status_lock:
            for db_client in db_clients:
                ip = db_client["ip_address"]
                info = client_status.get(ip)
                
                if info is None:
                    online = False
                    last_checked = None
                    offline_since = None
                else:
                    online = info["online"]
                    last_checked = info["last_checked"]
                    offline_since = info.get("offline_since")  # Thời điểm bắt đầu offline

                # Kiểm tra xem client có thực sự đang chạy không
                # Ưu tiên probe status (port mở = client đang chạy) vì chính xác và real-time hơn
                # last_seen chỉ là indicator bổ sung, không phải điều kiện bắt buộc
                last_seen_db = db_client.get("last_seen")
                is_really_online = False
                last_seen_ts = None
                
                # Nếu probe cho thấy port đang mở, coi là online (client đang chạy)
                if online:
                    is_really_online = True
                # Nếu probe không thấy port mở, kiểm tra last_seen như fallback
                elif last_seen_db:
                    try:
                        if isinstance(last_seen_db, str):
                            from datetime import datetime
                            last_seen_ts = datetime.strptime(last_seen_db, "%Y-%m-%d %H:%M:%S").timestamp()
                        else:
                            last_seen_ts = time.mktime(last_seen_db.timetuple())
                        
                        # Nếu last_seen trong vòng 10 phút (600 giây), coi là online
                        # (vì client có thể không gửi hello định kỳ nhưng vẫn đang chạy)
                        time_since_last_seen = time.time() - last_seen_ts
                        if time_since_last_seen < 600:  # 10 phút
                            is_really_online = True
                    except Exception:
                        is_really_online = False
                
                # Connection status: chỉ "online" nếu thực sự online
                connection_status = "online" if is_really_online else ("offline" if last_checked else "unknown")
                
                # Format last_seen - nếu offline thì tính từ offline_since, không phải last_seen
                last_seen_str = "Never"
                if is_really_online:
                    # Online: dùng last_seen từ database
                    if last_seen_db:
                        try:
                            if isinstance(last_seen_db, str):
                                from datetime import datetime
                                last_seen_ts = datetime.strptime(last_seen_db, "%Y-%m-%d %H:%M:%S").timestamp()
                            else:
                                last_seen_ts = time.mktime(last_seen_db.timetuple())
                            last_seen_str = format_time_delta(last_seen_ts, is_online=True)
                        except Exception:
                            last_seen_str = "Active now"
                    else:
                        last_seen_str = "Active now"
                elif offline_since:
                    # Offline: tính từ thời điểm bắt đầu offline (offline_since)
                    last_seen_str = format_time_delta(offline_since, is_online=False)
                elif last_seen_db:
                    # Fallback: nếu không có offline_since, dùng last_seen
                    try:
                        if isinstance(last_seen_db, str):
                            from datetime import datetime
                            last_seen_ts = datetime.strptime(last_seen_db, "%Y-%m-%d %H:%M:%S").timestamp()
                        else:
                            last_seen_ts = time.mktime(last_seen_db.timetuple())
                        last_seen_str = format_time_delta(last_seen_ts, is_online=False)
                    except Exception:
                        last_seen_str = "Never"
                
                client_data.append({
                    "ip": ip,
                    "name": db_client.get("name") or ip,
                    "status": db_client.get("status", "active"),  # active/inactive từ DB
                    "connection": connection_status,  # online/offline từ probe
                    "last_seen": last_seen_str,
                    "created_at": str(db_client.get("created_at", "")),
                    "notes": db_client.get("notes") or "",
                    "is_online": is_really_online  # Thêm flag để sắp xếp
                })

        # Sắp xếp: online lên đầu, sau đó offline, cuối cùng unknown
        client_data.sort(key=lambda x: (
            0 if x["connection"] == "online" else (1 if x["connection"] == "offline" else 2),
            x["ip"]
        ))

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(client_data).encode("utf-8"))

    def serve_api_files(self):
        """API endpoint for files data - đã sắp xếp theo mtime DESC"""
        files = list_server_files()  # Đã được sắp xếp theo mtime DESC trong list_server_files()
        file_data = []
        
        for f in files:
            name = f["name"]
            size = format_size(f["size"])
            mtime_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(f["mtime"]))
            file_data.append({
                "name": name,
                "size": size,
                "mtime": mtime_str,
                "mtime_ts": f["mtime"]  # Thêm timestamp để JavaScript có thể sort nếu cần
            })

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(file_data).encode("utf-8"))

    def serve_api_stats(self):
        """API endpoint for statistics data"""
        stats = stats_by_client()
        
        # Format data cho Chart.js
        stats_data = []
        for row in stats:
            stats_data.append({
                "client_ip": row['client_ip'],
                "modified": int(row['modified']),
                "deleted": int(row['deleted']),
                "other": int(row['other'])
            })

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(stats_data).encode("utf-8"))

    def serve_api_history(self):
        """API endpoint for history data"""
        try:
            records = load_recent_history(limit=200)
            history_data = []
            
            for rec in records:
                fname = rec.get("path", "")
                # Với renamed event, path có format "old → new", chỉ check new filename
                if " → " in fname:
                    # Lấy phần sau "→" (new filename) để check ignore
                    new_filename = fname.split(" → ", 1)[1].strip()
                    if is_ignored_name(new_filename):
                        continue
                elif is_ignored_name(fname):
                    continue
                
                # Format time
                t = rec.get("created_at")
                if hasattr(t, "strftime"):
                    timestr = t.strftime("%Y-%m-%d %H:%M:%S")
                else:
                    timestr = str(t) if t else ""
                
                history_data.append({
                    "time": timestr,
                    "client_ip": rec.get("client_ip", "unknown"),
                    "event": rec.get("event", "unknown"),
                    "file": fname,
                    "size": format_size(rec.get("size", 0) or 0)
                })
            
            write_log(f"[API] Returning {len(history_data)} history records")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(history_data).encode("utf-8"))
        except Exception as e:
            write_log(f"[ERROR] API history error: {e}")
            import traceback
            traceback.print_exc()
            self.send_response(500)
            self.end_headers()
            self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))

    def serve_history_page(self):
        """Render history page (dữ liệu từ MySQL)"""
        try:
            records = load_recent_history(200)
            stats = stats_by_client()
            user = self.get_current_user()
            username = user.get("username", "Unknown") if user else "Unknown"

            # Stats rows
            if not stats:
                stats_rows = "<tr><td colspan='4'><i>No history records yet.</i></td></tr>"
            else:
                stats_rows = ""
                for row in stats:
                    stats_rows += f"""
                    <tr>
                        <td>{row['client_ip']}</td>
                        <td>{row['modified']}</td>
                        <td>{row['deleted']}</td>
                        <td>{row['other']}</td>
                    </tr>
                    """

            # History rows
            if not records:
                history_rows = "<tr><td colspan='5'><i>No history records.</i></td></tr>"
            else:
                history_rows = ""
                for rec in records:
                    t = rec["created_at"]
                    if hasattr(t, "strftime"):
                        timestr = t.strftime("%Y-%m-%d %H:%M:%S")
                    else:
                        timestr = str(t)
                    ip = rec["client_ip"] or "unknown"
                    event = rec["event"]
                    fname = rec["path"]
                    # Với renamed event, path đã có format "old → new", hiển thị trực tiếp
                    # Với các event khác, check ignore như bình thường
                    if " → " not in fname and is_ignored_name(fname):
                        continue
                    fsize = format_size(rec["size"] or 0)
                    history_rows += f"""
                    <tr>
                        <td>{timestr}</td>
                        <td>{ip}</td>
                        <td>{event}</td>
                        <td>{fname}</td>
                        <td>{fsize}</td>
                    </tr>
                    """

            context = {
                "stats_rows": stats_rows,
                "history_rows": history_rows,
                "username": username,
            }
            html = render_template("history.html", context)
            if not html or len(html.strip()) == 0:
                self.send_response(500)
                self.end_headers()
                self.wfile.write(b"Error: Template is empty")
                return
            self.send_html(html)
        except Exception as e:
            write_log(f"[ERROR] History page error: {e}")
            import traceback
            traceback.print_exc()
            self.send_response(500)
            self.end_headers()
            self.wfile.write(f"Error loading history page: {e}".encode("utf-8"))

    def serve_clients_page(self):
        """Render clients management page"""
        try:
            user = self.get_current_user()
            username = user.get("username", "Unknown") if user else "Unknown"
            html = render_template("clients.html", {"username": username})
            if not html or len(html.strip()) == 0:
                self.send_response(500)
                self.end_headers()
                self.wfile.write(b"Error: Template is empty")
                return
            self.send_html(html)
        except Exception as e:
            write_log(f"[ERROR] Clients page error: {e}")
            import traceback
            traceback.print_exc()
            self.send_response(500)
            self.end_headers()
            self.wfile.write(f"Error loading clients page: {e}".encode("utf-8"))

    def serve_dashboard(self):
        """Render main dashboard"""
        user = self.get_current_user()
        
        # Lấy tất cả clients từ database (giống như serve_api_clients)
        db_clients = get_all_clients(active_only=False)
        
        client_rows = ""
        with status_lock:
            for db_client in db_clients:
                ip = db_client["ip_address"]
                info = client_status.get(ip)
                
                if info is None:
                    online = False
                    last_checked = None
                    offline_since = None
                else:
                    online = info["online"]
                    last_checked = info["last_checked"]
                    offline_since = info.get("offline_since")  # Thời điểm bắt đầu offline

                # Kiểm tra xem client có thực sự đang chạy không (giống serve_api_clients)
                # Ưu tiên probe status (port mở = client đang chạy) vì chính xác và real-time hơn
                last_seen_db = db_client.get("last_seen")
                is_really_online = False
                last_seen_ts = None
                
                # Nếu probe cho thấy port đang mở, coi là online (client đang chạy)
                if online:
                    is_really_online = True
                # Nếu probe không thấy port mở, kiểm tra last_seen như fallback
                elif last_seen_db:
                    try:
                        if isinstance(last_seen_db, str):
                            from datetime import datetime
                            last_seen_ts = datetime.strptime(last_seen_db, "%Y-%m-%d %H:%M:%S").timestamp()
                        else:
                            last_seen_ts = time.mktime(last_seen_db.timetuple())
                        
                        # Nếu last_seen trong vòng 10 phút (600 giây), coi là online
                        time_since_last_seen = time.time() - last_seen_ts
                        if time_since_last_seen < 600:  # 10 phút
                            is_really_online = True
                    except Exception:
                        is_really_online = False
                
                # Connection status: chỉ "online" nếu thực sự online
                connection_status = "online" if is_really_online else ("offline" if last_checked else "unknown")
                
                # Format last_seen - nếu offline thì tính từ offline_since, không phải last_seen
                last_seen_str = "Never"
                if is_really_online:
                    # Online: dùng last_seen từ database
                    if last_seen_db:
                        try:
                            if isinstance(last_seen_db, str):
                                from datetime import datetime
                                last_seen_ts = datetime.strptime(last_seen_db, "%Y-%m-%d %H:%M:%S").timestamp()
                            else:
                                last_seen_ts = time.mktime(last_seen_db.timetuple())
                            last_seen_str = format_time_delta(last_seen_ts, is_online=True)
                        except Exception:
                            last_seen_str = "Active now"
                    else:
                        last_seen_str = "Active now"
                elif offline_since:
                    # Offline: tính từ thời điểm bắt đầu offline (offline_since)
                    last_seen_str = format_time_delta(offline_since, is_online=False)
                elif last_seen_db:
                    # Fallback: nếu không có offline_since, dùng last_seen
                    try:
                        if isinstance(last_seen_db, str):
                            from datetime import datetime
                            last_seen_ts = datetime.strptime(last_seen_db, "%Y-%m-%d %H:%M:%S").timestamp()
                        else:
                            last_seen_ts = time.mktime(last_seen_db.timetuple())
                        last_seen_str = format_time_delta(last_seen_ts, is_online=False)
                    except Exception:
                        last_seen_str = "Never"
                
                # Connection color
                if connection_status == "online":
                    color = "#4caf50"
                elif connection_status == "offline":
                    color = "#f44336"
                else:
                    color = "#9e9e9e"
                
                # Lấy client name từ database
                client_name = db_client.get("name") or ip
                
                client_rows += f"""
                <tr>
                    <td><strong>{client_name}</strong></td>
                    <td>{ip}</td>
                    <td style='color:{color};font-weight:bold'>{connection_status}</td>
                    <td>{last_seen_str}</td>
                </tr>
                """

        # File list
        files = list_server_files()
        file_rows = ""
        if not files:
            file_rows = "<tr><td colspan='4'><i>No files in STORAGE directory.</i></td></tr>"
        else:
            for f in files:
                name = f["name"]
                size = format_size(f["size"])
                mtime_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(f["mtime"]))
                link_view = f"/view?file={quote(name)}"
                link_dl = f"/download?file={quote(name)}"
                file_rows += f"""
                <tr>
                    <td>{name}</td>
                    <td>{size}</td>
                    <td>{mtime_str}</td>
                    <td>
                        <a href='{link_view}'>View</a> | 
                        <a href='{link_dl}'>Download</a>
                    </td>
                </tr>
                """

        username = user.get("username", "Unknown") if user else "Unknown"
        context = {
            "username": username,
            "client_rows": client_rows,
            "file_rows": file_rows,
            "file_port": FILE_PORT
        }
        html = render_template("dashboard.html", context)
        self.send_html(html)

    def do_POST(self):
        global clients  # Khai báo global ở đầu hàm
        parsed = urlparse(self.path)
        path = parsed.path
        length = int(self.headers.get("Content-Length", "0") or "0")
        body = self.rfile.read(length).decode("utf-8")
        params = parse_qs(body)

        if path == "/login":
            username = (params.get("username", [""])[0] or "").strip()
            password = params.get("password", [""])[0]

            if verify_user(username, password):
                token = create_session(username)
                self.send_response(302)
                self.send_header("Location", "/")
                self.send_header("Set-Cookie", f"session={token}; HttpOnly")
                self.end_headers()
            else:
                context = {"error": "Invalid username or password."}
                html = render_template("login.html", context)
                self.send_html(html)
            return

        if path == "/register":
            username = (params.get("username", [""])[0] or "").strip()
            password = params.get("password", [""])[0]

            if not username or not password:
                context = {"error": "Username and password cannot be empty."}
                html = render_template("register.html", context)
                self.send_html(html)
                return

            ok = create_user(username, password)
            if not ok:
                context = {"error": "Username already exists."}
                html = render_template("register.html", context)
                self.send_html(html)
            else:
                self.redirect("/login")
            return

        # ========== CLIENT MANAGEMENT ==========
        if path == "/clients/add":
            ip_address = (params.get("ip_address", [""])[0] or "").strip()
            name = (params.get("name", [""])[0] or "").strip()
            notes = (params.get("notes", [""])[0] or "").strip()
            
            if not ip_address:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b"IP address is required")
                return
            
            # Validate IP format (simple check)
            try:
                parts = ip_address.split(".")
                if len(parts) != 4 or not all(0 <= int(p) <= 255 for p in parts):
                    raise ValueError("Invalid IP")
            except:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b"Invalid IP address format")
                return
            
            success = add_client_manual(ip_address, name if name else None, notes if notes else None)
            if success:
                # Reload clients list
                with clients_lock:
                    global clients
                    clients = load_clients_from_db()
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"OK")
            else:
                self.send_response(409)  # Conflict - IP already exists
                self.end_headers()
                self.wfile.write(b"Client with this IP already exists")
            return

        if path == "/clients/activate":
            ip_address = (params.get("ip_address", [""])[0] or "").strip()
            if not ip_address:
                self.send_response(400)
                self.end_headers()
                return
            
            success = update_client(ip_address, status="active")
            if success:
                with clients_lock:
                    clients = load_clients_from_db()
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"OK")
            else:
                self.send_response(404)
                self.end_headers()
                self.wfile.write(b"Client not found")
            return

        if path == "/clients/deactivate":
            ip_address = (params.get("ip_address", [""])[0] or "").strip()
            if not ip_address:
                self.send_response(400)
                self.end_headers()
                return
            
            success = update_client(ip_address, status="inactive")
            if success:
                with clients_lock:
                    clients = load_clients_from_db()
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"OK")
            else:
                self.send_response(404)
                self.end_headers()
                self.wfile.write(b"Client not found")
            return

        if path == "/clients/approve":
            ip_address = (params.get("ip_address", [""])[0] or "").strip()
            if not ip_address:
                self.send_response(400)
                self.end_headers()
                return
            
            success = update_client(ip_address, status="active")
            if success:
                with clients_lock:
                    clients = load_clients_from_db()
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"OK")
            else:
                self.send_response(404)
                self.end_headers()
                self.wfile.write(b"Client not found")
            return

        if path == "/clients/reject":
            ip_address = (params.get("ip_address", [""])[0] or "").strip()
            if not ip_address:
                self.send_response(400)
                self.end_headers()
                return
            
            # Reject = xóa client khỏi database
            success = delete_client(ip_address)
            if success:
                with clients_lock:
                    clients = load_clients_from_db()
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"OK")
            else:
                self.send_response(404)
                self.end_headers()
                self.wfile.write(b"Client not found")
            return

        if path == "/clients/delete":
            ip_address = (params.get("ip_address", [""])[0] or "").strip()
            if not ip_address:
                self.send_response(400)
                self.end_headers()
                return
            
            success = delete_client(ip_address)
            if success:
                with clients_lock:
                    clients = load_clients_from_db()
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"OK")
            else:
                self.send_response(404)
                self.end_headers()
                self.wfile.write(b"Client not found")
            return

        self.send_response(404)
        self.end_headers()
        self.wfile.write(b"Not found")

def start_web_server():
    server_address = ("0.0.0.0", 8080)
    httpd = HTTPServer(server_address, ClientStatusHandler)
    write_log(f"\033[92m✅ [WEB] Web UI running on http://0.0.0.0:8080\033[0m")
    httpd.serve_forever()

# =========================
# Banner & Display Functions
# =========================
def print_banner():
    """In banner ASCII art khi khởi động server"""
    banner = """
    ╔══════════════════════════════════════════════════════════════╗
    ║                                                              ║
    ║     ██████╗ ██████╗ ██╗         ███████╗██╗   ██╗███╗   ██╗  ║
    ║    ██╔══██╗██╔══██╗██║         ██╔════╝╚██╗ ██╔╝ ████╗  ██║  ║
    ║    ██████╔╝██████╔╝██║         █████╗   ╚████╔╝ ██╔██╗ ██║   ║
    ║    ██╔══██╗██╔══██╗██║         ██╔══╝    ╚██╔╝  ██║╚██╗██║   ║
    ║    ██████╔╝██████╔╝███████╗    ███████╗   ██║   ██║ ╚████║   ║
    ║    ╚═════╝ ╚═════╝ ╚══════╝    ╚══════╝   ╚═╝   ╚═╝  ╚═══╝   ║
    ║                                                              ║
    ║              🖥️  FILE SYNCHRONIZATION SERVER 🖥️             ║
    ║                                                              ║
    ╚══════════════════════════════════════════════════════════════╝
    """
    print("\033[95m" + banner + "\033[0m")  # Magenta color

def print_section(title: str, icon: str = "📋"):
    """In section header với format đẹp"""
    print()
    print("\033[96m" + "=" * 70 + "\033[0m")  # Cyan color
    print(f"\033[96m  {icon} {title}\033[0m")
    print("\033[96m" + "=" * 70 + "\033[0m")

def print_info(label: str, value: str, icon: str = "  "):
    """In thông tin với format đẹp"""
    print(f"\033[93m{icon}\033[0m \033[1m{label:.<25}\033[0m \033[92m{value}\033[0m")

def print_success(message: str):
    """In message thành công"""
    print(f"\033[92m✅ {message}\033[0m")

def print_error(message: str):
    """In message lỗi"""
    print(f"\033[91m❌ {message}\033[0m")

def print_warning(message: str):
    """In message cảnh báo"""
    print(f"\033[93m⚠️  {message}\033[0m")

# =========================
# Main
# =========================
if __name__ == "__main__":
    # Clear screen và in banner
    import sys
    if sys.platform == "win32":
        os.system("cls")
    else:
        os.system("clear")
    
    print_banner()
    
    print_section("🚀 STARTING SERVER SERVICES", "🚀")
    
    # Hiển thị cấu hình
    print_section("⚙️  SERVER CONFIGURATION", "⚙️")
    print_info("📡 Report Port", str(REPORT_PORT), "  ")
    print_info("📥 File Port", str(FILE_PORT), "  ")
    print_info("📁 Storage Directory", STORAGE_DIR, "  ")
    print_info("🌐 Web UI Port", "8080", "  ")
    print_info("📝 Log File", LOG_FILE, "  ")
    
    # Kiểm tra storage directory
    if os.path.exists(STORAGE_DIR):
        print_success(f"Storage directory ready: {STORAGE_DIR}")
    else:
        print_warning(f"Storage directory not found, creating: {STORAGE_DIR}")
        os.makedirs(STORAGE_DIR, exist_ok=True)
        print_success(f"Storage directory created: {STORAGE_DIR}")
    
    # Load clients từ database
    print()
    print_section("👥 LOADING CLIENTS", "👥")
    active_clients = load_clients_from_db()
    if active_clients:
        print_success(f"Loaded {len(active_clients)} active client(s) from database")
        for ip in active_clients:
            print_info("  Client IP", ip, "  ")
    else:
        print_warning("No active clients found. Clients will be auto-detected when they connect.")
    
    # Start threads
    print()
    print_section("🔄 STARTING BACKGROUND SERVICES", "🔄")
    
    web_thread = threading.Thread(target=start_web_server, daemon=True)
    web_thread.start()
    print_success("Web UI server started")
    
    probe_thread = threading.Thread(target=probe_clients_loop, daemon=True)
    probe_thread.start()
    print_success("Client probe service started")
    
    # Cleanup expired sessions định kỳ (mỗi 1 giờ)
    def cleanup_sessions_loop():
        while True:
            time.sleep(3600)  # 1 giờ
            try:
                deleted = cleanup_expired_sessions()
                if deleted > 0:
                    write_log(f"[CLEANUP] Removed {deleted} expired sessions")
            except Exception as e:
                write_log(f"[CLEANUP ERROR] Failed to cleanup sessions: {e}")
    
    cleanup_thread = threading.Thread(target=cleanup_sessions_loop, daemon=True)
    cleanup_thread.start()
    print_success("Session cleanup service started")
    
    print()
    print_section("🎯 SERVER IS RUNNING", "🎯")
    print_success("Server is running successfully!")
    print_info("💡 Web Dashboard", "http://localhost:8080", "  ")
    print_info("💡 Network Access", "http://0.0.0.0:8080", "  ")
    print_warning("Press Ctrl+C to stop the server.")
    print()
    print("\033[96m" + "-" * 70 + "\033[0m")
    print()

    # Start report server (blocking)
    try:
        report_server()
    except KeyboardInterrupt:
        print()
        print()
        print_section("🛑 STOPPING SERVER", "🛑")
        print_warning("Shutting down services...")
        print_success("Server stopped successfully!")
        print_success("Thank you for using PBL4 File Sync Server!")
        print()
        print("\033[96m" + "=" * 70 + "\033[0m")
        print()