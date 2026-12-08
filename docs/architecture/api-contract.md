# Đặc Tả Hợp Đồng Giao Tiếp API (RESTful API Contract)

Tài liệu này quy định giao thức trao đổi dữ liệu (RESTful API Contract), mã trạng thái HTTP và bộ quy tắc kiểm tra/làm sạch dữ liệu đầu vào (**Input Validation & Sanitization**) giữa giao diện web tĩnh (S3), công cụ kiểm thử (Locust/pytest) và hệ thống Backend qua **Amazon API Gateway + AWS Lambda**.

- **Phạm vi Tuần 1 – T1.3 (Nguyễn Thành Tiến – `24110352`):** Khung tổng thể, quy ước chuẩn, bộ quy tắc Validate/Sanitize và đặc tả chi tiết `POST /links`, `GET /{short_id}/stats`.
- **Phạm vi Tuần 1 – T1.6 (Nguyễn Đặng Cao Tường – `24110375`):** Hoàn thiện chi tiết đặc tả endpoint `GET /{short_id}` (`301`, `404`, `410 Gone`, `Cache-Control: no-store`).

---

## 1. Thông Tin Chung

- **Base URL:** `https://<api-id>.execute-api.us-east-1.amazonaws.com/Prod`
- **Region:** `us-east-1`
- **Định dạng trao đổi:** `application/json; charset=utf-8` *(trừ phản hồi chuyển hướng `301` trả header `Location`)*.
- **CORS Headers mặc định:**
  - `Access-Control-Allow-Origin: *` *(hoặc domain S3 Website khi siết cấu hình)*
  - `Access-Control-Allow-Methods: GET,POST,OPTIONS`
  - `Access-Control-Allow-Headers: Content-Type,X-Amz-Date,Authorization,X-Api-Key`

### Bảng tổng hợp Endpoint

| STT | Method | Path | Lambda Function (`Reserved Conc`) | Chức năng | Mã phản hồi chính |
| :-: | :---: | :--- | :--- | :--- | :--- |
| 1 | `POST` | `/links` | `CreateLink` (`2`) | Kiểm tra URL, sinh `short_id`, lưu DynamoDB kèm `ttl_expire` | `201`, `400`, `429`, `500` |
| 2 | `GET` | `/{short_id}` | `RedirectLink` (`4`) | Chuyển hướng sang URL gốc & tăng `clicks` | `301`, `404`, `410`, `429` |
| 3 | `GET` | `/{short_id}/stats` | `GetStats` (`2`) | Tra cứu thông tin URL, lượt click & trạng thái TTL | `200`, `400`, `404`, `410`, `429` |

### Cấu trúc JSON lỗi chuẩn (Error Envelope)

Mọi phản hồi lỗi (`4xx` / `5xx`) do Lambda trả về tuân thủ định dạng thống nhất:

```json
{
  "error": "INVALID_URL",
  "message": "URL chỉ hỗ trợ giao thức http hoặc https.",
  "request_id": "c7a8d1e2-1234-4abc-9def-0123456789ab"
}
```

---

## 2. Bộ Quy Tắc Kiểm Tra & Làm Sạch Đầu Vào (Input Validation & Sanitization)

Áp dụng tại tầng **Lambda `CreateLink`** trước khi ghi vào DynamoDB nhằm ngăn chặn dữ liệu sai chuẩn, XSS payload, SSRF hoặc vòng lặp tự rút gọn:

| STT | Quy tắc kiểm tra | Chi tiết triển khai (`urllib.parse` + `ipaddress` + `re`) | Mã lỗi khi vi phạm |
| :-: | :--- | :--- | :--- |
| 1 | **Kiểu JSON & trường bắt buộc** | Parse body JSON an toàn; trường `long_url` phải tồn tại và là kiểu `str`. | `400` (`INVALID_JSON` / `MISSING_URL`) |
| 2 | **Làm sạch (Sanitization)** | Loại bỏ khoảng trắng đầu/cuối (`strip()`); từ chối chuỗi chứa ký tự điều khiển ASCII (`\x00`–`\x1f`, `\x7f`), newline (`\r`, `\n`) hoặc null byte. | `400` (`INVALID_CHARACTERS`) |
| 3 | **Giới hạn độ dài** | Sau khi trim, chuỗi `long_url` phải thỏa `1 <= len(long_url) <= 2048` ký tự. | `400` (`URL_TOO_LONG` / `EMPTY_URL`) |
| 4 | **Giao thức hợp lệ (Scheme)** | `parsed.scheme.lower()` bắt buộc thuộc `{"http", "https"}`. Chặn tuyệt đối `javascript:`, `data:`, `file:`, `ftp:`, `vbscript:`. | `400` (`UNSUPPORTED_SCHEME`) |
| 5 | **Tên miền / Host hợp lệ** | `parsed.netloc` và `parsed.hostname` không rỗng, có dấu `.` hợp lệ (trừ các trường hợp bị chặn ở bước 6) và không chứa userinfo bất thường gây nhầm lẫn URL. | `400` (`INVALID_HOST`) |
| 6 | **Chặn Private IP / Loopback / Self-URL** | Chặn `localhost`, `*.local`, `*.internal`; phân giải/kiểm tra IP qua `ipaddress`: chặn `is_private`, `is_loopback`, `is_link_local` (bao gồm `169.254.169.254`), `is_reserved`, `is_multicast`; chặn rút gọn chính domain `execute-api` của API hiện tại (anti self-shortening loop). | `400` (`BLOCKED_HOST`) |
| 7 | **Kiểm tra `ttl_seconds` (tùy chọn)** | Nếu không truyền: dùng mặc định `DEFAULT_TTL_SECONDS` (`86400` giây = 24 giờ). Nếu truyền: phải là số nguyên dương trong khoảng `30 <= ttl_seconds <= 2592000` (từ 30 giây phục vụ test/demo tới tối đa 30 ngày). | `400` (`INVALID_TTL`) |
| 8 | **Chống đụng độ `short_id`** | Sinh `short_id` ngẫu nhiên 7 ký tự Base62 (`[A-Za-z0-9]`, $\approx 3.52 \times 10^{12}$ tổ hợp) bằng `secrets.choice`; ghi DynamoDB kèm `ConditionExpression="attribute_not_exists(short_id)"` và retry tối đa 3 lần nếu trùng. | `500` (`ID_GENERATION_FAILED`) |

---

## 3. Chi Tiết Các Endpoint

### 3.1. `POST /links` — Tạo liên kết rút gọn (`CreateLink`)

Tiếp nhận URL gốc, chạy toàn bộ bộ lọc Validate & Sanitize ở Mục 2, tính mốc `ttl_expire = created_at + ttl_seconds` và lưu item vào DynamoDB `LinksTable`.

- **Method & Path:** `POST /links`
- **Request Headers:**
  - `Content-Type: application/json`
- **Request Body:**

```json
{
  "long_url": "https://aws.amazon.com/dynamodb/",
  "ttl_seconds": 3600
}
```
*(Trường `ttl_seconds` là tùy chọn; nếu bỏ qua sẽ dùng mặc định `86400` giây).*

- **Response `201 Created` (Thành công):**

```json
{
  "short_id": "aB3x9Kq",
  "short_url": "https://<api-id>.execute-api.us-east-1.amazonaws.com/Prod/aB3x9Kq",
  "long_url": "https://aws.amazon.com/dynamodb/",
  "created_at": 1796712300,
  "ttl_expire": 1796715900,
  "ttl_seconds": 3600
}
```

- **Các mã lỗi có thể trả về:**
  - `400 Bad Request` — Dữ liệu JSON lỗi, URL rỗng, vượt quá `2048` ký tự, sai scheme (`javascript:...`), trỏ vào `localhost` / private IP, hoặc `ttl_seconds` ngoài ngưỡng cho phép:
    ```json
    {
      "error": "URL_TOO_LONG",
      "message": "Độ dài URL không được vượt quá 2048 ký tự.",
      "request_id": "c7a8d1e2-1234-4abc-9def-0123456789ab"
    }
    ```
  - `429 Too Many Requests` — Vượt ngưỡng `ReservedConcurrentExecutions` (`2`) của `CreateLink` hoặc burst limit trên API Gateway:
    ```json
    {
      "message": "Rate exceeded"
    }
    ```
  - `500 Internal Server Error` — Lỗi kết nối DynamoDB hoặc không thể sinh `short_id` duy nhất sau số lần thử lại tối đa.

---

### 3.2. `GET /{short_id}` — Chuyển hướng (`RedirectLink`)

> *[Phần việc T1.6 – Nguyễn Đặng Cao Tường hoàn thiện chi tiết hợp đồng phản hồi `301 Moved Permanently`, `404 Not Found`, `410 Gone` và header `Cache-Control: no-store` sau khi đối chiếu với DynamoDB Schema].*

- **Method & Path:** `GET /{short_id}`
- **Path Parameter:** `short_id` (`String`, khớp `^[A-Za-z0-9]{6,12}$`)
- **Tóm tắt mã trạng thái thống nhất:**
  - `301 Moved Permanently`: Link tồn tại và còn hạn (`now < ttl_expire`), kèm header `Location: <long_url>` và `Cache-Control: no-store, no-cache, must-revalidate`; tăng atomic `clicks`.
  - `404 Not Found`: Không tìm thấy bản ghi lẫn tombstone trong DynamoDB.
  - `410 Gone`: Link đã quá hạn (`now >= ttl_expire`) hoặc đã có tombstone record do DynamoDB Stream (`TTL REMOVE`) ghi lại.
  - `429 Too Many Requests`: Throttling khi lưu lượng vượt `RedirectConcurrency` (`4`).

---

### 3.3. `GET /{short_id}/stats` — Xem thống kê lượt click (`GetStats`)

Truy vấn thông tin chi tiết của liên kết rút gọn từ bảng `LinksTable` (thao tác chỉ đọc `GetItem`, không làm tăng `clicks`), đồng thời kiểm tra chính xác trạng thái hết hạn TTL để phân biệt `404` và `410 Gone`.

- **Method & Path:** `GET /{short_id}/stats`
- **Path Parameter:**
  - `short_id` (`String`, bắt buộc): Chuỗi ký tự Base62 hợp lệ (`^[A-Za-z0-9]{6,12}$`).

- **Response `200 OK` (Liên kết còn hiệu lực):**

```json
{
  "short_id": "aB3x9Kq",
  "long_url": "https://aws.amazon.com/dynamodb/",
  "clicks": 42,
  "created_at": 1796712300,
  "ttl_expire": 1796715900,
  "remaining_seconds": 3120,
  "status": "ACTIVE"
}
```

- **Ý nghĩa các trường phản hồi:**
  - `short_id` (`String`): Mã định danh rút gọn.
  - `long_url` (`String`): URL gốc đã qua kiểm tra và chuẩn hóa.
  - `clicks` (`Number`): Tổng số lượt chuyển hướng thành công đã ghi nhận.
  - `created_at` (`Number`): Thời điểm tạo liên kết (Unix epoch, giây).
  - `ttl_expire` (`Number`): Thời điểm hết hạn (Unix epoch, giây).
  - `remaining_seconds` (`Number`): Số giây còn lại trước khi hết hạn (`max(0, ttl_expire - now)`).
  - `status` (`String`): Trạng thái hiện tại của liên kết (`"ACTIVE"`).

- **Các mã lỗi có thể trả về:**
  - `400 Bad Request` — Định dạng `short_id` không hợp lệ (chứa ký tự đặc biệt hoặc sai độ dài):
    ```json
    {
      "error": "INVALID_SHORT_ID",
      "message": "Mã short_id phải gồm 6-12 ký tự chữ hoặc số.",
      "request_id": "f1b2c3d4-5678-4abc-9def-0123456789ab"
    }
    ```
  - `404 Not Found` — Mã `short_id` chưa từng tồn tại trong hệ thống:
    ```json
    {
      "error": "NOT_FOUND",
      "message": "Không tìm thấy liên kết rút gọn tương ứng.",
      "request_id": "f1b2c3d4-5678-4abc-9def-0123456789ab"
    }
    ```
  - `410 Gone` — Liên kết đã hết hạn TTL (`now >= ttl_expire` hoặc đã có bản ghi tombstone từ DynamoDB Stream):
    ```json
    {
      "error": "LINK_EXPIRED",
      "message": "Liên kết này đã hết hạn và không còn khả dụng.",
      "short_id": "aB3x9Kq",
      "expired_at": 1796715900,
      "status": "EXPIRED",
      "request_id": "f1b2c3d4-5678-4abc-9def-0123456789ab"
    }
    ```
  - `429 Too Many Requests` — Vượt ngưỡng `StatsConcurrency` (`2`).
