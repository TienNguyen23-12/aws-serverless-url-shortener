# Serverless URL Shortener Service (AWS Learner Lab)

Đồ án môn **Điện toán đám mây (Cloud Computing)** – Đợt 2, HK1 2026–2027, Trường Đại học Công nghệ Kỹ thuật TP. HCM (HCM-UTE).  
Hệ thống rút gọn liên kết theo kiến trúc **Serverless** trên nền tảng **AWS** (`us-east-1`), tích hợp cơ chế hết hạn **TTL (`410 Gone`)**, kiểm tra/làm sạch dữ liệu đầu vào, giám sát **CloudWatch Alarms + SNS**, kiểm toán **CloudTrail** và **CI/CD (`CodePipeline` / `CodeBuild`)**.

---

## Thông tin chung

- **Giảng viên hướng dẫn:** TS. Huỳnh Xuân Phụng
- **Repository:** [https://github.com/TienNguyen23-12/aws-serverless-url-shortener](https://github.com/TienNguyen23-12/aws-serverless-url-shortener)
- **Region triển khai:** `us-east-1` (AWS Learner Lab)
- **IAM Role sử dụng:** `LabRole` (không tạo mới IAM Role/Policy)
- **Ngân sách Lambda Concurrency:** Tổng $\le 10$ (`Redirect=4`, `Create=2`, `Stats=2`, `TTLStream=1` — Tổng $= 9$)
- **Quy ước Tagging:**
  - `Project = ServerlessURLShortener`
  - `Owner = 24110352_24110375`

### Thành viên thực hiện

| STT | Họ và tên | MSSV | Vai trò & Trụ cột phụ trách |
| :-: | :--- | :---: | :--- |
| 1 | **Nguyễn Thành Tiến** | `24110352` | **Nhóm trưởng** – Cloud Ingress, Security/Auditing (`CloudTrail`), IaC (`template.yaml`) & CI/CD |
| 2 | **Nguyễn Đặng Cao Tường** | `24110375` | **Thành viên** – Cloud Data/TTL (`410 Gone`), Backend/Frontend, Observability (`CloudWatch`/`SNS`) & FinOps |

---

## Cấu trúc thư mục

```text
aws-serverless-url-shortener/
├── backend/
│   └── common/              # Validator, sanitizer, response helper, EMF logger
├── frontend/                # Giao diện web tĩnh host trên Amazon S3
├── tests/
│   ├── unit/                # Unit tests (pytest)
│   ├── integration/         # Automated API integration tests cho CI/CD
│   └── load/                # Locust load test (100 concurrent users / 10 phút)
├── cicd/                    # buildspec.yaml cho AWS CodeBuild
├── scripts/                 # Script đồng bộ S3 Frontend & dọn dẹp tài nguyên
├── docs/
│   ├── ROADMAP.md           # Lộ trình thực hiện 4 tuần
│   ├── architecture/        # Sơ đồ Draw.io (.drawio + .png), API Contract, DB Schema, Tagging/Limits
│   ├── evidence/            # Ảnh chụp màn hình minh chứng theo tuần (week1 -> week4)
│   ├── worklogs/            # Nhật ký làm việc hằng tuần (worklog-week1.md -> worklog-week4.md)
│   └── ai-usage-log.md      # Nhật ký minh bạch việc tham khảo AI
├── template.yaml            # AWS SAM template duy nhất, tham số hóa toàn bộ stack
└── samconfig.toml           # Cấu hình triển khai AWS SAM CLI (us-east-1, Tags)
```

---

## Tài liệu thiết kế & Tiến độ

- **Lộ trình dự án:** [`docs/ROADMAP.md`](./docs/ROADMAP.md)
- **Quy ước Tagging & Giới hạn Learner Lab:** [`docs/architecture/tagging-and-lab-limits.md`](./docs/architecture/tagging-and-lab-limits.md)
- **Sơ đồ kiến trúc:** [`docs/architecture/architecture-diagram.png`](./docs/architecture/architecture-diagram.png) ([nguồn Draw.io](./docs/architecture/architecture-diagram.drawio))
- **Đặc tả API (RESTful Contract):** [`docs/architecture/api-contract.md`](./docs/architecture/api-contract.md)
- **Worklog Tuần 1:** [`docs/worklogs/worklog-week1.md`](./docs/worklogs/worklog-week1.md)
- **Nhật ký sử dụng AI:** [`docs/ai-usage-log.md`](./docs/ai-usage-log.md)
