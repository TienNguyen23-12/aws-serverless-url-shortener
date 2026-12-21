# NHẬT KÝ LÀM VIỆC TUẦN 3 (WORKLOG – WEEK 3)

## Giai đoạn: CloudTrail, Alarms/SNS/EMF & CI/CD Pipeline

- **Thời gian thực hiện:** `16/12/2026` – `22/12/2026`
- **GitHub Repository:** [https://github.com/TienNguyen23-12/aws-serverless-url-shortener](https://github.com/TienNguyen23-12/aws-serverless-url-shortener)
- **Region / Account:** `us-east-1` / `735566488943`

## Nguyễn Thành Tiến (`24110352`)

Số giờ và commit hash điền sau khi commit, theo thời gian làm thật.

| Mã việc | Nội dung | File | Commit | Giờ | Trạng thái |
| :--- | :--- | :--- | :---: | :---: | :--- |
| T3.1 | CloudTrail data events + S3 Audit Bucket | [`template.yaml`](../../template.yaml), [`show_audit_log.py`](../../scripts/show_audit_log.py) | | | Đã viết, `cfn-lint` sạch (local), chưa deploy |
| T3.2 | CodeBuild + CodePipeline dùng `LabRole` | [`template.yaml`](../../template.yaml), [`buildspec.yaml`](../../cicd/buildspec.yaml), [`requirements.txt`](../../cicd/requirements.txt) | | | Đã viết, `cfn-lint` sạch (local), chưa chạy trên AWS |
| T3.3 | Integration test cho API | [`test_api.py`](../../tests/integration/test_api.py) | | | 9/9 pass với server giả ở local, chưa chạy trên endpoint thật |
| T3.8a | E2E, minh chứng, cleanup, tài liệu | [`audit-and-cicd.md`](../audit-and-cicd.md) | | | Chưa làm E2E |

## Nguyễn Đặng Cao Tường (`24110375`)

*(Tường điền)*
