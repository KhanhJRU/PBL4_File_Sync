# 🗄️ MySQL Database Setup Guide

## 📋 Hướng dẫn thiết lập MySQL cho PBL4 File Sync System

---

## ✅ **BƯỚC 1: CÀI ĐẶT XAMPP**

1. **Download XAMPP:**
   - Truy cập: https://www.apachefriends.org/
   - Download phiên bản phù hợp với Windows của bạn

2. **Cài đặt XAMPP:**
   - Chạy installer
   - Chọn components: **Apache** và **MySQL**
   - Cài đặt vào thư mục mặc định (thường là `C:\xampp`)

3. **Start MySQL:**
   - Mở **XAMPP Control Panel**
   - Click **Start** cho MySQL
   - ✅ MySQL đang chạy khi thấy màu xanh

---

## ✅ **BƯỚC 2: TẠO DATABASE**

### **Cách 1: Dùng phpMyAdmin (Dễ nhất)** ⭐

1. **Mở phpMyAdmin:**
   ```
   http://localhost/phpmyadmin
   ```

2. **Chọn tab "SQL":**
   - Click tab **SQL** ở trên cùng

3. **Chạy SQL script:**
   - Mở file `database_setup.sql` trong Notepad
   - Copy **TOÀN BỘ** nội dung
   - Paste vào ô SQL trong phpMyAdmin
   - Click nút **Go** (hoặc nhấn Ctrl+Enter)

4. **Kiểm tra kết quả:**
   - Phải thấy message: "3 queries executed successfully"
   - Bên trái sẽ thấy database **filesync** với 3 tables:
     - ✅ `users`
     - ✅ `history`
     - ✅ `files`

---

### **Cách 2: Dùng MySQL Command Line**

1. **Mở MySQL Command Line:**
   ```
   Start → XAMPP → MySQL → MySQL
   ```

2. **Chạy script:**
   ```sql
   source E:\University_DUT\HK5\PBL4\DEMO3\database_setup.sql
   ```

   Hoặc copy-paste từng lệnh trong file SQL.

---

## ✅ **BƯỚC 3: CẤU HÌNH DATABASE USER (TÙY CHỌN)**

### **Option A: Dùng root user (Đơn giản, cho test)**

**Sửa file `db.py`:**
```python
DB_CONFIG = {
    "host": "localhost",
    "user": "root",              # ← Đổi thành root
    "password": "",               # ← Để trống (hoặc password root của bạn)
    "database": "filesync",
    "charset": "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor,
}
```

---

### **Option B: Tạo user riêng (An toàn hơn, khuyến nghị)**

1. **Trong phpMyAdmin, chạy SQL:**
   ```sql
   CREATE USER IF NOT EXISTS 'filesync'@'localhost' IDENTIFIED BY 'FileSync@12345';
   GRANT ALL PRIVILEGES ON filesync.* TO 'filesync'@'localhost';
   FLUSH PRIVILEGES;
   ```

2. **File `db.py` đã đúng:**
   ```python
   DB_CONFIG = {
       "host": "localhost",
       "user": "filesync",        # ← Đã đúng
       "password": "FileSync@12345",  # ← Đã đúng
       ...
   }
   ```

---

## ✅ **BƯỚC 4: CÀI ĐẶT PYTHON LIBRARY**

### **Cài PyMySQL:**

```bash
pip install pymysql
```

**Hoặc nếu dùng Python 3:**
```bash
pip3 install pymysql
```

---

## ✅ **BƯỚC 5: KIỂM TRA KẾT NỐI**

### **Test connection:**

Tạo file `test_db.py`:

```python
from db import get_conn

try:
    with get_conn() as conn:
        print("✅ Kết nối MySQL thành công!")
        with conn.cursor() as cur:
            cur.execute("SELECT DATABASE()")
            result = cur.fetchone()
            print(f"📊 Database hiện tại: {result}")
except Exception as e:
    print(f"❌ Lỗi kết nối: {e}")
```

**Chạy:**
```bash
python test_db.py
```

**Phải thấy:**
```
✅ Kết nối MySQL thành công!
📊 Database hiện tại: {'DATABASE()': 'filesync'}
```

---

## ✅ **BƯỚC 6: CHẠY SERVER**

```bash
python server2.py
```

**Phải thấy:**
```
[SERVER] Loaded clients from client.json: [...]
[WEB] Web UI running on http://0.0.0.0:8080
[SERVER] Listening for reports on port 4001
```

**Không có lỗi MySQL → Thành công!** ✅

---

## 🔧 **TROUBLESHOOTING**

### **Lỗi: "Access denied for user"**

**Nguyên nhân:** Username/password sai

**Giải pháp:**
1. Check username/password trong `db.py`
2. Nếu dùng root, đảm bảo password đúng (hoặc để trống nếu chưa set)
3. Test lại với `test_db.py`

---

### **Lỗi: "Unknown database 'filesync'"**

**Nguyên nhân:** Database chưa được tạo

**Giải pháp:**
1. Chạy lại `database_setup.sql` trong phpMyAdmin
2. Verify: `SHOW DATABASES;` phải thấy `filesync`

---

### **Lỗi: "Table 'users' doesn't exist"**

**Nguyên nhân:** Tables chưa được tạo

**Giải pháp:**
1. Chạy lại phần CREATE TABLE trong `database_setup.sql`
2. Verify: `SHOW TABLES;` phải thấy 3 tables

---

### **Lỗi: "No module named 'pymysql'"**

**Nguyên nhân:** Chưa cài PyMySQL

**Giải pháp:**
```bash
pip install pymysql
```

---

## 📊 **VERIFY DATABASE STRUCTURE**

### **Trong phpMyAdmin:**

1. **Chọn database `filesync`**
2. **Check tables:**

   **Table `users`:**
   ```
   Columns:
   - id (INT, AUTO_INCREMENT, PRIMARY KEY)
   - username (VARCHAR(100), UNIQUE)
   - password_hash (VARCHAR(64))
   - created_at (TIMESTAMP)
   ```

   **Table `history`:**
   ```
   Columns:
   - id (INT, AUTO_INCREMENT, PRIMARY KEY)
   - path (VARCHAR(500))
   - client_ip (VARCHAR(45))
   - event (VARCHAR(50))
   - size (BIGINT)
   - username (VARCHAR(100), NULL)
   - created_at (TIMESTAMP)
   ```

   **Table `files`:**
   ```
   Columns:
   - path (VARCHAR(500), PRIMARY KEY)
   - latest_size (BIGINT)
   - latest_mtime (TIMESTAMP)
   ```

---

## 🎯 **QUICK CHECKLIST**

- [ ] XAMPP đã cài và MySQL đang chạy
- [ ] Database `filesync` đã tạo
- [ ] 3 tables (`users`, `history`, `files`) đã tạo
- [ ] User MySQL đã config (root hoặc filesync)
- [ ] File `db.py` đã sửa đúng username/password
- [ ] PyMySQL đã cài: `pip install pymysql`
- [ ] Test connection thành công
- [ ] Server chạy không lỗi

---

## 🚀 **READY TO GO!**

Sau khi hoàn tất các bước trên, server sẽ:
- ✅ Lưu users vào MySQL thay vì JSON
- ✅ Lưu history vào MySQL thay vì JSONL
- ✅ Lưu file metadata vào MySQL
- ✅ Hiển thị statistics từ database
- ✅ Tất cả logic giữ nguyên, chỉ đổi storage backend

---

**Developed for PBL4 Project - Network & Operating Systems**



