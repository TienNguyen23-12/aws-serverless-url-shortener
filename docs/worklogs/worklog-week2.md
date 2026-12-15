# NHẬT KÝ LÀM VIỆC TUẦN 2 (WORKLOG – WEEK 2)
## Giai đoạn: Triển khai hạ tầng Serverless IaC, Core API, Cơ chế `410 Gone` & Kiểm thử thực tế

- **Môn học:** Điện toán đám mây (Cloud Computing) – Đợt 2, HK1 2026–2027
- **Giảng viên hướng dẫn:** TS. Huỳnh Xuân Phụng
- **Thời gian thực hiện:** `11/12/2026` – `17/12/2026` *(Cập nhật đến `15/12/2026`)*
- **GitHub Repository:** [https://github.com/TienNguyen23-12/aws-serverless-url-shortener](https://github.com/TienNguyen23-12/aws-serverless-url-shortener)
- **Region / Account:** `us-east-1` / `735566488943` (AWS Learner Lab, chạy trên một tài khoản của Tường)
- **Stack đã triển khai:** `serverless-url-shortener` (`CREATE_COMPLETE`)
  - **API Endpoint:** `https://u9avu14gu6.execute-api.us-east-1.amazonaws.com/Prod`
  - **S3 Frontend URL:** `http://url-shortener-frontend-prod-735566488943.s3-website-us-east-1.amazonaws.com`
- **Quy ước gắn nhãn (Tagging):** `Project = ServerlessURLShortener`, `Owner = 24110352_24110375`, `Environment = prod`

---

## 1. MỤC TIÊU TUẦN 2

1. Hoàn thiện mã nguồn hạ tầng IaC ([`template.yaml`](../../template.yaml)) gồm API Gateway (`ShortenerApi`), 4 hàm Lambda (`CreateLinkFunction`, `GetStatsFunction`, `RedirectFunction`, `ArchiveExpiredLinkFunction`) với tổng `ReservedConcurrentExecutions = 4 + 2 + 2 + 1 = 9 <= 10`, DynamoDB `LinksTable` (TTL + Streams) và S3 Static Website.
2. Triển khai đầy đủ 3 endpoint RESTful API (`POST /links`, `GET /{short_id}`, `GET /{short_id}/stats`) kèm kiểm tra/làm sạch URL đầu vào và bộ Unit Test bằng `pytest`.
3. Triển khai cơ chế **`410 Gone` 2 lớp** (kiểm tra `ttl_expire` tức thời trong `redirect.py` + ghi bản ghi Tombstone qua DynamoDB Streams trong `ttl_archive.py` sau khi TTL xóa bản ghi gốc).
4. Xây dựng giao diện web tĩnh trên S3 (tạo link rút gọn & tra cứu thống kê), triển khai thực tế lên AWS Learner Lab, chạy Smoke Test và Light Load Test xác minh cơ chế Throttling.

---

## 2. BẢNG TỔNG HỢP PHÂN CÔNG & SỐ GIỜ LÀM VIỆC TUẦN 2
*(Yêu cầu tối thiểu $\ge 8.0$ giờ/tuần/sinh viên)*

| Thành viên | MSSV | Mã việc | Công việc chính Tuần 2 | Giờ cá nhân | Họp nhóm / Phối hợp | Tổng số giờ |
| :--- | :---: | :--- | :--- | :---: | :---: | :---: |
| **Nguyễn Thành Tiến** | `24110352` | T2.1, T2.2, T2.3, T2.7a | Khai báo `ShortenerApi`, `CreateLinkFunction`, `GetStatsFunction` trong `template.yaml`; viết `validators.py`, `responses.py`, `create.py`, `stats.py` và unit test; dựng giao diện tạo link, `deploy_frontend.ps1`, `smoke_test_api.ps1`; kiểm tra local (`pytest`, `cfn-lint`, `sam build`); phối hợp chốt schema, theo dõi deploy/load test và hoàn thiện báo cáo. | `8.0 giờ` | `1.5 giờ` | **`9.5 giờ`** |
| **Nguyễn Đặng Cao Tường** | `24110375` | T2.4, T2.5, T2.6, T2.7b | Lập kế hoạch Tuần 2, gộp `api-contract.md`; khai báo `RedirectFunction`, `ArchiveExpiredLinkFunction` + DynamoDB Stream trigger trong `template.yaml`; viết `redirect.py`, `ttl_archive.py` và unit test; hoàn thiện Card 2 & UI frontend; deploy stack lên AWS Learner Lab, kiểm chứng `301` / `410 Gone` 2 lớp / Load Test Throttling, vẽ sơ đồ & chụp minh chứng. | `8.5 giờ` | `1.5 giờ` | **`10.0 giờ`** |

---

## 3. CHI TIẾT CÔNG VIỆC THEO NGÀY CỦA TỪNG THÀNH VIÊN

### 3.1. Sinh viên 1: Nguyễn Thành Tiến (MSSV: `24110352`) — Tổng: `9.5 giờ`

- **Ngày `13/12/2026` — `[T2.7a]` Họp nhóm chốt API Contract & DynamoDB Schema (`0.5 giờ`):**
  - Rà soát và thống nhất 4 điểm đồng bộ với Tường (chuẩn thời gian `ISO-8601 UTC` cho `created_at`/`expired_at`, giữ `ttl_expire` là Unix epoch, regex `short_id` `^[A-Za-z0-9_-]{4,16}$`, mã tạo mới `201`, chưa mở custom alias và tùy chọn không hết hạn ở Tuần 2).

- **Ngày `14/12/2026` — `[T2.2]` Bộ Validate/Sanitize URL, Lambda `CreateLink` & `GetStats` và Unit Tests (`3.0 giờ`):**
  - **Commit [`2d223e6`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/2d223e6):** Viết bộ kiểm tra và chuẩn hóa URL (chặn scheme ngoài `http/https`, loopback, private IP, metadata IP `169.254.169.254`, độ dài $> 2048$) kèm unit test.
    - File cụ thể: [`backend/common/__init__.py`](../../backend/common/__init__.py), [`backend/common/validators.py`](../../backend/common/validators.py), [`tests/unit/test_validators.py`](../../tests/unit/test_validators.py).
  - **Commit [`09defec`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/09defec):** Triển khai `CreateLinkFunction` (`PutItem` kèm `attribute_not_exists(short_id)` và retry 3 lần), `GetStatsFunction` (`ConsistentRead=True`, không tăng `clicks`), helper phản hồi HTTP/CORS, cấu hình `pytest.ini` và unit test (`pytest` đạt `98/98` pass).
    - File cụ thể: [`backend/common/responses.py`](../../backend/common/responses.py), [`backend/create.py`](../../backend/create.py), [`backend/stats.py`](../../backend/stats.py), [`pytest.ini`](../../pytest.ini), [`tests/unit/test_create.py`](../../tests/unit/test_create.py), [`tests/unit/test_stats.py`](../../tests/unit/test_stats.py).

- **Ngày `14/12/2026` — `[T2.1 & T2.3]` Hạ tầng SAM API Gateway/Lambda, Frontend tạo link, Script Deploy/Smoke Test & Bàn giao (`5.0 giờ`):**
  - **Commit [`f64ad22`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/f64ad22):** Khai báo `ShortenerApi` (`OpenApiVersion: 3.0.1`, `GatewayResponses` CORS cho `4XX`/`5XX`, Tags), `CreateLinkFunction`, `GetStatsFunction` (`ReservedConcurrentExecutions: 2`, `LabRole`) và Output `ApiEndpoint` trong `template.yaml`; dựng giao diện tạo link rút gọn (Card 1) và khung chờ Card 2.
    - File cụ thể: [`template.yaml`](../../template.yaml), [`frontend/index.html`](../../frontend/index.html), [`frontend/style.css`](../../frontend/style.css), [`frontend/app.js`](../../frontend/app.js), [`frontend/config.js`](../../frontend/config.js).
  - **Commit [`0baabdb`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/0baabdb):** Viết script tự động sinh `config.js` + sync frontend lên S3 và script smoke test 10 kịch bản API.
    - File cụ thể: [`scripts/deploy_frontend.ps1`](../../scripts/deploy_frontend.ps1), [`scripts/smoke_test_api.ps1`](../../scripts/smoke_test_api.ps1).
  - **Commit [`07fc3c5`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/07fc3c5):** Cập nhật hợp đồng API, soạn tài liệu bàn giao hướng dẫn deploy/chụp minh chứng cho Tường và khởi tạo worklog Tuần 2; xác minh local đạt `cfn-lint`, `sam validate --lint`, `sam build`.
    - File cụ thể: [`docs/architecture/api-contract.md`](../architecture/api-contract.md), [`docs/week2-handoff-tien.md`](../week2-handoff-tien.md), [`docs/worklogs/worklog-week2.md`](./worklog-week2.md).

- **Ngày `15/12/2026` — `[T2.7a]` Đồng giám sát triển khai AWS, đẩy bộ ảnh minh chứng & cập nhật worklog (`1.0 giờ`):**
  - Theo dõi quá trình Tường deploy stack, chạy smoke test và load test trên AWS Learner Lab qua chia sẻ màn hình; đối chiếu minh chứng và hoàn thiện báo cáo Tuần 2.
  - **Commit [`7848cc3`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/7848cc3):** Đẩy 20 ảnh minh chứng phần Tiến (CloudFormation, API Gateway, Lambda `Create`/`Stats`, S3, giao diện tạo link, smoke test) và mục lục minh chứng lên repository.
    - File cụ thể: [`docs/evidence/week2/README.md`](../evidence/week2/README.md), [`04-cfn-stack.png`](../evidence/week2/04-cfn-stack.png), [`06-apigw-resources.png`](../evidence/week2/06-apigw-resources.png), [`15-web-create.png`](../evidence/week2/15-web-create.png), [`21-smoke-test.png`](../evidence/week2/21-smoke-test.png) (và các ảnh `03b`, `05`, `05b`, `07`, `07b`, `08-lambda-create-*`, `08-lambda-stats-*`, `12`, `12b`, `13`, `14`, `16`).
  - **Commit [`21464b4`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/21464b4):** Bổ sung bảng commit và link file phần Tiến vào [`docs/worklogs/worklog-week2.md`](./worklog-week2.md) (ghi chú giao diện tạo link ở `f64ad22` sau đó được Tường làm lại ở `cbb8c54`).

---

### 3.2. Sinh viên 2: Nguyễn Đặng Cao Tường (MSSV: `24110375`) — Tổng: `10.0 giờ`

- **Ngày `12–13/12/2026` — `[T2.4 & T2.7b]` Lập kế hoạch Tuần 2, họp chốt schema & gộp API Contract (`1.5 giờ`):**
  - **Commit [`88bb316`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/88bb316) (`13/12/2026`):** Gộp đặc tả `GET /{short_id}` từ `api-redirect-draft.md` vào `api-contract.md` và đồng bộ các trường dữ liệu với DynamoDB Schema.
    - File cụ thể: [`docs/architecture/api-contract.md`](../architecture/api-contract.md), [`docs/architecture/api-redirect-draft.md`](../architecture/api-redirect-draft.md).
  - **Commit [`d8f4aba`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/d8f4aba) *(push `14/12/2026`)*:** Lập kế hoạch phân công Tuần 2 và tài liệu hướng dẫn chi tiết phần việc của Tường.
    - File cụ thể: [`docs/week2-plan.md`](../week2-plan.md), [`docs/week2-guide-tuong.md`](../week2-guide-tuong.md).

- **Ngày `14/12/2026` — `[T2.5]` Triển khai Lambda `Redirect`, `TTL Archive` và Unit Tests (`3.0 giờ`):**
  - **Commit [`101ce76`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/101ce76):** Viết hàm `redirect.py` dùng 1 round-trip `UpdateItem` + `ReturnValuesOnConditionCheckFailure=ALL_OLD` xử lý `301` (`Cache-Control: no-store`), `404` và `410 Gone`.
    - File cụ thể: [`backend/redirect.py`](../../backend/redirect.py).
  - **Commit [`043dc8b`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/043dc8b):** Viết hàm `ttl_archive.py` xử lý sự kiện `REMOVE` từ DynamoDB Streams (`userIdentity` của TTL), chống vòng lặp và ghi bản ghi Tombstone `EXPIRED`.
    - File cụ thể: [`backend/ttl_archive.py`](../../backend/ttl_archive.py).
  - **Commit [`7f39dcf`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/7f39dcf):** Cấu hình `pytest.ini` và viết 13 unit test cho `redirect.py` và `ttl_archive.py`.
    - File cụ thể: [`pytest.ini`](../../pytest.ini), [`tests/unit/test_redirect.py`](../../tests/unit/test_redirect.py), [`tests/unit/test_ttl_archive.py`](../../tests/unit/test_ttl_archive.py).

- **Ngày `14/12/2026` — `[T2.4]` Cập nhật IaC `ArchiveExpiredLinkFunction` & kiểm thử tích hợp (`1.5 giờ`):**
  - **Commit [`08d6ecb`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/08d6ecb):** Thêm biến môi trường `TABLE_NAME` và khai báo `ArchiveExpiredLinkFunction` (`ReservedConcurrentExecutions: 1`, `LabRole`, `FilterCriteria` cho DynamoDB Stream TTL) vào `template.yaml`.
    - File cụ thể: [`template.yaml`](../../template.yaml).
  - Ghép code T2.1–T2.3 của Tiến, kiểm tra `pytest` (`98/98` pass), `cfn-lint`, `sam validate --lint`, `sam build` và triển khai stack lên AWS Learner Lab (`us-east-1`).

- **Ngày `15/12/2026` — `[T2.4 & T2.6]` Hoàn thiện `RedirectFunction`, giao diện Card 2, deploy AWS & kiểm chứng thực tế (`2.5 giờ`):**
  - **Commit [`e86ccbe`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/e86ccbe):** Bổ sung `RedirectFunction` (`GET /{short_id}`, `ReservedConcurrentExecutions: 4`, `LabRole`) vào `template.yaml` và deploy lên AWS Learner Lab.
    - File cụ thể: [`template.yaml`](../../template.yaml).
  - **Commit [`cbb8c54`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/cbb8c54):** Hoàn thiện Card 2 tra cứu thống kê (`ACTIVE` kèm đếm ngược, `410`, `404`, `400`), thiết kế lại giao diện và sync lên S3 Static Website.
    - File cụ thể: [`frontend/index.html`](../../frontend/index.html), [`frontend/style.css`](../../frontend/style.css), [`frontend/app.js`](../../frontend/app.js).
  - Thực nghiệm trên AWS Learner Lab (`us-east-1`): chạy smoke test (`10/10` pass), xác minh `301` tăng đúng `clicks`, xác minh `410 Gone` 2 lớp (kiểm tra tức thời + sau khi DynamoDB TTL xóa và tạo Tombstone sau 13–27 phút), và chạy Light Load Test (`200` request / `50` song song: `51` trả `301`, `149` trả `500`, CloudWatch ghi nhận `Throttles=149`, `ConcurrentExecutions=4`).

- **Ngày `15/12/2026` — `[T2.7b]` Vẽ sơ đồ Tuần 2, tổng hợp ảnh minh chứng & cập nhật Worklog (`1.5 giờ`):**
  - **Commit [`ce05bd5`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/ce05bd5):** Vẽ 4 sơ đồ kiến trúc và luồng xử lý Tuần 2.
    - File cụ thể: [`kien-truc-tuan2.png`](../architecture/week2/kien-truc-tuan2.png), [`luong-tao-link.png`](../architecture/week2/luong-tao-link.png), [`luong-chuyen-huong-410.png`](../architecture/week2/luong-chuyen-huong-410.png), [`quy-trinh-sam.png`](../architecture/week2/quy-trinh-sam.png) (kèm file nguồn `.drawio`).
  - **Commit [`1c272d2`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/1c272d2):** Đẩy bộ ảnh minh chứng triển khai, kiểm thử và kiểm chứng AWS Tuần 2.
    - File cụ thể tiêu biểu: [`01-curl-301.png`](../evidence/week2/01-curl-301.png), [`02-curl-410.png`](../evidence/week2/02-curl-410.png), [`03-curl-clicks.png`](../evidence/week2/03-curl-clicks.png), [`08-lambda-redirect-concurrency.png`](../evidence/week2/08-lambda-redirect-concurrency.png), [`09-lambda-trigger.png`](../evidence/week2/09-lambda-trigger.png), [`20-pytest.png`](../evidence/week2/20-pytest.png), [`22-load-test.png`](../evidence/week2/22-load-test.png), [`23-metric-throttles.png`](../evidence/week2/23-metric-throttles.png), [`25-metric-ttl-deleted.png`](../evidence/week2/25-metric-ttl-deleted.png), [`27-ddb-tombstone.png`](../evidence/week2/27-ddb-tombstone.png), [`28-curl-410-tombstone.png`](../evidence/week2/28-curl-410-tombstone.png), [`31-learner-lab-credit.png`](../evidence/week2/31-learner-lab-credit.png).
  - **Commit [`313251c`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/313251c) & [`601016c`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/601016c):** Bổ sung minh chứng credit Tuần 1 ([`credit-usage-tuong.png`](../evidence/week1/credit-usage-tuong.png), [`worklog-week1.md`](./worklog-week1.md)) và cập nhật [`worklog-week2.md`](./worklog-week2.md).

---

## 4. BẢNG TRA CỨU NHANH COMMIT TUẦN 2

| Ngày | Commit | Thành viên | Mô tả ngắn | File chính |
| :---: | :---: | :--- | :--- | :--- |
| `13/12` | [`88bb316`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/88bb316) | Cao Tường | Gộp `api-redirect-draft` vào `api-contract` và đồng bộ schema | [`api-contract.md`](../architecture/api-contract.md), [`api-redirect-draft.md`](../architecture/api-redirect-draft.md) |
| `14/12` | [`101ce76`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/101ce76) | Cao Tường | Code hàm `redirect` 1 round-trip và xử lý `410 Gone` | [`backend/redirect.py`](../../backend/redirect.py) |
| `14/12` | [`043dc8b`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/043dc8b) | Cao Tường | Code hàm `ttl_archive` ghi tombstone khi TTL xóa item | [`backend/ttl_archive.py`](../../backend/ttl_archive.py) |
| `14/12` | [`7f39dcf`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/7f39dcf) | Cao Tường | Thêm unit test cho `redirect` và `ttl_archive` | [`pytest.ini`](../../pytest.ini), [`test_redirect.py`](../../tests/unit/test_redirect.py), [`test_ttl_archive.py`](../../tests/unit/test_ttl_archive.py) |
| `14/12` | [`d8f4aba`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/d8f4aba) | Cao Tường | Thêm kế hoạch phân công Tuần 2 | [`docs/week2-plan.md`](../week2-plan.md), [`docs/week2-guide-tuong.md`](../week2-guide-tuong.md) |
| `14/12` | [`08d6ecb`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/08d6ecb) | Cao Tường | Thêm `TABLE_NAME` và `ArchiveExpiredLinkFunction` vào `template.yaml` | [`template.yaml`](../../template.yaml) |
| `14/12` | [`2d223e6`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/2d223e6) | Thành Tiến | Thêm bộ validator kiểm tra URL và unit test | [`validators.py`](../../backend/common/validators.py), [`test_validators.py`](../../tests/unit/test_validators.py) |
| `14/12` | [`09defec`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/09defec) | Thành Tiến | Code `create.py`, `stats.py`, `responses.py` và unit test | [`create.py`](../../backend/create.py), [`stats.py`](../../backend/stats.py), [`responses.py`](../../backend/common/responses.py), [`test_create.py`](../../tests/unit/test_create.py), [`test_stats.py`](../../tests/unit/test_stats.py) |
| `14/12` | [`f64ad22`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/f64ad22) | Thành Tiến | Thêm `ShortenerApi`, `CreateLinkFunction`, `GetStatsFunction` & frontend tạo link | [`template.yaml`](../../template.yaml), [`frontend/index.html`](../../frontend/index.html), [`frontend/app.js`](../../frontend/app.js), [`frontend/style.css`](../../frontend/style.css), [`frontend/config.js`](../../frontend/config.js) |
| `14/12` | [`0baabdb`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/0baabdb) | Thành Tiến | Thêm script deploy frontend và smoke test API | [`scripts/deploy_frontend.ps1`](../../scripts/deploy_frontend.ps1), [`scripts/smoke_test_api.ps1`](../../scripts/smoke_test_api.ps1) |
| `14/12` | [`07fc3c5`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/07fc3c5) | Thành Tiến | Cập nhật `api-contract.md`, tài liệu bàn giao và khởi tạo worklog Tuần 2 | [`api-contract.md`](../architecture/api-contract.md), [`week2-handoff-tien.md`](../week2-handoff-tien.md), [`worklog-week2.md`](./worklog-week2.md) |
| `15/12` | [`e86ccbe`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/e86ccbe) | Cao Tường | Thêm `RedirectFunction` vào `template.yaml` (T2.4) | [`template.yaml`](../../template.yaml) |
| `15/12` | [`ce05bd5`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/ce05bd5) | Cao Tường | Thêm 4 sơ đồ kiến trúc & luồng xử lý Tuần 2 | [`docs/architecture/week2/`](../architecture/week2/) |
| `15/12` | [`601016c`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/601016c) | Cao Tường | Cập nhật worklog Tuần 2 | [`docs/worklogs/worklog-week2.md`](./worklog-week2.md) |
| `15/12` | [`1c272d2`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/1c272d2) | Cao Tường | Thêm bộ ảnh minh chứng triển khai & kiểm chứng Tuần 2 | [`docs/evidence/week2/`](../evidence/week2/) |
| `15/12` | [`313251c`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/313251c) | Cao Tường | Bổ sung minh chứng dọn dẹp / credit Tuần 1 | [`credit-usage-tuong.png`](../evidence/week1/credit-usage-tuong.png), [`worklog-week1.md`](./worklog-week1.md) |
| `15/12` | [`cbb8c54`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/cbb8c54) | Cao Tường | Hoàn thiện Card 2 tra cứu thống kê và cải tiến giao diện frontend | [`frontend/index.html`](../../frontend/index.html), [`frontend/style.css`](../../frontend/style.css), [`frontend/app.js`](../../frontend/app.js) |
| `15/12` | [`7848cc3`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/7848cc3) | Thành Tiến | Đẩy 20 ảnh minh chứng Tuần 2 phần Tiến và `README.md` | [`docs/evidence/week2/README.md`](../evidence/week2/README.md), [`docs/evidence/week2/`](../evidence/week2/) |
| `15/12` | [`21464b4`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/21464b4) | Thành Tiến | Bổ sung bảng commit và link file phần Tiến vào worklog Tuần 2 | [`docs/worklogs/worklog-week2.md`](./worklog-week2.md) |

---

## 5. MINH CHỨNG & QUẢN LÝ TÀI NGUYÊN CUỐI TUẦN 2

- [x] **Unit Test & Smoke Test:** `pytest` đạt `98/98` pass ([`20-pytest.png`](../evidence/week2/20-pytest.png)); `smoke_test_api.ps1` đạt `10/10` pass ([`21-smoke-test.png`](../evidence/week2/21-smoke-test.png)).
- [x] **Kiểm chứng `301`, đếm `clicks` & `410 Gone` 2 lớp:** [`01-curl-301.png`](../evidence/week2/01-curl-301.png), [`02-curl-410.png`](../evidence/week2/02-curl-410.png), [`03-curl-clicks.png`](../evidence/week2/03-curl-clicks.png), [`25-metric-ttl-deleted.png`](../evidence/week2/25-metric-ttl-deleted.png), [`27-ddb-tombstone.png`](../evidence/week2/27-ddb-tombstone.png), [`28-curl-410-tombstone.png`](../evidence/week2/28-curl-410-tombstone.png).
- [x] **Light Load Test & Throttling:** `200` request / `50` song song (`51` trả `301`, `149` trả `500`), CloudWatch ghi nhận `Throttles = 149`, `ConcurrentExecutions = 4` ([`22-load-test.png`](../evidence/week2/22-load-test.png), [`23-metric-throttles.png`](../evidence/week2/23-metric-throttles.png), [`24-metric-concurrent.png`](../evidence/week2/24-metric-concurrent.png)).
- [x] **Nhật ký sử dụng AI Tuần 2:** [`docs/evidence/week2/ai-usage-log-week2.md`](../evidence/week2/ai-usage-log-week2.md).
- [ ] **Dọn dẹp tài nguyên (Resource Cleanup):** Làm rỗng S3 bucket frontend, chạy `sam delete` và chụp minh chứng sau khi hoàn tất nộp báo cáo Tuần 2.

---

## 6. KẾ HOẠCH CHUYỂN TIẾP SANG TUẦN 3

- **Nguyễn Thành Tiến (`24110352`):** Cấu hình CloudTrail audit log (T3.1), dựng CI/CD Pipeline bằng CodePipeline & CodeBuild (T3.2) và viết bộ Integration Test (T3.3, cập nhật kỳ vọng `POST /links` trả `201`).
- **Nguyễn Đặng Cao Tường (`24110375`):** Triển khai SNS Topic & 4 CloudWatch Alarms (T3.4), Custom Metrics EMF & CloudWatch Dashboard (T3.5), tài liệu giải trình ngưỡng cảnh báo (T3.6) và nâng cấp giao diện người dùng (T3.7).
