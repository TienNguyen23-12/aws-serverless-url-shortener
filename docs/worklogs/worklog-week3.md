# NHẬT KÝ LÀM VIỆC TUẦN 3 (WORKLOG – WEEK 3)
## Giai đoạn: Kiểm toán CloudTrail, Giám sát tự động (Alarms / SNS / EMF / Dashboard), CI/CD & Cải tiến giao diện

- **Môn học:** Điện toán đám mây (Cloud Computing) – Đợt 2, HK1 2026–2027
- **Giảng viên hướng dẫn:** TS. Huỳnh Xuân Phụng
- **Thời gian thực hiện:** `16/12/2026` – `23/12/2026` *(Cập nhật đến `23/12/2026`)*
- **GitHub Repository:** [https://github.com/TienNguyen23-12/aws-serverless-url-shortener](https://github.com/TienNguyen23-12/aws-serverless-url-shortener)
- **Region / Account:** `us-east-1` / `735566488943` (AWS Learner Lab, chạy trên một tài khoản của Tường)
- **Stack đã triển khai:** `serverless-url-shortener` (giữ nguyên tổng `ReservedConcurrentExecutions = 9 <= 10`)
  - **API Endpoint:** `https://u9avu14gu6.execute-api.us-east-1.amazonaws.com/Prod`
  - **S3 Frontend URL:** `http://url-shortener-frontend-prod-735566488943.s3-website-us-east-1.amazonaws.com`
  - **S3 Audit Bucket:** `url-shortener-audit-prod-735566488943`
  - **CloudTrail:** `serverless-url-shortener-audit` *(đã dừng ghi log sau khi thu thập minh chứng)*
  - **CloudWatch Dashboard:** `serverless-url-shortener-prod-dashboard`
- **Quy ước gắn nhãn (Tagging):** `Project = ServerlessURLShortener`, `Owner = 24110352_24110375`, `Environment = prod`

---

## 1. MỤC TIÊU TUẦN 3

1. Bổ sung **AWS CloudTrail Data Events** (`PutItem`, `UpdateItem` trên `LinksTable`) cùng **S3 Audit Bucket** (chặn public, lifecycle 30 ngày, `EnableLogFileValidation: true`) trong [`template.yaml`](../../template.yaml) để truy vết thao tác tạo link và chuyển hướng.
2. Khai báo IaC hệ thống **4 CloudWatch Alarms** (`LambdaErrorsAlarm`, `ApiGateway4xxAlarm`, `ApiGateway5xxAlarm`, `DynamoDBWriteThrottleAlarm`) gửi cảnh báo qua **Amazon SNS** (`AlertTopic`), tích hợp custom metric `TotalLinkClicks` bằng **CloudWatch EMF** và dựng **CloudWatch Dashboard** tập trung.
3. Viết bộ **Automated API Integration Tests** ([`tests/integration/test_api.py`](../../tests/integration/test_api.py)) và khai báo **CI/CD Pipeline** (`CodePipeline` / `CodeBuild` dùng `LabRole`, [`cicd/buildspec.yaml`](../../cicd/buildspec.yaml)) trong cùng một mẫu SAM duy nhất.
4. Hoàn thiện tài liệu giải trình ngưỡng cảnh báo ([`docs/monitoring-and-security.md`](../monitoring-and-security.md)) và cải tiến giao diện web tĩnh trên S3 (desktop & mobile).

---

## 2. BẢNG TỔNG HỢP PHÂN CÔNG & SỐ GIỜ LÀM VIỆC TUẦN 3
*(Yêu cầu tối thiểu $\ge 8.0$ giờ/tuần/sinh viên)*

| Thành viên | MSSV | Mã việc | Công việc chính Tuần 3 | Giờ cá nhân | Họp nhóm / Phối hợp | Tổng số giờ |
| :--- | :---: | :--- | :--- | :---: | :---: | :---: |
| **Nguyễn Thành Tiến** | `24110352` | T3.1, T3.2, T3.3, T3.8a | Khai báo CloudTrail Data Events, S3 Audit Bucket và CodeBuild/CodePipeline dùng `LabRole` trong `template.yaml`; viết `cicd/buildspec.yaml`, `cicd/requirements.txt`, `scripts/show_audit_log.py` và bộ integration test `tests/integration/test_api.py`; soạn `docs/audit-and-cicd.md` và cập nhật worklog. | `8.5 giờ` | `1.5 giờ` | **`10.0 giờ`** |
| **Nguyễn Đặng Cao Tường** | `24110375` | T3.4, T3.5, T3.6, T3.7, T3.8b | Tích hợp custom metric EMF `TotalLinkClicks` trong `redirect.py` + unit test; khai báo CloudWatch Dashboard, 4 CloudWatch Alarms và `AlertEmail2` trong `template.yaml`; thực nghiệm kích hoạt 4 alarm nhận email SNS; soạn `docs/monitoring-and-security.md`; cải tiến UI `frontend/`; triển khai kiểm chứng CloudTrail/integration test/CodeBuild trên Learner Lab và vẽ sơ đồ tuần 3. | `10.0 giờ` | `2.0 giờ` | **`12.0 giờ`** |

---

## 3. CHI TIẾT CÔNG VIỆC THEO NGÀY CỦA TỪNG THÀNH VIÊN

### 3.1. Sinh viên 1: Nguyễn Thành Tiến (MSSV: `24110352`) — Tổng: `10.0 giờ`

- **Ngày `21/12/2026` — `[T3.1]` AWS CloudTrail Data Events, S3 Audit Bucket & Script đọc log (`3.0 giờ`):**
  - **Commit [`af9e31d`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/af9e31d):** Bổ sung `AuditLogsBucket`, `AuditLogsBucketPolicy`, `LinksAuditTrail` (`AdvancedEventSelectors` lọc `PutItem`/`UpdateItem` trên `LinksTable`, tham số `EnableCloudTrail`, `EnableLogFileValidation: true`) vào `template.yaml` và kiểm tra sạch lỗi với `cfn-lint`.
    - File cụ thể: [`template.yaml`](../../template.yaml).
  - **Commit [`c1e953e`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/c1e953e):** Viết script đọc và lọc bản ghi log JSON nén `.gz` từ CloudTrail theo `short_id`.
    - File cụ thể: [`scripts/show_audit_log.py`](../../scripts/show_audit_log.py).

- **Ngày `21/12/2026` — `[T3.2]` Cấu hình CI/CD (`CodeBuild`, `CodePipeline`, `buildspec.yaml`) (`3.5 giờ`):**
  - **Commit [`af9e31d`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/af9e31d):** Khai báo điều kiện (`HasPipeline` khi `GitHubConnectionArn` khác rỗng) cho `PipelineArtifactsBucket`, `BuildProject` (CodeBuild) và `Pipeline` (CodePipeline) sử dụng `LabRole` trong `template.yaml`.
    - File cụ thể: [`template.yaml`](../../template.yaml).
  - **Commit [`7d54ef5`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/7d54ef5):** Viết `cicd/buildspec.yaml` tự động hóa chuỗi `pytest tests/unit` → `sam validate --lint` → `sam build` → `sam deploy` → sinh `config.js` & `aws s3 sync` → `pytest tests/integration`, kèm danh sách thư viện build/test.
    - File cụ thể: [`cicd/buildspec.yaml`](../../cicd/buildspec.yaml), [`cicd/requirements.txt`](../../cicd/requirements.txt).

- **Ngày `21/12/2026` — `[T3.3]` Bộ kiểm thử tích hợp API tự động (`2.0 giờ`):**
  - **Commit [`48deb93`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/48deb93):** Viết 9 kịch bản kiểm thử đầu-cuối cho 3 endpoint (`POST /links` `201`/`400` bad-scheme, private-ip, >2048 ký tự; `GET /{short_id}` `301`/`404`/`410` với TTL 30 giây; `GET /{short_id}/stats` `200`/`404`), chạy kiểm chứng `9/9` pass với server giả ở local.
    - File cụ thể: [`tests/integration/test_api.py`](../../tests/integration/test_api.py).

- **Ngày `21–23/12/2026` — `[T3.8a]` Tài liệu kiểm toán/CI-CD, Bộ ảnh minh chứng & Worklog (`1.5 giờ`):**
  - **Commit [`c1e953e`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/c1e953e), [`f673c93`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/f673c93), [`6703871`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/6703871), [`ebf8136`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/ebf8136), [`6ce0803`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/6ce0803), [`2e5592e`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/2e5592e) & [`5ba7153`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/5ba7153):** Soạn và cập nhật tài liệu triển khai/dọn dẹp `docs/audit-and-cicd.md`, bổ sung mục kiểm toán CloudTrail vào `docs/monitoring-and-security.md`, đẩy đầy đủ 6 ảnh minh chứng CloudTrail / integration test / lỗi CodeBuild (cập nhật lại `cloudtrail-data-events.jpg` hiển thị rõ thời gian) và cập nhật `worklog-week3.md`.
    - File cụ thể: [`docs/audit-and-cicd.md`](../audit-and-cicd.md), [`docs/monitoring-and-security.md`](../monitoring-and-security.md), [`docs/worklogs/worklog-week3.md`](./worklog-week3.md), [`cloudtrail-trail.jpg`](../evidence/week3/cloudtrail-trail.jpg), [`cloudtrail-data-events.jpg`](../evidence/week3/cloudtrail-data-events.jpg), [`cloudtrail-s3-logs.jpg`](../evidence/week3/cloudtrail-s3-logs.jpg), [`cloudtrail-events.jpg`](../evidence/week3/cloudtrail-events.jpg), [`integration-test.jpg`](../evidence/week3/integration-test.jpg), [`codebuild-denied.jpg`](../evidence/week3/codebuild-denied.jpg).

---

### 3.2. Sinh viên 2: Nguyễn Đặng Cao Tường (MSSV: `24110375`) — Tổng: `12.0 giờ`

- **Ngày `21/12/2026` — `[T3.5]` Custom Metric EMF (`TotalLinkClicks`) & CloudWatch Dashboard (`2.0 giờ`):**
  - **Commit [`64258b5`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/64258b5):** Tích hợp xuất log JSON chuẩn CloudWatch Embedded Metric Format (EMF) trong `backend/redirect.py` (Namespace `ServerlessURLShortener`, Metric `TotalLinkClicks`, Dimension `Environment`, không gọi `PutMetricData`) và bổ sung unit test đạt `100/100` pass.
    - File cụ thể: [`backend/redirect.py`](../../backend/redirect.py), [`tests/unit/test_redirect.py`](../../tests/unit/test_redirect.py).
  - **Commit [`dd7e8ac`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/dd7e8ac):** Khai báo `ObservabilityDashboard` (`serverless-url-shortener-prod-dashboard`) với 6 widget tập trung và Output `DashboardURL` trong `template.yaml`.
    - File cụ thể: [`template.yaml`](../../template.yaml).

- **Ngày `21/12/2026` — `[T3.4]` Bốn CloudWatch Alarms & Amazon SNS (`3.5 giờ`):**
  - **Commit [`4ae75dc`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/4ae75dc) & [`8991ed1`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/8991ed1):** Bổ sung tham số `AlertEmail2` cho SNS Topic `AlertTopic` và khai báo 4 `AWS::CloudWatch::Alarm` (`LambdaErrorsAlarm` dùng Metric Math `SUM([...])`, `ApiGateway4xxAlarm`, `ApiGateway5xxAlarm`, `DynamoDBWriteThrottleAlarm`) kèm các tham số ngưỡng và thẻ Tag chuẩn trong `template.yaml`.
    - File cụ thể: [`template.yaml`](../../template.yaml).

- **Ngày `21/12/2026` — `[T3.8b]` Kích hoạt thử nghiệm 4 Alarms, Email SNS & Dashboard (`1.0 giờ`):**
  - **Commit [`f916b8b`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/f916b8b) & [`9e783ae`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/9e783ae):** Deploy stack lên `us-east-1`, xác nhận email subscription SNS, chủ động kích hoạt lỗi kiểm chứng cả 4 alarm đều chuyển sang trạng thái `ALARM` (ghi nhận `4xx` 15×404, `5xx` 451×500/451 throttles, `Lambda Errors` payload sai trên `ArchiveExpiredLink`, `DynamoDB Write Throttle` tạm hạ `PROVISIONED` 1 WCU đạt 133–171 throttle events/phút rồi trả về `PAY_PER_REQUEST`), kiểm chứng `TotalLinkClicks` (648 lượt trong 30 phút) và lưu ảnh minh chứng.
    - File cụ thể: [`alarms-list.jpg`](../evidence/week3/alarms-list.jpg), [`alarm-lambda-errors.jpg`](../evidence/week3/alarm-lambda-errors.jpg), [`alarm-api-4xx.jpg`](../evidence/week3/alarm-api-4xx.jpg), [`alarm-api-5xx.jpg`](../evidence/week3/alarm-api-5xx.jpg), [`alarm-ddb-write-throttle.jpg`](../evidence/week3/alarm-ddb-write-throttle.jpg), [`Alarm-email-SNS.jpg`](../evidence/week3/Alarm-email-SNS.jpg), [`alarm-history.txt`](../evidence/week3/alarm-history.txt), [`dashboard-1.jpg`](../evidence/week3/dashboard-1.jpg), [`dashboard-2.jpg`](../evidence/week3/dashboard-2.jpg), [`metric-totallinkclicks.jpg`](../evidence/week3/metric-totallinkclicks.jpg).

- **Ngày `21–22/12/2026` — `[T3.6]` Tài liệu giải trình ngưỡng cảnh báo (`2.5 giờ`):**
  - **Commit [`b46ce94`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/b46ce94) & [`6e752c7`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/6e752c7):** Soạn chi tiết `docs/monitoring-and-security.md` giải thích cơ sở chọn ngưỡng gắn với giới hạn Concurrency $\le 10$, phân tích hạn chế của từng alarm, phát hiện timeout khi DynamoDB throttle, cơ chế EMF 0ms và bổ sung hạng mục cải tiến UI vào `docs/ROADMAP.md`.
    - File cụ thể: [`docs/monitoring-and-security.md`](../monitoring-and-security.md), [`docs/ROADMAP.md`](../ROADMAP.md).

- **Ngày `22/12/2026` — `[T3.7]` Cải tiến giao diện web tĩnh trên S3 (`2.0 giờ`):**
  - **Commit [`624654a`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/624654a), [`8ef6cbc`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/8ef6cbc) & [`c389480`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/c389480):** Chụp ảnh giao diện trước khi sửa; thiết kế lại toàn diện `frontend/` (chọn nhanh TTL, nút sao chép, đếm ngược thời hạn, tra cứu bằng link đầy đủ hoặc `short_id`, thông báo lỗi theo từng mã HTTP, tối ưu responsive trên máy tính và điện thoại); đồng bộ lên S3 và chụp ảnh đối chiếu sau khi cải tiến.
    - File cụ thể: [`frontend/index.html`](../../frontend/index.html), [`frontend/style.css`](../../frontend/style.css), [`frontend/app.js`](../../frontend/app.js), [`UI-desktop-before.png`](../evidence/week3/UI-desktop-before.png), [`UI-desktop-after.png`](../evidence/week3/UI-desktop-after.png), [`UI-phone-before.png`](../evidence/week3/UI-phone-before.png), [`UI-phone-after.jpg`](../evidence/week3/UI-phone-after.jpg).

- **Ngày `22/12/2026` — `[T3.8b]` Phối hợp kiểm chứng AWS cho T3.1–T3.3 & Sơ đồ kiến trúc Tuần 3 (`1.0 giờ`):**
  - *(0.5 giờ — phối hợp chạy trên AWS Learner Lab cho phần T3.1–T3.3; Tiến đối chiếu và đẩy bộ ảnh minh chứng phần việc của Tiến tại [`6703871`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/6703871) & [`5ba7153`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/5ba7153)):* Triển khai `LinksAuditTrail`, kiểm chứng tệp log lúc 22:15 trong S3 Audit Bucket (11 bản ghi: 5 `PutItem`, 4 `UpdateItem` thành công, 2 `UpdateItem` `ConditionalCheckFailedException`), tắt ghi log CloudTrail sau khi lấy minh chứng; chạy `pytest tests/integration` đạt **`9/9` pass** trên endpoint thật; kiểm tra quyền CodeBuild và xác nhận lỗi `AccessDeniedException` từ policy `Pvoclabs2` cùng trust policy của `LabRole` không chứa `codebuild.amazonaws.com` / `codepipeline.amazonaws.com`.
  - **Commit [`fb02a12`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/fb02a12)** *(0.5 giờ)*: Vẽ sơ đồ kiến trúc hệ thống cập nhật Tuần 3 (bổ sung nhánh CloudTrail, CloudWatch/SNS và nhánh CI/CD nét đứt).
    - File cụ thể: [`docs/architecture/week3/kien-truc-tuan3.drawio`](../architecture/week3/kien-truc-tuan3.drawio), [`docs/architecture/week3/kien-truc-tuan3.png`](../architecture/week3/kien-truc-tuan3.png).

---

## 4. BẢNG TRA CỨU NHANH COMMIT TUẦN 3

| Ngày | Commit | Thành viên | Mô tả ngắn | File chính |
| :---: | :---: | :--- | :--- | :--- |
| `21/12` | [`64258b5`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/64258b5) | Cao Tường | Thêm log EMF `TotalLinkClicks` trong `redirect.py` và unit test | [`backend/redirect.py`](../../backend/redirect.py), [`tests/unit/test_redirect.py`](../../tests/unit/test_redirect.py) |
| `21/12` | [`dd7e8ac`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/dd7e8ac) | Cao Tường | Thêm CloudWatch Dashboard vào `template.yaml` | [`template.yaml`](../../template.yaml) |
| `21/12` | [`4ae75dc`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/4ae75dc) | Cao Tường | Thêm email cảnh báo thứ hai `AlertEmail2` | [`template.yaml`](../../template.yaml) |
| `21/12` | [`8991ed1`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/8991ed1) | Cao Tường | Thêm 4 CloudWatch Alarms và tham số ngưỡng vào `template.yaml` | [`template.yaml`](../../template.yaml) |
| `21/12` | [`af9e31d`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/af9e31d) | Thành Tiến | Khai báo CloudTrail, S3 Audit Bucket, CodeBuild & CodePipeline trong `template.yaml` | [`template.yaml`](../../template.yaml) |
| `21/12` | [`48deb93`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/48deb93) | Thành Tiến | Thêm bộ kiểm thử tích hợp API (9 test case) | [`tests/integration/test_api.py`](../../tests/integration/test_api.py) |
| `21/12` | [`7d54ef5`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/7d54ef5) | Thành Tiến | Thêm `buildspec.yaml` và `requirements.txt` cho CI/CD | [`cicd/buildspec.yaml`](../../cicd/buildspec.yaml), [`cicd/requirements.txt`](../../cicd/requirements.txt) |
| `21/12` | [`c1e953e`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/c1e953e) | Thành Tiến | Thêm script đọc log CloudTrail và tài liệu `audit-and-cicd.md` | [`scripts/show_audit_log.py`](../../scripts/show_audit_log.py), [`docs/audit-and-cicd.md`](../audit-and-cicd.md) |
| `21/12` | [`f673c93`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/f673c93) | Thành Tiến | Khởi tạo worklog Tuần 3 | [`docs/worklogs/worklog-week3.md`](./worklog-week3.md) |
| `21/12` | [`f916b8b`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/f916b8b) | Cao Tường | Thêm ảnh minh chứng 4 CloudWatch Alarms, email SNS và lịch sử alarm | [`docs/evidence/week3/`](../evidence/week3/) |
| `21/12` | [`9e783ae`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/9e783ae) | Cao Tường | Thêm ảnh minh chứng CloudWatch Dashboard và metric `TotalLinkClicks` | [`dashboard-1.jpg`](../evidence/week3/dashboard-1.jpg), [`dashboard-2.jpg`](../evidence/week3/dashboard-2.jpg), [`metric-totallinkclicks.jpg`](../evidence/week3/metric-totallinkclicks.jpg) |
| `21/12` | [`6e752c7`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/6e752c7) | Cao Tường | Bổ sung mục cải tiến giao diện vào `ROADMAP.md` | [`docs/ROADMAP.md`](../ROADMAP.md) |
| `22/12` | [`624654a`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/624654a) | Cao Tường | Thêm ảnh giao diện trước khi cải tiến (desktop & mobile) | [`UI-desktop-before.png`](../evidence/week3/UI-desktop-before.png), [`UI-phone-before.png`](../evidence/week3/UI-phone-before.png) |
| `22/12` | [`b46ce94`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/b46ce94) | Cao Tường | Thêm tài liệu giải trình ngưỡng cảnh báo | [`docs/monitoring-and-security.md`](../monitoring-and-security.md) |
| `22/12` | [`8ef6cbc`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/8ef6cbc) | Cao Tường | Cải tiến giao diện web tĩnh theo thiết kế mới (T3.7) | [`frontend/index.html`](../../frontend/index.html), [`frontend/style.css`](../../frontend/style.css), [`frontend/app.js`](../../frontend/app.js) |
| `22/12` | [`c389480`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/c389480) | Cao Tường | Thêm ảnh giao diện sau khi cải tiến (desktop & mobile) | [`UI-desktop-after.png`](../evidence/week3/UI-desktop-after.png), [`UI-phone-after.jpg`](../evidence/week3/UI-phone-after.jpg) |
| `22/12` | [`fb02a12`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/fb02a12) | Cao Tường | Thêm sơ đồ kiến trúc cập nhật Tuần 3 | [`kien-truc-tuan3.drawio`](../architecture/week3/kien-truc-tuan3.drawio), [`kien-truc-tuan3.png`](../architecture/week3/kien-truc-tuan3.png) |
| `23/12` | [`6703871`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/6703871) | Thành Tiến | Đẩy 6 ảnh minh chứng CloudTrail, integration test và lỗi CodeBuild | [`docs/evidence/week3/`](../evidence/week3/) |
| `23/12` | [`ebf8136`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/ebf8136) | Thành Tiến | Bổ sung mục kiểm toán CloudTrail vào `monitoring-and-security.md` | [`docs/monitoring-and-security.md`](../monitoring-and-security.md) |
| `23/12` | [`6ce0803`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/6ce0803) | Thành Tiến | Cập nhật kết quả chạy thực tế trong `audit-and-cicd.md` | [`docs/audit-and-cicd.md`](../audit-and-cicd.md) |
| `23/12` | [`2e5592e`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/2e5592e) | Thành Tiến | Cập nhật trạng thái kiểm chứng phần Tiến trong `worklog-week3.md` | [`docs/worklogs/worklog-week3.md`](./worklog-week3.md) |
| `23/12` | [`5ba7153`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/5ba7153) | Thành Tiến | Cập nhật lại ảnh `cloudtrail-data-events.jpg` hiển thị rõ thời gian | [`cloudtrail-data-events.jpg`](../evidence/week3/cloudtrail-data-events.jpg) |

---

## 5. MINH CHỨNG & QUẢN LÝ TÀI NGUYÊN CUỐI TUẦN 3

- [x] **CloudWatch Alarms & SNS:** Cả 4 alarm (`LambdaErrorsAlarm`, `ApiGateway4xxAlarm`, `ApiGateway5xxAlarm`, `DynamoDBWriteThrottleAlarm`) đã kiểm chứng vào trạng thái `ALARM` và gửi email cảnh báo ([`alarms-list.jpg`](../evidence/week3/alarms-list.jpg), [`Alarm-email-SNS.jpg`](../evidence/week3/Alarm-email-SNS.jpg), [`alarm-history.txt`](../evidence/week3/alarm-history.txt)).
- [x] **EMF Custom Metric & Dashboard:** Ghi nhận `648` lượt click trên `TotalLinkClicks` trong 30 phút và hiển thị đủ 6 widget ([`dashboard-1.jpg`](../evidence/week3/dashboard-1.jpg), [`dashboard-2.jpg`](../evidence/week3/dashboard-2.jpg), [`metric-totallinkclicks.jpg`](../evidence/week3/metric-totallinkclicks.jpg)).
- [x] **CloudTrail Data Events & Integration Tests:** Thu được 11 bản ghi `PutItem`/`UpdateItem` trong S3 Audit Bucket; `pytest tests/unit` đạt `100/100` và `pytest tests/integration` đạt `9/9` trên endpoint thật ([`cloudtrail-trail.jpg`](../evidence/week3/cloudtrail-trail.jpg), [`cloudtrail-data-events.jpg`](../evidence/week3/cloudtrail-data-events.jpg), [`cloudtrail-s3-logs.jpg`](../evidence/week3/cloudtrail-s3-logs.jpg), [`cloudtrail-events.jpg`](../evidence/week3/cloudtrail-events.jpg), [`integration-test.jpg`](../evidence/week3/integration-test.jpg), [`codebuild-denied.jpg`](../evidence/week3/codebuild-denied.jpg)).
- [x] **Giao diện web mới:** Hoàn thiện bản responsive desktop & mobile ([`UI-desktop-before.png`](../evidence/week3/UI-desktop-before.png), [`UI-desktop-after.png`](../evidence/week3/UI-desktop-after.png), [`UI-phone-before.png`](../evidence/week3/UI-phone-before.png), [`UI-phone-after.jpg`](../evidence/week3/UI-phone-after.jpg)).
- [x] **CI/CD Pipeline (ghi nhận giới hạn Learner Lab):** Đã khai báo đầy đủ IaC và `buildspec.yaml`, nhưng không thể tạo CodeBuild/CodePipeline do chính sách `Pvoclabs2` cấm `codebuild:CreateProject` và trust policy của `LabRole` không hỗ trợ CodeBuild/CodePipeline. Ngày `23/12/2026`, giảng viên hướng dẫn (TS. Huỳnh Xuân Phụng) đã phản hồi cho phép nhóm bỏ qua phần triển khai CI/CD, ghi rõ các giới hạn trong báo cáo và sẽ giao yêu cầu thay thế trong Tuần 4.
- [ ] **Dọn dẹp tài nguyên & Chi phí cuối tuần 3:** Đã dừng ghi log CloudTrail (`aws cloudtrail stop-logging`) ngay sau khi thu thập minh chứng. Mức sử dụng ngân sách trên AWS Learner Lab cuối tuần 3 là **`Used $0.2 of $50`** ([`week3-cost.png`](../evidence/week3/week3-cost.png)); các bước làm rỗng bucket S3 và chạy `sam delete` xóa stack sẽ được thực hiện sau khi chốt toàn bộ minh chứng.

---

## 6. KẾ HOẠCH CHUYỂN TIẾP SANG TUẦN 4

- **Phối hợp chung:** Thực hiện yêu cầu bổ sung thay thế hạng mục CI/CD từ giảng viên hướng dẫn; quay video demo ($\le 10$ phút); thực hiện dọn dẹp sạch tài nguyên (Cleanup) và hoàn thiện báo cáo cuối kỳ.
- **Nguyễn Đặng Cao Tường (`24110375`):** Chạy kiểm thử tải **Locust 100 concurrent users trong 10 phút** (`allow_redirects=False`), thu thập `p50`/`p95`/`p99` và throttling; lập báo cáo phân tích tối ưu chi phí **DynamoDB On-Demand vs Provisioned Throughput**.
- **Nguyễn Thành Tiến (`24110352`):** Giám sát CloudWatch Metrics/Logs trong suốt phiên chạy tải 10 phút; tổng hợp báo cáo tổng chi phí thực tế AWS Billing theo Tag và đồng biên tập báo cáo cuối kỳ.
