# KẾ HOẠCH PHÂN CHIA CÔNG VIỆC TUẦN 2 (WEEK 2 EXECUTION PLAN)
## Giai đoạn: Triển khai tính năng cốt lõi, Bảo mật Input & Cơ chế `410 Gone`

- **Đề tài:** Serverless URL Shortener Service (Đợt 2 – HK1 2026–2027)
- **Môn học:** Điện toán đám mây (Cloud Computing) – GVHD: TS. Huỳnh Xuân Phụng
- **Thành viên:**
  - **Nguyễn Thành Tiến** (`24110352`) – Trụ cột: **Cloud Ingress, API Gateway, Security Input & S3 Hosting**
  - **Nguyễn Đặng Cao Tường** (`24110375`) – Trụ cột: **Cloud Data, DynamoDB TTL/Streams & Serverless Redirect**
- **Môi trường triển khai:** AWS Learner Lab (`us-east-1`, Account `735566488943`, IAM Role duy nhất: `LabRole`)
- **Quy ước Tagging bắt buộc:** `Project = ServerlessURLShortener`, `Owner = 24110352_24110375`
- **Ngân sách Lambda Reserved Concurrency ($\le 10$):** `CreateLink = 2`, `GetStats = 2`, `RedirectLink = 4`, `ArchiveExpiredLink = 1` (**Tổng = 9**)
- **Cam kết thời lượng:** $\ge 8.0$ giờ/tuần/thành viên (kế hoạch: **9.5 – 10.0 giờ/người**)

---

## 1. NGUYÊN TẮC PHÂN CHIA ĐẢM BẢO CẢ 2 ĐỀU LÀM ĐIỆN TOÁN ĐÁM MÂY

Cả hai thành viên đều trực tiếp viết **IaC (`template.yaml`)**, lập trình **AWS Lambda**, cấu hình dịch vụ AWS, tự chạy **`sam build && sam deploy`** trên `us-east-1`, kiểm chứng trên **AWS Console/CloudWatch** và dọn dẹp tài nguyên. Công việc được chia theo **2 nhánh Serverless dọc ngang nhau**:

| Thành viên | Trụ cột Cloud Tuần 2 | Dịch vụ AWS trực tiếp triển khai & vận hành |
| :--- | :--- | :--- |
| **Nguyễn Thành Tiến** (`24110352`) | **Ingress, API, Security Input & S3 Hosting** | `AWS::Serverless::Api` (CORS, Stage `Prod`, Tags), Lambda `CreateLink` (`Conc=2`) & `GetStats` (`Conc=2`) dùng `LabRole`, S3 Static Website + `aws s3 sync`, CloudFormation Outputs, API Gateway/Lambda CloudWatch Logs |
| **Nguyễn Đặng Cao Tường** (`24110375`) | **Data, DynamoDB TTL/Streams & Redirect** | DynamoDB `LinksTable` (TTL `ttl_expire`, Stream `OLD_IMAGE`), Event Source Mapping (`FilterCriteria`), Lambda `RedirectLink` (`Conc=4`) & `ArchiveExpiredLink` (`Conc=1`) dùng `LabRole`, CloudWatch Metrics (`Throttles`, `TimeToLiveDeletedItemCount`) |

---

## 2. VIỆC CẦN ĐỒNG BỘ NGAY ĐẦU TUẦN 2 (TRƯỚC KHI CODE)

1. **Chốt thống nhất hợp đồng giữa `docs/architecture/api-contract.md` và `docs/architecture/dynamodb-schema.md`:**
   - **Kiểu dữ liệu `created_at` và `expired_at`:** `api-contract.md` đang ghi Unix epoch (`Number`), còn `dynamodb-schema.md` đang ghi ISO-8601 (`String`) $\rightarrow$ chốt dùng chung **1 kiểu duy nhất** (riêng `ttl_expire` bắt buộc là `Number` Unix epoch để DynamoDB TTL hoạt động).
   - **Định dạng `short_id`:** `api-contract.md` ghi `^[A-Za-z0-9]{6,12}$`, còn `dynamodb-schema.md` ghi `^[a-zA-Z0-9_-]{4,16}$` $\rightarrow$ chốt chung 1 regex duy nhất cho cả Validator, Redirect và Stats.
   - **Gộp tài liệu:** Gộp `docs/architecture/api-redirect-draft.md` vào `docs/architecture/api-contract.md`.
2. **Hoàn tất bộ công cụ Cloud trên máy Tiến:**
   - Cài đặt **AWS CLI v2** và **AWS SAM CLI**, cấu hình credentials Learner Lab và xác nhận chạy thành công `aws sts get-caller-identity` để Tiến trực tiếp `sam validate`, `sam build`, `sam deploy`, `aws s3 sync` trên máy cá nhân.
3. **Quy ước dùng chung 1 tài khoản Learner Lab (`735566488943`):**
   - Trước khi chỉnh sửa/push lên `main`, luôn chạy `git pull --rebase origin main`.
   - Khi deploy lên stack `serverless-url-shortener` trên `us-east-1`, báo nhau khung giờ chạy để không ghi đè thay đổi của nhau.

---

## 3. BẢNG PHÂN CÔNG CHI TIẾT THEO ĐẦU VIỆC

### 3.1. Nguyễn Thành Tiến (`24110352`) — Tổng dự kiến: `9.5 giờ`

| Mã việc | Nội dung công việc | Giờ | Sản phẩm đầu ra (Deliverables) |
| :--- | :--- | :---: | :--- |
| **T2.1** | **IaC Ingress & Compute (`template.yaml`):** Cài AWS CLI v2 + SAM CLI; khai báo `AWS::Serverless::Api` (CORS, Stage `Prod`, Tags), `CreateLinkFunction` (`ReservedConc=2`), `GetStatsFunction` (`ReservedConc=2`) dùng `LabRole`, biến môi trường `TABLE_NAME` và Output `ApiEndpoint`. | 3.0h | Phần IaC API Gateway & 2 hàm Lambda trong `template.yaml`, `sam validate` pass |
| **T2.2** | **Backend Security & API (`Create` / `Stats`):** Lập trình `backend/common/validators.py` (validate/sanitize URL `http`/`https`, $\le 2048$ ký tự, chặn control chars, `localhost`/private IP, chống vòng lặp `execute-api`, kiểm tra `ttl_seconds`), `backend/common/responses.py`, `backend/create.py` (`PutItem` + `attribute_not_exists(short_id)` + retry), `backend/stats.py`; viết Unit Tests. | 3.0h | `validators.py`, `responses.py`, `create.py`, `stats.py` + `tests/unit/` pass (`pytest`) |
| **T2.3** | **S3 Static Website & Deploy AWS:** Xây dựng giao diện tạo link rút gọn (có chọn TTL) trong `frontend/`; viết script `scripts/deploy_frontend.ps1` tự đọc `ApiEndpoint` từ CloudFormation Outputs và chạy `aws s3 sync`; trực tiếp chạy `sam build && sam deploy` lên `us-east-1`, test live `POST /links` (`201`/`400`) & `GET /{short_id}/stats` (`200`/`404`), chụp minh chứng Console. | 2.0h | `frontend/` (phần tạo link), `scripts/deploy_frontend.ps1`, ảnh Console Stack/API GW/S3/Tags/Concurrency |
| **T2.7a** | **Phối hợp Light Load Test, Cleanup & Worklog:** Cùng Tường chạy Light Load Test (30–50 req đồng thời), theo dõi API Gateway `4XX`/`5XX` & CloudWatch Logs của `CreateLink`/`GetStats`; cùng chạy `sam delete` và hoàn thiện `worklog-week2.md`. | 1.5h | Minh chứng Light Load Test + `docs/worklogs/worklog-week2.md` |

### 3.2. Nguyễn Đặng Cao Tường (`24110375`) — Tổng dự kiến: `10.0 giờ`

| Mã việc | Nội dung công việc | Giờ | Sản phẩm đầu ra (Deliverables) |
| :--- | :--- | :---: | :--- |
| **T2.4** | **IaC Data/TTL & Compute (`template.yaml`):** Gộp `api-redirect-draft.md` vào `api-contract.md`; khai báo `RedirectFunction` (`ReservedConc=4`) và `ArchiveExpiredLinkFunction` (`ReservedConc=1`, Event Source Mapping từ `LinksTable.StreamArn` kèm `FilterCriteria` chỉ nhận `REMOVE` từ `dynamodb.amazonaws.com`) dùng `LabRole`; chạy `cfn-lint` & `sam validate --lint`. | 3.0h | Phần IaC 2 hàm Lambda & Stream Trigger trong `template.yaml`, lint sạch |
| **T2.5** | **Backend Redirect & TTL Tombstone:** Lập trình `backend/redirect.py` (1 round-trip `UpdateItem` atomic `ADD clicks :inc` + `ReturnValuesOnConditionCheckFailure="ALL_OLD"`, trả `301` + `Cache-Control: no-store`, hoặc `404` / `410 Gone`) và `backend/ttl_archive.py` (kiểm tra đủ 3 điều kiện chống vòng lặp, ghi Tombstone `status = EXPIRED` không có `ttl_expire`); viết Unit Tests. | 3.0h | `redirect.py`, `ttl_archive.py` + `tests/unit/` pass (`pytest`) |
| **T2.6** | **UI Thống kê & Thực nghiệm `410 Gone` trên AWS:** Hoàn thiện phần giao diện tra cứu thống kê và hiển thị trạng thái `410 Expired` trên `frontend/`; test live `GET /{short_id}` (`301` + tăng `clicks`); tạo link `ttl_seconds = 60` chứng minh **cả 2 lớp `410 Gone`** (hết hạn tức thời + sau khi DynamoDB TTL xóa vật lý và Stream tạo Tombstone). | 2.5h | `frontend/` (phần thống kê/`410`), ảnh minh chứng `HTTP 410 Gone`, `TimeToLiveDeletedItemCount`, CloudWatch Logs `ArchiveExpiredLink` & Tombstone |
| **T2.7b** | **Phối hợp Light Load Test, Cleanup & Worklog:** Cùng Tiến chạy Light Load Test vượt ngưỡng Reserved Concurrency, theo dõi & chụp CloudWatch Metrics `Throttles` và `ConcurrentExecutions`; kiểm tra chéo commit, cùng `sam delete` và cập nhật `worklog-week2.md`. | 1.5h | Ảnh CloudWatch `Throttles` + `docs/worklogs/worklog-week2.md` |

---

## 4. LỊCH TRÌNH PHỐI HỢP THEO NGÀY (NGÀY 1 $\rightarrow$ NGÀY 7)

| Ngày | Nguyễn Thành Tiến (`24110352`) | Nguyễn Đặng Cao Tường (`24110375`) | Điểm đồng bộ (Sync) |
| :---: | :--- | :--- | :--- |
| **Ngày 1** | Cài AWS CLI v2 & SAM CLI; viết phần API Gateway + `CreateLink` + `GetStats` vào `template.yaml`. | Gộp `api-redirect-draft.md`; viết phần `RedirectLink` + `ArchiveExpiredLink` (Stream `FilterCriteria`) vào `template.yaml`; chạy `sam validate --lint`. | **Họp 30p:** Chốt kiểu `created_at`/`expired_at`, regex `short_id` & `TABLE_NAME`. |
| **Ngày 2** | Code `backend/common/validators.py`, `responses.py` và khung `create.py`. | Code `backend/redirect.py` (1 round-trip `UpdateItem` + xử lý `ALL_OLD`). | Push commit nhỏ lên `main`, tránh sửa trùng file `common/`. |
| **Ngày 3** | Hoàn thiện `create.py`, `stats.py` + viết & chạy `pytest` Unit Tests. | Code `backend/ttl_archive.py` + viết & chạy `pytest` Unit Tests cho `301`/`404`/`410`/Stream. | Toàn bộ `pytest tests/unit` pass 100%. |
| **Ngày 4** | Chạy `sam build && sam deploy` lên `us-east-1`; test live `POST /links` (`201`/`400`), `GET /stats`; chụp ảnh Console Stack/API GW/Concurrency/Tags. | Test live `GET /{short_id}` (`301` + `clicks`); tạo link `ttl_seconds = 60` test lớp 1 `410 Gone` và để sẵn vài link TTL ngắn chờ DynamoDB Sweeper xóa vật lý. | Stack chạy ổn định trên `us-east-1`. |
| **Ngày 5** | Làm giao diện tạo link trong `frontend/` + viết `scripts/deploy_frontend.ps1` (`aws s3 sync`); test gọi API từ S3 Website (fix CORS nếu có). | Hoàn thiện giao diện thống kê & `410 Expired` trong `frontend/`; kiểm tra & chụp minh chứng DynamoDB TTL đã xóa bản ghi gốc + Tombstone + `HTTP 410 Gone`. | Frontend trên S3 kết nối thông suốt với API Gateway. |
| **Ngày 6** | **Phối hợp Light Load Test:** Theo dõi API Gateway `4XX`/`5XX` & CloudWatch Logs `CreateLink`/`GetStats`. | **Phối hợp Light Load Test:** Theo dõi & chụp CloudWatch Metrics `Throttles` & `ConcurrentExecutions`. | Có đủ minh chứng hiện tượng Throttling. |
| **Ngày 7** | Chạy `sam delete` dọn stack/S3; cập nhật phần việc vào `worklog-week2.md`, `ai-usage-log.md` và ghép Báo cáo Tuần 2. | Kiểm tra sạch tài nguyên + chi phí Learner Lab (`docs/evidence/week2/`); cập nhật `worklog-week2.md` và review chéo Báo cáo Tuần 2. | Chốt hồ sơ Tuần 2 & xác nhận không còn tài nguyên tồn đọng. |

---

## 5. QUY TẮC GIT & CHECKLIST NGHIỆM THU TUẦN 2

### Quy tắc Git (bám sát `ROADMAP.md`)
- Làm việc trực tiếp trên nhánh `main`, luôn `git pull --rebase origin main` trước khi push.
- Giữ lịch sử **"commit dơ" tự nhiên**: mỗi thành viên tự commit phần việc của mình theo từng bước nhỏ (code nháp $\rightarrow$ test $\rightarrow$ fix bug CORS/DynamoDB/TTL), không gộp 1 cục lớn, không dùng commit message hoa mỹ kiểu AI.

### Checklist nghiệm thu & Minh chứng (`docs/evidence/week2/`)
- [ ] Mọi ảnh chụp màn hình AWS Console/CLI hiển thị rõ **`Account ID` (`735566488943`)**, **`Region: us-east-1`** và **thời gian thực tế**.
- [ ] `template.yaml` deploy thành công bằng `sam deploy`, dùng 100% `LabRole`, đủ Tag `Project`/`Owner`, tổng Lambda Concurrency $= 9 \le 10$.
- [ ] `POST /links` chặn thành công URL sai định dạng / `javascript:` / `localhost` / > 2048 ký tự với mã `400 Bad Request`.
- [ ] `GET /{short_id}` trả đúng `301 Moved Permanently`, `Cache-Control: no-store` và tăng `clicks` trong DynamoDB.
- [ ] Có minh chứng thực tế trên AWS cho cả 2 lớp **`410 Gone`** (hết hạn tức thời và sau khi DynamoDB TTL xóa + Stream ghi Tombstone).
- [ ] S3 Static Website tạo link, xem thống kê và hiển thị trạng thái `410 Expired` hoạt động bình thường.
- [ ] Có ảnh chụp Light Load Test ghi nhận hiện tượng **Lambda Throttling** trên CloudWatch.
- [ ] Hoàn thành `docs/worklogs/worklog-week2.md`, cập nhật `docs/ai-usage-log.md` và đã chạy `sam delete` dọn sạch tài nguyên cuối tuần.
