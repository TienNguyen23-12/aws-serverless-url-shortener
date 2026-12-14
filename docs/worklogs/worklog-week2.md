# NHẬT KÝ LÀM VIỆC TUẦN 2 (WORKLOG – WEEK 2)

- **Thời gian thực hiện:** `11/12/2026` – `17/12/2026`
- **Region:** `us-east-1` (AWS Learner Lab, chạy trên một tài khoản của Tường)

## Nguyễn Thành Tiến (`24110352`)

| Mã việc | Nội dung | Trạng thái | Giờ |
| :--- | :--- | :--- | :---: |
| T2.1 | API Gateway, `CreateLinkFunction`, `GetStatsFunction` trong `template.yaml` | Xong, đã deploy (14/12) | 3,0 |
| T2.2 | `validators.py`, `responses.py`, `create.py`, `stats.py` và unit test | Xong, `pytest` 98/98 pass (14/12) | 3,0 |
| T2.3 | Giao diện tạo link, `deploy_frontend.ps1` | Xong, đã sync lên S3 (14/12) | 2,0 |
| T2.7a | Họp chốt API contract và DynamoDB schema, cùng xem kết quả load test, worklog, báo cáo (13–15/12) | Xong, còn dọn dẹp tài nguyên | 1,5 |
| | **Tổng** | | **9,5** |

- Kiểm tra local (14/12): `cfn-lint`, `sam validate --lint`, `sam build` đều qua.
- Phân công chạy AWS: Tường deploy, sync frontend và chụp minh chứng; chi tiết ở [`docs/week2-handoff-tien.md`](../week2-handoff-tien.md).

## Nguyễn Đặng Cao Tường (`24110375`)

| Mã việc | Nội dung | Trạng thái | Giờ |
| :--- | :--- | :--- | :---: |
| T2.4 | Gộp tài liệu API contract; `RedirectFunction`, `ArchiveExpiredLinkFunction` và trigger DynamoDB Stream trong `template.yaml` (13–14/12) | Xong, đã deploy (14/12) | 3,0 |
| T2.5 | `redirect.py`, `ttl_archive.py` và unit test (14/12) | Xong, `pytest` 98/98 pass (14/12) | 3,0 |
| T2.6 | Giao diện tra cứu thống kê (Card 2), deploy stack, kiểm chứng `301` và `410 Gone` hai lớp, chụp minh chứng (14–15/12) | Xong | 2,5 |
| T2.7b | Họp chốt API contract và DynamoDB schema, cùng chạy load test, worklog, báo cáo (13–15/12) | Xong, còn dọn dẹp tài nguyên | 1,5 |
| | **Tổng** | | **10,0** |

- Minh chứng: commit `88bb316`, `08d6ecb`, `101ce76`, `043dc8b`, `7f39dcf`; ảnh trong [`docs/evidence/week2/`](../evidence/week2/).
