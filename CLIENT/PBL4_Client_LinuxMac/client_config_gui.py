import socket
import json
import os
import time
import threading
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import subprocess
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

# ===============================
# FILE CẤU HÌNH
# ===============================
CONFIG_FILE = "client_config.json"

# ===============================
# CẤU HÌNH MẶC ĐỊNH
# ===============================
DEFAULT_CONFIG = {
    "server_ip": "192.168.180.1",
    "server_port": 4001,
    "file_recv_port": 4002,
    "path_to_watch": "",
    "client_name": "",
    "quiet_seconds": 2.0,  # Tăng từ 1.0 lên 2.0 giây để giảm spam event
    "flush_interval": 0.5
}

# Biến toàn cục lưu cấu hình
config = {}

# ===============================
# QUẢN LÝ CẤU HÌNH
# ===============================
def load_config():
    """Load cấu hình từ file JSON"""
    global config
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                config = json.load(f)
                print("[CONFIG] Loaded configuration from", CONFIG_FILE)
                return True
        except Exception as e:
            print(f"[CONFIG] Error loading config: {e}")
            config = DEFAULT_CONFIG.copy()
            return False
    else:
        print("[CONFIG] Config file not found, will create new one")
        config = DEFAULT_CONFIG.copy()
        return False

def save_config():
    """Lưu cấu hình vào file JSON"""
    try:
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=4, ensure_ascii=False)
        print("[CONFIG] Configuration saved to", CONFIG_FILE)
        return True
    except Exception as e:
        print(f"[CONFIG] Error saving config: {e}")
        return False

def validate_ip(ip):
    """Kiểm tra IP hợp lệ"""
    try:
        parts = ip.split('.')
        if len(parts) != 4:
            return False
        for part in parts:
            num = int(part)
            if num < 0 or num > 255:
                return False
        return True
    except:
        return False

def validate_port(port):
    """Kiểm tra port hợp lệ"""
    try:
        p = int(port)
        return 1 <= p <= 65535
    except:
        return False

def validate_path(path):
    """Kiểm tra đường dẫn hợp lệ"""
    if not path or path.strip() == "":
        return False
    return True

# ===============================
# GUI CẤU HÌNH
# ===============================
class ConfigGUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("PBL4 - Client Configuration")
        self.root.geometry("720x800")
        self.root.resizable(True, True)
        self.root.minsize(650, 750)
        
        # Màu gradient giống web - dark elegant theme
        self.bg_color = "#0f0c29"
        self.accent_color = "#667eea"
        self.card_bg = "#1a1a2e"
        self.text_color = "#e0e0e0"
        self.label_color = "#b0b0b0"
        
        # Set background
        self.root.configure(bg=self.bg_color)
        
        # Biến lưu trữ
        self.server_ip_var = tk.StringVar(value=config.get("server_ip", "192.168.180.1"))
        self.server_port_var = tk.StringVar(value=str(config.get("server_port", 4001)))
        self.file_port_var = tk.StringVar(value=str(config.get("file_recv_port", 4002)))
        self.path_var = tk.StringVar(value=config.get("path_to_watch", ""))
        self.client_name_var = tk.StringVar(value=config.get("client_name", ""))
        
        self.setup_ui()
        self.center_window()
        
    def setup_ui(self):
        """Thiết lập giao diện hiện đại với scrollbar"""
        # Container chính với padding
        main_container = tk.Frame(self.root, bg=self.bg_color)
        main_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # Canvas và Scrollbar cho scrollable content
        canvas = tk.Canvas(main_container, bg=self.bg_color, highlightthickness=0)
        scrollbar = tk.Scrollbar(main_container, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg=self.bg_color)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Glass card effect - frame chứa nội dung
        card_frame = tk.Frame(
            scrollable_frame,
            bg=self.card_bg,
            relief=tk.FLAT,
            bd=0
        )
        card_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Header với gradient
        header_frame = tk.Frame(card_frame, bg=self.accent_color, height=80)
        header_frame.pack(fill=tk.X)
        header_frame.pack_propagate(False)
        
        title = tk.Label(
            header_frame,
            text="⚙️ Client Configuration",
            font=("Arial", 20, "bold"),
            bg=self.accent_color,
            fg="white"
        )
        title.pack(expand=True, pady=20)
        
        # Main content với padding và scrollable
        content_frame = tk.Frame(card_frame, bg=self.card_bg, padx=40, pady=30)
        content_frame.pack(fill=tk.BOTH, expand=True)
        
        # Configure grid weights for responsive layout
        content_frame.columnconfigure(0, weight=1)
        
        # Client Name
        tk.Label(
            content_frame,
            text="👤 Client Name (Your Name)",
            font=("Arial", 10, "bold"),
            bg=self.card_bg,
            fg=self.text_color
        ).grid(row=0, column=0, sticky=tk.W, pady=(0, 8))
        
        client_name_entry = tk.Entry(
            content_frame,
            textvariable=self.client_name_var,
            font=("Arial", 11),
            relief=tk.FLAT,
            bd=0,
            bg="#2a2a3e",
            fg=self.text_color,
            insertbackground=self.text_color,
            highlightthickness=1,
            highlightbackground="#3a3a4e",
            highlightcolor=self.accent_color
        )
        client_name_entry.grid(row=1, column=0, sticky=tk.EW, pady=(0, 20), ipady=8, ipadx=10)
        
        # Server IP
        tk.Label(
            content_frame,
            text="🖥️ Server IP Address",
            font=("Arial", 10, "bold"),
            bg=self.card_bg,
            fg=self.text_color
        ).grid(row=2, column=0, sticky=tk.W, pady=(0, 8))
        
        server_ip_entry = tk.Entry(
            content_frame,
            textvariable=self.server_ip_var,
            font=("Arial", 11),
            relief=tk.FLAT,
            bd=0,
            bg="#2a2a3e",
            fg=self.text_color,
            insertbackground=self.text_color,
            highlightthickness=1,
            highlightbackground="#3a3a4e",
            highlightcolor=self.accent_color
        )
        server_ip_entry.grid(row=3, column=0, sticky=tk.EW, pady=(0, 20), ipady=8, ipadx=10)
        
        # Ports frame (side by side)
        ports_frame = tk.Frame(content_frame, bg=self.card_bg)
        ports_frame.grid(row=4, column=0, sticky=tk.EW, pady=(0, 20))
        ports_frame.columnconfigure(0, weight=1)
        ports_frame.columnconfigure(1, weight=1)
        
        # Server Port
        port1_frame = tk.Frame(ports_frame, bg=self.card_bg)
        port1_frame.grid(row=0, column=0, sticky=tk.EW, padx=(0, 10))
        tk.Label(
            port1_frame,
            text="🔌 Server Port",
            font=("Arial", 10, "bold"),
            bg=self.card_bg,
            fg=self.text_color
        ).pack(anchor=tk.W, pady=(0, 8))
        
        server_port_entry = tk.Entry(
            port1_frame,
            textvariable=self.server_port_var,
            font=("Arial", 11),
            relief=tk.FLAT,
            bd=0,
            bg="#2a2a3e",
            fg=self.text_color,
            insertbackground=self.text_color,
            highlightthickness=1,
            highlightbackground="#3a3a4e",
            highlightcolor=self.accent_color
        )
        server_port_entry.pack(fill=tk.X, ipady=8, ipadx=10)
        
        # File Receive Port
        port2_frame = tk.Frame(ports_frame, bg=self.card_bg)
        port2_frame.grid(row=0, column=1, sticky=tk.EW, padx=(10, 0))
        tk.Label(
            port2_frame,
            text="📥 File Receive Port",
            font=("Arial", 10, "bold"),
            bg=self.card_bg,
            fg=self.text_color
        ).pack(anchor=tk.W, pady=(0, 8))
        
        file_port_entry = tk.Entry(
            port2_frame,
            textvariable=self.file_port_var,
            font=("Arial", 11),
            relief=tk.FLAT,
            bd=0,
            bg="#2a2a3e",
            fg=self.text_color,
            insertbackground=self.text_color,
            highlightthickness=1,
            highlightbackground="#3a3a4e",
            highlightcolor=self.accent_color
        )
        file_port_entry.pack(fill=tk.X, ipady=8, ipadx=10)
        
        # Sync Folder Path
        tk.Label(
            content_frame,
            text="📁 Sync Folder Path",
            font=("Arial", 10, "bold"),
            bg=self.card_bg,
            fg=self.text_color
        ).grid(row=5, column=0, sticky=tk.W, pady=(0, 8))
        
        path_frame = tk.Frame(content_frame, bg=self.card_bg)
        path_frame.grid(row=6, column=0, sticky=tk.EW, pady=(0, 30))
        path_frame.columnconfigure(0, weight=1)
        
        path_entry = tk.Entry(
            path_frame,
            textvariable=self.path_var,
            font=("Arial", 11),
            relief=tk.FLAT,
            bd=0,
            bg="#2a2a3e",
            fg=self.text_color,
            insertbackground=self.text_color,
            highlightthickness=1,
            highlightbackground="#3a3a4e",
            highlightcolor=self.accent_color
        )
        path_entry.grid(row=0, column=0, sticky=tk.EW, ipady=8, ipadx=10, padx=(0, 10))
        
        browse_btn = tk.Button(
            path_frame,
            text="📂 Browse",
            command=self.browse_folder,
            bg=self.accent_color,
            fg="white",
            font=("Arial", 10, "bold"),
            relief=tk.FLAT,
            bd=0,
            padx=20,
            pady=8,
            cursor="hand2",
            activebackground="#5568d3",
            activeforeground="white"
        )
        browse_btn.grid(row=0, column=1, sticky=tk.EW)
        
        # Buttons frame - centered
        btn_frame = tk.Frame(content_frame, bg=self.card_bg)
        btn_frame.grid(row=7, column=0, pady=(20, 0))
        
        # Test Connection button
        test_btn = tk.Button(
            btn_frame,
            text="🔍 Test Connection",
            command=self.test_connection,
            bg="#2196F3",
            fg="white",
            font=("Arial", 10, "bold"),
            relief=tk.FLAT,
            bd=0,
            padx=20,
            pady=10,
            cursor="hand2",
            activebackground="#1976D2",
            activeforeground="white"
        )
        test_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        # Save & Start button
        save_btn = tk.Button(
            btn_frame,
            text="💾 Save & Start",
            command=self.save_and_start,
            bg="#4caf50",
            fg="white",
            font=("Arial", 10, "bold"),
            relief=tk.FLAT,
            bd=0,
            padx=25,
            pady=10,
            cursor="hand2",
            activebackground="#388E3C",
            activeforeground="white"
        )
        save_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        # Cancel button
        cancel_btn = tk.Button(
            btn_frame,
            text="❌ Cancel",
            command=self.cancel,
            bg="#f44336",
            fg="white",
            font=("Arial", 10, "bold"),
            relief=tk.FLAT,
            bd=0,
            padx=25,
            pady=10,
            cursor="hand2",
            activebackground="#d32f2f",
            activeforeground="white"
        )
        cancel_btn.pack(side=tk.LEFT)
        
        # Pack canvas and scrollbar
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Bind mousewheel to canvas (Linux uses Button-4/5, Mac uses different events)
        def _on_mousewheel(event):
            if event.num == 4:
                canvas.yview_scroll(-1, "units")
            elif event.num == 5:
                canvas.yview_scroll(1, "units")
            else:
                canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        canvas.bind_all("<Button-4>", _on_mousewheel)
        canvas.bind_all("<Button-5>", _on_mousewheel)
        canvas.bind_all("<MouseWheel>", _on_mousewheel)
        
    def cancel(self):
        """Hủy và thoát"""
        result = messagebox.askyesno(
            "Cancel Configuration",
            "Are you sure you want to cancel?\nThe application will exit.",
            icon='warning'
        )
        if result:
            print("[CONFIG] User cancelled configuration. Exiting...")
            self.root.quit()
            exit(0)
    
    def browse_folder(self):
        """Mở dialog chọn thư mục"""
        folder = filedialog.askdirectory(
            title="Select Sync Folder",
            mustexist=False
        )
        if folder:
            self.path_var.set(folder)
    
    def test_connection(self):
        """Test kết nối đến server"""
        server_ip = self.server_ip_var.get().strip()
        
        if not validate_ip(server_ip):
            messagebox.showerror(
                "Invalid IP",
                "❌ Please enter a valid IP address!\n\nExample: 192.168.1.100",
                icon='error'
            )
            return
        
        try:
            server_port = int(self.server_port_var.get())
        except:
            messagebox.showerror(
                "Invalid Port",
                "❌ Please enter a valid port number!\n\nPort must be between 1-65535",
                icon='error'
            )
            return
        
        # Create loading window
        loading = tk.Toplevel(self.root)
        loading.title("Testing Connection")
        loading.geometry("300x100")
        loading.resizable(False, False)
        loading.configure(bg=self.accent_color)
        
        label = tk.Label(
            loading,
            text=f"🔍 Testing connection to\n{server_ip}:{server_port}...",
            font=("Poppins", 11),
            bg=self.accent_color,
            fg="white"
        )
        label.pack(expand=True)
        
        loading.transient(self.root)
        loading.grab_set()
        loading.update()
        
        # Test connection
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(3)
            s.connect((server_ip, server_port))
            s.close()
            loading.destroy()
            messagebox.showinfo(
                "Connection Successful",
                f"✅ Connection successful!\n\n"
                f"Server: {server_ip}:{server_port}\n"
                f"Status: Online and reachable",
                icon='info'
            )
        except Exception as e:
            loading.destroy()
            messagebox.showerror(
                "Connection Failed",
                f"❌ Cannot connect to server!\n\n"
                f"Error: {str(e)}\n\n"
                f"Please check:\n"
                f"• Server IP address is correct\n"
                f"• Server is running\n"
                f"• Firewall allows ports {server_port}\n"
                f"• Network connection",
                icon='error'
            )
    
    def save_and_start(self):
        """Lưu cấu hình và bắt đầu"""
        # Validate inputs
        server_ip = self.server_ip_var.get().strip()
        if not validate_ip(server_ip):
            messagebox.showerror(
                "Invalid IP",
                "❌ Please enter a valid IP address!\n\nExample: 192.168.1.100",
                icon='error'
            )
            return
        
        try:
            server_port = int(self.server_port_var.get())
            if not validate_port(server_port):
                raise ValueError()
        except:
            messagebox.showerror(
                "Invalid Port",
                "❌ Server port must be between 1 and 65535!\n\nDefault: 4001",
                icon='error'
            )
            return
        
        try:
            file_port = int(self.file_port_var.get())
            if not validate_port(file_port):
                raise ValueError()
        except:
            messagebox.showerror(
                "Invalid Port",
                "❌ File receive port must be between 1 and 65535!\n\nDefault: 4002",
                icon='error'
            )
            return
        
        path = self.path_var.get().strip()
        if not validate_path(path):
            messagebox.showerror(
                "Invalid Path",
                "❌ Please select a sync folder!\n\nClick 'Browse' button to choose a folder.",
                icon='error'
            )
            return
        
        # Tạo thư mục nếu chưa tồn tại
        if not os.path.exists(path):
            result = messagebox.askyesno(
                "Create Folder",
                f"📁 Folder does not exist:\n{path}\n\nDo you want to create it?",
                icon='question'
            )
            if result:
                try:
                    os.makedirs(path, exist_ok=True)
                    messagebox.showinfo(
                        "Folder Created",
                        f"✅ Successfully created sync folder:\n\n{path}",
                        icon='info'
                    )
                except Exception as e:
                    messagebox.showerror(
                        "Error",
                        f"❌ Cannot create folder!\n\nError: {str(e)}",
                        icon='error'
                    )
                    return
            else:
                return
        
        # Lưu cấu hình
        client_name = self.client_name_var.get().strip()
        config["server_ip"] = server_ip
        config["server_port"] = server_port
        config["file_recv_port"] = file_port
        config["path_to_watch"] = path
        config["client_name"] = client_name if client_name else ""
        
        if save_config():
            messagebox.showinfo(
                "Configuration Saved",
                "✅ Configuration saved successfully!\n\n"
                "🚀 Client will start now...\n\n"
                f"Server: {server_ip}:{server_port}\n"
                f"Sync Folder: {path}",
                icon='info'
            )
            self.root.quit()
        else:
            messagebox.showerror(
                "Save Failed",
                "❌ Failed to save configuration!\n\nPlease check file permissions.",
                icon='error'
            )
    
    def center_window(self):
        """Căn giữa cửa sổ trên màn hình"""
        self.root.update_idletasks()  # Cập nhật kích thước cửa sổ
        
        # Lấy kích thước cửa sổ
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        
        # Lấy kích thước màn hình
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        
        # Tính toán vị trí để căn giữa
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2
        
        # Đặt vị trí cửa sổ
        self.root.geometry(f"{width}x{height}+{x}+{y}")
    
    def run(self):
        """Chạy GUI"""
        self.root.mainloop()
        self.root.destroy()

# ===============================
# HỖ TRỢ IP CLIENT
# ===============================
def get_client_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "0.0.0.0"

CLIENT_IP = ""

# ===============================
# CÁC BIẾN TOÀN CỤC
# ===============================
ignore_files = set()
ignore_lock = threading.Lock()
# Lưu mtime của file khi nhận từ server (để tránh gửi lại file không thay đổi)
file_received_mtime = {}  # {fullpath: mtime}
file_received_lock = threading.Lock()

pending_changes = {}
pending_lock = threading.Lock()

TEMP_SUFFIXES = [".swp", ".swx", ".tmp", "~"]
TEMP_PREFIXES = [".goutputstream", ".~lock"]

def is_temp_file(path: str) -> bool:
    name = os.path.basename(path)
    for suf in TEMP_SUFFIXES:
        if name.endswith(suf):
            return True
    for pre in TEMP_PREFIXES:
        if name.startswith(pre):
            return True
    return False

def wait_file_stable(path, timeout=60, interval=0.2, stable_time=1.0):
    """Chờ file giữ nguyên kích thước trong stable_time giây."""
    start = time.time()
    last_size = -1
    last_change = time.time()

    while True:
        try:
            size = os.path.getsize(path)
        except FileNotFoundError:
            return False

        now = time.time()
        if size != last_size:
            last_size = size
            last_change = now
            last_size = size

        if now - last_change >= stable_time:
            return True

        if now - start > timeout:
            print("[WAIT_STABLE TIMEOUT]", path)
            return False

        time.sleep(interval)

def is_ignored(fullpath):
    with ignore_lock:
        return fullpath in ignore_files

def add_ignore_temp(fullpath):
    """Đánh dấu file vừa được server ghi xuống, để watchdog không gửi ngược lại."""
    with ignore_lock:
        ignore_files.add(fullpath)

def remove_ignore(fullpath):
    with ignore_lock:
        ignore_files.discard(fullpath)

def schedule_flush(fullpath):
    """Lên lịch flush file (anti-spam)."""
    with pending_lock:
        pending_changes[fullpath] = time.time()

def unschedule_flush(fullpath):
    with pending_lock:
        pending_changes.pop(fullpath, None)

def send_report_to_server(event: str, filename: str, filesize: int, data_file: bytes = b""):
    """Gửi báo cáo đến server."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(5.0)
        s.connect((config["server_ip"], config["server_port"]))

        metadata = {
            "event": event,
            "filename": filename,
            "filesize": filesize,
            "ip": CLIENT_IP
        }
        s.sendall(json.dumps(metadata).encode())

        if event == "modified":
            resp = s.recv(1024).decode().strip()
            if resp == "OK":
                s.sendall(data_file)
                print(f"[SENT] {event} => {filename}")
            else:
                print(f"[ERROR] Server not ready: {resp}")
        elif event == "deleted":
            print(f"[SENT] {event} => {filename}")

        s.close()
    except Exception as e:
        print(f"[ERROR] Cannot send to server: {e}")

class MyHandler(FileSystemEventHandler):
    def on_created(self, event):
        if event.is_directory:
            return
        fullpath = event.src_path
        if is_temp_file(fullpath) or is_ignored(fullpath):
            return
        schedule_flush(fullpath)

    def on_modified(self, event):
        if event.is_directory:
            return
        fullpath = event.src_path
        if is_temp_file(fullpath) or is_ignored(fullpath):
            return
        
        # Kiểm tra xem file có thực sự thay đổi không (so với lần nhận từ server)
        try:
            current_mtime = os.path.getmtime(fullpath)
            with file_received_lock:
                received_mtime = file_received_mtime.get(fullpath)
                if received_mtime is not None:
                    # Nếu mtime không thay đổi (hoặc chỉ thay đổi rất ít < 0.1s), có thể là do server gửi lại
                    # Chỉ gửi nếu mtime thay đổi đáng kể (> 0.5s)
                    if abs(current_mtime - received_mtime) < 0.5:
                        print(f"[SKIP] File {fullpath} not actually changed (mtime diff: {abs(current_mtime - received_mtime):.3f}s)")
                        return
                    # Xóa mtime đã lưu vì file đã thay đổi thực sự
                    file_received_mtime.pop(fullpath, None)
        except:
            pass
        
        schedule_flush(fullpath)

    def on_moved(self, event):
        """Handle file rename/move events"""
        if event.is_directory:
            return
        
        src_path = event.src_path
        dest_path = event.dest_path
        
        # Chỉ xử lý nếu destination không phải temp file và không bị ignore
        if is_temp_file(dest_path) or is_ignored(dest_path):
            return
        
        # Kiểm tra destination có trong watch folder không
        try:
            dest_relpath = os.path.relpath(dest_path, config["path_to_watch"])
            if dest_relpath.startswith(".."):
                return  # Destination outside watch folder
            dest_relpath = dest_relpath.replace("\\", "/")
        except:
            return
        
        # Kiểm tra source có trong watch folder không
        try:
            src_relpath = os.path.relpath(src_path, config["path_to_watch"])
            src_in_watch = not src_relpath.startswith("..")
            if src_in_watch:
                src_relpath = src_relpath.replace("\\", "/")
        except:
            src_in_watch = False
        
        # Nếu cả source và destination đều trong watch folder → Đây là RENAME
        if src_in_watch and not is_temp_file(src_path) and not is_ignored(src_path):
            # RENAME: Gửi event "renamed" với old_filename và new_filename
            print(f"[RENAME] {src_path} → {dest_path}")
            # Gửi event "renamed" với metadata chứa old_filename
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.settimeout(5.0)
                s.connect((config["server_ip"], config["server_port"]))
                
                metadata = {
                    "event": "renamed",
                    "filename": dest_relpath,  # File mới
                    "old_filename": src_relpath,  # File cũ
                    "filesize": os.path.getsize(dest_path) if os.path.exists(dest_path) else 0,
                    "ip": CLIENT_IP
                }
                s.sendall(json.dumps(metadata).encode())
                
                # Gửi nội dung file mới
                resp = s.recv(1024).decode().strip()
                if resp == "OK":
                    with open(dest_path, "rb") as f:
                        data_file = f.read()
                    s.sendall(data_file)
                    print(f"[SENT] renamed => {src_relpath} → {dest_relpath}")
                s.close()
            except Exception as e:
                print(f"[ERROR] Cannot send rename to server: {e}")
        else:
            # MOVE từ ngoài vào (ví dụ: temp_file → real_file từ editor)
            # Chỉ sync file mới
            schedule_flush(dest_path)
            print(f"[MOVED] {dest_path} - will sync")

    def on_deleted(self, event):
        if event.is_directory:
            return
        fullpath = event.src_path
        if is_temp_file(fullpath) or is_ignored(fullpath):
            return

        relpath = os.path.relpath(fullpath, config["path_to_watch"])
        relpath = relpath.replace("\\", "/")
        send_report_to_server("deleted", relpath, 0)

def flush_pending():
    """Thread định kỳ flush các file pending sau QUIET_SECONDS."""
    while True:
        time.sleep(config["flush_interval"])
        now = time.time()
        to_flush = []

        with pending_lock:
            for fpath, last_t in list(pending_changes.items()):
                if now - last_t >= config["quiet_seconds"]:
                    to_flush.append(fpath)

        for fpath in to_flush:
            unschedule_flush(fpath)
            if not os.path.exists(fpath):
                continue
            if not wait_file_stable(fpath, stable_time=config["quiet_seconds"]):
                continue

            # QUAN TRỌNG: Kiểm tra xem file có phải là file vừa nhận từ server không
            # Nếu mtime không thay đổi so với lúc nhận, có nghĩa là file không thay đổi thực sự
            try:
                current_mtime = os.path.getmtime(fpath)
                with file_received_lock:
                    received_mtime = file_received_mtime.get(fpath)
                    if received_mtime is not None:
                        # Nếu mtime không thay đổi đáng kể (> 1 giây), bỏ qua
                        # (1 giây để tránh sai số do timing)
                        if abs(current_mtime - received_mtime) < 1.0:
                            print(f"[FLUSH SKIP] File {fpath} not actually changed (mtime diff: {abs(current_mtime - received_mtime):.3f}s)")
                            # Xóa khỏi received_mtime sau 10 giây để cho phép thay đổi sau này
                            threading.Timer(10.0, lambda: file_received_mtime.pop(fpath, None)).start()
                            continue
                        # File đã thay đổi thực sự, xóa mtime đã lưu
                        file_received_mtime.pop(fpath, None)
            except Exception as e:
                print(f"[FLUSH CHECK ERROR] {fpath}: {e}")

            try:
                with open(fpath, "rb") as f:
                    data = f.read()
                relpath = os.path.relpath(fpath, config["path_to_watch"])
                relpath = relpath.replace("\\", "/")
                send_report_to_server("modified", relpath, len(data), data)
            except Exception as e:
                print(f"[FLUSH ERROR] {fpath}: {e}")

def file_receiver():
    """Lắng nghe server push file."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("0.0.0.0", config["file_recv_port"]))
    s.listen(5)
    print(f"[FILE_RECEIVER] Listening on port {config['file_recv_port']}")

    while True:
        conn, addr = s.accept()
        threading.Thread(target=handle_incoming_file, args=(conn, addr), daemon=True).start()

def handle_incoming_file(conn: socket.socket, addr):
    try:
        metadata_raw = conn.recv(4096).decode().strip()
        if not metadata_raw:
            return
        data = json.loads(metadata_raw)
        event = data.get("event")
        filename = data.get("filename", "")
        filesize = data.get("filesize", 0)

        fullpath = os.path.join(config["path_to_watch"], filename)
        add_ignore_temp(fullpath)

        if event == "modified":
            conn.sendall(b"READY")
            file_data = recv_exact(conn, filesize)
            folder = os.path.dirname(fullpath)
            if folder and not os.path.exists(folder):
                os.makedirs(folder, exist_ok=True)
            with open(fullpath, "wb") as f:
                f.write(file_data)
            
            # Lưu mtime của file vừa nhận (để tránh gửi lại nếu không thay đổi)
            try:
                mtime = os.path.getmtime(fullpath)
                with file_received_lock:
                    file_received_mtime[fullpath] = mtime
            except:
                pass
            
            print(f"[RECV] {event} => {filename}")
        elif event == "deleted":
            if os.path.exists(fullpath):
                os.remove(fullpath)
                print(f"[RECV] {event} => {filename}")

        # Tăng ignore time lên 5 giây để tránh vòng lặp đồng bộ
        threading.Timer(5.0, remove_ignore, args=(fullpath,)).start()
    except Exception as e:
        print(f"[FILE_RECEIVER ERROR] {e}")
    finally:
        conn.close()

def recv_exact(conn: socket.socket, size: int) -> bytes:
    data = b""
    while len(data) < size:
        chunk = conn.recv(min(4096, size - len(data)))
        if not chunk:
            break
        data += chunk
    return data

def send_hello():
    """Gửi hello đến server khi khởi động."""
    try:
        files = []
        for root, dirs, filenames in os.walk(config["path_to_watch"]):
            for name in filenames:
                rel = os.path.relpath(os.path.join(root, name), config["path_to_watch"])
                rel = rel.replace("\\", "/")
                if not is_temp_file(rel):
                    files.append(rel)

        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(5.0)
        s.connect((config["server_ip"], config["server_port"]))

        metadata = {
            "event": "hello",
            "ip": CLIENT_IP,
            "name": config.get("client_name", ""),
            "files": files
        }
        s.sendall(json.dumps(metadata).encode())
        print(f"[HELLO] Sent initial sync with {len(files)} files")
        s.close()
    except Exception as e:
        print(f"[HELLO ERROR] {e}")

# ===============================
# MAIN
# ===============================
if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("  🚀 PBL4 - FILE SYNCHRONIZATION CLIENT")
    print("=" * 60)
    print()
    
    # Load hoặc tạo cấu hình
    load_config()
    
    # Luôn mở GUI để người dùng có thể thay đổi cấu hình
    print("⚙️  Opening configuration GUI...")
    print()
    gui = ConfigGUI()
    gui.run()
    
    # Reload config sau khi GUI đóng
    if not load_config() or not config.get("path_to_watch"):
        print("\n❌ Configuration not completed. Exiting...")
        exit(1)
    
    print()
    print("=" * 60)
    print("  📋 CONFIGURATION")
    print("=" * 60)
    if config.get("client_name"):
        print(f"  👤 Client Name:       {config['client_name']}")
    print(f"  🖥️  Server IP:        {config['server_ip']}")
    print(f"  🔌 Server Port:      {config['server_port']}")
    print(f"  📥 File Recv Port:   {config['file_recv_port']}")
    print(f"  📁 Sync Folder:      {config['path_to_watch']}")
    print("=" * 60)
    print()
    
    # Validate path
    if not os.path.exists(config["path_to_watch"]):
        print(f"⚠️  Sync folder does not exist: {config['path_to_watch']}")
        print("📂 Creating folder...")
        try:
            os.makedirs(config["path_to_watch"], exist_ok=True)
            print("✅ Folder created successfully!")
        except Exception as e:
            print(f"❌ Cannot create folder: {e}")
            exit(1)
    
    # Lấy IP client
    CLIENT_IP = get_client_ip()
    print(f"🌐 Client IP Address: {CLIENT_IP}")
    print()
    
    # Start threads
    print("=" * 60)
    print("  🚀 STARTING CLIENT SERVICES")
    print("=" * 60)
    
    # File receiver thread
    receiver_thread = threading.Thread(target=file_receiver, daemon=True)
    receiver_thread.start()
    print("✅ File receiver started")
    
    # Flush thread
    flush_thread = threading.Thread(target=flush_pending, daemon=True)
    flush_thread.start()
    print("✅ File monitor started")
    
    # Send hello
    print("📡 Connecting to server...")
    send_hello()
    
    # Watchdog observer
    observer = Observer()
    observer.schedule(MyHandler(), config["path_to_watch"], recursive=True)
    observer.start()
    print("✅ Folder watcher started")
    
    print()
    print("=" * 60)
    print(f"  👀 WATCHING: {config['path_to_watch']}")
    print("=" * 60)
    print()
    print("✅ Client is running successfully!")
    print("💡 Any changes in the sync folder will be automatically synchronized.")
    print("⚠️  Press Ctrl+C to stop the client.")
    print()
    print("-" * 60)
    print()
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n\n" + "=" * 60)
        print("  🛑 STOPPING CLIENT")
        print("=" * 60)
        print("⏳ Shutting down services...")
        observer.stop()
        observer.join()
        print("✅ Client stopped successfully!")
        print("👋 Thank you for using PBL4 File Sync!")
        print("=" * 60)
        print()

