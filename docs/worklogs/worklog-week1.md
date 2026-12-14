# NHẬT KÝ LÀM VIỆC TUẦN 1 (WORKLOG – WEEK 1)
## Giai đoạn: Tìm hiểu dịch vụ, Thiết kế kiến trúc & Thiết lập nền tảng

- **Môn học:** Điện toán đám mây (Cloud Computing) – Đợt 2, HK1 2026–2027
- **Giảng viên hướng dẫn:** TS. Huỳnh Xuân Phụng
- **Thời gian thực hiện:** `04/12/2026` – `10/12/2026` *(Cập nhật đến 08/12/2026)*
- **GitHub Repository:** [https://github.com/TienNguyen23-12/aws-serverless-url-shortener](https://github.com/TienNguyen23-12/aws-serverless-url-shortener)
- **Region cố định:** `us-east-1` (AWS Learner Lab)
- **Quy ước gắn nhãn (Tagging):**
  - `Project = ServerlessURLShortener`
  - `Owner = 24110352_24110375`

---

## 1. MỤC TIÊU TUẦN 1

1. Tìm hiểu chuyên sâu các dịch vụ AWS sử dụng trong đề tài: API Gateway, Lambda, DynamoDB (TTL & Streams), S3, CloudFormation/SAM, CloudWatch, SNS, CloudTrail và CodePipeline/CodeBuild.
2. Khảo sát giới hạn thực tế của môi trường **AWS Learner Lab** (`us-east-1`, quyền hạn của `LabRole`, giới hạn tổng Lambda concurrency $\le 10$ / reserved concurrency $\le 5$) và thống nhất quy ước gắn thẻ `Project` / `Owner`.
3. Thiết kế kiến trúc tổng thể Serverless URL Shortener đáp ứng cả yêu cầu cốt lõi lẫn 4 yêu cầu nâng cao, vẽ sơ đồ hệ thống trên Draw.io.
4. Thiết kế Schema bảng DynamoDB hỗ trợ cơ chế tự động xóa liên kết hết hạn (**TTL**) kết hợp lưu dấu vết để trả mã trạng thái **`410 Gone`** rõ ràng.
5. Thiết kế hợp đồng giao tiếp **RESTful API Contract** (`POST /links`, `GET /{short_id}`, `GET /{short_id}/stats`) kèm bộ quy tắc kiểm tra/làm sạch dữ liệu đầu vào (Input Validation & Sanitization).
6. Thiết lập cấu trúc thư mục dự án trên Git, cài đặt bộ công cụ phát triển cục bộ (Python 3.12, Docker, AWS CLI v2, AWS SAM CLI, Locust, pytest) và kiểm tra kết nối tới AWS Learner Lab.

---

## 2. BẢNG TỔNG HỢP PHÂN CÔNG & SỐ GIỜ LÀM VIỆC TUẦN 1
*(Yêu cầu tối thiểu $\ge 8.0$ giờ/tuần/sinh viên)*

| Thành viên | MSSV | Trụ cột Cloud phụ trách | Công việc chính Tuần 1 | Giờ cá nhân | Họp nhóm | Tổng số giờ |
| :--- | :---: | :--- | :--- | :---: | :---: | :---: |
| **Nguyễn Thành Tiến** | `24110352` | Cloud Ingress, Security/Auditing & CI/CD | Khởi tạo Git repo & cấu trúc dự án; khảo sát quyền `LabRole` (API GW/Lambda/S3/CloudTrail/CodeBuild) & quy ước Tagging/Concurrency; vẽ sơ đồ kiến trúc (nhánh Ingress/Audit/CI-CD) & đặc tả API `create`/`stats`; dựng khung `template.yaml` nháp. | `9.0 giờ` | `1.0 giờ` | **`10.0 giờ`** |
| **Nguyễn Đặng Cao Tường** | `24110375` | Cloud Data/TTL, Observability & FinOps | Khảo sát dịch vụ DynamoDB (TTL, Streams) & CloudWatch/SNS trên Learner Lab; thiết kế DynamoDB Schema (`410 Gone` tombstone), API `redirect` & bổ sung nhánh Data/Observability vào sơ đồ; dựng phần DynamoDB/SNS nháp cho `template.yaml`; nghiên cứu đơn giá DynamoDB `us-east-1` & phác thảo UI S3. | `9.0 giờ` | `1.0 giờ` | **`10.0 giờ`** |

---

## 3. CHI TIẾT CÔNG VIỆC TỪNG THÀNH VIÊN

### 3.1. Sinh viên 1: Nguyễn Thành Tiến (MSSV: `24110352`)

- **[T1.1] Khởi tạo Git Repository, cấu trúc dự án và nhật ký theo dõi (`1.5 giờ`):**
  - Thiết lập cấu trúc thư mục chuẩn (`backend/common/`, `frontend/`, `tests/unit/`, `tests/integration/`, `tests/load/`, `cicd/`, `scripts/`, `docs/`), cấu hình [`.gitignore`](../../.gitignore) chặn thư mục build `.aws-sam/` và khóa xác thực AWS.
  - Khởi tạo lộ trình [`docs/ROADMAP.md`](../ROADMAP.md), nhật ký tuần [`docs/worklogs/worklog-week1.md`](./worklog-week1.md) và [`README.md`](../../README.md).
- **[T1.2] Khảo sát AWS Learner Lab, quyền `LabRole` (API GW/S3/CloudTrail/CodeBuild) & quy ước Tagging (`2.5 giờ`):**
  - Tổng hợp phạm vi quyền thực tế của `LabRole` đối với API Gateway, Lambda, S3, CloudTrail và CodeBuild tại region `us-east-1`.
  - Xây dựng tài liệu quy ước gắn thẻ (`Project = ServerlessURLShortener`, `Owner = 24110352_24110375`) và phân bổ ngân sách Lambda Reserved Concurrency tổng $= 9 \le 10$ (`Redirect=4, Create=2, Stats=2, TTLStream=1`).
  - Tài liệu đầu ra: [`docs/architecture/tagging-and-lab-limits.md`](../architecture/tagging-and-lab-limits.md).
  - Minh chứng kết nối CLI (`aws sts get-caller-identity`): [`docs/evidence/week1/sts-caller-identity.jpg`](../evidence/week1/sts-caller-identity.jpg).
  - Minh chứng gắn thẻ S3 bucket (`Project`, `Owner`; bucket thử đã xóa sau khi chụp): [`docs/evidence/week1/s3-bucket-tags.jpg`](../evidence/week1/s3-bucket-tags.jpg).
  - *Ghi chú:* Cả hai ảnh được chụp trên máy của Nguyễn Đặng Cao Tường vì nhóm chỉ chạy **một tài khoản AWS Learner Lab** (Account `735566488943`).
- **[T1.3] Vẽ Sơ đồ kiến trúc (nhánh Ingress/Audit/CI-CD) & Đặc tả API `create`/`stats` (`3.0 giờ`):**
  - Vẽ sơ đồ kiến trúc trên Draw.io cho luồng API Gateway, Lambda, S3 Hosting, CloudTrail và CI/CD Pipeline.
  - Đặc tả Request/Response và bộ quy tắc Validate/Sanitize URL đầu vào (`http/https`, độ dài $\le 2048$, chặn private IP/loopback) cho `POST /links` và `GET /{short_id}/stats`.
  - Tài liệu đầu ra: [`docs/architecture/architecture-diagram.drawio`](../architecture/architecture-diagram.drawio), [`docs/architecture/architecture-diagram.png`](../architecture/architecture-diagram.png), [`docs/architecture/api-contract.md`](../architecture/api-contract.md).
- **[T1.4] Cài đặt công cụ local & dựng khung nháp `template.yaml` tham số hóa (`2.0 giờ`):**
  - Kiểm tra công cụ local (Docker `29.8.1`, Python `3.13.7`; cần cài bổ sung AWS CLI v2 & AWS SAM CLI để chạy `sam validate` trên máy).
  - Viết khung `Parameters`, `Globals`, `Tags`, resource S3 Static Website nháp trong [`template.yaml`](../../template.yaml) và cấu hình [`samconfig.toml`](../../samconfig.toml).
- **[Họp nhóm Tuần 1] (`1.0 giờ`):**
  - Ghép nối 2 nhánh sơ đồ kiến trúc, đối chiếu API Contract với DynamoDB Schema của Tường và chốt phần việc IaC/Lambda Tuần 2.

---

### 3.2. Sinh viên 2: Nguyễn Đặng Cao Tường (MSSV: `24110375`)

- **[T1.5] Khảo sát dịch vụ DynamoDB (TTL, Streams) & CloudWatch/SNS trên AWS Learner Lab (`2.5 giờ`):**
  - Kiểm tra kết nối AWS Learner Lab (`us-east-1`), khảo sát giới hạn thực tế của `LabRole` đối với DynamoDB Streams (`OLD_IMAGE`), CloudWatch Alarms và SNS Topic.
  - Minh chứng kết nối CLI (`aws sts get-caller-identity`): [`docs/evidence/week1/sts-caller-identity.jpg`](../evidence/week1/sts-caller-identity.jpg) *(dùng chung với T1.2 vì nhóm chỉ chạy một tài khoản Learner Lab)*.
  - Ảnh minh chứng riêng có thời gian chụp trên máy Tường: [`docs/evidence/week1/sts-caller-identity-tuong.png`](../evidence/week1/sts-caller-identity-tuong.png).
  - Ngày 08/12/2026 đã tạo thử bảng DynamoDB (TTL + Stream `OLD_IMAGE`), SNS Topic và CloudWatch Alarm trên `us-east-1`, không gặp `AccessDenied`, rồi xóa sạch tài nguyên thử. Chi tiết và danh sách ảnh: [`docs/architecture/learner-lab-service-check-tuong.md`](../architecture/learner-lab-service-check-tuong.md).
  - Nhóm chỉ chạy một tài khoản Learner Lab nên Tường chụp hộ trên máy mình ảnh S3 bucket có tag cho T1.2 của Tiến (ảnh `s3-bucket-tags.jpg`).
- **[T1.6] Thiết kế DynamoDB Schema (`410 Gone` TTL), API `redirect` & bổ sung Sơ đồ kiến trúc (`3.0 giờ`):**
  - Thiết kế bảng `LinksTable` với thuộc tính `ttl_expire` (Unix epoch) kết hợp bản ghi dấu vết (tombstone qua DynamoDB Streams) giúp phân biệt chính xác `404 Not Found` với **`410 Gone`**.
  - Hoàn thiện đặc tả endpoint `GET /{short_id}` (`301`, `404`, `410 Gone`, `Cache-Control: no-store`) trong `api-contract.md` và bổ sung luồng Data/TTL/Observability vào sơ đồ Draw.io.
  - Tài liệu đầu ra: [`docs/architecture/dynamodb-schema.md`](../architecture/dynamodb-schema.md), [`docs/architecture/api-redirect-draft.md`](../architecture/api-redirect-draft.md) *(đặc tả `GET /{short_id}`, sẽ gộp vào `api-contract.md` sau khi Tiến push)*, [`docs/architecture/data-observability-diagram.drawio`](../architecture/data-observability-diagram.drawio).
- **[T1.7] Cài đặt môi trường local & cấu hình nháp DynamoDB/SNS cho `template.yaml` (`2.0 giờ`):**
  - Cài đặt Python 3.12, Docker, AWS CLI v2, AWS SAM CLI, `pytest`, `locust` và kiểm tra kết nối AWS CLI.
  - Soạn cấu hình DynamoDB (`TimeToLiveSpecification`, `StreamSpecification`, chế độ tính phí tham số hóa) và SNS Topic, gộp vào [`template.yaml`](../../template.yaml) của Tiến; kiểm tra bằng `cfn-lint` và `sam validate --lint`.
- **[T1.8] Nghiên cứu đơn giá DynamoDB (`us-east-1`) & phác thảo giao diện S3 (`1.5 giờ`):**
  - Tổng hợp bảng giá `On-Demand` (WRU/RRU) và `Provisioned Throughput` (WCU/RCU) tại `us-east-1` làm cơ sở cho bài toán FinOps Tuần 4.
  - Phác thảo bố cục giao diện web tĩnh S3 (tạo link kèm TTL linh hoạt & khu vực xem thống kê/`410 Expired`): [`docs/architecture/s3-frontend-wireframe.md`](../architecture/s3-frontend-wireframe.md).
  - Ghi chú giá và công thức FinOps: [`docs/architecture/dynamodb-pricing-notes.md`](../architecture/dynamodb-pricing-notes.md).
- **[Họp nhóm Tuần 1] (`1.0 giờ`):**
  - Đối chiếu DynamoDB Schema với API Contract, thống nhất cấu trúc chia file trong `template.yaml` và chốt kế hoạch triển khai Tuần 2.

---

## 4. MINH CHỨNG & QUẢN LÝ TÀI NGUYÊN CUỐI TUẦN 1

- [ ] Tất cả ảnh chụp màn hình trong [`docs/evidence/week1/`](../evidence/week1/) đã hiển thị rõ **`Account ID`**, **`Region: us-east-1`** và **thời gian thực tế**.
- [x] **Dọn dẹp tài nguyên (Resource Cleanup):** Đã xóa toàn bộ tài nguyên thử nghiệm (bảng DynamoDB, SNS Topic, CloudWatch Alarm, S3 bucket) sau buổi thực hành; ảnh kiểm tra sau dọn dẹp: [`docs/evidence/week1/cleanup-tuong.png`](../evidence/week1/cleanup-tuong.png). Chi phí phát sinh Tuần 1: `$0,00` (trang Learner Lab hiển thị `Used $0 of $50`, ảnh: [`docs/evidence/week1/credit-usage-tuong.png`](../evidence/week1/credit-usage-tuong.png)).

---

## 5. KẾ HOẠCH CHUYỂN TIẾP SANG TUẦN 2

- **Nguyễn Thành Tiến:** Khai báo IaC (`template.yaml`) cho API Gateway, S3 Static Website, Lambda `CreateLink` & `GetStats`; lập trình `validators.py`, `create.py`, `stats.py`, phần form tạo link và chạy `sam deploy` kiểm thử trên `us-east-1`.
- **Nguyễn Đặng Cao Tường:** Khai báo IaC (`template.yaml`) cho DynamoDB `LinksTable` (TTL + Streams), Lambda `RedirectLink` & `ArchiveExpiredLink`; lập trình `redirect.py`, `ttl_archive.py`, phần giao diện thống kê và thực nghiệm chứng minh mã **`410 Gone`** trên AWS thật.
