# NHẬT KÝ LÀM VIỆC TUẦN 3 (WORKLOG – WEEK 3)

## Giai đoạn: CloudTrail, Alarms/SNS/EMF & CI/CD Pipeline

- **Thời gian thực hiện:** `16/12/2026` – `22/12/2026`
- **GitHub Repository:** [https://github.com/TienNguyen23-12/aws-serverless-url-shortener](https://github.com/TienNguyen23-12/aws-serverless-url-shortener)
- **Region / Account:** `us-east-1` / `735566488943`

## Nguyễn Thành Tiến (`24110352`)

Số giờ điền theo thời gian làm thật.

Tiến viết code. Vì Learner Lab chỉ truy cập được từ máy của Tường, phần chạy trên AWS ngày 22/12 do Tường thực hiện.

| Mã việc | Nội dung | File | Commit | Giờ | Trạng thái |
| :--- | :--- | :--- | :---: | :---: | :--- |
| T3.1 | CloudTrail data events + S3 Audit Bucket | [`template.yaml`](../../template.yaml), [`show_audit_log.py`](../../scripts/show_audit_log.py) | `af9e31d`, `c1e953e` | | Đã deploy 22/12; log có `PutItem` và `UpdateItem` |
| T3.2 | CodeBuild + CodePipeline dùng `LabRole` | [`template.yaml`](../../template.yaml), [`buildspec.yaml`](../../cicd/buildspec.yaml), [`requirements.txt`](../../cicd/requirements.txt) | `af9e31d`, `7d54ef5` | | Đã viết, **không triển khai được**: Learner Lab cấm `codebuild:CreateProject`, `LabRole` không cho CodeBuild/CodePipeline assume |
| T3.3 | Integration test cho API | [`test_api.py`](../../tests/integration/test_api.py) | `48deb93` | | 9/9 pass trên endpoint thật 22/12 (chạy từ máy local, chưa chạy trong CI/CD) |
| T3.8a | E2E, minh chứng, cleanup, tài liệu | [`audit-and-cicd.md`](../audit-and-cicd.md), [`monitoring-and-security.md`](../monitoring-and-security.md) | `c1e953e` | | Đã có ảnh minh chứng và tài liệu; chưa làm E2E qua `git push` (pipeline bị chặn) và chưa cleanup |

## Nguyễn Đặng Cao Tường (`24110375`)

*(Tường điền)*
