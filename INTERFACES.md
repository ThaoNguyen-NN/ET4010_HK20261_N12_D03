# INTERFACES.md – Máy trạng thái và API nút CSMA/CD

**Người phụ trách:** Người 3 – Hà Minh Thành (20214088)  
**Issue:** [CD-01] Thiết kế máy trạng thái và API nút

---

## 1. Sơ đồ máy trạng thái

Các trạng thái chính của nút CSMA/CD:

```
                    ┌─────────────┐
                    │    IDLE     │
                    └──────┬──────┘
                           │ Có khung cần gửi
                           ▼
                    ┌─────────────┐
              ┌─────│   SENSE     │◄────┐
              │     └──────┬──────┘     │
              │ Kênh bận   │ Kênh rảnh  │
              │            ▼            │
              │     ┌─────────────┐     │
              │     │  WAIT_IFG   │     │
              │     └──────┬──────┘     │
              │            │ Hết IFG    │
              │            ▼            │
              │     ┌─────────────┐     │
              │     │     TX      │     │
              │     └──────┬──────┘     │
              │            │            │
              │   Va chạm  │ Thành công │
              │            ▼            │
              │     ┌─────────────┐     │
              └────►│    JAM      │     │
                    └──────┬──────┘     │
                           │            │
                           ▼            │
                    ┌─────────────┐     │
                    │   BACKOFF   │─────┘
                    └─────────────┘
```

---

## 2. Mô tả chi tiết các trạng thái

### 2.1. IDLE (Rảnh)
- **Mô tả:** Nút không có khung nào cần gửi.
- **Sự kiện vào:** Khởi tạo hoặc vừa gửi xong một khung thành công.
- **Sự kiện ra:** Có khung mới được sinh ra.
- **Chuyển sang:** SENSE

### 2.2. SENSE (Nghe kênh)
- **Mô tả:** Nút đang kiểm tra xem kênh có đang bận không.
- **Sự kiện vào:** Có khung cần gửi (từ IDLE hoặc sau BACKOFF).
- **Sự kiện ra:** 
  - Kênh rảnh → chuyển sang WAIT_IFG
  - Kênh bận → tiếp tục nghe hoặc chờ
- **Chuyển sang:** WAIT_IFG (nếu rảnh) hoặc giữ SENSE (nếu bận)

### 2.3. WAIT_IFG (Chờ Interframe Gap)
- **Mô tả:** Kênh đã rảnh, nút chờ đủ thời gian IFG trước khi được phép truyền.
- **Sự kiện vào:** Phát hiện kênh rảnh.
- **Sự kiện ra:** Hết thời gian IFG.
- **Chuyển sang:** TX

### 2.4. TX (Đang truyền)
- **Mô tả:** Nút đang phát khung dữ liệu lên kênh.
- **Sự kiện vào:** Hết IFG.
- **Sự kiện ra:**
  - Truyền thành công (không va chạm) → IDLE
  - Phát hiện va chạm → JAM
- **Chuyển sang:** IDLE hoặc JAM

### 2.5. JAM (Phát tín hiệu jam)
- **Mô tả:** Nút phát tín hiệu jam để báo cho các nút khác biết có va chạm.
- **Sự kiện vào:** Phát hiện va chạm trong lúc TX.
- **Sự kiện ra:** Kết thúc phát jam.
- **Chuyển sang:** BACKOFF

### 2.6. BACKOFF (Chờ backoff)
- **Mô tả:** Nút chọn số slot ngẫu nhiên theo Binary Exponential Backoff và chờ hết thời gian đó.
- **Sự kiện vào:** Vừa kết thúc JAM.
- **Sự kiện ra:** Hết thời gian backoff.
- **Chuyển sang:** SENSE (thử lại)

---

## 3. Điều kiện chuyển trạng thái tóm tắt

| Từ trạng thái | Điều kiện | Sang trạng thái |
|---------------|-----------|-----------------|
| IDLE | Có khung cần gửi | SENSE |
| SENSE | Kênh rảnh | WAIT_IFG |
| SENSE | Kênh bận | SENSE (tiếp tục) |
| WAIT_IFG | Hết thời gian IFG | TX |
| TX | Truyền thành công | IDLE |
| TX | Phát hiện va chạm | JAM |
| JAM | Kết thúc jam | BACKOFF |
| BACKOFF | Hết thời gian backoff | SENSE |

---

## 4. API đề xuất của nút

```python
class Node:
    def __init__(self, node_id, config)
    def generate_frame(self)          # Sinh khung mới
    def sense_channel(self)           # Kiểm tra kênh
    def start_transmission(self)      # Bắt đầu truyền
    def detect_collision(self)        # Phát hiện va chạm
    def send_jam(self)                # Phát jam
    def start_backoff(self)           # Bắt đầu chờ backoff
    def on_event(self, event)         # Xử lý sự kiện từ kênh/simulator
```

---

## 5. Ghi chú
- Các trạng thái trên là bản thiết kế tối thiểu theo yêu cầu CD-01.
- Chi tiết thời gian (IFG, jam, slot time) lấy từ `docs/PARAMS.md`.
- Thuật toán backoff dùng Binary Exponential Backoff với giới hạn m (baseline m = 10).

**Người thực hiện:** Hà Minh Thành – 20214088
