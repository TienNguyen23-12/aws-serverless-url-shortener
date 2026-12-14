# Bàn giao Tuần 2 – phần của Tiến gửi Tường (T2.1–T2.3)

## 1. Đã làm

- `template.yaml`: `ShortenerApi` (stage `Prod`, CORS, Tags), `CreateLinkFunction`, `GetStatsFunction` (concurrency 2, `LabRole`), Output `ApiEndpoint`.
- `backend/create.py`, `backend/stats.py`, `backend/common/validators.py`, `backend/common/responses.py`.
- `frontend/` (Card 1 hoàn chỉnh, Card 2 chừa sẵn), `scripts/deploy_frontend.ps1`, `scripts/smoke_test_api.ps1`.
- `pytest.ini`: thêm `backend` vào `pythonpath` (Lambda import `common.*` trực tiếp).
- Đã chạy trên máy Tiến (14/12/2026): `pytest` 98/98 pass, `cfn-lint`, `sam validate --lint`, `sam build` đều qua. **Chưa deploy lên AWS.**
- Frontend và smoke test mới chạy với server giả ở máy local (code Lambda thật, bảng trong bộ nhớ).

Đồng ý 4 điểm "cần chốt": thời gian ISO-8601 / `ttl_expire` epoch, regex `short_id`, `201`, tuần này chưa làm custom alias và "không hết hạn".

## 2. Card 2 (phần của Tường)

| Thành phần | ID |
| :--- | :--- |
| Form | `stats-form` |
| Ô nhập `short_id` / link | `stats-short-id` |
| Nút tra cứu | `stats-submit` |
| Vùng kết quả | `stats-result` |

- Trong `frontend/app.js`, thay handler tạm ở cuối file. Dùng lại được `apiRequest(path)`, `describeFailure(result)`, `showNotice(element, kind, message)` với `kind` = `success` / `error` / `expired` / `warning` / `neutral`.
- Ô nhập cho phép dán cả link, nên cần tách đoạn cuối của đường dẫn trước khi gọi `/{short_id}/stats`.
- Nút "Xem thống kê" ở Card 1 đã tự điền ô nhập và submit form.

## 3. Việc Tường cần làm thêm trước khi test `301`

`RedirectFunction` chưa có trong template, nên link rút gọn và nút "Mở thử (301)" sẽ **chưa chạy** (API trả `403 Missing Authentication Token`). Event cần khai: `RestApiId: !Ref ShortenerApi`, `Path: /{short_id}`, `Method: GET`.

## 4. Lệnh chạy

Kiểm tra trước khi deploy (nên làm):

```powershell
aws lambda get-account-settings --region us-east-1 --query AccountLimit
```

Nếu `ConcurrentExecutions` là `10`, AWS có thể từ chối mọi `ReservedConcurrentExecutions` (lỗi `UnreservedConcurrentExecution below its minimum value`). Gặp trường hợp này thì gửi log cho Tiến, hai đứa bàn lại ngân sách concurrency.

```powershell
git pull --rebase origin main
```

```powershell
sam build
```

```powershell
sam deploy
```

`deploy_frontend.ps1` (tham số tùy chọn: `-StackName`, mặc định `serverless-url-shortener`; `-Region`, mặc định `us-east-1`):

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\deploy_frontend.ps1
```

Script in ra API URL và Website URL, gửi lại 2 URL này cho Tiến.

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\smoke_test_api.ps1
```

## 5. Request test và kết quả mong đợi

`smoke_test_api.ps1` chạy sẵn các ca sau và in `PASS` / `FAIL` kèm body:

| Request | Mong đợi |
| :--- | :--- |
| `POST /links` `{"long_url":"https://aws.amazon.com/dynamodb/","ttl_seconds":3600}` | `201`, có `short_id` 7 ký tự |
| `POST /links` `javascript:alert(1)` | `400 UNSUPPORTED_SCHEME` |
| `POST /links` `http://localhost:3000/` | `400 BLOCKED_HOST` |
| `POST /links` `http://169.254.169.254/latest/meta-data/` | `400 BLOCKED_HOST` |
| `POST /links` URL dài hơn 2048 ký tự | `400 URL_TOO_LONG` |
| `POST /links` `ttl_seconds: 5` | `400 INVALID_TTL` |
| `POST /links` body `{broken` | `400 INVALID_JSON` |
| `GET /{short_id}/stats` của link vừa tạo | `200`, `clicks: 0`, `status: ACTIVE` |
| `GET /zzzz0000/stats` | `404 LINK_NOT_FOUND` |
| `GET /ab/stats` | `400 INVALID_SHORT_ID` |

## 6. Ảnh cần chụp cho phần của Tiến (`docs/evidence/week2/`)

Ảnh nào cũng phải thấy Account ID, Region `us-east-1` và thời gian.

1. CloudFormation stack `serverless-url-shortener`: trạng thái `CREATE_COMPLETE` và tab **Outputs** (có `ApiEndpoint`).
2. API Gateway → Resources: `/links` (`POST`, `OPTIONS`) và `/{short_id}/stats` (`GET`, `OPTIONS`).
3. API Gateway → Stages → `Prod`, kèm Tags `Project` / `Owner`.
4. Lambda `CreateLinkFunction` và `GetStatsFunction`: Concurrency = 2, Execution role = `LabRole`, Tags.
5. S3 bucket frontend: Static website hosting, Tags, danh sách file.
6. Website trên S3: tạo link thành công và một ca lỗi `400`.
7. Terminal chạy `smoke_test_api.ps1`.
8. DynamoDB → Explore items: item vừa tạo (`status`, `clicks`, `created_at`, `ttl_expire`).
9. CloudWatch Logs của `CreateLinkFunction` có dòng `Created short_id=...`.

## 7. Dọn dẹp cuối buổi

Phải làm rỗng bucket trước khi xóa stack:

```powershell
aws s3 rm "s3://$(aws cloudformation describe-stacks --stack-name serverless-url-shortener --region us-east-1 --query "Stacks[0].Outputs[?OutputKey=='FrontendBucketName'].OutputValue" --output text)" --recursive
```

```powershell
sam delete
```

## 8. Lưu ý khi viết báo cáo

- API Gateway đã được thêm header CORS cho lỗi `4XX` / `5XX` tự sinh (`GatewayResponses`), nên giao diện đọc được `429` / `500` thay vì chỉ báo lỗi mạng.
- Validator không phân giải DNS; chỉ chặn tên nội bộ và IP ghi trực tiếp.
- `ROADMAP.md` mục T3.3 còn ghi `POST /links` trả `200`, cần sửa thành `201` khi làm Tuần 3.
