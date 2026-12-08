# Nghiên Cứu Đơn Giá Amazon DynamoDB (`us-east-1`) & Khung Công Thức FinOps

- **Đề tài:** Serverless URL Shortener Service (Đợt 2 – HK1 2026–2027)
- **Người phụ trách:** Nguyễn Đặng Cao Tường – MSSV: `24110375` *(Nhiệm vụ T1.8 – Chuẩn bị nền tảng cho báo cáo FinOps Tuần 4)*
- **Region áp dụng:** `us-east-1` (US East – N. Virginia)
- **Table Class:** DynamoDB Standard
- **Đối chiếu giá lần cuối:** 08/12/2026 với các ví dụ tính giá trên trang chính thức [On-Demand](https://aws.amazon.com/dynamodb/pricing/on-demand/) và [Provisioned](https://aws.amazon.com/dynamodb/pricing/provisioned/) (`$0.625`/1M WRU, `$0.125`/1M RRU, `$0.00065`/WCU-giờ, `$0.00013`/RCU-giờ, `$0.25`/GB-tháng). Trước khi nộp báo cáo Tuần 4 cần mở lại 2 trang này và chụp ảnh bảng giá hiện hành làm minh chứng.

---

## 1. Bảng Đơn Giá Chính Thức Amazon DynamoDB Tại `us-east-1`

> **Lưu ý cập nhật giá AWS:** Từ cuối năm 2024, AWS đã giảm **50%** đơn giá chế độ **On-Demand (Pay-per-Request)** cho DynamoDB Standard tại `us-east-1` (từ mức cũ `$1.25 / 1M WRU` và `$0.25 / 1M RRU` xuống còn `$0.625 / 1M WRU` và `$0.125 / 1M RRU`). Báo cáo FinOps Tuần 4 sẽ áp dụng trực tiếp bảng giá hiện hành dưới đây.

| Hạng mục chi phí | Chế độ On-Demand (`PAY_PER_REQUEST`) | Chế độ Provisioned (`PROVISIONED`) | Ghi chú kỹ thuật & Đơn vị tính |
| :--- | :--- | :--- | :--- |
| **Ghi dữ liệu (Write)** | **`$0.625`** / 1.000.000 WRU | **`$0.00065`** / WCU-giờ (`~$0.4745` / WCU / tháng 730 giờ) | 1 WRU / 1 WCU = 1 thao tác ghi bản ghi $\le 1\text{ KB}$ (1 WCU = 1 ghi/giây liên tục). |
| **Đọc dữ liệu (Read)** | **`$0.125`** / 1.000.000 RRU | **`$0.00013`** / RCU-giờ (`~$0.0949` / RCU / tháng 730 giờ) | 1 RRU / 1 RCU = 1 lần đọc Strongly Consistent hoặc **2 lần đọc Eventually Consistent** cho bản ghi $\le 4\text{ KB}$. |
| **Lưu trữ (Storage)** | **`$0.25`** / GB-tháng | **`$0.25`** / GB-tháng | Tính theo tổng dung lượng bản ghi + metadata (~100 bytes/item). Free Tier có 25 GB đầu miễn phí *(tài khoản Learner Lab tính theo credit thực tế)*. |
| **Xóa tự động bằng TTL** | **`$0.00`** (Miễn phí) | **`$0.00`** (Miễn phí) | Tiến trình nền DynamoDB TTL xóa bản ghi hết hạn không tiêu thụ WRU/WCU. |
| **Đọc DynamoDB Streams từ Lambda** | **`$0.00`** (Miễn phí) | **`$0.00`** (Miễn phí) | AWS miễn phí Streams Read Request khi đọc qua AWS Lambda Event Source Mapping (`ArchiveExpiredLink`). Chỉ tính 1 WRU khi Lambda ghi bản ghi Tombstone `EXPIRED`. |

---

## 2. Ánh Xạ Lưu Lượng URL Shortener Sang Đơn Vị Tiêu Thụ DynamoDB

Đây là điểm phân tích kỹ thuật quan trọng nhất của bài toán URL Shortener: **Mặc dù người dùng gọi phương thức HTTP `GET /{short_id}` (mang ngữ nghĩa "đọc" ở tầng REST API), nhưng ở tầng DynamoDB đây lại là thao tác GHI (`UpdateItem`)** vì hệ thống phải tăng nguyên tử bộ đếm `clicks = clicks + 1`.

Giả sử trong 1 tháng (730 giờ = $2.628.000$ giây), hệ thống ghi nhận:
- $N_{\text{create}}$: Tổng số yêu cầu tạo link (`POST /links`).
- $N_{\text{redirect}}$: Tổng số lượt chuyển hướng (`GET /{short_id}`).
- $N_{\text{stats}}$: Tổng số lượt tra cứu thống kê (`GET /{short_id}/stats`).
- $N_{\text{expired}}$: Tổng số link hết hạn bị TTL xóa và tạo bản ghi Tombstone.
- Kích thước item trung bình $\le 1\text{ KB}$ (theo [dynamodb-schema.md](./dynamodb-schema.md)).

Khi đó tổng lượng đơn vị tiêu thụ hàng tháng là:
- **Tổng Write Request Units ($W_{\text{month}}$):**
  $$W_{\text{month}} = 1 \times N_{\text{create}} + 1 \times N_{\text{redirect}} + 1 \times N_{\text{expired}}$$
- **Tổng Read Request Units ($R_{\text{month}}$, dùng Eventually Consistent cho `GetStats`):**
  $$R_{\text{month}} = 0.5 \times N_{\text{stats}}$$

*(Nhận xét: Với kịch bản Locust tỷ lệ Redirect : Create = 9 : 1, gần **100% chi phí request của DynamoDB nằm ở phần Write (WRU/WCU)** chứ không phải Read).*

---

## 3. Khung Công Thức So Sánh Chi Phí & Điểm Hòa Vốn (Break-Even Analysis)

### 3.1. Công thức chi phí tháng (chưa tính Storage vì 2 chế độ giống nhau)

1. **Chế độ On-Demand (`PAY_PER_REQUEST`):**
   $$C_{\text{On-Demand}} = \frac{W_{\text{month}}}{10^6} \times 0.625 + \frac{R_{\text{month}}}{10^6} \times 0.125$$

2. **Chế độ Provisioned Throughput (`PROVISIONED`):**
   Gọi $\text{WCU}_{\text{prov}}$ và $\text{RCU}_{\text{prov}}$ là mức công suất cấp phát trung bình trong tháng (đã nhân hệ số dự phòng đỉnh tải $\alpha \ge 1.0$, thường $\alpha = 1.25 - 1.43$ khi bật Auto Scaling Target Utilization = 70%–80%, hoặc lấy theo đỉnh `p99` RPS nếu cấp phát tĩnh không Auto Scaling):
   $$C_{\text{Provisioned}} = (\text{WCU}_{\text{prov}} \times 0.00065 + \text{RCU}_{\text{prov}} \times 0.00013) \times 730$$
   $$C_{\text{Provisioned}} = \text{WCU}_{\text{prov}} \times 0.4745 + \text{RCU}_{\text{prov}} \times 0.0949$$

### 3.2. Tính điểm hòa vốn (Break-Even Utilization)

Xét trên mỗi **1 WCU cấp phát liên tục 24/7** trong 1 tháng (730 giờ):
- Chi phí Provisioned cố định: `1 WCU × 730 giờ × $0.00065 = $0.4745 / tháng`.
- Khả năng ghi tối đa lý thuyết của 1 WCU trong 1 tháng: `1 ghi/giây × 2.628.000 giây = 2.628.000 WRU`.
- Số lượt ghi hòa vốn $W_{\text{break-even}}$ để $C_{\text{On-Demand}} = C_{\text{Provisioned}}$:
  $$W_{\text{break-even}} = \frac{0.4745}{0.625} \times 10^6 = 759.200 \text{ WRU / tháng / WCU}$$
- **Tỷ lệ sử dụng công suất hòa vốn (Break-Even Utilization):**
  $$U_{\text{break-even}} = \frac{759.200}{2.628.000} \approx \mathbf{28.89\%}$$

*(Tương tự đối với Read: `0.0949 / 0.125 × 10^6 = 759.200 RRU / tháng / RCU`, tỷ lệ hòa vốn cũng đúng **28.89%**! Với mức giá cũ `$1.25 / 1M WRU` trước cuối 2024 thì điểm hòa vốn chỉ là `14.44%`, còn nay nhờ AWS giảm 50% giá On-Demand nên On-Demand trở nên kinh tế hơn cho đến tận ngưỡng sử dụng trung bình **~29%**).*

### 3.3. Ý nghĩa ứng dụng cho Báo cáo FinOps Tuần 4
- **Tải học thuật / khởi nghiệp / biến động mạnh (Spiky traffic, tỷ lệ sử dụng trung bình < 29%):** **On-Demand** rẻ hơn rõ rệt và tránh hoàn toàn `WriteThrottleEvents`.
- **Tải sản xuất ổn định 24/7 (Steady traffic, tỷ lệ sử dụng trung bình > 29% hoặc dùng Auto Scaling bám sát 70%):** **Provisioned Throughput** giúp tiết kiệm tới **~55–65%** chi phí so với On-Demand.
- Ở **Tuần 4**, sau khi chạy **Locust 100 concurrent users trong 10 phút**, nhóm sẽ lấy chính xác số **Average RPS** và **Peak RPS** thực tế đo được thay vào 2 công thức trên để lập bảng so sánh định lượng cho 3 kịch bản (Tải hiện tại, Tải giờ hành chính 8h/ngày, Tải cao điểm 24/7).

---

## 4. Ví Dụ Số Minh Họa (Giả định – Sẽ Thay Bằng Số Đo Thật Ở Tuần 4)

> **Các con số dưới đây chỉ là giả định để kiểm tra công thức**, không phải kết quả đo. Ở Tuần 4 phải thay bằng `Average RPS` / `Peak RPS` đo được từ Locust và CloudWatch (`ConsumedWriteCapacityUnits`).

**4.1. Tải ổn định 24/7 (730 giờ), Provisioned cấp phát sao cho mức sử dụng trung bình ≈ 70%** (chỉ tính phần ghi vì $\approx 100\%$ request là `UpdateItem`/`PutItem`):

| RPS ghi trung bình | WRU/tháng | On-Demand | WCU cấp phát (`⌈RPS/0.7⌉`) | Provisioned | Tiết kiệm |
| :-: | :-: | :-: | :-: | :-: | :-: |
| 0.5 | 1.314.000 | `$0.82` | 1 | `$0.47` | 42% |
| 1 | 2.628.000 | `$1.64` | 2 | `$0.95` | 42% |
| 5 | 13.140.000 | `$8.21` | 8 | `$3.80` | 54% |
| 20 | 52.560.000 | `$32.85` | 29 | `$13.76` | 58% |
| 100 | 262.800.000 | `$164.25` | 143 | `$67.85` | 59% |

**4.2. Tải thực tế của đồ án (đột biến, rất ngắn):** một phiên Locust 10 phút ở 50 / 100 / 200 RPS ghi lần lượt khoảng 30.000 / 60.000 / 120.000 WRU, tức khoảng **`$0.019` / `$0.038` / `$0.075`** theo On-Demand. Một bảng Provisioned tối thiểu (1 WCU + 1 RCU) chạy cả tháng đã tốn `$0.57`, nên với tải nhàn rỗi và đột biến của đồ án thì **On-Demand rẻ hơn**; bảng 4.1 chỉ có lợi cho Provisioned khi tải duy trì liên tục.

**4.3. Việc cần làm ở Tuần 4:** lập 3 kịch bản (tải hiện tại đo được, 8 giờ/ngày giờ hành chính, 24/7 cao điểm), điền `N_create`, `N_redirect`, `N_stats`, `N_expired` vào công thức mục 2, xuất bảng so sánh On-Demand với Provisioned (có và không có Auto Scaling) và nêu ngưỡng chuyển đổi.

---

## 5. Lưu Ý Khi Kiểm Chứng `DynamoDBWriteThrottleAlarm` (Tuần 3)

- Với **On-Demand**, bảng tạo mới hỗ trợ sẵn thông lượng ghi rất lớn (theo tài liệu AWS khoảng 4.000 WRU/giây ngay từ đầu), trong khi `RedirectLink` chỉ có tối đa **4** thực thi đồng thời nên số ghi/giây của cả hệ thống nhỏ hơn mức này nhiều bậc. Vì vậy **`WriteThrottleEvents` gần như không thể xuất hiện** ở chế độ On-Demand khi chạy Locust 100 users.
- Để tái hiện được cảnh báo `IN ALARM` của DynamoDB, triển khai thử với **`DynamoDBBillingMode=PROVISIONED`**, `ProvisionedWriteCapacity=1` rồi bắn tải (template nháp đã tham số hóa sẵn; tham số này có `MinValue: 1`). Sau khi chụp minh chứng, đổi về `PAY_PER_REQUEST` hoặc xóa stack.
- Cần ghi rõ lựa chọn này trong `docs/monitoring-and-security.md` và trong báo cáo FinOps, vì nó là lý do ngưỡng cảnh báo throttle có ý nghĩa kể cả khi On-Demand là chế độ mặc định.
