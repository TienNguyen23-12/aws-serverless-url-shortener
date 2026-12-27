# Serverless URL Shortener Service (AWS Learner Lab)

Đồ án môn **Điện toán đám mây (Cloud Computing)** – Đợt 2, HK1 2026–2027, Trường Đại học Công nghệ Kỹ thuật TP. HCM.

Dịch vụ rút gọn liên kết theo kiến trúc **serverless** trên AWS (`us-east-1`): tạo link, chuyển hướng `301`, đếm lượt click, hết hạn bằng DynamoDB TTL (`410 Gone`), kiểm tra dữ liệu đầu vào, giám sát bằng CloudWatch + SNS, kiểm toán bằng CloudTrail và CI/CD bằng GitHub Actions.

- **Giảng viên hướng dẫn:** TS. Huỳnh Xuân Phụng
- **Repository:** <https://github.com/TienNguyen23-12/aws-serverless-url-shortener>

| STT | Họ và tên | MSSV | Vai trò và phần phụ trách |
| :-: | :--- | :---: | :--- |
| 1 | **Nguyễn Thành Tiến** | `24110352` | Nhóm trưởng – API Gateway, bảo mật và kiểm toán (CloudTrail), IaC, CI/CD |
| 2 | **Nguyễn Đặng Cao Tường** | `24110375` | Dữ liệu và TTL (`410 Gone`), backend/frontend, giám sát (CloudWatch/SNS), tải và chi phí |

---

## 1. Kiến trúc

![Sơ đồ kiến trúc](./docs/architecture/week3/kien-truc-tuan3.png)

> Sơ đồ vẽ ở tuần 3. Khối CI/CD trong hình là thiết kế CodePipeline/CodeBuild, Learner Lab không cho triển khai; hiện nhóm dùng GitHub Actions (mục 6).

| Dịch vụ | Vai trò |
| :--- | :--- |
| Amazon S3 | Trang web tĩnh (tạo link, xem thống kê) và bucket lưu log kiểm toán (xóa sau 30 ngày) |
| Amazon API Gateway | REST API, stage `Prod`, bật CORS |
| AWS Lambda (Python 3.12) | `CreateLink`, `RedirectLink`, `GetStats`, `ArchiveExpiredLink` |
| Amazon DynamoDB | Bảng `LinksTable`: khóa `short_id`, TTL trên `ttl_expire`, Stream `OLD_IMAGE`, mặc định on-demand |
| Amazon CloudWatch + SNS | Log, metric `TotalLinkClicks` (EMF), 1 dashboard, 4 alarm gửi email |
| AWS CloudTrail | Data event `PutItem`/`UpdateItem` trên `LinksTable` |
| AWS SAM / CloudFormation | Toàn bộ hạ tầng trong một file `template.yaml` |

Khi DynamoDB TTL xóa một link, Stream kích hoạt `ArchiveExpiredLink` để ghi bản ghi đánh dấu `EXPIRED`, nhờ đó link đã hết hạn vẫn trả `410` thay vì `404`.

### API

| Method | Path | Chức năng | Mã phản hồi chính |
| :---: | :--- | :--- | :--- |
| `POST` | `/links` | Tạo link rút gọn (`long_url`, `ttl_seconds` tùy chọn) | `201`, `400` |
| `GET` | `/{short_id}` | Chuyển hướng và tăng `clicks` | `301`, `400`, `404`, `410` |
| `GET` | `/{short_id}/stats` | Xem thống kê | `200`, `400`, `404`, `410` |

Khi Lambda bị throttle, client thường nhận `500`. Chi tiết request, response và quy tắc kiểm tra URL: [`docs/architecture/api-contract.md`](./docs/architecture/api-contract.md).

### Giới hạn Learner Lab

- Chỉ dùng `us-east-1`; mọi tài nguyên chạy bằng `LabRole` có sẵn, không tạo IAM user/role/policy.
- Reserved concurrency: Redirect 4, Create 2, Stats 2, ArchiveExpiredLink 1 (tổng **9**, giới hạn 10).
- Tag: `Project=ServerlessURLShortener`, `Owner=24110352_24110375`, `Environment=prod`.

---

## 2. Cấu trúc thư mục

```text
.
├── .github/workflows/pipeline.yml   # CI/CD bằng GitHub Actions
├── backend/                         # Mã 4 hàm Lambda
│   └── common/                      # Kiểm tra đầu vào, định dạng phản hồi
├── frontend/                        # Trang web tĩnh
├── tests/
│   ├── unit/                        # Kiểm thử đơn vị (pytest)
│   ├── integration/                 # Kiểm thử API đã triển khai
│   └── load/                        # Kiểm thử tải (Locust)
├── scripts/                         # Đưa frontend lên S3, smoke test, đọc log CloudTrail
├── cicd/                            # requirements.txt và buildspec.yaml (CodeBuild, không dùng được trên lab)
├── docs/                            # Thiết kế, phân tích, minh chứng, worklog
├── template.yaml                    # Template SAM của toàn bộ stack
└── samconfig.toml                   # Cấu hình triển khai (stack, region, tham số, tag)
```

---

## 3. Triển khai

Các lệnh dưới đây chạy bằng **PowerShell** tại thư mục gốc của repo.

### 3.1. Chuẩn bị

- AWS CLI v2, AWS SAM CLI, Python 3.12, Git.
- Một phiên AWS Learner Lab đang chạy. Chép nội dung ở **AWS Details → AWS CLI** vào `~/.aws/credentials`. Khóa này hết hạn theo phiên; **không commit lên Git**.

Kiểm tra kết nối:

```powershell
aws sts get-caller-identity
```

### 3.2. Đóng gói và triển khai hạ tầng

```powershell
sam validate --lint
```

```powershell
sam build
```

```powershell
sam deploy
```

`sam deploy` lấy tên stack `serverless-url-shortener`, region và tham số từ `samconfig.toml`, rồi hỏi xác nhận changeset trước khi tạo tài nguyên.

Để nhận email cảnh báo, truyền địa chỉ khi triển khai (thay bằng email thật), sau đó bấm **Confirm subscription** trong email SNS gửi tới:

```powershell
sam deploy --parameter-overrides "AlertEmail=email-1@example.com AlertEmail2=email-2@example.com"
```

### 3.3. Đưa giao diện web lên S3

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\deploy_frontend.ps1
```

Script tạo `config.js` chứa địa chỉ API, đồng bộ `frontend/` lên bucket và in ra `Website URL`. File `frontend/config.js` trong Git không bị sửa.

Xem lại toàn bộ output của stack:

```powershell
aws cloudformation describe-stacks --stack-name serverless-url-shortener --region us-east-1 --query "Stacks[0].Outputs" --output table
```

### 3.4. Tham số chính của template

| Tham số | Mặc định | Ý nghĩa |
| :--- | :---: | :--- |
| `DefaultTTLSeconds` | `86400` | Thời hạn mặc định của link (30 đến 2592000 giây) |
| `RedirectConcurrency`, `CreateConcurrency`, `StatsConcurrency`, `StreamConcurrency` | `4`, `2`, `2`, `1` | Reserved concurrency của từng hàm |
| `DynamoDBBillingMode` | `PAY_PER_REQUEST` | Đổi sang `PROVISIONED` thì đặt thêm `ProvisionedReadCapacity` và `ProvisionedWriteCapacity` |
| `EnableCloudTrail` | `true` | `false` để ngừng ghi log, giữ lại trail và log cũ |
| `AlertEmail`, `AlertEmail2` | rỗng | Email nhận cảnh báo |
| `LambdaErrorsThreshold`, `Api4xxThreshold`, `Api5xxThreshold`, `DdbWriteThrottleThreshold` | `1`, `10`, `1`, `1` | Ngưỡng alarm, tính trên tổng trong 60 giây |

---

## 4. Kiểm thử

Cài công cụ cho unit test và integration test:

```powershell
py -m pip install pytest requests boto3
```

### 4.1. Unit test (không cần AWS)

```powershell
py -m pytest tests/unit -v
```

### 4.2. Smoke test trên API đã triển khai

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\smoke_test_api.ps1
```

### 4.3. Integration test

Đặt địa chỉ API (output `ApiEndpoint`):

```powershell
$env:API_ENDPOINT = aws cloudformation describe-stacks --stack-name serverless-url-shortener --region us-east-1 --query "Stacks[0].Outputs[?OutputKey=='ApiEndpoint'].OutputValue" --output text
```

```powershell
py -m pytest tests/integration -v -rs
```

Có một test chờ hơn 30 giây để kiểm tra `410 Gone`. Nếu chưa đặt `API_ENDPOINT`, các test này bị bỏ qua.

### 4.4. Kiểm thử tải bằng Locust

Trước khi chạy, ngừng ghi log CloudTrail để không phát sinh phí cho hàng chục nghìn data event:

```powershell
aws cloudtrail stop-logging --name serverless-url-shortener-audit --region us-east-1
```

```powershell
py -m pip install -r tests/load/requirements.txt
```

100 người dùng trong 10 phút (cần `$env:API_ENDPOINT` ở mục 4.3):

```powershell
py -m locust -f tests/load/locustfile.py --headless -u 100 -r 10 -t 10m --host $env:API_ENDPOINT --csv "$env:TEMP\locust" --html "$env:TEMP\locust-report.html"
```

Lệnh trên ghi báo cáo vào thư mục tạm để không đè lên kết quả đã nộp trong `docs/evidence/week4/`. Locust trả mã thoát 1 nếu có request lỗi.

Bật lại log sau khi chạy xong:

```powershell
aws cloudtrail start-logging --name serverless-url-shortener-audit --region us-east-1
```

Kết quả và phân tích chi phí: [`docs/load-test-and-cost-analysis.md`](./docs/load-test-and-cost-analysis.md).

---

## 5. Giám sát và kiểm toán

- **Dashboard:** mở đường dẫn ở output `DashboardURL`.
- **Alarm:** `lambda-errors`, `api-4xx`, `api-5xx`, `ddb-write-throttle`. Giải thích ngưỡng: [`docs/monitoring-and-security.md`](./docs/monitoring-and-security.md).
- **Log CloudTrail:** tải về rồi lọc bằng script (thêm `short_id` ở cuối để lọc một link):

```powershell
$account = aws sts get-caller-identity --query Account --output text
```

```powershell
aws s3 sync "s3://url-shortener-audit-prod-$account" "$env:TEMP\audit-logs"
```

```powershell
py scripts/show_audit_log.py "$env:TEMP\audit-logs"
```

---

## 6. CI/CD (GitHub Actions)

Learner Lab không cho dùng CodeBuild/CodePipeline, nên nhóm đề xuất thay bằng [`.github/workflows/pipeline.yml`](./.github/workflows/pipeline.yml):

| Job | Khi nào chạy | Các bước |
| :--- | :--- | :--- |
| `test` (CI) | Mỗi lần push hoặc pull request vào `main` | Unit test, `sam validate --lint`, `sam build` |
| `deploy` (CD) | Bấm tay trên nhánh `main` | `sam deploy`, đưa frontend lên S3, integration test |

Cách chạy CD:

1. Start Lab, lấy ba khóa ở **AWS Details → AWS CLI**.
2. Trên GitHub: **Settings → Secrets and variables → Actions**, cập nhật `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN`.
3. **Actions → pipeline → Run workflow**.

Khóa hết hạn theo phiên lab nên phải cập nhật lại trước mỗi lần chạy. Không chạy CD khi đang đo tải hoặc sau khi đã dọn tài nguyên (CD sẽ tạo lại stack).

---

## 7. Dọn dẹp tài nguyên

> Thao tác này xóa toàn bộ dữ liệu và log, không khôi phục được. Chụp đủ ảnh minh chứng (CloudWatch, Cost Explorer) trước khi chạy.

1. Ngừng ghi log để bucket kiểm toán không nhận thêm file:

```powershell
aws cloudtrail stop-logging --name serverless-url-shortener-audit --region us-east-1
```

2. Làm rỗng hai bucket S3 (CloudFormation không xóa được bucket còn file):

```powershell
$account = aws sts get-caller-identity --query Account --output text
```

```powershell
aws s3 rm "s3://url-shortener-frontend-prod-$account" --recursive
```

```powershell
aws s3 rm "s3://url-shortener-audit-prod-$account" --recursive
```

3. Xóa stack (nếu báo bucket audit chưa rỗng thì chạy lại bước 2):

```powershell
sam delete --stack-name serverless-url-shortener --region us-east-1
```

4. Log group của Lambda không nằm trong stack. Liệt kê rồi xóa từng cái:

```powershell
aws logs describe-log-groups --log-group-name-prefix /aws/lambda/serverless-url-shortener --region us-east-1 --query "logGroups[].logGroupName" --output text
```

```powershell
aws logs delete-log-group --log-group-name "<tên-log-group>" --region us-east-1
```

5. Kiểm tra trên Console rằng CloudFormation, Lambda, DynamoDB, API Gateway và S3 không còn tài nguyên của đề tài. Bucket `aws-sam-cli-managed-default-*` thuộc stack riêng của SAM: nếu muốn xóa, chọn **Empty** bucket rồi xóa stack `aws-sam-cli-managed-default`.

---

## 8. Tài liệu

- Lộ trình: [`docs/ROADMAP.md`](./docs/ROADMAP.md)
- Đặc tả API: [`docs/architecture/api-contract.md`](./docs/architecture/api-contract.md)
- Schema DynamoDB: [`docs/architecture/dynamodb-schema.md`](./docs/architecture/dynamodb-schema.md)
- Tag và giới hạn lab: [`docs/architecture/tagging-and-lab-limits.md`](./docs/architecture/tagging-and-lab-limits.md)
- Giám sát và bảo mật: [`docs/monitoring-and-security.md`](./docs/monitoring-and-security.md)
- Kiểm toán và CI/CD: [`docs/audit-and-cicd.md`](./docs/audit-and-cicd.md)
- Giám sát và chi phí tuần 4: [`docs/monitoring-and-cost-week4.md`](./docs/monitoring-and-cost-week4.md)
- Kiểm thử tải và phân tích chi phí: [`docs/load-test-and-cost-analysis.md`](./docs/load-test-and-cost-analysis.md)
- Worklog: [`docs/worklogs/`](./docs/worklogs/)
- Minh chứng: [`docs/evidence/`](./docs/evidence/)
