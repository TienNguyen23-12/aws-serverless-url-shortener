# Quy Ước Gắn Nhãn (Tagging), Quyền `LabRole` & Giới Hạn AWS Learner Lab

Tài liệu này tổng hợp kết quả khảo sát môi trường **AWS Learner Lab** tại region `us-east-1`, quy ước gắn nhãn tài nguyên (**Tagging**), phân tích phạm vi quyền hạn của **`LabRole`** và bảng phân bổ ngân sách **Lambda Reserved Concurrency** cho đề tài **Serverless URL Shortener Service**.

- **Nhóm thực hiện:** Nguyễn Thành Tiến (`24110352`) & Nguyễn Đặng Cao Tường (`24110375`)
- **Phụ trách tài liệu (T1.2):** Nguyễn Thành Tiến (`24110352`)

---

## 1. Region Cố Định & Quyền Thực Thi (`LabRole`)

### 1.1. Region triển khai

- **Region bắt buộc:** `us-east-1` (US East – N. Virginia).
- Toàn bộ tài nguyên SAM/CloudFormation, S3 bucket, DynamoDB, CloudWatch, CloudTrail và CodeBuild/CodePipeline đều triển khai thống nhất trên `us-east-1` để tránh phân mảnh dữ liệu, lỗi cross-region S3/Lambda và đảm bảo tương thích với chính sách của AWS Learner Lab.

### 1.2. Vai trò IAM sử dụng (`LabRole`)

Trong môi trường AWS Learner Lab, tài khoản sinh viên **không có quyền tạo mới IAM User, IAM Role hoặc gắn/sửa IAM Policy**. Mọi dịch vụ phải sử dụng trực tiếp Role dựng sẵn:

- **Role Name:** `LabRole`
- **Role ARN:**
  ```text
  arn:aws:iam::<AWS_ACCOUNT_ID>:role/LabRole
  ```
- **Instance Profile ARN (nếu cần):**
  ```text
  arn:aws:iam::<AWS_ACCOUNT_ID>:instance-profile/LabInstanceProfile
  ```
- **Tham số hóa trong AWS SAM (`template.yaml`):**
  ```yaml
  Role: !Sub "arn:aws:iam::${AWS::AccountId}:role/LabRole"
  ```
  _(Tuyệt đối **không** dùng các SAM Policy Templates như `DynamoDBCrudPolicy` hay `S3ReadPolicy` vì SAM sẽ tự sinh IAM Role mới và gây lỗi `AccessDenied` khi deploy trên Learner Lab)._

### 1.3. Khảo sát khả năng thao tác của `LabRole` theo từng dịch vụ

| Dịch vụ AWS                      | Phạm vi sử dụng trong đề tài                                                              | Lưu ý / Ràng buộc thực tế trên Learner Lab                                                                                                                                                                                                     |
| :------------------------------- | :---------------------------------------------------------------------------------------- | :--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **AWS CloudFormation / SAM**     | Triển khai toàn bộ stack từ `template.yaml`                                               | Khi chạy lệnh `sam deploy` hoặc tạo stack qua CodePipeline, chỉ định `LabRole` làm execution role (`--role-arn` khi cần) và giữ `CAPABILITY_IAM` ở mức tối thiểu (không sinh Role mới).                                                        |
| **Amazon API Gateway**           | REST API (`POST /links`, `GET /{short_id}`, `GET /{short_id}/stats`)                      | Khai báo tường minh resource `AWS::Serverless::Api` (thay vì để SAM tạo implicit API) để gắn trực tiếp Tag lên Stage và cấu hình CORS chuẩn xác.                                                                                               |
| **AWS Lambda**                   | 4 hàm: `CreateLink`, `RedirectLink`, `GetStats`, `ArchiveExpiredLink`                     | Gắn cứng `Role: !Sub "arn:aws:iam::${AWS::AccountId}:role/LabRole"`. Tổng concurrency toàn tài khoản bị giới hạn **$\le 10$**.                                                                                                                 |
| **Amazon S3**                    | Hosting Static Website (`FrontendBucket`) + lưu SAM artifacts + lưu CloudTrail Audit Logs | Cần cấu hình `PublicAccessBlockConfiguration` phù hợp riêng cho bucket Static Website và gắn Bucket Policy riêng cho `cloudtrail.amazonaws.com` đối với Audit Bucket.                                                                          |
| **Amazon DynamoDB**              | Bảng `LinksTable` (TTL `ttl_expire` + Streams `OLD_IMAGE`)                                | Dùng `LabRole` cho phép Lambda `PutItem`, `GetItem`, `UpdateItem` và đọc DynamoDB Streams (`EventSourceMapping`).                                                                                                                              |
| **AWS CloudTrail**               | Ghi Data Events (`create` / `redirect`) lưu vào S3 Audit Bucket                           | Audit Bucket bắt buộc có `s3:GetBucketAcl` và `s3:PutObject` (với `aws:SourceArn` / `s3:x-amz-acl: bucket-owner-full-control`) cho principal `cloudtrail.amazonaws.com`. Cần xóa/dừng Trail sau buổi thực hành để tránh phát sinh phí lưu trữ. |
| **AWS CodeBuild / CodePipeline** | Tự động test, `sam build`, `sam deploy`, `aws s3 sync`                                    | Cả `ServiceRole` của CodeBuild/CodePipeline và role triển khai CloudFormation đều trỏ về `LabRole` để không vướng lỗi `iam:CreateRole`.                                                                                                        |
| **Amazon CloudWatch & SNS**      | Log groups, EMF custom metrics, 4 Alarms + SNS email alert                                | Dùng `AWS::SNS::Topic` và `AWS::CloudWatch::Alarm` chuẩn; xác nhận email subscription thủ công qua hộp thư khi deploy lần đầu.                                                                                                                 |

---

## 2. Quy Ước Gắn Nhãn Tài Nguyên (Tagging Convention)

Mọi tài nguyên tạo ra trên AWS (CloudFormation Stack, API Gateway, Lambda Functions, DynamoDB Table, S3 Buckets, SNS Topic, CloudTrail) **bắt buộc** phải có đủ 2 cặp Key–Value sau:

| Tag Key   | Tag Value                | Mục đích                                                                                              |
| :-------- | :----------------------- | :---------------------------------------------------------------------------------------------------- |
| `Project` | `ServerlessURLShortener` | Nhóm toàn bộ tài nguyên thuộc đề tài để lọc trên AWS Resource Groups & AWS Billing/Cost Explorer.     |
| `Owner`   | `24110352_24110375`      | Định danh MSSV hai thành viên chịu trách nhiệm trực tiếp (Nguyễn Thành Tiến & Nguyễn Đặng Cao Tường). |

### Cách áp dụng đồng bộ trong dự án

1. **Trong `samconfig.toml`:** Khai báo tham số `--tags`:
   ```toml
   tags = "Project=\"ServerlessURLShortener\" Owner=\"24110352_24110375\""
   ```
2. **Trong `template.yaml`:**
   - Truyền qua Parameters `ProjectTag` (mặc định `ServerlessURLShortener`) và `OwnerTag` (mặc định `24110352_24110375`).
   - Khai báo trong `Globals.Function.Tags` cho toàn bộ Lambda.
   - Khai báo tường minh `Tags:` trên từng resource độc lập (`AWS::Serverless::Api`, `AWS::DynamoDB::Table`, `AWS::S3::Bucket`, `AWS::SNS::Topic`, `AWS::CloudTrail::Trail`), vì SAM không tự truyền tag từ `Globals.Function` sang các resource hạ tầng khác.

---

## 3. Phân Bổ Ngân Sách Lambda Reserved Concurrency

### 3.1. Ràng buộc của môi trường & đề tài

- **Giới hạn tài khoản AWS Learner Lab:** Tổng concurrency đồng thời cho AWS Lambda tối đa là **`10`** (mức mặc định unreserved của các tài khoản học tập bị siết chặt).
- **Ràng buộc riêng của đồ án:** Tổng Lambda concurrency toàn hệ thống **$\le 10$** và `ReservedConcurrentExecutions` của mỗi hàm riêng lẻ **$\le 5$**.
- **Lỗi cấu hình cần tránh:** Tuyệt đối **không** đặt `ReservedConcurrentExecutions` bên trong `Globals.Function` của `template.yaml`, vì khi có 4 hàm Lambda với cùng mức `5` thì tổng dự trữ yêu cầu sẽ là $4 \times 5 = 20 > 10$, dẫn đến lỗi deploy `InvalidParameterValueException` hoặc chiếm dụng sai ngân sách.

### 3.2. Bảng phân bổ chính thức của nhóm

| Hàm Lambda                                  | Endpoint / Trigger         | Vai trò lưu lượng dự kiến                                            | `ReservedConcurrentExecutions` | Tham số trong `template.yaml` |
| :------------------------------------------ | :------------------------- | :------------------------------------------------------------------- | :----------------------------: | :---------------------------- |
| **`RedirectLink`** (`redirect.py`)          | `GET /{short_id}`          | Tác vụ đọc/chuyển hướng chiếm ~80–90% lưu lượng thực tế (Read-heavy) |       **`4`** ($\le 5$)        | `RedirectConcurrency`         |
| **`CreateLink`** (`create.py`)              | `POST /links`              | Tác vụ ghi tạo mới (~10% lưu lượng)                                  |       **`2`** ($\le 5$)        | `CreateConcurrency`           |
| **`GetStats`** (`stats.py`)                 | `GET /{short_id}/stats`    | Tra cứu thống kê lượt click từ UI/API                                |       **`2`** ($\le 5$)        | `StatsConcurrency`            |
| **`ArchiveExpiredLink`** (`ttl_archive.py`) | DynamoDB Stream (`REMOVE`) | Chạy nền bất đồng bộ theo batch khi TTL xóa item                     |       **`1`** ($\le 5$)        | `StreamConcurrency`           |
| **Tổng cộng toàn stack**                    |                            | **4 hàm Lambda**                                                     |     **`9`** (**$\le 10$**)     | _Dự phòng 1 slot trống_       |

> **Lý do giữ tổng bằng `9` (dư `1` slot):** Đảm bảo không chạm trần cứng `10` của Learner Lab khi CloudFormation cập nhật/deploy hoặc khi chạy kiểm thử tải Locust 100 concurrent users (hệ thống sẽ chủ động kích hoạt Throttling `429`/`503` khi vượt ngưỡng để thu thập số liệu đo kiểm CloudWatch Alarms thay vì làm treo toàn tài khoản).

---

## 4. Kiểm Chứng Kết Nối CLI & Bảo Mật Credentials

### 4.1. Quy tắc bảo mật khóa xác thực

- AWS Learner Lab cấp thông tin xác thực tạm thời (`aws_access_key_id`, `aws_secret_access_key`, `aws_session_token`) có thời hạn ~4 giờ/phiên trong file `~/.aws/credentials`.
- **Tuyệt đối không** lưu key vào mã nguồn hoặc push lên GitHub (`.gitignore` đã chặn `.aws/`, `aws-credentials*`, `.env.*`, `*.pem`).

### 4.2. Lệnh kiểm tra kết nối chuẩn

Sau khi nạp credentials phiên Learner Lab tại `us-east-1`, thực thi lệnh sau để xác nhận Account ID và Role đang dùng:

```powershell
aws configure list
aws sts get-caller-identity --region us-east-1
```

Kết quả mong đợi trả về JSON chứa `Account` (12 chữ số Account ID) và `Arn` dạng `arn:aws:sts::<ACCOUNT_ID>:assumed-role/voclabs/user...`.

- **Minh chứng CLI:** [`docs/evidence/week1/sts-caller-identity.jpg`](../evidence/week1/sts-caller-identity.jpg) _(chụp terminal hiển thị rõ `Account ID`, `Region: us-east-1` và thời gian hệ thống khi mở phiên Learner Lab)_.

---

## 5. Quy Trình Dọn Dẹp Tài Nguyên (Resource Cleanup)

Cuối mỗi buổi thực hành trên AWS Learner Lab, nhóm thực hiện dọn dẹp theo thứ tự sau để giữ chi phí phát sinh ở mức tối thiểu (`$0.00` trong giai đoạn thiết kế Tuần 1):

1. Làm rỗng S3 Bucket (nếu có dữ liệu thử nghiệm): `aws s3 rm s3://<bucket-name> --recursive`
2. Xóa stack thử nghiệm: `sam delete --stack-name serverless-url-shortener --region us-east-1`
3. Kiểm tra lại trên AWS Console (`CloudFormation`, `S3`, `DynamoDB`, `CloudTrail`) để xác nhận không còn tài nguyên mồ côi.
