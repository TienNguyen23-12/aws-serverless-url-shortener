# 🗺️ LỘ TRÌNH THỰC HIỆN ĐỒ ÁN (PROJECT ROADMAP)
## Đề tài: Serverless URL Shortener Service (Đợt 2 – HK1 2026–2027)

- **Môn học:** Điện toán đám mây (Cloud Computing)
- **Giảng viên hướng dẫn (GVHD):** TS. Huỳnh Xuân Phụng
- **Thời lượng thực hiện:** 4 tuần *(Cam kết tối thiểu $\ge 8$ giờ/tuần/thành viên)*
- **Môi trường triển khai:** AWS Learner Lab (`us-east-1`, sử dụng `LabRole` / `LabInstanceProfile`)
- **Tài liệu đặc tả đề tài:** [`docs/serverless_url_shortener_service_project_specification.md`](./serverless_url_shortener_service_project_specification.md)

---

## 1. THÀNH VIÊN NHÓM & PHÂN CHIA TRỤ CỘT CLOUD

Cả hai thành viên cùng trực tiếp thiết kế kiến trúc, viết hạ tầng IaC (`template.yaml`), lập trình hàm Lambda, triển khai thực tế trên AWS Learner Lab và review chéo 100% commit của nhau. Công việc được chia cân bằng theo **2 trụ cột dịch vụ Cloud ngang nhau**:

| STT | Họ và Tên | MSSV | Trụ cột Cloud phụ trách | Phạm vi dịch vụ AWS & Công việc chính |
| :-: | :--- | :---: | :--- | :--- |
| 1 | **Nguyễn Thành Tiến** | `24110352` | **Cloud Ingress, Security/Auditing & CI/CD** | - **Hạ tầng IaC & Dịch vụ AWS:** API Gateway (`AWS::Serverless::Api`, CORS, Stage, Tags), S3 Static Website Hosting & Bucket Policy, **AWS CloudTrail** (Data Events + S3 Audit Bucket), **AWS CodePipeline / CodeBuild** (dùng `LabRole`).<br>- **Serverless Compute & Test:** Hàm Lambda `CreateLink` (Validate & Sanitize Input) và `GetStats`, phần giao diện tạo link, Unit Tests & **Automated API Integration Tests** chạy trong CI/CD.<br>- **Vận hành & Chi phí:** Theo dõi CloudWatch Metrics/Logs trong lúc chạy tải, thống kê tổng chi phí thực tế trên AWS Billing theo Tag, thực hiện Resource Cleanup & đồng tổng hợp Báo cáo/Demo. |
| 2 | **Nguyễn Đặng Cao Tường** | `24110375` | **Cloud Data/TTL, Observability & FinOps** | - **Hạ tầng IaC & Dịch vụ AWS:** **Amazon DynamoDB** (`LinksTable`, TTL `ttl_expire`, DynamoDB Streams `OLD_IMAGE`), **Amazon CloudWatch** (EMF Custom Metrics & bộ 4 **CloudWatch Alarms**), **Amazon SNS** (Topic & Email Cảnh báo).<br>- **Serverless Compute & Test:** Hàm Lambda `RedirectLink` (`301`, Atomic Counter, `410 Gone`) và `ArchiveExpiredLink` (xử lý TTL Stream), phần giao diện tra cứu thống kê/`410 Gone`, Unit Tests cho luồng Redirect/TTL.<br>- **Hiệu năng & Tối ưu chi phí:** Xây dựng kịch bản **Locust Load Test (100 users / 10 phút)** đo `p50/p95/p99` & throttling, lập báo cáo tối ưu chi phí **DynamoDB On-Demand vs Provisioned**, đồng thực hiện Cleanup & Báo cáo/Demo. |

---

## 2. ĐỊNH HƯỚNG GIẢI PHÁP KỸ THUẬT CHO CÁC YÊU CẦU TRỌNG TÂM

Từ các yêu cầu chuyên môn và yêu cầu nâng cao của đề tài, nhóm thống nhất các quyết định thiết kế cốt lõi ngay từ đầu để đảm bảo tính chặt chẽ, bảo mật và tối ưu hiệu năng:

| Hạng mục yêu cầu | Bài toán kỹ thuật đặt ra | Giải pháp thiết kế của nhóm (Tiến & Tường) |
| :--- | :--- | :--- |
| **1. Giới hạn Lambda Concurrency** | Tổng Lambda concurrency toàn hệ thống phải $\le 10$ và `Reserved Concurrency` mỗi hàm $\le 5$ (nếu khai báo chung ở `Globals` sẽ dễ làm tổng vượt quá 10). | Cấp phát tường minh theo từng hàm qua `Parameters`: `Redirect = 4`, `Create = 2`, `Stats = 2`, `TTLStream = 1` (**Tổng = 9 $\le 10$**, mỗi hàm $\le 5$). |
| **2. Xử lý TTL & Mã `410 Gone`** | Cần trả mã **`410 Gone`** rõ ràng cho liên kết hết hạn (khác với `404 Not Found`), trong khi tiến trình xóa nền của DynamoDB TTL có thể trễ tới 48 giờ. | Kết hợp **2 cơ chế**: (1) Kiểm tra tức thời `now >= ttl_expire` trong Lambda; (2) Dùng **DynamoDB Streams (`OLD_IMAGE`)** bắt sự kiện xóa tự động của TTL để lưu dấu vết (tombstone), đảm bảo trả **`410 Gone`** chuẩn xác ngay cả sau khi bản ghi gốc đã bị TTL xóa vật lý khỏi bảng chính. |
| **3. Bảo mật Input & Kiểm toán (Audit)** | Chặn các URL quá dài, sai định dạng hoặc độc hại; đồng thời truy vết kiểm toán được thao tác `create` và `redirect`. | Validate & sanitize bằng `urllib.parse` + regex, giới hạn `long_url <= 2048` ký tự, chặn localhost/private IP, chống trùng `short_id`. Cấu hình **AWS CloudTrail** ghi Data Events cho DynamoDB (`PutItem` khi `create`, `UpdateItem` khi `redirect`) lưu vào S3. |
| **4. Giám sát & Cảnh báo (Alarms + SNS)** | Cảnh báo tự động cho lỗi Lambda, API Gateway `4xx`/`5xx` và DynamoDB Write Throttles mà không làm tăng độ trễ xử lý khi tải cao. | Ghi Custom Metric qua **CloudWatch Embedded Metric Format (EMF)** (độ trễ 0ms). Khai báo IaC cho bộ **CloudWatch Alarms** kết nối **SNS Topic** gửi email tự động và tài liệu hóa lý do chọn từng ngưỡng. |
| **5. Kiểm thử tải & Phân tích chi phí** | Chạy **Locust 100 concurrent users trong 10 phút**, thu thập `p50/p95/p99`, throttling và so sánh chi phí hai chế độ DynamoDB. | Viết `locustfile.py` mô phỏng lưu lượng thực tế (tỷ lệ Read/Write 9:1, dùng `allow_redirects=False` để đo đúng độ trễ API Gateway/Lambda và không bắn tải sang web đích), xuất CSV/biểu đồ và tính điểm hòa vốn giữa **On-Demand** và **Provisioned Throughput**. |
| **6. IaC, Tagging & CI/CD** | Gói gọn toàn bộ hạ tầng trong **1 template SAM tham số hóa duy nhất**, gắn đủ Tag và tự động hóa triển khai + kiểm thử dưới quyền `LabRole`. | Tham số hóa toàn bộ `template.yaml`; khai báo tường minh `AWS::Serverless::Api` để gắn đủ Tag `Project`/`Owner`; dựng pipeline `CodeBuild`/`CodePipeline` chạy bằng `LabRole` tự động build, deploy, cập nhật cấu hình S3 Frontend và chạy `pytest` kiểm thử API. |
| **7. Quản lý tiến độ & Hồ sơ nộp bài** | Đảm bảo chất lượng minh chứng thực tế trên AWS Learner Lab, kiểm soát chi phí và hoàn thành đầy đủ báo cáo + demo đúng hạn. | Duy trì viết báo cáo cuốn chiếu từng tuần song song với Worklog, dọn dẹp tài nguyên cuối mỗi buổi thực hành và khóa sổ Báo cáo cuối kỳ + Video Demo ($\le 10$ phút) trước hạn tối thiểu 24 giờ. |

---

## 3. KIẾN TRÚC MỤC TIÊU & QUY ƯỚC HẠ TẦNG

### 3.1. Sơ đồ luồng kiến trúc tổng thể

```mermaid
flowchart LR
    User["Người dùng / Locust"] -->|HTTPS| S3Web["S3 Static Website<br>(index.html + stats UI)"]
    User -->|REST API| APIGW["API Gateway<br>(Stage: Prod)"]

    APIGW -->|POST /links| FnCreate["Lambda: CreateLink<br>(Reserved Conc: 2)"]
    APIGW -->|GET /{short_id}| FnRedirect["Lambda: RedirectLink<br>(Reserved Conc: 4)"]
    APIGW -->|GET /{short_id}/stats| FnStats["Lambda: GetStats<br>(Reserved Conc: 2)"]

    FnCreate -->|PutItem| DDB[("DynamoDB: LinksTable<br>(TTL: ttl_expire)")]
    FnRedirect -->|Atomic UpdateItem / GetItem| DDB
    FnStats -->|GetItem| DDB

    DDB -->|DynamoDB Stream<br>TTL REMOVE Event| FnTTL["Lambda: ArchiveExpiredLink<br>(Reserved Conc: 1)"]
    FnTTL -->|Save Tombstone| DDB

    DDB -.->|Data Events: create/redirect| Trail["AWS CloudTrail"]
    Trail -.->|Audit Logs| S3Audit["S3 Audit & Artifact Bucket"]

    FnCreate & FnRedirect & FnStats & APIGW & DDB -.->|Metrics & Logs| CW["CloudWatch<br>(Logs + Alarms)"]
    CW -->|Threshold Breached| SNS["Amazon SNS Topic<br>(Email Cảnh báo)"]

    Git["GitHub Repo"] -->|Trigger / Source| CICD["AWS CodePipeline + CodeBuild<br>(Role: LabRole)"]
    CICD -->|sam deploy + pytest + s3 sync| APIGW & S3Web
```

### 3.2. Quy ước bắt buộc trên AWS Learner Lab
- **Region cố định:** `us-east-1` (N. Virginia).
- **IAM Role duy nhất:** `arn:aws:iam::<AWS_ACCOUNT_ID>:role/LabRole` *(Tuyệt đối không tạo mới IAM Role/Policy trong SAM template)*.
- **Ngân sách Lambda Concurrency ($\le 10$):** Tổng `ReservedConcurrentExecutions` toàn stack $\le 9$ (mỗi hàm $\le 5$).
- **Quy ước Tagging bắt buộc trên mọi tài nguyên:**
  - `Project`: `ServerlessURLShortener`
  - `Owner`: `24110352_24110375` *(Cập nhật MSSV chính xác vào `samconfig.toml` ngay Tuần 1)*
- **Cấu trúc thư mục chuẩn của Repository:**
  ```text
  aws-serverless-url-shortener/
  ├── backend/
  │   ├── common/              # Validator, sanitizer, response helper, EMF logger
  │   ├── create.py            # POST /links
  │   ├── redirect.py          # GET /{short_id} (301 Redirect / 410 Gone / 404)
  │   ├── stats.py             # GET /{short_id}/stats
  │   └── ttl_archive.py       # Xử lý DynamoDB Stream khi TTL xóa bản ghi -> 410 Gone
  ├── frontend/
  │   ├── index.html           # Giao diện rút gọn link & trang thống kê chi tiết
  │   ├── app.js               # Logic gọi API, hiển thị trạng thái 301 / 404 / 410
  │   └── style.css
  ├── tests/
  │   ├── unit/                # Unit tests kiểm tra validate/sanitize, logic 410 Gone
  │   ├── integration/         # Automated API tests chạy trong CI/CD sau khi deploy
  │   └── load/                # locustfile.py & script xuất báo cáo tải 100 users / 10m
  ├── cicd/
  │   └── buildspec.yaml       # Đặc tả build, deploy SAM, sync S3 & test tự động cho CodeBuild
  ├── scripts/                 # Script hỗ trợ đồng bộ S3 Frontend / dọn dẹp tài nguyên
  ├── docs/
  │   ├── ROADMAP.md
  │   ├── architecture/        # Sơ đồ Draw.io (.drawio + .png), API Contract, DB Schema
  │   ├── monitoring-and-security.md  # Giải trình ngưỡng CloudWatch Alarms & CloudTrail
  │   ├── load-test-and-cost-analysis.md # Kết quả Locust p50/p95/p99 & bài toán chi phí DynamoDB
  │   ├── ai-usage-log.md      # Nhật ký minh bạch các phần có hỗ trợ từ LLM/AI
  │   ├── evidence/            # Ảnh chụp màn hình theo từng tuần (week1 -> week4)
  │   └── worklogs/            # worklog-week1.md -> worklog-week4.md
  ├── template.yaml            # Template AWS SAM duy nhất, tham số hóa toàn bộ stack
  └── samconfig.toml
  ```

### 3.3. Quy tắc Git Workflow & Lịch sử Commit tự nhiên ("Commit dơ" – Không commit kiểu AI)

> [!WARNING]
> **Tuyệt đối không commit kiểu AI!** Lịch sử Git là minh chứng trực tiếp cho quá trình tự tay triển khai của từng sinh viên khi GVHD kiểm tra repository và vấn đáp.

- **Các kiểu "Commit mùi AI" bị cấm trong nhóm:**
  - Gom cả tuần hoặc hàng trăm dòng code hoàn chỉnh vào 1 commit khổng lồ duy nhất (*one-shot code dump*).
  - Viết commit message bóng bẩy, máy móc kiểu LLM sinh tự động (ví dụ: `✨ feat(lambda): implement comprehensive RFC-3986 URL validation and sanitization pipeline`, dùng icon/emoji màu mè, viết đoạn văn gạch đầu dòng sáo rỗng trong body commit, hoặc để dính chữ ký `Co-authored-by: ...`).
  - Một người đứng tên commit thay cho phần việc của người kia.
- **Nguyên tắc "Commit dơ" (Chân thực theo nhịp độ code & gỡ lỗi thật):**
  - **Chia nhỏ commit theo quá trình làm thật:** Code khung sườn commit 1 lần → test thử trên AWS phát sinh lỗi (CORS, thiếu biến môi trường, lệch format JSON, sai quyền S3...) sửa xong lại commit tiếp → tinh chỉnh tài liệu lại commit riêng. Giữ nguyên lịch sử sửa sai tự nhiên, không `squash` làm phẳng lịch sử quá mức.
  - **Commit message ngắn gọn, đời thường đúng chất sinh viên:** Dùng tiếng Việt (không dấu hoặc có dấu) hoặc cụm từ tiếng Anh ngắn, đi thẳng vào việc vừa sửa. Ví dụ:
    - `khoi tao khung thu muc du an tuan 1`
    - `viet nhap schema dynamodb voi api contract`
    - `code tam ham create link co ban`
    - `fix loi cors khi goi tu s3 sang api gateway`
    - `sua redirect tra ve 410 gone thay vi 500 khi het ttl`
    - `bo sung tag cho api gateway trong template`
    - `them allow_redirects=False cho script locust`
  - **Đúng người – Đúng thời điểm:** **Tiến (`24110352`)** và **Tường (`24110375`)** bắt buộc cấu hình đúng `git config user.name` & `user.email` cá nhân, tự push các phần việc của mình rải đều trong tuần khớp với số giờ khai báo trong `worklog-weekX.md`.
  - **Làm việc trực tiếp trên nhánh `main`:** cả hai thành viên commit và push thẳng lên `main`, không tạo nhánh phụ và không dùng Pull Request. Trước mỗi lần push chạy `git pull --rebase origin main` để lấy commit mới của người kia và tránh xung đột; hai người cùng sửa một file thì báo nhau trước. Việc review chéo thực hiện bằng cách đọc lại commit của nhau trên `main`.

---

## 4. KẾ HOẠCH CHI TIẾT 4 TUẦN (WEEK-BY-WEEK EXECUTION PLAN)

> [!IMPORTANT]
> **Nguyên tắc vận hành hàng tuần:**
> 1. Mỗi thành viên đảm bảo **tối thiểu 8.0 giờ làm việc thực chất/tuần** và cập nhật đầy đủ vào `docs/worklogs/worklog-weekX.md`.
> 2. Duy trì thói quen **"commit dơ" tự nhiên hàng ngày** theo tiến độ làm thật (nhiều commit nhỏ, message mộc mạc, giữ dấu vết fix bug thực tế; không gộp 1 cục hay dùng văn phong commit của AI).
> 3. Mọi ảnh chụp màn hình minh chứng trên AWS Console/CLI **bắt buộc hiển thị rõ góc trên bên phải gồm `Account ID`, `Region (us-east-1)` và đồng hồ thời gian hệ thống**.
> 4. Cuối mỗi buổi thực hành trên Learner Lab, thực hiện quy trình **Resource Cleanup** (`sam delete` hoặc xóa stack thử nghiệm) để bảo toàn ngân sách credit.

---

### 📅 TUẦN 1: TÌM HIỂU DỊCH VỤ, THIẾT KẾ KIẾN TRÚC & THIẾT LẬP NỀN TẢNG
*(Bám sát Kế hoạch Tuần 1 của GVHD: Tìm hiểu dịch vụ, thiết kế kiến trúc, vẽ sơ đồ, thiết lập nền tảng IAM LabRole/S3..., và gắn thẻ tags)*

#### 🎯 Mục tiêu trọng tâm Tuần 1
1. Nắm vững cơ chế hoạt động và giới hạn của các dịch vụ: API Gateway, Lambda (Concurrency/Throttling), DynamoDB (TTL & Streams), S3, CloudFormation/SAM, CloudWatch, SNS, CloudTrail, CodePipeline/CodeBuild dưới quyền `LabRole`.
2. Hoàn chỉnh bộ tài liệu thiết kế kỹ thuật (Architecture Diagram, Parameterized IaC Design, DynamoDB Schema hỗ trợ `410 Gone`, RESTful API Contract).
3. Thiết lập môi trường phát triển cục bộ cho cả 2 máy, kiểm chứng quyền thực tế của `LabRole` trên AWS Learner Lab và khởi tạo khung dự án chuẩn kèm quy ước Tagging.

#### 👥 Bảng phân công & Định mức giờ làm việc Tuần 1

| Thành viên | Đầu việc cụ thể (Tasks) | Giờ dự kiến | Sản phẩm đầu ra (Deliverables) |
| :--- | :--- | :---: | :--- |
| **Nguyễn Thành Tiến**<br>*(`24110352`)* | **T1.1.** Chuẩn hóa GitHub Repo (chỉ dùng nhánh `main`, commit trực tiếp, không tạo nhánh phụ; `.gitignore` chặn `.aws-sam/` và khóa AWS), khởi tạo khung thư mục dự án, Worklog và AI-log. | 1.5h | Cấu trúc repo chuẩn, `docs/worklogs/worklog-week1.md`, `docs/ai-usage-log.md` |
| | **T1.2.** Khảo sát môi trường AWS Learner Lab (`us-east-1`): trích xuất ARN `LabRole`, kiểm thử quyền thực tế đối với API Gateway, Lambda, S3, CloudTrail và CodeBuild; lập quy ước Tagging (`Project`, `Owner`) & phân bổ ngân sách Concurrency ($\le 10$). | 2.5h | `docs/architecture/tagging-and-lab-limits.md` + ảnh `aws sts get-caller-identity` |
| | **T1.3.** Thiết kế & vẽ Sơ đồ kiến trúc tổng thể trên Draw.io (nhánh Ingress API Gateway, Lambda, S3 Hosting, CloudTrail & CI/CD Pipeline); đặc tả API Contract cho `POST /links`, `GET /{short_id}/stats` và quy tắc Validate/Sanitize URL. | 3.0h | `docs/architecture/architecture-diagram.drawio`/`.png`, phần 1 `api-contract.md` |
| | **T1.4.** Cài đặt AWS CLI v2, SAM CLI, Python 3.12, Docker; dựng khung `template.yaml` nháp (`Parameters`, `Globals`, `Tags`) và kiểm thử `sam validate`. | 2.0h | Khung `template.yaml` (v0.1) |
| | **Họp nhóm Tuần 1:** Ghép nối sơ đồ kiến trúc, thống nhất API Contract – DynamoDB Schema và chốt đầu việc IaC/Lambda Tuần 2. | 1.0h | Biên bản họp trong Worklog Tuần 1 |
| | **Tổng cộng (Nguyễn Thành Tiến)** | **10.0 giờ** | *(Đạt yêu cầu $\ge 8$h/tuần)* |
| **Nguyễn Đặng Cao Tường**<br>*(`24110375`)* | **T1.5.** Khảo sát dịch vụ **DynamoDB** (TTL, Streams `OLD_IMAGE`, On-Demand vs Provisioned) & **CloudWatch / SNS** trên AWS Learner Lab (`us-east-1`); kiểm tra quyền `LabRole` cho DynamoDB Streams, CloudWatch Alarms và SNS Topic. | 2.5h | Ghi chú kiểm chứng dịch vụ & ảnh `aws sts get-caller-identity` |
| | **T1.6.** Thiết kế **DynamoDB Schema (`LinksTable`)** hỗ trợ cơ chế TTL và bản ghi dấu vết (tombstone) để phân biệt chuẩn xác `404 Not Found` vs **`410 Gone`**; hoàn thiện API Contract cho `GET /{short_id}` và bổ sung nhánh Data/Observability vào Sơ đồ kiến trúc. | 3.0h | `docs/architecture/dynamodb-schema.md`, hoàn chỉnh `api-contract.md` |
| | **T1.7.** Cài đặt AWS CLI v2, SAM CLI, Python 3.12, Docker, `pytest`, `locust`; thiết kế khung thử nghiệm `sam validate` cho phần tài nguyên DynamoDB & SNS. | 2.0h | Môi trường local sẵn sàng + cấu hình nháp DynamoDB trong `template.yaml` |
| | **T1.8.** Nghiên cứu bảng giá DynamoDB (`us-east-1`: WRU/RRU vs WCU/RCU) phục vụ bài toán FinOps Tuần 4 và phác thảo bố cục giao diện S3 (tạo link kèm TTL + xem thống kê). | 1.5h | Khung công thức tính chi phí DynamoDB & wireframe `frontend/` |
| | **Họp nhóm Tuần 1:** Đối chiếu Schema với API Contract, kiểm tra kết nối AWS CLI chéo và chốt phân công triển khai Tuần 2. | 1.0h | Biên bản họp trong Worklog Tuần 1 |
| | **Tổng cộng (Nguyễn Đặng Cao Tường)** | **10.0 giờ** | *(Đạt yêu cầu $\ge 8$h/tuần)* |

#### ✅ Checklist nghiệm thu & Minh chứng Tuần 1
- [ ] Sơ đồ kiến trúc `.png` rõ nét, phản ánh đúng 100% dịch vụ AWS sử dụng.
- [ ] Tài liệu API Contract quy định rõ trường hợp trả về `301`, `400`, `404`, `410 Gone`, `429`.
- [ ] Ảnh chụp màn hình AWS Console & Terminal xác nhận Region `us-east-1`, `Account ID`, `LabRole` và S3 staging bucket đã gắn đủ Tag `Project` & `Owner`.
- [ ] Hoàn thành `docs/worklogs/worklog-week1.md` và xóa sạch các stack nháp cuối buổi.

---

### 📅 TUẦN 2: TRIỂN KHAI TÍNH NĂNG CỐT LÕI, BẢO MẬT INPUT & CƠ CHẾ `410 GONE`
*(Bám sát Kế hoạch Tuần 2 của GVHD: Triển khai các tính năng cốt lõi trên AWS và kiểm thử từng thành phần + Yêu cầu nâng cao mục 2 về Input Validation & `410 Gone`)*

#### 🎯 Mục tiêu trọng tâm Tuần 2
1. Hoàn thiện và triển khai thành công các dịch vụ cốt lõi (API Gateway, Lambda, DynamoDB với TTL, S3 Static Website) thông qua **1 template SAM tham số hóa (`template.yaml`)** tuân thủ nghiêm ngặt giới hạn Concurrency $\le 10$.
2. Lập trình hoàn chỉnh bộ hàm Lambda với bộ lọc **Validate & Sanitize Input** chống dữ liệu độc hại/sai chuẩn.
3. Triển khai và chứng minh thực nghiệm cơ chế liên kết hết hạn trả về mã **`410 Gone`** rõ ràng (kể cả trước và sau khi tiến trình nền DynamoDB TTL quét xóa bản ghi).
4. Chạy kiểm thử đơn vị (Unit Test), kiểm thử thành phần và kiểm thử tải nhẹ (Light Load Test) bước đầu ghi nhận hiện tượng Throttling.

#### 👥 Bảng phân công & Định mức giờ làm việc Tuần 2

| Thành viên | Đầu việc cụ thể (Tasks) | Giờ dự kiến | Sản phẩm đầu ra (Deliverables) |
| :--- | :--- | :---: | :--- |
| **Nguyễn Thành Tiến**<br>*(`24110352`)* | **T2.1.** Khai báo IaC trong `template.yaml` cho nhóm tài nguyên **Ingress & Hosting**: `AWS::Serverless::Api` (CORS + Tags), `CreateLinkFunction` (`ReservedConc=2`), `GetStatsFunction` (`ReservedConc=2`) dùng `LabRole`, và `FrontendBucket` (S3 Static Website + BucketPolicy + Tags). | 3.0h | Phần IaC API Gateway, S3 & 2 hàm Lambda trong `template.yaml` |
| | **T2.2.** Lập trình `backend/common/validators.py`, `backend/create.py` (Validate & Sanitize URL $\le 2048$ ký tự, chặn private IP/sai định dạng, chống trùng `short_id`) và `backend/stats.py`; viết Unit Tests tương ứng trong `tests/unit/`. | 3.0h | `validators.py`, `create.py`, `stats.py` + Unit Tests Pass |
| | **T2.3.** Xây dựng phần giao diện tạo link rút gọn (có chọn TTL) trên `frontend/`, viết script lấy `ApiEndpoint` từ CloudFormation Outputs và đồng bộ lên S3 (`aws s3 sync`); thực thi `sam build && sam deploy` kiểm chứng Tags & Concurrency trên AWS Console. | 2.0h | Script `scripts/deploy_frontend.*`, ảnh Console Stack/API GW/S3 |
| | **Phối hợp kiểm thử & Họp nhóm Tuần 2:** Cùng Tường chạy Light Load Test (50 requests đồng thời) kiểm chứng Lambda Throttling và rà soát toàn bộ stack trên `us-east-1`. | 1.5h | Minh chứng Light Load Test + Worklog Tuần 2 |
| | **Tổng cộng (Nguyễn Thành Tiến)** | **9.5 giờ** | *(Đạt yêu cầu $\ge 8$h/tuần)* |
| **Nguyễn Đặng Cao Tường**<br>*(`24110375`)* | **T2.4.** Khai báo IaC trong `template.yaml` cho nhóm tài nguyên **Data & TTL**: bảng DynamoDB `LinksTable` (`TimeToLiveSpecification` trên `ttl_expire`, `StreamSpecification: OLD_IMAGE`, Tags), `RedirectFunction` (`ReservedConc=4`) và `ArchiveExpiredLinkFunction` (`ReservedConc=1`, Event Source Mapping từ DynamoDB Stream) dùng `LabRole`. | 3.0h | Phần IaC DynamoDB, Streams & 2 hàm Lambda trong `template.yaml` |
| | **T2.5.** Lập trình `backend/redirect.py` (Atomic Counter `clicks`, trả `301` + `Cache-Control: no-store`, kiểm tra tức thời `ttl_expire` & tombstone trả **`410 Gone`**, trả `404` nếu không tồn tại) và `backend/ttl_archive.py`; viết Unit Tests kiểm chứng đủ luồng `301`/`404`/`410`. | 3.0h | `redirect.py`, `ttl_archive.py` + Unit Tests Pass |
| | **T2.6.** Hoàn thiện phần trang thống kê & hiển thị trạng thái `410 Expired` trên `frontend/`; trực tiếp chạy `sam deploy` thử nghiệm trên `us-east-1`, tạo link có TTL = 60 giây và chụp minh chứng DynamoDB TTL xóa bản ghi + HTTP **`410 Gone`** thực tế. | 2.5h | Giao diện thống kê hoàn chỉnh + ảnh minh chứng `410 Gone` & `TimeToLiveDeletedItemCount` |
| | **Phối hợp kiểm thử & Họp nhóm Tuần 2:** Chạy Light Load Test kiểm chứng cơ chế Throttling ở mức Reserved Concurrency và kiểm tra chéo commit của Tiến. | 1.5h | Minh chứng Throttling trên CloudWatch + Worklog Tuần 2 |
| | **Tổng cộng (Nguyễn Đặng Cao Tường)** | **10.0 giờ** | *(Đạt yêu cầu $\ge 8$h/tuần)* |

#### ✅ Checklist nghiệm thu & Minh chứng Tuần 2
- [ ] API `POST /links` chặn thành công URL sai định dạng và URL > 2048 ký tự với mã `400 Bad Request`.
- [ ] API `GET /{short_id}` trả đúng `301 Moved Permanently` và tăng đúng `clicks` trong DynamoDB.
- [ ] Có ảnh chụp minh chứng bản ghi hết hạn bị xóa bởi DynamoDB TTL và khi truy cập lại trả về đúng **`HTTP/1.1 410 Gone`**.
- [ ] Có ảnh chụp kết quả chạy Light Load Test ghi nhận hiện tượng Throttling khi vượt ngưỡng Reserved Concurrency.
- [ ] Hoàn thành `docs/worklogs/worklog-week2.md` và chạy `sam delete` dọn dẹp tài nguyên cuối buổi.

---

### 📅 TUẦN 3: BẢO MẬT KIỂM TOÁN (CLOUDTRAIL), GIÁM SÁT TỰ ĐỘNG (ALARMS/SNS) & CI/CD PIPELINE
*(Bám sát Kế hoạch Tuần 3 của GVHD: Tích hợp hệ thống, bảo mật, giám sát CloudWatch, tự động hóa/IaC + Yêu cầu nâng cao mục 1, mục 2 và mục 4)*

#### 🎯 Mục tiêu trọng tâm Tuần 3
1. Tích hợp **AWS CloudTrail** ghi nhận nhật ký kiểm toán (audit logs) cho các thao tác tạo liên kết (`create`) và chuyển hướng (`redirect`).
2. Cấu hình tự động bằng IaC hệ thống **CloudWatch Alarms** (Lambda Errors, API Gateway `4xx`/`5xx`, DynamoDB Write Throttle Exceptions) gửi cảnh báo qua **SNS Topic**, kèm tài liệu giải trình chi tiết từng ngưỡng (threshold).
3. Xây dựng hoàn chỉnh **CI/CD Pipeline (`CodePipeline` / `CodeBuild`)** sử dụng `LabRole`, tự động hóa hoàn toàn quy trình từ khi `git push` -> Unit Test -> `sam deploy` -> Sync S3 -> **Automated API Integration Tests**.
4. **Cải thiện UI** trên `frontend/` (bố cục, hiển thị thích ứng, thông báo lỗi/trạng thái rõ ràng) để chuẩn bị cho phần demo.

#### 👥 Bảng phân công & Định mức giờ làm việc Tuần 3

| Thành viên | Đầu việc cụ thể (Tasks) | Giờ dự kiến | Sản phẩm đầu ra (Deliverables) |
| :--- | :--- | :---: | :--- |
| **Nguyễn Thành Tiến**<br>*(`24110352`)* | **T3.1.** Mở rộng `template.yaml` bổ sung **AWS CloudTrail** + S3 Audit Bucket (kèm Bucket Policy chuẩn cho `cloudtrail.amazonaws.com`), cấu hình **Advanced Event Selectors (Data Events)** trên bảng DynamoDB `LinksTable` để ghi log kiểm toán cho các thao tác `create` (`PutItem`) và `redirect` (`UpdateItem`). | 3.0h | Cấu hình CloudTrail trong `template.yaml` + ảnh log `PutItem`/`UpdateItem` trên S3/CloudTrail |
| | **T3.2.** Xây dựng **CI/CD Pipeline** bằng **AWS CodePipeline & CodeBuild** sử dụng `LabRole`: viết `cicd/buildspec.yaml` tự động chạy `pytest tests/unit`, `sam build`, `sam deploy --no-confirm-changeset`, đồng bộ S3 Frontend và chạy kiểm thử API sau triển khai. | 3.5h | `cicd/buildspec.yaml` + Pipeline chạy xanh (`Succeeded`) trên AWS Console |
| | **T3.3.** Phát triển bộ **Automated API Integration Tests (`tests/integration/test_api.py`)** gắn trực tiếp vào bước post-deploy của CodeBuild để kiểm tra đầu-cuối (`POST /links` `200/400`, `GET /{short_id}` `301/404`, `GET /{short_id}/stats` `200`). | 2.0h | `tests/integration/test_api.py` chạy tự động trong CodeBuild |
| | **Phối hợp kiểm thử & Họp nhóm Tuần 3:** Thử nghiệm `git push` kích hoạt CI/CD end-to-end, kiểm tra log CloudTrail và phối hợp xác nhận email cảnh báo SNS. | 1.5h | Minh chứng Pipeline, CloudTrail & Worklog Tuần 3 |
| | **Tổng cộng (Nguyễn Thành Tiến)** | **10.0 giờ** | *(Đạt yêu cầu $\ge 8$h/tuần)* |
| **Nguyễn Đặng Cao Tường**<br>*(`24110375`)* | **T3.4.** Khai báo IaC trong `template.yaml` cho **Amazon SNS Topic** (tham số hóa `AlertEmail`) và bộ **4 CloudWatch Alarms** bắt buộc:<br>1. `LambdaErrorsAlarm` (Tổng `Errors` của các hàm Lambda)<br>2. `ApiGateway4xxAlarm` (`4XXError` của API Gateway)<br>3. `ApiGateway5xxAlarm` (`5XXError` của API Gateway)<br>4. `DynamoDBWriteThrottleAlarm` (`WriteThrottleEvents` của `LinksTable`). | 3.5h | Các resource `AWS::SNS::Topic` & `AWS::CloudWatch::Alarm` trong `template.yaml` |
| | **T3.5.** Tối ưu hóa việc ghi Custom Metric `TotalLinkClicks` trong `redirect.py` sang chuẩn **CloudWatch Embedded Metric Format (EMF)** và dựng **CloudWatch Dashboard** tổng hợp để theo dõi hệ thống tập trung. | 2.0h | Cập nhật `backend/redirect.py` + CloudWatch Dashboard |
| | **T3.6.** Soạn tài liệu kỹ thuật giải trình chi tiết cơ sở chọn từng ngưỡng cảnh báo (`Metric`, `Statistic`, `Period`, `EvaluationPeriods`, `Threshold`, `TreatMissingData`) gắn với giới hạn Concurrency $\le 10$ và mô tả luồng kiểm toán CloudTrail. | 2.5h | `docs/monitoring-and-security.md` |
| | **T3.7.** **Cải thiện giao diện người dùng** trên `frontend/` (`index.html`, `style.css`, `app.js`): rà soát bố cục, màu sắc, khả năng đọc và hiển thị thích ứng trên điện thoại; thông báo lỗi/trạng thái rõ ràng hơn (`400`, `404`, `410 Expired`, loading); kiểm tra lại giao diện sau khi `sam deploy` và sync S3. | 2.0h | `frontend/` đã cải thiện + ảnh chụp giao diện trước/sau |
| | **Phối hợp kiểm thử & Họp nhóm Tuần 3:** Chủ động kích hoạt lỗi trên AWS để kiểm chứng Alarm chuyển `IN ALARM` và nhận email cảnh báo từ SNS; rà soát tính tham số hóa toàn diện của `template.yaml` (v2.0). | 2.0h | Ảnh chụp Alarm `IN ALARM` + Email SNS thực tế + Worklog Tuần 3 |
| | **Tổng cộng (Nguyễn Đặng Cao Tường)** | **12.0 giờ** | *(Đạt yêu cầu $\ge 8$h/tuần)* |

#### ✅ Checklist nghiệm thu & Minh chứng Tuần 3
- [ ] Toàn bộ hạ tầng nằm gọn trong **1 file `template.yaml` duy nhất có tham số hóa**, chạy hoàn toàn dưới quyền `LabRole` và tổng Concurrency $\le 10$.
- [ ] Có ảnh chụp CloudWatch Alarms chuyển trạng thái cảnh báo và email gửi về từ SNS Topic, kèm bảng giải thích lý do chọn từng ngưỡng.
- [ ] Có ảnh chụp bản ghi kiểm toán CloudTrail (Data Events) chứng minh truy vết được thao tác `create` và `redirect`.
- [ ] Có ảnh chụp lịch sử chạy thành công của `CodePipeline` / `CodeBuild` kèm log chạy Automated API Tests.
- [ ] Có ảnh chụp UI `frontend/` trước và sau khi cải thiện, hiển thị đúng trên máy tính và điện thoại.
- [ ] Hoàn thành `docs/worklogs/worklog-week3.md` và dọn dẹp tài nguyên sau buổi thực hành (lưu ý tắt CloudTrail & xóa stack khi nghỉ giữa tuần để không phát sinh phí S3/CloudTrail ngoài ý muốn).

---

### 📅 TUẦN 4: KIỂM THỬ TẢI QUY MÔ LỚN (LOCUST), TỐI ƯU CHI PHÍ, BÁO CÁO & DEMO
*(Bám sát Kế hoạch Tuần 4 của GVHD: Kiểm thử tổng thể, tối ưu hóa chi phí, dọn dẹp tài nguyên, viết báo cáo và chuẩn bị demo + Yêu cầu nâng cao mục 3)*

#### 🎯 Mục tiêu trọng tâm Tuần 4
1. Thực thi bài **kiểm thử tải quy mô lớn bằng Locust với 100 người dùng đồng thời (concurrent users) liên tục trong 10 phút**; thu thập đầy đủ độ trễ **`p50`, `p95`, `p99`** và tổng số lượng **throttling**.
2. Hoàn thành **Báo cáo phân tích tối ưu hóa chi phí** so sánh định lượng giữa **DynamoDB On-Demand (Pay-per-Request)** và **Provisioned Throughput** dựa trên dữ liệu lưu lượng click thực tế thu được.
3. Tổng rà soát toàn bộ hệ thống (End-to-End Acceptance Test), đối soát tổng chi phí trên AWS Billing, thực hiện **Resource Cleanup** sạch sẽ sau khi quay demo, hoàn thiện **Báo cáo cuối kỳ** và **Video Demo ($\le 10$ phút)** hoàn chỉnh trước hạn tối thiểu 24 giờ.

#### 👥 Bảng phân công & Định mức giờ làm việc Tuần 4

| Thành viên | Đầu việc cụ thể (Tasks) | Giờ dự kiến | Sản phẩm đầu ra (Deliverables) |
| :--- | :--- | :---: | :--- |
| **Nguyễn Đặng Cao Tường**<br>*(`24110375`)* | **T4.1.** Lập trình & chạy kịch bản kiểm thử tải **`tests/load/locustfile.py`** với **100 concurrent users trong đúng 10 phút** (`--users 100 --spawn-rate 10 --run-time 10m`, bắt buộc `allow_redirects=False`): thu thập **`p50`, `p95`, `p99`**, RPS và số lượng throttling (`429`/`503`). | 3.5h | `tests/load/locustfile.py` + dữ liệu CSV/HTML kết quả Locust |
| | **T4.2.** Thực hiện **Phân tích tối ưu hóa chi phí DynamoDB (FinOps)**: từ lưu lượng thực tế ghi nhận được, lập công thức tính và so sánh chi phí tháng giữa **Pay-per-Request (On-Demand)** và **Provisioned Throughput** (có/không có Auto Scaling), xác định ngưỡng chuyển đổi tối ưu. | 3.0h | `docs/load-test-and-cost-analysis.md` |
| | **T4.3.** Soạn các chương báo cáo về DynamoDB TTL/`410 Gone`, CloudWatch Alarms/SNS, Kết quả Locust (`p50/p95/p99`) và Phân tích tối ưu chi phí. | 2.0h | Nội dung các chương phụ trách trong Báo cáo cuối kỳ |
| | **Phối hợp quay Demo, Dọn dẹp & Họp tổng kết:** Cùng quay Video Demo ($\le 10$ phút), kiểm tra chéo Cleanup và luyện tập hỏi-đáp vấn đáp. | 1.5h | Video Demo & Worklog Tuần 4 |
| | **Tổng cộng (Nguyễn Đặng Cao Tường)** | **10.0 giờ** | *(Đạt yêu cầu $\ge 8$h/tuần)* |
| **Nguyễn Thành Tiến**<br>*(`24110352`)* | **T4.4.** Giám sát trực tiếp hạ tầng trên CloudWatch Metrics/Logs trong suốt 10 phút chạy Locust 100 users; thu thập ảnh chụp biến động Concurrency, Throttles, Cold Start vs Warm Start và kích hoạt Alarms. | 2.0h | Bộ ảnh chụp CloudWatch trong phiên tải 100 users / 10 phút |
| | **T4.5.** Trích xuất báo cáo tổng chi phí thực tế của cả 4 tuần trên **AWS Billing & Cost Management** (lọc theo Tag `Project` / `Owner` và từng dịch vụ AWS). | 1.5h | Ảnh chụp & bảng tổng kết chi phí thực tế toàn dự án |
| | **T4.6.** Soạn các chương Kiến trúc, IaC tham số hóa, Bảo mật Input & CloudTrail, CI/CD Pipeline, Tổng chi phí AWS và biên tập hợp nhất **Báo cáo cuối kỳ** hoàn chỉnh. | 3.5h | File Báo cáo cuối kỳ hoàn chỉnh (`.pdf` / `.docx`) |
| | **T4.7.** Cùng xây dựng kịch bản, quay & hậu kỳ **Video Demo ($\le 10$ phút)**; thực hiện **Resource Cleanup triệt để** (xóa CloudFormation Stack, tắt CloudTrail, xóa S3 Buckets) và chụp minh chứng Console sạch tài nguyên. | 2.0h | Video Demo ($\le 10$ phút) + ảnh xác nhận Cleanup |
| | **Họp tổng kết & Nộp bài:** Rà soát checklist nộp bài với Tường, nộp hồ sơ trước hạn tối thiểu 24h và luyện tập vấn đáp. | 1.0h | Hồ sơ nộp bài đầy đủ 100% |
| | **Tổng cộng (Nguyễn Thành Tiến)** | **10.0 giờ** | *(Đạt yêu cầu $\ge 8$h/tuần)* |

#### ✅ Checklist nghiệm thu & Minh chứng Tuần 4
- [ ] Báo cáo HTML/CSV của Locust chứng minh chạy đủ **100 concurrent users trong 10 phút**, có số liệu rõ ràng cho **`p50`, `p95`, `p99`** và **throttling count**.
- [ ] Bảng tính toán đối chiếu chi phí **DynamoDB On-Demand vs Provisioned Throughput** có số liệu cụ thể dựa trên traffic thực tế đo được.
- [ ] Ảnh chụp tổng chi phí cuối kỳ trên AWS Billing & ảnh chụp xác nhận đã xóa sạch CloudFormation Stack / S3 Buckets sau khi kết thúc dự án.
- [ ] **Đã nộp Báo cáo cuối kỳ + Link GitHub + Worklog 4 tuần + Video Demo ($\le 10$ phút)** đúng hạn quy định.

---

## 5. QUẢN TRỊ RỦI RO KỸ THUẬT & CÁCH PHÒNG NGỪA TRÊN AWS LEARNER LAB

| Rủi ro tiềm ẩn | Mức độ | Biện pháp xử lý chủ động |
| :--- | :---: | :--- |
| **1. Lỗi `AccessDenied` khi tạo IAM Role trong SAM / CI/CD** | Cao | Khai báo cứng `Role: !Sub "arn:aws:iam::${AWS::AccountId}:role/LabRole"` cho mọi hàm Lambda, CodeBuild Project, CodePipeline và truyền `--role-arn` khi gọi CloudFormation. Không dùng SAM policy templates tự sinh Role. |
| **2. Phiên AWS Learner Lab tự tắt sau 4 giờ làm đổi `aws_session_token`** | Trung bình | Trước mỗi buổi làm việc hoặc trước khi chạy Locust 10 phút, khởi động lại Lab và cập nhật `~/.aws/credentials`. Với CI/CD chạy trên CodeBuild trong AWS thì dùng trực tiếp `LabRole` nội bộ nên không bị phụ thuộc CLI token ở máy cá nhân. |
| **3. Chạy Locust 100 users gây quá tải sang trang web đích (ví dụ trang trường)** | Cao | Trong `locustfile.py`, bắt buộc cấu hình `client.get(f"/{short_id}", allow_redirects=False)`. Locust sẽ dừng lại ngay khi nhận mã `301` từ API Gateway mà không truy cập tiếp vào `Location` đích, vừa đo chính xác độ trễ hệ thống của nhóm vừa an toàn tuyệt đối. |
| **4. DynamoDB TTL xóa ngầm chậm (tới 48h) làm gián đoạn buổi quay Demo** | Trung bình | Chuẩn bị sẵn 2 lớp minh chứng: (1) Tạo sẵn một số link có TTL ngắn từ hôm trước để quay cảnh bị xóa vật lý bởi TTL + biểu đồ `TimeToLiveDeletedItemCount`; (2) Tạo trực tiếp trong lúc quay demo link có `ttl_seconds = 30` để chứng minh ngay lập tức hệ thống trả về **`410 Gone`**. |
| **5. Quên nộp Báo cáo cuối kỳ hoặc thiếu minh chứng Account ID** | Cao | Khóa deadline nội bộ sớm hơn deadline của giảng viên **24 giờ**. Áp dụng quy tắc: ảnh chụp màn hình nào thiếu `Account ID` + `Region` + `Thời gian` phải chụp bổ sung ngay trong buổi lab đó trước khi chạy lệnh xóa stack. |
| **6. Lịch sử Git bị nghi ngờ copy/dùng AI sinh nguyên cục** | Cao | Cấm tuyệt đối commit 1 cục hoàn chỉnh hoặc dùng message hoa mỹ kiểu AI; cả 2 thành viên commit nhỏ liên tục theo từng bước code/test/fix bug thực tế và hiểu rõ từng dòng code để giải thích khi vấn đáp. |

---

## 6. TỔNG HỢP CAM KẾT ĐẦU RA CUỐI KỲ (FINAL DELIVERABLES CHECKLIST)

| STT | Hạng mục bàn giao | Người chịu trách nhiệm chính | Người kiểm duyệt chéo | Trạng thái mục tiêu |
| :-: | :--- | :--- | :--- | :---: |
| 1 | `template.yaml` tham số hóa, Backend Lambda & S3 Frontend trên GitHub | Tiến (API GW/S3/Create/Stats) & Tường (DDB/TTL/Redirect) | Cả hai | Tuần 2 – Tuần 3 |
| 2 | Hệ thống CloudWatch Alarms + SNS Topic, EMF & Tài liệu giải trình ngưỡng | Nguyễn Đặng Cao Tường | Nguyễn Thành Tiến | Tuần 3 |
| 3 | Bảo mật Input Validation, `410 Gone` (TTL Stream) & CloudTrail Audit Logs | Tiến (Input/CloudTrail) & Tường (`410 Gone`/TTL) | Cả hai | Tuần 2 – Tuần 3 |
| 4 | CI/CD Pipeline (`CodePipeline`/`CodeBuild`) + Automated API Tests | Nguyễn Thành Tiến | Nguyễn Đặng Cao Tường | Tuần 3 |
| 5 | Kết quả Locust (100 users / 10 phút: `p50, p95, p99`, throttling) & Báo cáo Chi phí DynamoDB | Nguyễn Đặng Cao Tường | Nguyễn Thành Tiến | Tuần 4 |
| 6 | Worklog chi tiết 4 tuần ($\ge 8$h/tuần/SV) + Nhật ký sử dụng AI (`ai-usage-log.md`) | Cả hai cùng cập nhật hàng tuần | Cả hai | Hàng tuần (1–4) |
| 7 | **Báo cáo cuối kỳ hoàn chỉnh** + Sơ đồ kiến trúc + Báo cáo tổng chi phí AWS | Tiến & Tường cùng biên soạn | Cả hai | Tuần 4 (Trước hạn 24h) |
| 8 | **Video Demo ($\le 10$ phút)** + Minh chứng dọn dẹp sạch tài nguyên (Cleanup) | Tiến & Tường cùng thực hiện | Cả hai | Tuần 4 (Trước hạn 24h) |
