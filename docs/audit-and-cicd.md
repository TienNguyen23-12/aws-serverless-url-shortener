# Kiểm toán CloudTrail & CI/CD (Tuần 3 – Nguyễn Thành Tiến, `24110352`)

> Trạng thái: đã viết code; ngày 21/12 kiểm tra local (`cfn-lint` sạch, unit test 100/100, integration test 9/9 với server giả), **chưa triển khai trên AWS**. Các mục đánh dấu "cần kiểm chứng" chỉ được coi là đúng sau khi đã chạy thật trên Learner Lab.
> Mục 1 sẽ được ghép vào `docs/monitoring-and-security.md` (T3.6).

## 1. Luồng kiểm toán CloudTrail

```text
POST /links      -> CreateLink   -> PutItem    ─┐
GET /{short_id}  -> RedirectLink -> UpdateItem ─┼─> LinksTable ─> CloudTrail (data events) ─> S3 AuditLogsBucket
TTL xóa bản ghi  -> ArchiveExpiredLink -> PutItem (tombstone) ─┘
```

| Thiết lập | Giá trị | Lý do |
| :--- | :--- | :--- |
| Loại sự kiện | `eventCategory = Data`, `resources.type = AWS::DynamoDB::Table` | `PutItem`/`UpdateItem` là data event, trail mặc định không ghi |
| Phạm vi | `resources.ARN` = ARN của `LinksTable`, `eventName` = `PutItem`, `UpdateItem` | Chỉ ghi `create` và `redirect`, giảm phí data event |
| `GET /{short_id}/stats` | Không ghi (`GetItem`) | Thao tác chỉ đọc |
| Management events | Không ghi | Trail này chỉ phục vụ kiểm toán dữ liệu |
| Bucket log | Chặn public, chỉ `cloudtrail.amazonaws.com` từ đúng trail này được ghi, tự xóa sau 30 ngày | Log kiểm toán không được công khai |
| `EnableLogFileValidation` | `true` | Phát hiện file log bị sửa hoặc xóa |
| Tham số `EnableCloudTrail` | `true` / `false` | Tắt ghi log khi không thực nghiệm mà không xóa trail |

Cách đọc một bản ghi:

- Phân biệt thao tác theo `eventName` và tên phiên trong `userIdentity.arn` (trùng tên hàm Lambda).
- `PutItem` từ hàm `ArchiveExpiredLink` là ghi tombstone, không phải người dùng tạo link.
- Lượt truy cập link hết hạn hoặc không tồn tại vẫn gọi `UpdateItem`; bản ghi có `errorCode = ConditionalCheckFailedException` (cần kiểm chứng).
- CloudTrail giao log vào S3 trễ vài phút, không phải thời gian thực.

## 2. CI/CD

```text
git push (main) -> CodePipeline (Source: GitHub qua CodeConnections) -> CodeBuild (LabRole)
                   -> pytest tests/unit -> sam build/deploy -> s3 sync -> pytest tests/integration
```

- Khai báo trong `template.yaml`; pipeline chỉ được tạo khi `GitHubConnectionArn` khác rỗng.
- Các bước build nằm trong [`cicd/buildspec.yaml`](../cicd/buildspec.yaml), bộ test trong [`tests/integration/test_api.py`](../tests/integration/test_api.py).
- Tham số không có trong `samconfig.toml` (ví dụ `AlertEmail`, `DynamoDBBillingMode`) giữ giá trị của stack đang chạy. Nếu đang để `PROVISIONED` 1 WCU để thử alarm thì chưa push, vì integration test có thể đỏ.

**Cần kiểm chứng trên Learner Lab** (chưa chạy lần nào):

1. Phiên `voclabs` tạo được trail có `AdvancedEventSelectors`, CodeBuild project và pipeline.
2. Tạo được CodeConnections tới GitHub.
3. `LabRole` được CodeBuild/CodePipeline assume và đủ quyền chạy `sam deploy`, dùng connection, đọc ghi S3.

Nếu CodeConnections bị chặn: dùng CodeBuild nối thẳng GitHub bằng webhook. Phần này **chưa viết** trong template.

## 3. Các bước triển khai (máy có SAM CLI và khóa Learner Lab)

Báo trong nhóm trước khi deploy.

1. Push code lên `main` (pipeline đọc `cicd/buildspec.yaml` từ GitHub).
2. Console → Developer Tools → Settings → Connections → Create connection → GitHub. Chủ repo cấp quyền, đợi trạng thái `Available`, copy ARN.
3. Deploy lần đầu (nếu stack chưa tồn tại thì thêm `AlertEmail=...`):

```powershell
git pull --rebase origin main
```

```powershell
sam build
```

```powershell
sam deploy --parameter-overrides "GitHubConnectionArn=<ARN_CONNECTION>"
```

4. Kiểm tra trail:

```powershell
aws cloudtrail get-trail-status --name serverless-url-shortener-audit --region us-east-1
```

```powershell
aws cloudtrail get-event-selectors --trail-name serverless-url-shortener-audit --region us-east-1
```

5. Tạo một link, bấm vào link, đợi khoảng 10 phút rồi tải log (để ngoài repo):

```powershell
aws s3 sync s3://url-shortener-audit-prod-735566488943/AWSLogs "$env:TEMP\trail-logs"
```

```powershell
py scripts/show_audit_log.py "$env:TEMP\trail-logs" <short_id>
```

6. Chụp minh chứng vào `docs/evidence/week3/`: cấu hình trail, file log trong S3, bản ghi `PutItem`/`UpdateItem`, pipeline `Succeeded`, log CodeBuild. Ảnh phải thấy Account ID, region, thời gian; che `accessKeyId`.

## 4. Dọn dẹp

Tắt ghi log trước, rồi làm rỗng bucket, sau đó mới xóa stack.

```powershell
aws cloudtrail stop-logging --name serverless-url-shortener-audit --region us-east-1
```

```powershell
aws s3 rm s3://url-shortener-audit-prod-735566488943 --recursive
```

```powershell
aws s3 rm s3://url-shortener-artifacts-prod-735566488943 --recursive
```

```powershell
aws s3 rm s3://url-shortener-frontend-prod-735566488943 --recursive
```

```powershell
sam delete
```
