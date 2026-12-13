# KẾ HOẠCH & HƯỚNG DẪN CHI TIẾT PHẦN VIỆC TUẦN 2 — NGUYỄN ĐẶNG CAO TƯỜNG (`24110375`)

- **Trụ cột Cloud phụ trách:** Cloud Data (DynamoDB TTL & Streams), Serverless Redirect (`301` / `410 Gone`) & Observability (CloudWatch Throttling)
- **Môi trường:** AWS Learner Lab (`us-east-1`, Account `735566488943`, `Role: LabRole`)
- **Mục tiêu thời lượng:** **10.0 giờ** *(đạt yêu cầu $\ge 8.0$ giờ/tuần)*
- **Tài liệu liên quan:** [week2-plan.md](./week2-plan.md) | [dynamodb-schema.md](./architecture/dynamodb-schema.md) | [api-redirect-draft.md](./architecture/api-redirect-draft.md) | [s3-frontend-wireframe.md](./architecture/s3-frontend-wireframe.md)

---

## PHẦN A: CÁC VIỆC CẦN THỐNG NHẤT & PHỐI HỢP VỚI TIẾN (`[PHỐI HỢP]`)

Những hạng mục dưới đây ảnh hưởng trực tiếp tới giao tiếp giữa 2 nhánh hoặc dùng chung file/tài khoản AWS, cần trao đổi và chốt với **Nguyễn Thành Tiến (`24110352`)** để tránh xung đột code và đè stack:

### A1. Thống nhất hợp đồng API & Schema (Đầu Ngày 1 — 30 phút, làm trước khi code)
Chốt **4 điểm đang lệch** từ Tuần 1 giữa `api-contract.md` và `dynamodb-schema.md`:
1. **Kiểu dữ liệu `created_at` và `expired_at`:** `api-contract.md` đang dùng Unix epoch (`Number`), còn `dynamodb-schema.md` dùng ISO-8601 (`String`). Chốt 1 kiểu duy nhất cho cả Backend và Frontend *(đề xuất: `ISO-8601 UTC` cho `created_at`/`expired_at`; riêng `ttl_expire` **bắt buộc** là `Number` Unix epoch cho DynamoDB TTL)*.
2. **Regex `short_id`:** Chốt chung 1 biểu thức giữa `^[A-Za-z0-9]{6,12}$` và `^[a-zA-Z0-9_-]{4,16}$` để cả `CreateLink`, `RedirectLink` và `GetStats` validate giống nhau.
3. **Response `GET /{short_id}/stats` khi link hết hạn:** Thống nhất trả **`410 Gone`** kèm `clicks` lịch sử và `expired_at` trong JSON body để Card 2 Frontend hiển thị được số click trước khi hết hạn.
4. **Cấu trúc dùng chung trong `backend/common/`:** Chốt tên hàm/module helper trả response (`responses.py`) và CORS headers để không viết trùng nhau.

### A2. Đồng bộ tên tài nguyên & biến môi trường trong `template.yaml` (Ngày 1)
- Chờ Tiến đẩy khung `AWS::Serverless::Api` (ví dụ Logical ID `ShortenerApi`, Stage `Prod`) và biến `TABLE_NAME: !Ref LinksTable` trong `Globals.Function.Environment.Variables` lên `main`.
- Tường chạy `git pull --rebase origin main` trước khi thêm `RedirectFunction` và `ArchiveExpiredLinkFunction` vào `template.yaml` để không bị merge conflict.
- Cả 2 đối chiếu tổng `ReservedConcurrentExecutions` toàn stack: `Create (2) + Stats (2) + Redirect (4) + TTLStream (1) = 9 <= 10`.

### A3. Phối hợp dùng chung tài khoản Learner Lab `735566488943` khi deploy & test TTL (Ngày 4–5)
- Nhóm dùng chung 1 tài khoản Learner Lab → trước khi chạy `sam deploy` hoặc `sam delete`, báo nhau khung giờ để không ghi đè stack `serverless-url-shortener`.
- **Quan trọng cho bài test `410 Gone` Lớp 2:** Cuối Ngày 4, sau khi Tường tạo 2–3 link có `ttl_seconds = 60`, thống nhất với Tiến **không chạy `sam delete` ngay trong tối Ngày 4** (hoặc giữ stack đủ lâu trong phiên Lab) để DynamoDB TTL Background Sweeper kịp quét xóa bản ghi và kích hoạt `ArchiveExpiredLink`.

### A4. Ghép Card 2 vào khung `frontend/` của Tiến (Ngày 5)
- Chờ Tiến tạo xong khung `frontend/index.html`, `frontend/style.css`, `frontend/config.js` (biến `API_BASE_URL`) và script `scripts/deploy_frontend.ps1`.
- Thống nhất ID các phần tử DOM của Card 2 (ô nhập `short_id`, nút tra cứu, vùng hiển thị kết quả/cảnh báo `410 Gone`) để Tường viết logic trong `frontend/app.js` không đụng phần Card 1 của Tiến.

### A5. Phối hợp chạy Light Load Test, Cleanup & Chốt hồ sơ Tuần 2 (Ngày 6–7)
- **Ngày 6 (Light Load Test):** Cả 2 chạy chung 1 phiên bắn tải (30–50 request đồng thời với `allow_redirects=False`):
  - Tường theo dõi CloudWatch Metrics `Throttles` và `ConcurrentExecutions` của `RedirectFunction`, kiểm chứng mã client nhận (`429` hay `500`).
  - Tiến theo dõi API Gateway `4XXError`/`5XXError` và CloudWatch Logs của `CreateLink`/`GetStats`.
- **Ngày 7 (Cleanup & Báo cáo):** Cùng rà soát `sam delete` (xóa rỗng S3 bucket trước nếu cần), đối chiếu ảnh minh chứng trong `docs/evidence/week2/` (đều có `Account ID`, `us-east-1`, thời gian), cập nhật `docs/worklogs/worklog-week2.md` và review chéo Báo cáo Tuần 2.

---

## PHẦN B: CÁC VIỆC TƯỜNG TỰ LÀM ĐỘC LẬP (`[TỰ LÀM]`)

Các đầu việc dưới đây Tường chủ động thực hiện hoàn toàn trên nhánh chuyên môn Cloud Data/TTL & Redirect:

### B1. Gộp đặc tả `GET /{short_id}` vào `api-contract.md` (`0.5h` — Ngày 1)
- Đưa nội dung từ `docs/architecture/api-redirect-draft.md` vào mục 3.2 của `docs/architecture/api-contract.md` theo đúng các điểm đã chốt ở mục **A1**.

### B2. Khai báo IaC 2 hàm Lambda & DynamoDB Stream Trigger (`T2.4` — `2.5h` — Ngày 1)
Bổ sung vào `template.yaml`:
1. **`RedirectFunction` (`AWS::Serverless::Function`):**
   - `CodeUri: backend/` | `Handler: redirect.lambda_handler`
   - `Role: !Sub "arn:aws:iam::${AWS::AccountId}:role/LabRole"` *(không tạo IAM Role mới)*
   - `ReservedConcurrentExecutions: !Ref RedirectConcurrency` *(mặc định `4`)*
   - `Events`: `Type: Api`, `RestApiId: !Ref ShortenerApi`, `Path: /{short_id}`, `Method: get`.
2. **`ArchiveExpiredLinkFunction` (`AWS::Serverless::Function`):**
   - `CodeUri: backend/` | `Handler: ttl_archive.lambda_handler`
   - `Role: !Sub "arn:aws:iam::${AWS::AccountId}:role/LabRole"`
   - `ReservedConcurrentExecutions: !Ref StreamConcurrency` *(mặc định `1`)*
   - `Events`:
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
3. **Kiểm tra cục bộ:**
   ```powershell
   .venv\Scripts\cfn-lint.exe template.yaml
   sam validate --lint
   ```

### B3. Lập trình `backend/redirect.py` (`T2.5` — `1.5h` — Ngày 2)
Triển khai luồng **1 round-trip** tới DynamoDB:
1. Đọc `short_id` từ `event["pathParameters"]["short_id"]`, `strip()` và validate fail-fast theo regex đã chốt $\rightarrow$ sai trả ngay `400 INVALID_SHORT_ID` (không gọi DynamoDB).
2. Gọi `table.update_item(...)`:
   - `UpdateExpression="ADD clicks :inc"`
   - `ConditionExpression="attribute_exists(short_id) AND #st = :active AND (attribute_not_exists(ttl_expire) OR ttl_expire > :now)"`
   - `ReturnValues="ALL_NEW"`
   - `ReturnValuesOnConditionCheckFailure="ALL_OLD"`
3. **Nhánh thành công:** Trả `301` với body `""` và headers bắt buộc:
   - `Location: <long_url>`
   - `Cache-Control: no-store, no-cache, must-revalidate, max-age=0`
   - `Pragma: no-cache`
   - `Access-Control-Allow-Origin: *`
4. **Nhánh lỗi (`ClientError`):**
   - Nếu `Code == "ConditionalCheckFailedException"`:
     - Lấy `old_item = e.response.get("Item")`.
     - Nếu rỗng $\rightarrow$ trả `404 LINK_NOT_FOUND`.
     - Nếu có `old_item` $\rightarrow$ giải mã bằng `boto3.dynamodb.types.TypeDeserializer` (vì `e.response["Item"]` là định dạng AttributeValue thô `{"S": ...}`, khác với `response["Attributes"]`), lấy `expired_at` (hoặc quy đổi từ `ttl_expire` nếu `status == "ACTIVE"`) và trả **`410 Gone`** kèm `Cache-Control: no-store`.
   - Các `ClientError` khác (throttle, quyền...) $\rightarrow$ log lỗi và trả `500 INTERNAL_SERVER_ERROR`.

### B4. Lập trình `backend/ttl_archive.py` (`T2.5` — `0.75h` — Ngày 3)
Duyệt từng `record` trong `event.get("Records", [])`:
1. Kiểm tra đủ **3 điều kiện chống vòng lặp**:
   - `record.get("eventName") == "REMOVE"`
   - `record.get("userIdentity", {}).get("principalId") == "dynamodb.amazonaws.com"`
   - `old_image.get("status", {}).get("S") == "ACTIVE"`
2. Ghi Tombstone vào `LinksTable` bằng `put_item`:
   - Thuộc tính: `short_id`, `status = "EXPIRED"`, `clicks`, `created_at`, `expired_at` (tính từ `OLD_IMAGE.ttl_expire`).
   - **Không ghi** `long_url` và **không ghi** `ttl_expire`.
   - Dùng `ConditionExpression="attribute_not_exists(short_id)"`; bắt `ConditionalCheckFailedException` và bỏ qua an toàn (idempotent khi Lambda retry).

### B5. Viết Unit Tests & Chạy `pytest` (`T2.5` — `0.75h` — Ngày 3)
- Tạo `tests/unit/test_redirect.py`: test đủ nhánh `400`, `301` (kiểm tra `Location` + `Cache-Control: no-store`), `404`, `410` (hết hạn tức thời + Tombstone `EXPIRED`), `500` (lỗi DynamoDB khác).
- Tạo `tests/unit/test_ttl_archive.py`: test bỏ qua `INSERT`/`MODIFY`, bỏ qua xóa tay, bỏ qua bản ghi đã `EXPIRED`, ghi đúng Tombstone không có `ttl_expire`, và không crash khi retry trùng `short_id`.
- Chạy:
  ```powershell
  .venv\Scripts\pytest.exe tests/unit -v
  ```

### B6. Thực nghiệm `301`, `clicks` và 2 lớp `410 Gone` trên AWS (`T2.6` — `1.5h` — Ngày 4–5)
1. **Kiểm tra `301` & Atomic Counter (Ngày 4):**
   ```powershell
   curl.exe -i "https://<api-id>.execute-api.us-east-1.amazonaws.com/Prod/<short_id>"
   ```
   Gọi 3 lần (không dùng `-L`) $\rightarrow$ chụp ảnh `301` + `Cache-Control: no-store` và kiểm tra `clicks = 3` trên DynamoDB Console.
2. **Kiểm tra `410 Gone` Lớp 1 — Hết hạn tức thời (Ngày 4):**
   - Tạo link với `ttl_seconds = 60`, đợi > 60 giây, gọi `curl.exe -i` $\rightarrow$ chụp ảnh `HTTP/1.1 410 Gone`.
3. **Kiểm tra `410 Gone` Lớp 2 — TTL xóa vật lý + Stream Tombstone (Cuối Ngày 4 $\rightarrow$ Ngày 5):**
   - Tạo sẵn 2–3 link `ttl_seconds = 60` và chờ DynamoDB Background Sweeper quét xóa.
   - Chụp đủ **4 minh chứng** (rõ `Account ID`, `Region: us-east-1`, đồng hồ):
     1. CloudWatch metric `TimeToLiveDeletedItemCount` của `LinksTable`.
     2. CloudWatch Logs của `ArchiveExpiredLinkFunction` xử lý sự kiện `REMOVE`.
     3. DynamoDB Console (`Explore items`) hiển thị bản ghi Tombstone `status = EXPIRED` (không có `ttl_expire`).
     4. Terminal chạy `curl.exe -i` gọi lại đúng `short_id` đó trả **`HTTP/1.1 410 Gone`**.

### B7. Hoàn thiện Card 2 trong `frontend/app.js` (`T2.6` — `1.0h` — Ngày 5)
- Implement logic tra cứu `GET ${API_BASE_URL}/${shortId}/stats` (hỗ trợ nhập `short_id` hoặc dán nguyên link rút gọn).
- Hiển thị đúng 4 trạng thái theo `s3-frontend-wireframe.md`:
  - `200 ACTIVE` (xanh lá + đồng hồ đếm ngược TTL).
  - `410 Gone` (khung đỏ đậm + `expired_at` + `clicks` lịch sử).
  - `404 Not Found` (xám đậm).
  - `429`/`500`/lỗi mạng (thông báo hệ thống đang chạm giới hạn tải).
- Test trực tiếp trên URL S3 Static Website sau khi sync.

---

## LỊCH TRÌNH GỢI Ý THEO NGÀY CHO TƯỜNG

| Ngày | Đầu việc | Loại | Thời lượng |
| :---: | :--- | :---: | :---: |
| **Ngày 1** | Chốt hợp đồng API/Schema với Tiến (**A1**) $\rightarrow$ Gộp `api-redirect-draft.md` (**B1**) $\rightarrow$ Thêm 2 Lambda vào `template.yaml` (**A2**, **B2**) và chạy `sam validate --lint`. | `[PHỐI HỢP]` + `[TỰ LÀM]` | `3.0h` |
| **Ngày 2** | Code `backend/redirect.py` (**B3**). | `[TỰ LÀM]` | `1.5h` |
| **Ngày 3** | Code `backend/ttl_archive.py` (**B4**) + viết & chạy `pytest` Unit Tests (**B5**). | `[TỰ LÀM]` | `1.5h` |
| **Ngày 4** | Test live `301`, `clicks`, `410 Gone` Lớp 1 trên AWS; tạo sẵn link TTL ngắn chờ Sweeper xóa (**A3**, **B6**). | `[PHỐI HỢP]` + `[TỰ LÀM]` | `1.0h` |
| **Ngày 5** | Ghép & code Card 2 Frontend (**A4**, **B7**); chụp bộ 4 minh chứng `410 Gone` Lớp 2 trên AWS (**B6**). | `[PHỐI HỢP]` + `[TỰ LÀM]` | `1.5h` |
| **Ngày 6** | Chạy Light Load Test cùng Tiến; chụp CloudWatch `Throttles` & `ConcurrentExecutions` (**A5**). | `[PHỐI HỢP]` | `1.0h` |
| **Ngày 7** | Phối hợp `sam delete` Cleanup, chụp ảnh sạch tài nguyên/credit & cập nhật `worklog-week2.md` (**A5**). | `[PHỐI HỢP]` | `0.5h` |
| | **Tổng cộng** | | **`10.0 giờ`** |

---

## GỢI Ý NHỊP COMMIT TỰ NHIÊN TRÊN `main` & CHECKLIST CÁ NHÂN

### Nhịp commit gợi ý (chạy `git pull --rebase origin main` trước khi push)
1. `gop api-redirect-draft vao api-contract va chot schema`
2. `them RedirectFunction va ArchiveExpiredLink vao template.yaml`
3. `code ban dau ham redirect 1 round-trip`
4. `fix giai ma AttributeValue ALL_OLD trong redirect.py`
5. `code ham ttl_archive tao tombstone 410 gone`
6. `them unit test cho redirect va ttl_archive`
7. `them phan tra cuu thong ke va hien thi 410 gone tren frontend`
8. `cap nhat worklog va minh chung tuan 2`

### Checklist nghiệm thu cá nhân của Tường
- [ ] `cfn-lint` & `sam validate --lint` pass, 2 hàm dùng `LabRole` (`Redirect=4`, `TTLStream=1`).
- [ ] `pytest tests/unit` pass toàn bộ case `301`/`400`/`404`/`410`/`500` và Stream chống vòng lặp.
- [ ] Có đủ ảnh minh chứng (rõ `Account ID`, `us-east-1`, giờ) cho: `301` + `clicks` tăng, `410 Gone` Lớp 1, bộ 4 ảnh `410 Gone` Lớp 2 (TTL xóa + Tombstone), và CloudWatch `Throttles` trong Light Load Test.
- [ ] Card 2 trên S3 Static Website hiển thị rõ `ACTIVE`, `410 Gone` và `404`.
- [ ] Đã phối hợp `sam delete` sạch tài nguyên và điền đủ `docs/worklogs/worklog-week2.md` + `docs/ai-usage-log.md`.
