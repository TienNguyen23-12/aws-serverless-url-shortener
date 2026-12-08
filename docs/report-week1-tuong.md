# BẢN NHÁP BÁO CÁO – NỘI DUNG TUẦN 1 (PHẦN CỦA NGUYỄN ĐẶNG CAO TƯỜNG)

> **Ghi chú cho người biên tập:** đây là bản nháp các mục thuộc trụ cột *Cloud Data/TTL, Observability & FinOps* với số liệu của Tuần 1. Các chỗ đánh dấu **[CHỜ …]** sẽ được bổ sung ở các tuần sau hoặc sau buổi họp nhóm. Hình ảnh lấy trong `docs/evidence/week1/`. Khi gộp vào Báo cáo cuối kỳ (T4.6), xóa mục ghi chú này.

---

## 1. Môi trường triển khai và kết quả kiểm chứng quyền trên AWS Learner Lab

### 1.1. Môi trường
Đồ án triển khai trên AWS Learner Lab, tài khoản `735566488943`, region cố định `us-east-1`. Theo quy định của đề tài, nhóm chỉ dùng role `LabRole` (`arn:aws:iam::735566488943:role/LabRole`) cho các dịch vụ chạy trong tài khoản, không tạo mới IAM user/role. Khóa AWS CLI trên máy sinh viên thuộc role phiên `voclabs` (không phải `LabRole`), và token đổi sau mỗi phiên Lab (tối đa khoảng 4 giờ). Mọi tài nguyên được gắn nhãn `Project = ServerlessURLShortener` và `Owner = 24110352_24110375`.

*(Hình 1.1: `sts get-caller-identity` kèm thời gian – `sts-caller-identity-tuong.png`.)*

### 1.2. Phương pháp kiểm chứng
Trước khi viết hạ tầng dưới dạng mã, nhóm kiểm tra bằng thao tác thật xem các dịch vụ thuộc trụ cột Data và Observability có được cho phép hay không. Ngày 08/12/2026, các tài nguyên thử có tiền tố `tuong-w1-` được tạo bằng AWS CLI, kiểm tra, gắn nhãn, rồi xóa ngay sau đó.

### 1.3. Kết quả

| Dịch vụ | Thao tác kiểm chứng | Kết quả |
| :--- | :--- | :---: |
| DynamoDB | Tạo bảng `PAY_PER_REQUEST` kèm tag; bật TTL trên `ttl_expire`; bật Stream `OLD_IMAGE` | Được |
| DynamoDB Streams | Đọc mô tả Stream (`StreamStatus: ENABLED`, 4 shard) | Được |
| SNS | Tạo Topic có tag | Được |
| CloudWatch | Tạo Alarm `WriteThrottleEvents` gắn vào SNS Topic | Được |
| IAM | Đọc ARN của `LabRole` | Được |

Không có thao tác nào bị `AccessDenied`. Chi phí phát sinh khi thử nghiệm là `$0.00` (trang Learner Lab hiển thị `Used $0 of $50`). *(Hình 1.2 – 1.7: các ảnh `iam-labrole-arn-tuong.png`, `ddb-create-table-tuong.png`, `ddb-ttl-enabled-tuong.png`, `ddb-stream-tuong.png`, `sns-topic-tuong.png`, `alarm-tuong.png`, `cleanup-tuong.png`.)*

### 1.4. Kết luận
Thiết kế `LinksTable` với TTL và Stream, cùng bộ Alarm gửi cảnh báo qua SNS, khả thi trong giới hạn quyền của `LabRole`. Các nội dung chưa được kiểm chứng ở Tuần 1 (Lambda đọc Stream, TTL xóa bản ghi thật, Alarm chuyển `IN ALARM`) sẽ được thực hiện ở Tuần 2 và Tuần 3.

---

## 2. Thiết kế bảng DynamoDB `LinksTable` và cơ chế trả mã `410 Gone`

### 2.1. Cấu hình bảng

| Thông số | Giá trị | Lý do |
| :--- | :--- | :--- |
| Khóa phân vùng | `short_id` (String), không có khóa sắp xếp | Mọi truy vấn là truy vấn điểm theo `short_id`, độ trễ thấp, tải phân tán đều |
| Chế độ tính phí | `PAY_PER_REQUEST` (có tham số hóa sang `PROVISIONED`) | Tự co giãn theo tải đột biến, thuận tiện so sánh chi phí ở Tuần 4 |
| TTL | Thuộc tính `ttl_expire` (Unix epoch, giây) | DynamoDB tự xóa bản ghi hết hạn, không tốn đơn vị ghi |
| Stream | `OLD_IMAGE` | Cho phép Lambda lưu dấu vết khi TTL xóa bản ghi |
| Mã hóa lưu trữ | Mặc định (AWS owned key) | Miễn phí; đặt `SSEEnabled: true` sẽ dùng AWS managed key và bị tính phí KMS |

### 2.2. Hai trạng thái bản ghi
Bảng lưu hai loại bản ghi dùng chung khóa `short_id`: bản ghi `ACTIVE` (có `long_url`, `clicks`, `created_at` và tùy chọn `ttl_expire`) và bản ghi dấu vết `EXPIRED` (*tombstone*, chỉ giữ `clicks`, `created_at`, `expired_at`). Bản ghi dấu vết không đặt `ttl_expire` để không bị TTL xóa lại.

### 2.3. Vấn đề của DynamoDB TTL và giải pháp hai lớp
Tiến trình nền của DynamoDB TTL không xóa bản ghi đúng giây hết hạn mà có thể trễ đến 48 giờ. Nếu chỉ dựa vào TTL thì có hai lỗi: (1) link quá hạn vẫn truy cập được trước khi bị xóa, (2) sau khi bị xóa, hệ thống trả `404` thay vì `410 Gone` theo yêu cầu của đề tài. Nhóm kết hợp hai lớp:

1. **Kiểm tra tức thời:** hàm `RedirectLink` dùng một lệnh `UpdateItem` nguyên tử với điều kiện `status = ACTIVE` và (`ttl_expire` không tồn tại hoặc lớn hơn thời điểm hiện tại), kèm `ReturnValuesOnConditionCheckFailure = ALL_OLD`. Khi điều kiện đạt, bộ đếm `clicks` tăng và hệ thống trả `301`. Khi điều kiện thất bại, hệ thống đọc bản ghi cũ trả về: không có bản ghi thì `404`, có bản ghi hết hạn hoặc `EXPIRED` thì `410 Gone`. Cách làm này chỉ tốn một lần gọi và một đơn vị ghi cho mỗi lượt chuyển hướng.
2. **Dấu vết qua Stream:** khi TTL xóa bản ghi, sự kiện `REMOVE` (kèm `OLD_IMAGE`) kích hoạt hàm `ArchiveExpiredLink`. Hàm này chỉ xử lý bản ghi bị xóa bởi tiến trình TTL (`principalId = dynamodb.amazonaws.com`) và có `status = ACTIVE`, sau đó ghi bản ghi dấu vết với điều kiện `attribute_not_exists(short_id)` để an toàn khi Lambda thử lại. Nhờ vậy `410 Gone` vẫn được trả đúng kể cả sau khi bản ghi gốc đã bị xóa vật lý.

*(Hình 2.1: sơ đồ nhánh Data/TTL trong `data-observability-diagram.drawio` – **[CHỜ gộp vào sơ đồ kiến trúc chung của Tiến]**.)*

### 2.4. Mã trạng thái của `GET /{short_id}`

| Mã | Điều kiện |
| :---: | :--- |
| `301` | Link `ACTIVE`, chưa hết hạn; kèm `Cache-Control: no-store` để trình duyệt không lưu đệm kết quả chuyển hướng |
| `400` | `short_id` sai định dạng (kiểm tra sớm, không gọi DynamoDB) |
| `404` | `short_id` chưa từng tồn tại |
| `410` | Link đã hết hạn |
| `429` / `500` | Bị giới hạn tốc độ. Với REST API tích hợp Lambda proxy, khi Lambda vượt Reserved Concurrency client thường nhận `500` thay vì `429` – **[CHỜ kiểm chứng thực nghiệm ở Light Load Test Tuần 2]** |

### 2.5. Ma trận truy vấn

| Truy vấn | Hàm Lambda | Lệnh | Mức tiêu thụ ($\le 1$ KB) |
| :--- | :--- | :--- | :--- |
| Tạo link | `CreateLink` | `PutItem` (điều kiện `attribute_not_exists`) | 1 WRU |
| Chuyển hướng | `RedirectLink` | `UpdateItem` | 1 WRU |
| Xem thống kê | `GetStats` | `GetItem` (eventually consistent) | 0.5 RRU |
| TTL xóa bản ghi | DynamoDB nội bộ | Xóa nền | 0 WRU |
| Lưu dấu vết | `ArchiveExpiredLink` | `PutItem` | 1 WRU |

*Nhận xét:* dù `GET /{short_id}` mang ngữ nghĩa "đọc" ở tầng REST, ở tầng DynamoDB đây là thao tác ghi vì phải tăng `clicks`; do đó gần như toàn bộ chi phí request của hệ thống nằm ở đơn vị ghi.

---

## 3. Thiết kế giám sát và cảnh báo (Observability)

*(Nội dung triển khai và minh chứng thuộc Tuần 3. Mục này nêu thiết kế đã chốt ở Tuần 1.)*

- **Số liệu tùy biến:** hàm `RedirectLink` ghi số liệu `TotalLinkClicks` theo định dạng CloudWatch Embedded Metric Format (EMF), ghi qua log nên không tăng độ trễ xử lý.
- **Bốn cảnh báo bắt buộc của đề tài:** `LambdaErrorsAlarm` (tổng `Errors` của các hàm Lambda), `ApiGateway4xxAlarm`, `ApiGateway5xxAlarm`, `DynamoDBWriteThrottleAlarm` (`WriteThrottleEvents` của `LinksTable`), cùng gửi thông báo tới một SNS Topic có địa chỉ email tham số hóa.
- **Kiểm chứng quyền:** Ở Tuần 1, nhóm đã tạo thử thành công SNS Topic và một CloudWatch Alarm gắn vào Topic (mục 1.3).
- **Lưu ý khi kiểm chứng:** ở chế độ On-Demand, `WriteThrottleEvents` gần như không thể xuất hiện vì thông lượng ghi sẵn có lớn hơn nhiều so với mức tối đa mà `RedirectLink` (tối đa 4 thực thi đồng thời) có thể tạo ra. Để tái hiện cảnh báo này, bảng sẽ được triển khai thử ở chế độ `PROVISIONED` với 1 WCU. Ngoài ra, throttle do Reserved Concurrency của Lambda biểu hiện ở API Gateway dưới dạng `5XXError`, nên có thể làm `ApiGateway5xxAlarm` chuyển trạng thái. **[CHỜ bảng giải thích ngưỡng từng cảnh báo – Tuần 3]**

---

## 4. Cơ sở phân tích chi phí DynamoDB (FinOps)

*(Phân tích định lượng thuộc Tuần 4 sau khi có số liệu Locust. Mục này nêu đơn giá và công thức đã chuẩn bị ở Tuần 1.)*

### 4.1. Đơn giá tại `us-east-1` (DynamoDB Standard)
Đối chiếu với trang giá chính thức của AWS ngày 08/12/2026:

| Hạng mục | On-Demand | Provisioned |
| :--- | :--- | :--- |
| Ghi | `$0.625` / 1 triệu WRU | `$0.00065` / WCU-giờ |
| Đọc | `$0.125` / 1 triệu RRU | `$0.00013` / RCU-giờ |
| Lưu trữ | `$0.25` / GB-tháng | `$0.25` / GB-tháng |
| TTL xóa bản ghi, đọc Stream bằng Lambda | Miễn phí | Miễn phí |

### 4.2. Công thức
Với $N_{create}$, $N_{redirect}$, $N_{stats}$, $N_{expired}$ là số lượt tạo, chuyển hướng, xem thống kê và tạo dấu vết trong tháng:

$$W_{month} = N_{create} + N_{redirect} + N_{expired}, \quad R_{month} = 0.5 \cdot N_{stats}$$

$$C_{On\text{-}Demand} = \frac{W_{month}}{10^6} \cdot 0.625 + \frac{R_{month}}{10^6} \cdot 0.125$$

$$C_{Provisioned} = WCU \cdot 0.4745 + RCU \cdot 0.0949 \quad (730\ \text{giờ/tháng})$$

### 4.3. Điểm hòa vốn
Một WCU cấp phát liên tục 730 giờ tốn `$0.4745`, tương đương $0.4745/0.625 \times 10^6 = 759{,}200$ WRU On-Demand. Khả năng tối đa của một WCU là $2{,}628{,}000$ lượt ghi mỗi tháng, nên điểm hòa vốn là **khoảng 28,9%** mức sử dụng. Dưới ngưỡng này On-Demand rẻ hơn; trên ngưỡng này Provisioned rẻ hơn. Với tải đột biến ngắn của đồ án (ví dụ một phiên Locust 10 phút ở 100 yêu cầu/giây khoảng 60.000 WRU, tương đương `$0.04`), On-Demand rẻ hơn rõ rệt.

**[CHỜ Tuần 4: thay bằng số RPS trung bình và đỉnh đo được từ Locust và CloudWatch, lập ba kịch bản và xác định ngưỡng chuyển đổi.]**

---

## 5. Điểm thiết kế cần thống nhất với phần Ingress (đang chờ họp nhóm)

| # | Nội dung | Trạng thái |
| :-: | :--- | :--- |
| 1 | Mã thành công của `POST /links` (`200` hay `201`) | **[CHỜ chốt]** |
| 2 | Mã khi alias trùng (`409`) | **[CHỜ chốt]** |
| 3 | `GET /{short_id}/stats` khi link hết hạn (`410` hay `200` kèm `status: EXPIRED`) | **[CHỜ chốt]** |
| 4 | Ánh xạ mã khi Lambda bị throttle | **[CHỜ kiểm chứng Tuần 2]** |
| 5 | Header CORS cho lỗi do chính API Gateway sinh ra | **[CHỜ chốt]** |
