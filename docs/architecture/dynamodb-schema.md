# Thiết Kế Schema Amazon DynamoDB (`LinksTable`) & Cơ Chế `410 Gone`

- **Đề tài:** Serverless URL Shortener Service (Đợt 2 – HK1 2026–2027)
- **Người phụ trách:** Nguyễn Đặng Cao Tường – MSSV: `24110375` *(Trụ cột Cloud Data/TTL, Observability & FinOps)*
- **Region mục tiêu:** `us-east-1` (AWS Learner Lab)
- **Quy ước Tagging:** `Project = ServerlessURLShortener`, `Owner = 24110352_24110375`

---

## 1. Cấu Hình Tổng Thể Bảng `LinksTable`

| Tham số cấu hình | Giá trị thiết kế | Giải thích kỹ thuật |
| :--- | :--- | :--- |
| **Tên bảng (Logical ID)** | `LinksTable` | Quản lý qua AWS SAM (`template.yaml`). **Không khai báo `TableName`** để CloudFormation tự sinh tên (tránh lỗi không thay thế được tài nguyên có tên cố định và hỗ trợ deploy nhiều môi trường); các hàm Lambda nhận tên bảng qua biến môi trường `!Ref LinksTable`. |
| **Partition Key (PK)** | `short_id` (`String`) | Khóa phân vùng duy nhất (6–10 ký tự Base62 hoặc alias hợp lệ), phân tán đều tải đọc/ghi giữa các partition của DynamoDB (tránh hot partition). |
| **Sort Key (SK)** | *Không sử dụng* | Toàn bộ truy vấn (`Create`, `Redirect`, `Stats`, `Tombstone`) đều là truy vấn điểm trực tiếp theo `short_id` (`O(1)`), giảm tối đa độ trễ và chi phí. |
| **Billing Mode** | `PAY_PER_REQUEST` *(mặc định, có tham số hóa)* | Tự động co giãn theo tải đột biến (như bài test Locust 100 users), không tốn phí duy trì khi hệ thống nhàn rỗi; tham số hóa để dễ so sánh với `PROVISIONED` ở Tuần 4. |
| **Time to Live (TTL)** | Bật trên thuộc tính `ttl_expire` (`Number`) | Lưu mốc hết hạn theo chuẩn Unix Epoch (giây). Tiến trình nền của DynamoDB tự động xóa bản ghi hết hạn miễn phí (`$0.00` WRU). |
| **DynamoDB Streams** | `StreamEnabled: true`, `StreamViewType: OLD_IMAGE` | Phát sự kiện `REMOVE` kèm toàn bộ dữ liệu cũ ngay khi DynamoDB TTL xóa vật lý bản ghi, kích hoạt Lambda `ArchiveExpiredLink` lưu dấu vết Tombstone. |
| **Encryption at Rest** | **Không khai báo `SSESpecification`** (mặc định) | DynamoDB luôn mã hóa dữ liệu lưu trữ; khi bỏ trống, bảng dùng **AWS owned key** (miễn phí, không cần quyền KMS trên Learner Lab). *Không đặt `SSEEnabled: true`:* theo tài liệu CloudFormation, giá trị `true` chuyển sang **AWS managed key (KMS) và bị tính phí KMS**, đồng thời có thể phát sinh lỗi quyền KMS cho `LabRole`. |

---

## 2. Cấu Trúc Thuộc Tính & Mô Hình Bản Ghi (Single-Table Tombstone Pattern)

Bảng `LinksTable` lưu trữ **2 trạng thái bản ghi** dùng chung khóa chính `short_id`:
1. **Bản ghi đang hoạt động (`status = "ACTIVE"`):** Lưu đầy đủ URL đích, bộ đếm lượt nhấp và mốc hết hạn TTL (nếu người dùng có chọn thời hạn).
2. **Bản ghi dấu vết đã hết hạn (`status = "EXPIRED"` – Tombstone):** Bản ghi siêu nhẹ được tạo tự động bởi `ArchiveExpiredLink` khi TTL xóa bản ghi gốc, giúp hệ thống phân biệt chính xác **`410 Gone`** (đã từng tồn tại nhưng hết hạn) với **`404 Not Found`** (chưa từng tồn tại).

| Tên thuộc tính | Kiểu DDB | Bản ghi `ACTIVE` | Bản ghi `EXPIRED` (Tombstone) | Mô tả & Ràng buộc |
| :--- | :---: | :---: | :---: | :--- |
| `short_id` *(PK)* | `S` | Bắt buộc | Bắt buộc | Mã rút gọn duy nhất (`^[a-zA-Z0-9_-]{4,16}$`). |
| `status` | `S` | `"ACTIVE"` | `"EXPIRED"` | Trạng thái vòng đời của liên kết. |
| `long_url` | `S` | Bắt buộc | *Lược bỏ* | URL gốc đã được validate & sanitize (`http`/`https`, độ dài $\le 2048$ ký tự). Lược bỏ khi hết hạn để giảm dung lượng lưu trữ. |
| `clicks` | `N` | Bắt buộc (`>= 0`) | Giữ giá trị cuối | Bộ đếm lượt chuyển hướng, cập nhật bằng phép cộng nguyên tử (`Atomic Counter`). |
| `created_at` | `S` | Bắt buộc | Giữ lại | Thời điểm khởi tạo theo chuẩn ISO-8601 UTC (ví dụ `2026-12-07T08:00:00Z`). |
| `ttl_expire` | `N` | Tùy chọn | *Lược bỏ* | Unix Epoch timestamp (giây) để DynamoDB TTL quét xóa. Nếu liên kết không đặt thời hạn, thuộc tính này **không được ghi vào item**. Bản ghi Tombstone **không đặt `ttl_expire`** để tránh bị TTL xóa lại. |
| `expired_at` | `S` | *Không có* | Bắt buộc | Thời điểm hết hạn thực tế (ISO-8601 UTC) trả về trong response `410 Gone` và trang thống kê. |

### 2.1. Ví dụ JSON Item thực tế

**Bản ghi đang hoạt động (`ACTIVE` có đặt TTL = 3600 giây):**
```json
{
  "short_id": { "S": "aB3x9Z" },
  "status": { "S": "ACTIVE" },
  "long_url": { "S": "https://hcmute.edu.vn/tin-tuc/dien-toan-dam-may" },
  "clicks": { "N": "42" },
  "created_at": { "S": "2026-12-07T08:00:00Z" },
  "ttl_expire": { "N": "1796634000" }
}
```

**Bản ghi dấu vết sau khi TTL xóa (`EXPIRED` – Tombstone):**
```json
{
  "short_id": { "S": "aB3x9Z" },
  "status": { "S": "EXPIRED" },
  "clicks": { "N": "42" },
  "created_at": { "S": "2026-12-07T08:00:00Z" },
  "expired_at": { "S": "2026-12-07T09:00:00Z" }
}
```

> **Ước tính kích thước bản ghi:**
> - Bản ghi `ACTIVE` trung bình (URL dài 100–200 ký tự): khoảng **250 – 350 bytes** (tối đa ngay cả với URL 2048 ký tự vẫn chỉ ~2.2 KB). Trong đa số lưu lượng thực tế ($\le 1\text{ KB}$), mỗi thao tác ghi chỉ tốn **1 WRU** và mỗi thao tác đọc Eventually Consistent chỉ tốn **0.5 RRU**.
> - Bản ghi `EXPIRED` (Tombstone): khoảng **130 bytes** ($\ll 1\text{ KB}$), gần như không đáng kể về chi phí lưu trữ (`$0.25 / GB-tháng`).

---

## 3. Cơ Chế 2 Lớp Xử Lý TTL & Trả Mã `410 Gone`

### 3.1. Bài toán kỹ thuật của DynamoDB TTL
Theo tài liệu chính thức của AWS, tiến trình nền (background sweeper) của DynamoDB TTL **không xóa bản ghi ngay tại giây `ttl_expire`**, mà có thể trễ từ vài phút đến **tối đa 48 giờ**. Nếu chỉ dựa vào TTL xóa bản ghi:
- **Vấn đề 1:** Trước khi TTL kịp xóa, người dùng vẫn truy cập được link đã quá hạn.
- **Vấn đề 2:** Sau khi TTL đã xóa vật lý bản ghi, bảng `LinksTable` không còn `short_id` đó nữa $\rightarrow$ API nhầm lẫn trả về `404 Not Found` thay vì `410 Gone` theo yêu cầu nâng cao của đề tài.

### 3.2. Giải pháp 2 lớp kết hợp (Kiểm tra tức thời + Tombstone qua DynamoDB Streams)

```mermaid
flowchart TD
    Req["Client: GET /{short_id}"] --> FnRed["Lambda: RedirectLink (Reserved Conc: 4)"]
    FnRed --> Upd["DynamoDB UpdateItem (ADD clicks 1, ReturnValuesOnConditionCheckFailure: ALL_OLD)"]

    Upd -->|"Condition PASS: status = ACTIVE va chua qua ttl_expire"| Ok301["HTTP 301 Moved Permanently + Location + Cache-Control: no-store"]
    Upd -->|"ConditionalCheckFailedException"| CheckItem{"Kiem tra Item trong ALL_OLD"}

    CheckItem -->|"Item rong (khong ton tai)"| Err404["HTTP 404 Not Found"]
    CheckItem -->|"status = EXPIRED hoac now >= ttl_expire"| Err410["HTTP 410 Gone (Link Expired)"]

    Sweeper["DynamoDB TTL Background Sweeper"] -->|"REMOVE Event (principalId = dynamodb.amazonaws.com)"| Stream["DynamoDB Stream (OLD_IMAGE)"]
    Stream --> FnTTL["Lambda: ArchiveExpiredLink (Reserved Conc: 1)"]
    FnTTL --> Filter{"OLD_IMAGE.status == ACTIVE?"}
    Filter -->|"Dung"| WriteTomb["PutItem Tombstone: status = EXPIRED (khong co ttl_expire)"]
    Filter -->|"Sai (da la EXPIRED)"| Skip["Bo qua - Chong vong lap vo han"]
```

### 3.3. Chi tiết triển khai tối ưu 1 Round-Trip trong `RedirectLink`

Thay vì gọi `GetItem` rồi mới gọi `UpdateItem` (tốn 2 network round-trips và 0.5 RRU + 1 WRU), hàm `RedirectLink` sử dụng **1 lệnh `UpdateItem` nguyên tử duy nhất** kết hợp tham số gốc của DynamoDB là `ReturnValuesOnConditionCheckFailure="ALL_OLD"`:

```python
response = table.update_item(
    Key={"short_id": short_id},
    UpdateExpression="ADD clicks :inc",
    ConditionExpression=(
        "attribute_exists(short_id) "
        "AND #st = :active "
        "AND (attribute_not_exists(ttl_expire) OR ttl_expire > :now)"
    ),
    ExpressionAttributeNames={"#st": "status"},
    ExpressionAttributeValues={
        ":inc": 1,
        ":active": "ACTIVE",
        ":now": int(time.time()),
    },
    ReturnValues="ALL_NEW",
    ReturnValuesOnConditionCheckFailure="ALL_OLD",
)
```

- **Nhánh thành công (Hot Path):** Tăng nguyên tử `clicks` + nhận luôn `long_url` trong `response["Attributes"]` $\rightarrow$ Trả `301 Moved Permanently`. Tổng chi phí đúng **1 WRU**, độ trễ tối thiểu.
- **Nhánh lỗi điều kiện (`ConditionalCheckFailedException`):**
  - Nếu `e.response.get("Item")` không tồn tại $\rightarrow$ Trả **`404 Not Found`**.
  - Nếu `Item` tồn tại (do `status == "EXPIRED"` hoặc `ttl_expire <= now`) $\rightarrow$ Trả **`410 Gone`** kèm `expired_at`.
  - Với bản ghi `ACTIVE` đã quá `ttl_expire` nhưng chưa bị TTL xóa, `expired_at` được tính từ `ttl_expire` (đổi epoch sang ISO-8601 UTC).

> **Lưu ý khi lập trình `redirect.py` (T2.5):**
> 1. `Item` trong `ClientError.response` là định dạng **AttributeValue thô** của DynamoDB (ví dụ `{"status": {"S": "EXPIRED"}}`), khác với `response["Attributes"]` của nhánh thành công do `Table` resource đã chuyển sang kiểu Python. Cần đọc theo dạng `item["status"]["S"]` hoặc dùng `boto3.dynamodb.types.TypeDeserializer`.
> 2. Tham số `ReturnValuesOnConditionCheckFailure` yêu cầu boto3 đủ mới; kiểm tra `boto3.__version__` trong runtime Lambda Python 3.12 trước khi dựa vào nó, nếu thiếu thì đóng gói boto3 kèm hàm.
> 3. Chỉ bắt đúng `ConditionalCheckFailedException`; các `ClientError` khác (throttle, quyền) phải ném lại để trả `500` và ghi log, không được nhầm thành `404`/`410`.

### 3.4. Cơ chế chống vòng lặp vô hạn trong `ArchiveExpiredLink`
Khi nhận batch bản ghi từ DynamoDB Stream (`OLD_IMAGE`), `ArchiveExpiredLink` kiểm tra **3 điều kiện bắt buộc**:
1. `record["eventName"] == "REMOVE"`
2. `record.get("userIdentity", {}).get("principalId") == "dynamodb.amazonaws.com"` *(chỉ xử lý các bản ghi bị xóa bởi tiến trình TTL, không xử lý khi admin xóa tay)*.
3. `old_image.get("status", {}).get("S") == "ACTIVE"` *(bỏ qua mọi bản ghi đã ở trạng thái `EXPIRED`)*.

Bản ghi Tombstone khi ghi ngược vào `LinksTable` **không gán `ttl_expire`** và sử dụng `ConditionExpression="attribute_not_exists(short_id)"` để đảm bảo tính lũy đẳng (idempotent) nếu Lambda có retry sự kiện Stream. Giá trị `expired_at` của Tombstone được lấy từ `OLD_IMAGE.ttl_expire` (thời điểm hết hạn theo thiết kế), không phải thời điểm tiến trình TTL xóa vật lý.

**Lọc sự kiện ngay tại Event Source Mapping (giảm số lần gọi Lambda):** ngoài kiểm tra trong code, nên khai báo `FilterCriteria` cho Stream trong `template.yaml` (T2.4) để Lambda chỉ được gọi với các bản ghi bị TTL xóa:

```yaml
Events:
  TTLStream:
    Type: DynamoDB
    Properties:
      Stream: !GetAtt LinksTable.StreamArn
      StartingPosition: TRIM_HORIZON
      BatchSize: 10
      FilterCriteria:
        Filters:
          - Pattern: '{"eventName": ["REMOVE"], "userIdentity": {"type": ["Service"], "principalId": ["dynamodb.amazonaws.com"]}}'
```

*(Bộ lọc này không thay thế 3 điều kiện trong code ở trên; giữ cả hai để an toàn và để giải thích được khi vấn đáp.)*

---

## 4. Ma Trận Access Patterns & Chi Phí Đơn Vị DynamoDB

| Access Pattern | Hàm Lambda gọi | Lệnh DynamoDB | Condition / Consistency | Mức tiêu thụ ước tính ($\le 1\text{ KB}$) |
| :--- | :--- | :--- | :--- | :--- |
| **AP1:** Tạo link rút gọn mới | `CreateLink` (`POST /links`) | `PutItem` | `attribute_not_exists(short_id)` (chống ghi đè cả link `ACTIVE` và Tombstone `EXPIRED`) | **1 WRU** |
| **AP2:** Chuyển hướng & tăng đếm | `RedirectLink` (`GET /{short_id}`) | `UpdateItem` | `status = ACTIVE` & `ttl_expire > now`, `ReturnValuesOnConditionCheckFailure = ALL_OLD` | **1 WRU** *(1 round-trip duy nhất)* |
| **AP3:** Tra cứu thống kê link | `GetStats` (`GET /{short_id}/stats`) | `GetItem` | Eventually Consistent (`ConsistentRead=False`) | **0.5 RRU** |
| **AP4:** TTL tự xóa bản ghi hết hạn | *DynamoDB Internal* | Background TTL Delete | `now >= ttl_expire` | **0 WRU (`$0.00`)** |
| **AP5:** Lưu Tombstone sau TTL | `ArchiveExpiredLink` (Stream) | `PutItem` | `attribute_not_exists(short_id)` | **0 RRU đọc Stream** + **1 WRU** ghi Tombstone |
