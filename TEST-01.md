# [TEST-01] Đặc Tả Định Nghĩa Metrics Và Log Format

* **Dự án:** `ET4010_HK20261_N12_D03`
* **Issue tham chiếu:** `#27` (Phụ thuộc: `#1`)
* **Phụ trách:** Người 4
* **Mục đích:** Chuẩn hóa bộ chỉ số đánh giá hiệu năng mạng/giao thức (Metrics), quy ước điều kiện bão hòa và định dạng xuất dữ liệu nhật ký (Log Format) phục vụ quá trình mô phỏng, kiểm thử và vẽ biểu đồ phân tích.

---

## 1. Định Nghĩa Bộ Chỉ Số Hiệu Năng (Metrics)

Tất cả các chỉ số dưới đây được tính toán trên cửa sổ thời gian quan sát $T_{\text{sim}}$ (hoặc sau khi loại bỏ giai đoạn khởi động *warm-up period*).

### 1.1. Bảng tổng hợp các chỉ số cốt lõi

| Tên chỉ số | Ký hiệu | Đơn vị | Công thức tính toán | Ý nghĩa & Giải thích |
| :--- | :---: | :---: | :--- | :--- |
| **Thông lượng chuẩn hóa** (Throughput) | $S$ | Không thứ nguyên $[0, 1]$ | $$S = \frac{N_{\text{success}} \times T_{\text{frame}}}{T_{\text{sim}}}$$ | Tỷ lệ thời gian kênh truyền được sử dụng để truyền tải dữ liệu có ích thành công trên tổng thời gian mô phỏng. *(Hoặc tính theo bit/s: $S_{\text{bps}} = \frac{\text{Tổng bit hữu ích}}{T_{\text{sim}}}$)* |
| **Tải thử truyền cung cấp** (Attempted Load) | $G_{\text{attempt}}$ | Không thứ nguyên $[0, \infty)$ | $$G_{\text{attempt}} = \frac{N_{\text{attempt}} \times T_{\text{frame}}}{T_{\text{sim}}}$$ | Tổng lưu lượng thực tế đưa lên kênh truyền (bao gồm cả khung truyền lần đầu và các khung truyền lại), chuẩn hóa theo thời gian truyền một khung $T_{\text{frame}}$. |
| **Tỷ lệ va chạm** (Collision Rate) | $P_{\text{coll}}$ | $\%$ hoặc $[0, 1]$ | $$P_{\text{coll}} = \frac{N_{\text{coll}}}{N_{\text{attempt}}} \times 100\%$$ | Xác suất một lần phát khung lên kênh gặp phải đụng độ tín hiệu với nút khác. |
| **Độ trễ trung bình** (Average Delay) | $D_{\text{avg}}$ | $\text{ms}$ | $$D_{\text{avg}} = \frac{1}{N_{\text{success}}} \sum_{i=1}^{N_{\text{success}}} (t_{\text{end}, i} - t_{\text{gen}, i})$$ | Thời gian trung bình tính từ lúc khung dữ liệu được sinh ra tại tầng trên ($t_{\text{gen}}$) đến khi truyền nhận thành công hoàn toàn ($t_{\text{end}}$). **Chỉ tính trên các khung thành công.** |
| **Độ trễ phân vị 95** (P95 Delay) | $D_{\text{P95}}$ | $\text{ms}$ | $$D_{\text{P95}} = \text{Percentile}_{95}(\{d_1, d_2, \dots, d_{N_{\text{success}}}\})$$ | Ngưỡng độ trễ mà $95\%$ số khung truyền thành công có độ trễ nhỏ hơn hoặc bằng giá trị này (phản ánh độ trễ đuôi - *tail latency*). |
| **Số lần truyền lại** (Retransmission Count) | $R_{\text{avg}}$ / $N_{\text{retry}}$ | Lần / khung | $$R_{\text{avg}} = \frac{N_{\text{retry\_total}}}{N_{\text{success}}}$$ | Tổng số lần phải thực hiện truyền lại ($N_{\text{retry\_total}}$) và số lần truyền lại trung bình trên mỗi khung được truyền thành công. |
| **Số khung bỏ** (Dropped Frames) | $N_{\text{drop}}$ | Khung | $$N_{\text{drop}} = N_{\text{drop\_retry}} + N_{\text{drop\_queue}}$$ | Tổng số khung dữ liệu bị hủy bỏ vĩnh viễn do vượt quá giới hạn truyền lại tối đa ($\text{RetryLimit}$) hoặc do tràn bộ đệm hàng đợi ($\text{QueueFull}$). |

### 1.2. Giải thích các biến đếm cơ sở (Counters)
* $T_{\text{sim}}$: Tổng thời gian mô phỏng hữu hiệu ($\text{ms}$).
* $T_{\text{frame}}$: Thời gian truyền một khung dữ liệu chuẩn trên kênh ($\text{ms}$), tính bằng $\frac{\text{FrameSize (bits)}}{\text{BitRate (bps)}}$.
* $N_{\text{gen}}$: Tổng số khung dữ liệu mới được sinh ra.
* $N_{\text{attempt}}$: Tổng số lần các nút thực hiện phát khung lên kênh truyền (lần đầu + truyền lại).
* $N_{\text{coll}}$: Tổng số lần phát khung bị va chạm.
* $N_{\text{success}}$: Tổng số khung truyền thành công (nhận được ACK hợp lệ).

---

## 2. Quy Ước Khi Bão Hòa (Saturation Condition Conventions)

Trạng thái **bão hòa (Saturation)** xảy ra khi tải sinh ra vượt quá khả năng phục vụ của kênh truyền, khiến hàng đợi của các nút mạng luôn có dữ liệu chờ phát. Để đảm bảo kết quả đo lường không bị sai lệch khi khảo sát vùng bão hòa, hệ thống tuân thủ 4 quy ước sau:

1. **Điều kiện kích hoạt/nhận diện bão hòa:**
   * Kịch bản thử nghiệm bão hòa được thiết lập bằng cách đảm bảo **hàng đợi truyền của mọi nút luôn khác rỗng** (tốc độ sinh gói $\lambda$ đủ lớn để ngay sau khi truyền xong hoặc hủy một khung, luôn có sẵn khung tiếp theo chờ trong hàng đợi).
   * Về mặt định lượng, hệ thống được coi là rơi vào vùng bão hòa khi độ sử dụng hàng đợi trung bình $\ge 95\%$ và thông lượng $S$ đạt đỉnh hoặc bắt đầu suy giảm trong khi $G_{\text{attempt}}$ tiếp tục tăng.

2. **Quy ước loại trừ gói tồn đọng cuối phiên (End-of-Simulation Tail):**
   * Khi đồng hồ mô phỏng kết thúc tại $T_{\text{sim}}$, các khung **đang nằm chờ trong hàng đợi** hoặc **đang truyền dở dang** sẽ **KHÔNG** được tính vào $N_{\text{success}}$ và **KHÔNG** bị tính là $N_{\text{drop}}$.
   * Công thức bảo toàn gói tin tại thời điểm dừng:
     $$N_{\text{gen}} = N_{\text{success}} + N_{\text{drop}} + N_{\text{pending}}$$

3. **Quy ước tính độ trễ ($D_{\text{avg}}$, $D_{\text{P95}}$) khi bão hòa:**
   * Các khung bị hủy bỏ ($N_{\text{drop}}$) có độ trễ về mặt lý thuyết là vô cùng ($\infty$), do đó **tuyệt đối không đưa vào tập tính $D_{\text{avg}}$ và $D_{\text{P95}}$** (tránh làm méo biểu đồ hoặc gây lỗi chia cho 0).
   * Khi báo cáo độ trễ ở vùng bão hòa, bắt buộc phải đi kèm chỉ số **Tỷ lệ mất gói** ($P_{\text{loss}} = \frac{N_{\text{drop}}}{N_{\text{gen}}} \times 100\%$) để phản ánh đúng chất lượng dịch vụ.

4. **Thời gian làm nóng hệ thống (Warm-up Period):**
   * Khi chạy kịch bản bão hòa, bỏ qua dữ liệu trong $10\%$ thời gian mô phỏng đầu tiên ($T_{\text{warmup}} = 0.1 \times T_{\text{sim}}$) để hệ thống đạt trạng thái ổn định (*steady-state*) trước khi ghi nhận các bộ đếm metrics.

---

## 3. Định Nghĩa Log Format (Cấu Trúc Tệp Nhật Ký)

Hệ thống xuất dữ liệu ra 3 định dạng tệp đồng bộ theo quy tắc đặt tên: `<scenario_id>_<num_nodes>n_<timestamp>.<log|csv|json>`.

### 3.1. Event Trace Log (`*.log`) — Nhật ký sự kiện chi tiết
Dùng để truy vết hành vi từng nút, kiểm tra logic va chạm và backoff. Mỗi dòng tuân theo định dạng chuẩn:
```text
[<time_ms>] [<LEVEL>] [<node_id>] [<EVENT>] frame=<frame_id> | <key=value> | <note>
```

* **Các giá trị `<EVENT>` chuẩn:** `GEN` (sinh khung), `TX_START` (bắt đầu phát), `COLLISION` (va chạm), `BACKOFF` (lùi ngẫu nhiên), `TX_OK` (truyền thành công), `DROP` (hủy khung).
* **Ví dụ mẫu:**
```text
[00010.250] [INFO ] [N01] [GEN      ] frame=F0012 | size=1024B | q_len=3
[00010.260] [DEBUG] [N01] [TX_START ] frame=F0012 | attempt=1 | g_state=SATURATED
[00010.310] [WARN ] [N01] [COLLISION] frame=F0012 | attempt=1 | peer=N04
[00010.315] [DEBUG] [N01] [BACKOFF  ] frame=F0012 | retry=1 | cw=4 | slots=2
[00011.840] [INFO ] [N01] [TX_OK    ] frame=F0012 | retry=1 | delay=1.590ms
[00015.400] [ERROR] [N02] [DROP     ] frame=F0015 | reason=MAX_RETRY | retry=7
```

### 3.2. Per-Frame Detail Log (`*.csv`) — Nhật ký vòng đời từng khung
Dùng để tính toán phân vị độ trễ ($D_{\text{P95}}$) và vẽ đồ thị phân bố (CDF/Boxplot). Dòng đầu tiên là header bắt buộc:

| Cột | Kiểu dữ liệu | Mô tả |
| :--- | :--- | :--- |
| `frame_id` | String | Mã định danh duy nhất của khung (VD: `F0001`). |
| `node_id` | String | Nút nguồn phát khung (VD: `N01`). |
| `t_gen` | Float | Thời điểm sinh khung ($\text{ms}$). |
| `t_end` | Float | Thời điểm kết thúc truyền thành công hoặc thời điểm bị hủy ($\text{ms}$). |
| `retry_count` | Integer | Số lần truyền lại của khung này ($0$ nếu thành công ngay lần đầu). |
| `status` | String | Trạng thái cuối: `SUCCESS`, `DROP_RETRY`, hoặc `DROP_QUEUE`. |
| `delay_ms` | Float | Độ trễ $t_{\text{end}} - t_{\text{gen}}$ ($\text{ms}$). Ghi `NaN` nếu `status != SUCCESS`. |

* **Ví dụ mẫu:**
```csv
frame_id,node_id,t_gen,t_end,retry_count,status,delay_ms
F0012,N01,10.250,11.840,1,SUCCESS,1.590
F0013,N03,10.400,10.920,0,SUCCESS,0.520
F0015,N02,11.100,15.400,7,DROP_RETRY,NaN
```

### 3.3. Summary Metrics Log (`*.json`) — Nhật ký tổng hợp kịch bản
Lưu trữ toàn bộ tham số đầu vào và các chỉ số đã định nghĩa tại Mục 1 để tự động hóa việc vẽ biểu đồ đường cong hiệu năng ($S$ theo $G_{\text{attempt}}$, $D$ theo tải).

```json
{
  "scenario": {
    "id": "SCEN_SATURATION_10N",
    "num_nodes": 10,
    "is_saturated": true,
    "t_sim_ms": 10000.0,
    "t_warmup_ms": 1000.0,
    "max_retries": 7
  },
  "counters": {
    "n_gen": 12500,
    "n_attempt": 18420,
    "n_coll": 6120,
    "n_success": 9850,
    "n_retry_total": 5920,
    "n_drop": 2610,
    "n_pending": 40
  },
  "metrics": {
    "S": 0.788,
    "G_attempt": 1.473,
    "collision_rate_pct": 33.22,
    "avg_delay_ms": 12.45,
    "p95_delay_ms": 38.90,
    "avg_retries": 0.601,
    "dropped_frames": 2610
  }
}
```