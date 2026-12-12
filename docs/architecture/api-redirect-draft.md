# Bản Nháp Đặc Tả API – Endpoint Chuyển Hướng `GET /{short_id}`

> **Trạng thái (Tuần 2 – B1):** Nội dung đặc tả này **đã được gộp chính thức** vào Mục `3.2` của [`docs/architecture/api-contract.md`](./api-contract.md) và đồng bộ schema (`ISO-8601 UTC` cho `created_at`/`expired_at`, regex `^[A-Za-z0-9_-]{4,16}$`, mã lỗi `LINK_NOT_FOUND`, kèm `clicks` trong `410 Gone` của `/stats`). File này chỉ giữ lại làm bản lưu tham chiếu cho Worklog Tuần 1.

> **Ghi chú phối hợp nhóm (Tuần 1):** Tệp này là phần đặc tả do **Nguyễn Đặng Cao Tường (`24110375`)** soạn cho nhiệm vụ **T1.6**, tách riêng để tránh xung đột Git trong lúc chờ **Nguyễn Thành Tiến (`24110352`)** push khung `docs/architecture/api-contract.md` (phần `POST /links` & `GET /{short_id}/stats`). Nội dung sẽ được gộp vào `api-contract.md` trong buổi họp nhóm cuối Tuần 1.

---

## 1. Tổng Quan Endpoint `GET /{short_id}`

- **Phương thức & Đường dẫn:** `GET /{short_id}`
- **API Gateway Stage:** `/Prod/{short_id}`
- **Hàm Lambda xử lý:** `RedirectLink` (`ReservedConcurrentExecutions = 4`, dùng `LabRole`)
- **Mục đích:**
  1. Tra cứu liên kết rút gọn trong bảng DynamoDB `LinksTable`.
  2. Tăng nguyên tử bộ đếm lượt nhấp (`clicks = clicks + 1`).
  3. Chuyển hướng người dùng tới `long_url` bằng mã **`301 Moved Permanently`**, hoặc trả về mã trạng thái chính xác **`400` / `404` / `410 Gone` / `429`**.
  4. Ghi Custom Metric `TotalLinkClicks` thông qua **CloudWatch Embedded Metric Format (EMF)** (độ trễ 0 ms, tích hợp hoàn chỉnh ở Tuần 3).

### Bảng tóm tắt mã trạng thái của `GET /{short_id}`

| Mã | Khi nào | Body | Nguồn sinh ra |
| :---: | :--- | :--- | :--- |
| `301` | Link `ACTIVE`, chưa quá `ttl_expire` | Rỗng + `Location`, `Cache-Control: no-store` | Lambda `RedirectLink` |
| `400` | `short_id` sai định dạng (fail-fast, không gọi DynamoDB) | JSON `INVALID_SHORT_ID` | Lambda |
| `404` | `short_id` chưa từng tồn tại | JSON `LINK_NOT_FOUND` | Lambda |
| `410` | Link hết hạn (quá `ttl_expire` hoặc đã có Tombstone `EXPIRED`) | JSON `LINK_EXPIRED` + `expired_at` | Lambda |
| `429` | Vượt giới hạn tốc độ/burst của API Gateway (stage/account) | `{"message": "Too Many Requests"}` | API Gateway |
| `500` | Lỗi nội bộ, **hoặc Lambda bị throttle do Reserved Concurrency** (xem mục 3.5) | `{"message": "Internal server error"}` hoặc JSON `INTERNAL_SERVER_ERROR` | Lambda / API Gateway |

---

## 2. Đặc Tả Đầu Vào (Request Specification)

### Path Parameter
| Tham số | Kiểu | Bắt buộc | Ràng buộc Validate | Ví dụ hợp lệ |
| :--- | :---: | :---: | :--- | :--- |
| `short_id` | `string` | Có | Biểu thức chính quy `^[a-zA-Z0-9_-]{4,16}$`, loại bỏ khoảng trắng đầu/cuối | `aB3x9Z`, `ute-2026` |

> **Bảo vệ sớm (Fail-fast):** Nếu `short_id` chứa ký tự đặc biệt, quá ngắn (`< 4`) hoặc quá dài (`> 16`), Lambda trả về ngay `400 Bad Request` mà **không gọi DynamoDB**, giúp chống quét đường dẫn rác và tiết kiệm WRU.

---

## 3. Đặc Tả Đầu Ra & Các Mã Trạng Thái (Response Specification)

### 3.1. Chuyển hướng thành công – `301 Moved Permanently`

**Headers bắt buộc:**
```http
HTTP/1.1 301 Moved Permanently
Location: https://hcmute.edu.vn/tin-tuc/dien-toan-dam-may
Cache-Control: no-store, no-cache, must-revalidate, max-age=0
Pragma: no-cache
Access-Control-Allow-Origin: *
```

**Body:** Rỗng (`""`).

> **Lý do kỹ thuật bắt buộc có `Cache-Control: no-store` trên mã `301`:**
> Theo chuẩn HTTP, trình duyệt web mặc định **cache vĩnh viễn** kết quả của mã `301 Moved Permanently`. Nếu không trả kèm `Cache-Control: no-store, no-cache, must-revalidate, max-age=0`:
> 1. Từ lần click thứ 2 trở đi trên cùng trình duyệt, request nhảy thẳng sang URL đích mà không đi qua API Gateway/Lambda $\rightarrow$ bộ đếm `clicks` trong DynamoDB không tăng.
> 2. Khi liên kết đã hết hạn TTL, trình duyệt vẫn tự chuyển hướng theo cache cũ thay vì nhận được mã **`410 Gone`** từ hệ thống.

*(Lưu ý cho kiểm thử tải Locust ở Tuần 4: Script `locustfile.py` bắt buộc đặt `allow_redirects=False` để dừng ngay tại response `301`, đo chuẩn xác độ trễ của API Gateway + Lambda + DynamoDB và không bắn tải sang trang web đích).*

---

### 3.2. Mã `short_id` sai định dạng – `400 Bad Request`

```http
HTTP/1.1 400 Bad Request
Content-Type: application/json
Access-Control-Allow-Origin: *
```
```json
{
  "error": "INVALID_SHORT_ID",
  "message": "Invalid short_id format. Must be 4-16 alphanumeric, hyphen, or underscore characters.",
  "short_id": "invalid$$id"
}
```

---

### 3.3. Liên kết chưa từng tồn tại – `404 Not Found`

Xảy ra khi `UpdateItem` thất bại `ConditionalCheckFailedException` và `ALL_OLD` không có bản ghi nào khớp `short_id`.

```http
HTTP/1.1 404 Not Found
Content-Type: application/json
Access-Control-Allow-Origin: *
```
```json
{
  "error": "LINK_NOT_FOUND",
  "message": "The requested short link does not exist.",
  "short_id": "nonexist1"
}
```

---

### 3.4. Liên kết đã hết hạn TTL – `410 Gone`

Xảy ra trong **cả 2 trường hợp**:
1. Thời điểm hiện tại `now >= ttl_expire` nhưng tiến trình nền DynamoDB TTL chưa kịp xóa bản ghi `ACTIVE`.
2. Tiến trình nền DynamoDB TTL đã xóa bản ghi gốc và Lambda `ArchiveExpiredLink` đã lưu bản ghi Tombstone (`status = "EXPIRED"`).

```http
HTTP/1.1 410 Gone
Content-Type: application/json
Cache-Control: no-store
Access-Control-Allow-Origin: *
```
```json
{
  "error": "LINK_EXPIRED",
  "message": "This short link has expired and is no longer available.",
  "short_id": "aB3x9Z",
  "expired_at": "2026-12-07T09:00:00Z"
}
```

---

### 3.5. Giới hạn tốc độ / đồng thời – `429 Too Many Requests` và trường hợp Lambda bị throttle

Có **2 lớp throttle khác nhau**, trả mã khác nhau:

| Lớp | Nguyên nhân | Mã client nhận được | Chỉ số CloudWatch |
| :--- | :--- | :---: | :--- |
| **API Gateway** | Vượt giới hạn steady-state/burst của stage hoặc account | **`429`** `{"message": "Too Many Requests"}` | `Count`, `4XXError` (API Gateway) |
| **Lambda Reserved Concurrency** | Số request đồng thời vượt `ReservedConcurrentExecutions = 4` của `RedirectLink` | Lambda trả `429 TooManyRequestsException` cho API Gateway, nhưng với REST API + Lambda proxy thì client thường nhận **`500`** `{"message": "Internal server error"}` (log API Gateway ghi `Lambda invocation failed with status: 429 ... Method completed with status: 500`) | `Throttles` (Lambda), `5XXError` (API Gateway) |

```http
HTTP/1.1 429 Too Many Requests
Content-Type: application/json
```
```json
{
  "message": "Too Many Requests"
}
```

**Hệ quả cần ghi nhớ cho các tuần sau:**
1. **Light Load Test (Tuần 2) và Locust (Tuần 4):** khi tính throttling phải đếm cả `429` lẫn `500`/`503` (không chỉ `429`), và đối chiếu với chỉ số `Throttles` của Lambda trên CloudWatch để phân biệt "throttle" với "lỗi code thật".
2. **`ApiGateway5xxAlarm` (Tuần 3)** sẽ chuyển `IN ALARM` khi Lambda bị throttle vì lỗi hiện ra dưới dạng `5XXError`; cần ghi rõ điều này khi giải trình ngưỡng trong `docs/monitoring-and-security.md`.
3. Nếu muốn client nhận đúng `429` cho trường hợp Lambda throttle, có thể ánh xạ lại bằng **Gateway Responses** trong API Gateway, nhưng cấu hình này thuộc phần Ingress của Tiến và `DEFAULT_5XX` ánh xạ sang `429` sẽ che luôn các lỗi `5XX` thật nên **chưa nên làm**. *Phương án mặc định:* giữ nguyên hành vi và tài liệu hóa.
4. **Cần kiểm chứng thực nghiệm** mã thực tế trong Light Load Test Tuần 2 (chụp log API Gateway/CloudWatch) rồi cập nhật lại mục này theo kết quả đo được.

---

### 3.6. Lỗi nội bộ hệ thống – `500 Internal Server Error`

```http
HTTP/1.1 500 Internal Server Error
Content-Type: application/json
Access-Control-Allow-Origin: *
```
```json
{
  "error": "INTERNAL_SERVER_ERROR",
  "message": "An unexpected error occurred while processing the redirect."
}
```

---

## 4. Điểm Cần Thống Nhất Với Tiến Khi Ghép `api-contract.md` (Họp Nhóm Tuần 1)

Để toàn bộ 3 endpoint (`POST /links`, `GET /{short_id}`, `GET /{short_id}/stats`) đồng nhất schema dữ liệu với `LinksTable`:
1. **`POST /links` (Tiến phụ trách):**
   - Khi tạo link thành công, ghi đủ các trường: `short_id`, `status = "ACTIVE"`, `long_url`, `clicks = 0`, `created_at` (ISO-8601 UTC), và chỉ ghi `ttl_expire = int(time.time()) + ttl_seconds` nếu client truyền `ttl_seconds > 0`.
   - Bắt buộc dùng `ConditionExpression = "attribute_not_exists(short_id)"` để không bao giờ ghi đè lên link đang chạy hoặc Tombstone `EXPIRED`.
2. **`GET /{short_id}/stats` (Tiến phụ trách):**
   - Đọc `LinksTable` bằng `GetItem` (Eventually Consistent).
   - Nếu `Item` không tồn tại $\rightarrow$ trả `404 Not Found`.
   - Nếu `Item.status == "EXPIRED"` hoặc `(ttl_expire tồn tại và now >= ttl_expire)` $\rightarrow$ đề xuất thống nhất trả mã **`410 Gone`** (hoặc `200 OK` kèm `"status": "EXPIRED"` + `"clicks"` cuối cùng để giao diện trang thống kê S3 vẫn hiển thị được số click lịch sử kèm huy hiệu cảnh báo đỏ **"Đã hết hạn – 410 Gone"**). *Hai thành viên sẽ chốt 1 phương án duy nhất trong buổi họp Tuần 1.*
   - **Đề xuất của Tường:** trả `410 Gone` với body JSON vẫn kèm `clicks` và `expired_at`, để (a) nhất quán với `GET /{short_id}`, (b) khớp checklist "quy định rõ `410`" và (c) trang thống kê đọc được số click lịch sử từ body. Cần Tiến đồng ý vì `stats.py` thuộc phần của Tiến.

### Các điểm lệch giữa tài liệu cần chốt trong buổi họp Tuần 1

| # | Nội dung | Tài liệu A | Tài liệu B | Đề xuất |
| :-: | :--- | :--- | :--- | :--- |
| 1 | Mã thành công của `POST /links` | `s3-frontend-wireframe.md`: `201 Created` | `ROADMAP.md` T3.3: `POST /links` `200/400` | Chọn **một** mã (đề xuất `201`) rồi sửa test T3.3 và wireframe cho khớp |
| 2 | Mã khi alias trùng | Wireframe: `409 Conflict` | Roadmap chỉ liệt kê `200/400` | Thêm `409` vào `api-contract.md` và test tích hợp |
| 3 | `GET /{short_id}/stats` khi link hết hạn | `410` | `200` + `status: EXPIRED` | Xem đề xuất ở trên |
| 4 | Mã client nhận khi Lambda bị throttle | Draft cũ: `429` | Thực tế REST API thường trả `500` | Xem mục 3.5; kiểm chứng ở Tuần 2 |
| 5 | CORS cho lỗi do chính API Gateway sinh ra (`429`, `500`) | — | Các response này thường **không có** `Access-Control-Allow-Origin` (cần kiểm chứng khi deploy) nên trình duyệt báo lỗi CORS thay vì hiển thị `429` | Tiến cân nhắc khai báo Gateway Responses có header CORS (không đổi mã trạng thái) |
