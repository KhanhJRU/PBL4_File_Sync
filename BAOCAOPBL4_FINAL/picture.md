# 📊 PICTURE.MD - CODE MERMAID CHO BÁO CÁO PBL4

## 🔧 Hướng dẫn sử dụng

### Cách 1: Mermaid Live Editor (Khuyến nghị)
1. Truy cập: **https://mermaid.live/**
2. Copy code Mermaid bên dưới
3. Paste vào editor bên trái
4. Chỉnh sửa nếu cần
5. Click **"Actions"** → chọn **PNG** hoặc **SVG**
6. Download và chèn vào Word

### Cách 2: Draw.io
1. Truy cập: **https://app.diagrams.net/**
2. Tạo diagram mới
3. Menu: **Insert** → **Advanced** → **Mermaid**
4. Paste code và OK

---

# 📋 DANH SÁCH HÌNH ẢNH

## CHƯƠNG 1: CƠ SỞ LÝ THUYẾT

---

### HÌNH 1.1: Mô hình Client-Server

**Mô tả:** Server ở trung tâm, 4 Client xung quanh (tỷ lệ cân đối).

```mermaid
graph TB
    subgraph LAN["Mạng LAN"]
        direction TB
        subgraph Row1[" "]
            Client1["CLIENT 1<br/>Windows"]
            Client2["CLIENT 2<br/>Linux"]
        end
        
        Server["SERVER<br/>(Điều phối)"]
        
        subgraph Row2[" "]
            Client3["CLIENT 3<br/>macOS"]
            Client4["CLIENT 4<br/>Windows"]
        end
    end
    
    Client1 <-->|"TCP"| Server
    Client2 <-->|"TCP"| Server
    Server <-->|"TCP"| Client3
    Server <-->|"TCP"| Client4
    
    style Server fill:#E8E8E8,stroke:#000,stroke-width:3px,color:#000
    style Client1 fill:#F5F5F5,stroke:#000,stroke-width:2px,color:#000
    style Client2 fill:#F5F5F5,stroke:#000,stroke-width:2px,color:#000
    style Client3 fill:#F5F5F5,stroke:#000,stroke-width:2px,color:#000
    style Client4 fill:#F5F5F5,stroke:#000,stroke-width:2px,color:#000
    style Row1 fill:none,stroke:none
    style Row2 fill:none,stroke:none
```

---

### HÌNH 1.2: Kiến trúc TCP/IP và Socket

**Mô tả:** 4 tầng TCP/IP với Socket API (tỷ lệ cân đối 2 cột).

```mermaid
graph TB
    subgraph Left["Ứng dụng"]
        App["Application<br/>Layer"]
        Socket["SOCKET<br/>API"]
    end
    
    subgraph Right["Giao thức"]
        Transport["Transport<br/>TCP/UDP"]
        Internet["Internet<br/>IP"]
        Network["Network<br/>Ethernet"]
    end
    
    App --> Socket
    Socket --> Transport
    Transport --> Internet
    Internet --> Network
    
    style Socket fill:#E8E8E8,stroke:#000,stroke-width:3px,color:#000
    style Transport fill:#F0F0F0,stroke:#000,stroke-width:2px,color:#000
    style Internet fill:#F5F5F5,stroke:#000,stroke-width:2px,color:#000
    style Network fill:#FAFAFA,stroke:#000,stroke-width:2px,color:#000
```

---

### HÌNH 1.3: Cơ chế hoạt động của Watchdog

**Mô tả:** File System → Observer → Events → Handler (tỷ lệ cân đối).

```mermaid
graph TB
    subgraph Input["Đầu vào"]
        FS["File System<br/>📁 files"]
    end
    
    subgraph Process["Xử lý"]
        Observer["WATCHDOG<br/>Observer"]
        Events["Events:<br/>created/modified<br/>deleted/moved"]
        Handler["Event<br/>Handler"]
    end
    
    subgraph Output["Đầu ra"]
        Action["Gửi đến<br/>Server"]
    end
    
    FS --> Observer
    Observer --> Events
    Events --> Handler
    Handler --> Action
    
    style Observer fill:#E8E8E8,stroke:#000,stroke-width:3px,color:#000
    style Handler fill:#F0F0F0,stroke:#000,stroke-width:2px,color:#000
    style Events fill:#F5F5F5,stroke:#000,stroke-width:2px,color:#000
    style Action fill:#FAFAFA,stroke:#000,stroke-width:2px,color:#000
```

---

### (Bổ sung) HÌNH 1.4: Cơ chế Threading (Đa luồng)

**LƯU Ý:** Hình này KHÔNG có trong báo cáo chính, chỉ là hình bổ sung (nếu cần).

**Mô tả:** Main Thread tạo nhiều Worker Thread (tỷ lệ cân đối).

```mermaid
graph TB
    Main["MAIN THREAD"]
    
    subgraph Workers["Worker Threads"]
        direction LR
        T1["Thread 1"]
        T2["Thread 2"]
        T3["Thread 3"]
        T4["Thread 4"]
    end
    
    Result["Kết quả"]
    
    Main --> T1
    Main --> T2
    Main --> T3
    Main --> T4
    T1 --> Result
    T2 --> Result
    T3 --> Result
    
    style Main fill:#E8E8E8,stroke:#000,stroke-width:3px,color:#000
    style T1 fill:#F5F5F5,stroke:#000,stroke-width:2px,color:#000
    style T2 fill:#F5F5F5,stroke:#000,stroke-width:2px,color:#000
    style T3 fill:#F5F5F5,stroke:#000,stroke-width:2px,color:#000
    style T4 fill:#F0F0F0,stroke:#000,stroke-width:2px,color:#000
```

---

## CHƯƠNG 2: PHÂN TÍCH VÀ THIẾT KẾ

---

### HÌNH 2.1: So sánh các phương pháp chia sẻ file

**Mô tả:** Bảng so sánh USB, Email, SMB, Cloud, và Hệ thống đề xuất.

**LƯU Ý:** Hình này là BẢNG, nên vẽ bằng Draw.io hoặc tạo table trực tiếp trong Word:

| Phương pháp | Tự động | Tốc độ | Internet | Chi phí | Bảo mật |
|-------------|---------|--------|----------|---------|---------|
| USB | ❌ | Trung bình | ❌ | Thấp | Cao |
| Email | ❌ | Chậm | ✅ | Thấp | Trung bình |
| SMB Share | ❌ | Nhanh | ❌ | Thấp | Cao |
| Google Drive | ✅ | Phụ thuộc | ✅ | Cao | Trung bình |
| Dropbox | ✅ | Phụ thuộc | ✅ | Cao | Trung bình |
| **Hệ thống đề xuất** | ✅ | Rất nhanh | ❌ | Miễn phí | Cao |

---

### HÌNH 2.2: Sơ đồ tổng thể hệ thống

**Mô tả:** Kiến trúc tổng quan (tỷ lệ cân đối hình chữ nhật).

```mermaid
graph TB
    subgraph Clients["CLIENT"]
        direction LR
        C1["Windows"]
        C2["Linux"]
        C3["macOS"]
    end
    
    subgraph Server["SERVER"]
        direction LR
        Main["server2.py"]
        DB["db.py"]
        MySQL[("MySQL")]
        Web["Web UI"]
        Storage["STORAGE"]
    end
    
    Admin["Admin"]
    
    C1 <-->|"4001"| Main
    C2 <-->|"4001"| Main
    C3 <-->|"4001"| Main
    
    Main --> DB --> MySQL
    Main --> Web
    Main --> Storage
    Admin -->|"8080"| Web
    
    style Main fill:#E8E8E8,stroke:#000,stroke-width:3px,color:#000
    style MySQL fill:#F0F0F0,stroke:#000,stroke-width:2px,color:#000
    style Web fill:#F5F5F5,stroke:#000,stroke-width:2px,color:#000
    style Storage fill:#FAFAFA,stroke:#000,stroke-width:2px,color:#000
```

---

### HÌNH 2.3: Sơ đồ luồng đồng bộ file

**Mô tả:** Flowchart đồng bộ file (tỷ lệ cân đối hình chữ nhật).

```mermaid
flowchart TB
    subgraph ClientSide["PHÍA CLIENT"]
        Start(["File thay đổi"])
        Detect["Watchdog"]
        Valid{{"Hợp lệ?"}}
        Send["Gửi Server"]
    end
    
    subgraph ServerSide["PHÍA SERVER"]
        Receive["Nhận file"]
        Save["Lưu STORAGE"]
        LogDB["Ghi Database"]
        Broadcast["Broadcast"]
    end
    
    subgraph Sync["ĐỒNG BỘ"]
        ClientB["Client B"]
        ClientC["Client C"]
        Done(["Hoàn tất"])
    end
    
    Start --> Detect --> Valid
    Valid -->|Có| Send
    Send --> Receive
    Receive --> Save --> LogDB --> Broadcast
    Broadcast --> ClientB --> Done
    Broadcast --> ClientC --> Done
    
    style Start fill:#E8E8E8,stroke:#000,stroke-width:3px,color:#000
    style Receive fill:#D0D0D0,stroke:#000,stroke-width:3px,color:#000
    style Broadcast fill:#F0F0F0,stroke:#000,stroke-width:2px,color:#000
    style Done fill:#F5F5F5,stroke:#000,stroke-width:2px,color:#000
```

---

### HÌNH 2.4: Sơ đồ ERD Database (5 bảng)

**Mô tả:** Entity Relationship Diagram với 5 bảng (tỷ lệ cân đối).

**LƯU Ý:** ERD tự động layout. Có 2 phiên bản: đầy đủ và rút gọn.

**PHIÊN BẢN RÚT GỌN (Khuyến nghị cho Word):**

```mermaid
erDiagram
    USERS ||--o{ SESSIONS : "has"
    CLIENTS ||--o{ HISTORY : "has"
    
    USERS {
        int id PK
        varchar username
    }
    SESSIONS {
        varchar token PK
        varchar username FK
    }
    CLIENTS {
        varchar ip PK
        varchar name
    }
    HISTORY {
        int id PK
        varchar path
        varchar client_ip FK
    }
    FILES {
        varchar path PK
        bigint size
    }
```

**PHIÊN BẢN ĐẦY ĐỦ (Nếu cần chi tiết):**

```mermaid
erDiagram
    USERS {
        int id PK
        varchar username UK
        varchar password_hash
    }
    SESSIONS {
        varchar token PK
        varchar username FK
        datetime expires_at
    }
    CLIENTS {
        varchar ip_address PK
        varchar name
        enum status
    }
    HISTORY {
        int id PK
        varchar path
        varchar client_ip FK
        varchar event
    }
    FILES {
        varchar path PK
        bigint latest_size
    }
    
    USERS ||--o{ SESSIONS : "has many"
    CLIENTS ||--o{ HISTORY : "has many"
```

**Chú thích:**
- PK = Primary Key (Khóa chính)
- FK = Foreign Key (Khóa ngoại)  
- `||--o{` = Quan hệ 1-nhiều

---

### HÌNH 2.5: Cấu trúc thư mục dự án

**Mô tả:** Tree structure của project (tỷ lệ cân đối, chia 2 cột).

```mermaid
graph TB
    subgraph Left["SERVER"]
        Root["DEMO3/"]
        Root --> Server["server2.py"]
        Root --> DB["db.py"]
        Root --> Templates["templates/"]
        Root --> Static["static/"]
        Root --> Storage["STORAGE/"]
    end
    
    subgraph Right["CLIENT"]
        Win["Windows/"]
        Win --> W1["client_gui.py"]
        Win --> W2["requirements.txt"]
        
        Linux["LinuxMac/"]
        Linux --> L1["client_gui.py"]
        Linux --> L2["requirements.txt"]
    end
    
    style Root fill:#E8E8E8,stroke:#000,stroke-width:3px,color:#000
    style Server fill:#F0F0F0,stroke:#000,stroke-width:2px,color:#000
    style DB fill:#F5F5F5,stroke:#000,stroke-width:2px,color:#000
    style Win fill:#F3F3F3,stroke:#000,stroke-width:2px,color:#000
    style Linux fill:#F3F3F3,stroke:#000,stroke-width:2px,color:#000
```

---

### (Bổ sung) HÌNH 2.6: Sequence Diagram - Quá trình đồng bộ

**LƯU Ý:** Hình này KHÔNG có trong báo cáo chính, chỉ là hình bổ sung (nếu cần).

**Mô tả:** Thứ tự tương tác giữa Client A, Server, Database, Client B.

```mermaid
sequenceDiagram
    participant CA as Client A
    participant S as Server
    participant DB as Database
    participant CB as Client B
    
    Note over CA: File thay đổi
    CA->>CA: Watchdog phát hiện
    CA->>CA: Chờ 2s (debounce)
    
    CA->>S: Gửi metadata + file
    S->>S: Lưu file vào STORAGE
    S->>DB: INSERT history
    S->>DB: UPDATE files
    DB-->>S: OK
    S-->>CA: ACK thành công
    
    S->>CB: Broadcast sự kiện
    CB->>S: REQUEST file
    S-->>CB: Gửi file
    CB->>CB: Lưu file cục bộ
    
    Note over CB: Đồng bộ hoàn tất
```

---

### (Bổ sung) HÌNH 2.7: Sơ đồ xử lý chống loop

**LƯU Ý:** Hình này KHÔNG có trong báo cáo chính, chỉ là hình bổ sung (nếu cần).

**Mô tả:** Cơ chế ngăn chặn vòng lặp đồng bộ (tỷ lệ cân đối).

```mermaid
flowchart TB
    subgraph Receive["NHẬN FILE"]
        R1["Client nhận"]
        R2["Lưu mtime"]
        R3["Ghi file"]
    end
    
    subgraph Check["KIỂM TRA"]
        Watchdog["Watchdog"]
        Compare{{"So mtime"}}
    end
    
    subgraph Result["KẾT QUẢ"]
        Skip["BỎ QUA"]
        Send["Gửi lại"]
    end
    
    R1 --> R2 --> R3
    R3 --> Watchdog --> Compare
    Compare -->|"Giống"| Skip
    Compare -->|"Khác"| Send
    
    style Watchdog fill:#E8E8E8,stroke:#000,stroke-width:2px,color:#000
    style Compare fill:#F0F0F0,stroke:#000,stroke-width:2px,color:#000
    style Skip fill:#F5F5F5,stroke:#000,stroke-width:2px,color:#000
    style Send fill:#D0D0D0,stroke:#000,stroke-width:2px,color:#000
```

---

### (Bổ sung) HÌNH 2.8: Connection Pool

**LƯU Ý:** Hình này KHÔNG có trong báo cáo chính, chỉ là hình bổ sung (nếu cần).

**Mô tả:** Cơ chế tái sử dụng kết nối database (tỷ lệ cân đối).

```mermaid
graph TB
    subgraph Requests["REQUESTS"]
        direction LR
        R1["Req 1"]
        R2["Req 2"]
        R3["Req 3"]
    end
    
    subgraph Pool["CONNECTION POOL"]
        direction LR
        C1["Conn 1"]
        C2["Conn 2"]
        C3["Conn 3"]
    end
    
    MySQL[("MySQL")]
    
    R1 --> C1
    R2 --> C2
    R3 --> C3
    
    C1 --> MySQL
    C2 --> MySQL
    C3 --> MySQL
    
    style Pool fill:#F8F8F8,stroke:#000,stroke-width:2px,color:#000
    style MySQL fill:#E8E8E8,stroke:#000,stroke-width:3px,color:#000
```

---

## CHƯƠNG 3: KẾT QUẢ (Screenshots)

**Lưu ý:** Các hình dưới đây cần chụp màn hình thực tế:

| Hình | Mô tả | Cách chụp |
|------|-------|-----------|
| 3.1 | Trang đăng nhập | Mở http://localhost:8080/login |
| 3.2 | Trang đăng ký | Mở http://localhost:8080/register |
| 3.3 | Dashboard | Mở http://localhost:8080/dashboard |
| 3.4 | Quản lý Clients | Mở http://localhost:8080/clients |
| 3.5 | Lịch sử đồng bộ | Mở http://localhost:8080/history |
| 3.6 | Quản lý Files | Mở http://localhost:8080/files |
| 3.7 | GUI Client Windows | Chạy client_config_gui.py |
| 3.8 | GUI Client Linux | Chạy trên Linux |
| 3.9 | Kết quả đồng bộ | So sánh folder trên các client |
| 3.10 | Log Server | Screenshot console server |

---

## CHƯƠNG 4: KIỂM THỬ

---

### (Bổ sung) HÌNH 4.1: Sơ đồ kiểm thử tổng quát

**LƯU Ý:** Hình này KHÔNG có trong báo cáo chính, chỉ là hình bổ sung (nếu cần).

```mermaid
graph LR
    subgraph Test["Các loại kiểm thử"]
        direction LR
        Unit["Unit Test"]
        Integ["Integration"]
        System["System"]
        Stress["Stress"]
    end
    
    Unit --> Integ --> System --> Stress
    
    style Unit fill:#F5F5F5,stroke:#000,stroke-width:2px,color:#000
    style Integ fill:#E8E8E8,stroke:#000,stroke-width:2px,color:#000
    style System fill:#F0F0F0,stroke:#000,stroke-width:2px,color:#000
    style Stress fill:#D0D0D0,stroke:#000,stroke-width:2px,color:#000
```

---

## ✅ CHECKLIST HÌNH ẢNH

### ⭐ Hình chính (CÓ trong báo cáo):

**Chương 1: Cơ sở lý thuyết**
- [ ] Hình 1.1: Mô hình Client-Server (Mermaid)
- [ ] Hình 1.2: Kiến trúc TCP/IP và Socket (Mermaid)
- [ ] Hình 1.3: Cơ chế Watchdog (Mermaid)

**Chương 2: Phân tích thiết kế**
- [ ] Hình 2.1: So sánh các phương pháp chia sẻ file (Bảng trong Word)
- [ ] Hình 2.2: Sơ đồ tổng thể hệ thống (Mermaid)
- [ ] Hình 2.3: Sơ đồ luồng đồng bộ file (Mermaid)
- [ ] Hình 2.4: ERD Database (5 bảng) (Mermaid)
- [ ] Hình 2.5: Cấu trúc thư mục dự án (Mermaid)

**Chương 3: Kết quả**
- [ ] Hình 3.1: Giao diện Login (Screenshot)
- [ ] Hình 3.2: Giao diện Register (Screenshot)
- [ ] Hình 3.3: Giao diện Dashboard (Screenshot)
- [ ] Hình 3.4: Giao diện Clients (Screenshot)
- [ ] Hình 3.5: Giao diện History (Screenshot)
- [ ] Hình 3.6: Giao diện View File (Screenshot)
- [ ] Hình 3.7: GUI Client Windows (Screenshot)
- [ ] Hình 3.8: GUI Client Linux (Screenshot)
- [ ] Hình 3.9: Kết quả đồng bộ file (Screenshot)
- [ ] Hình 3.10: Log Server (Screenshot)

**TỔNG: 18 hình chính**

---

### 📎 Hình bổ sung (KHÔNG CÓ trong báo cáo - tùy chọn):

- [ ] (Bổ sung) Hình 1.4: Cơ chế Threading
- [ ] (Bổ sung) Hình 2.6: Sequence Diagram
- [ ] (Bổ sung) Hình 2.7: Xử lý chống loop
- [ ] (Bổ sung) Hình 2.8: Connection Pool
- [ ] (Bổ sung) Hình 4.1: Sơ đồ kiểm thử

---

## 🎯 MẸO XUẤT ẢNH ĐẸP

1. **Trên mermaid.live:**
   - Theme: `default`
   - Background: **White** (đã set)
   - Export: PNG với scale 2x hoặc 3x

2. **Kích thước khuyến nghị:**
   - Sơ đồ nhỏ: 800x600 px
   - Sơ đồ lớn: 1200x800 px
   - ERD: 1000x700 px

3. **Lưu ý khi chèn vào Word:**
   - Chọn "In Line with Text" để dễ di chuyển
   - Thêm caption phía dưới ảnh
   - Căn giữa ảnh trong trang

---

**Chúc bạn vẽ sơ đồ thành công! 🎨**

**⚠️ Đã cập nhật theme TRẮNG ĐEN cho phù hợp với Word!**
