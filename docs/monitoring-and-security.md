# Giám sát và bảo mật — Serverless URL Shortener

Tài liệu mô tả phần Observability của hệ thống (khai báo trong [`template.yaml`](../template.yaml)), cơ sở chọn ngưỡng cảnh báo và kết quả thử nghiệm ngày 21–22/12/2026 trên AWS Learner Lab (`us-east-1`, Account `735566488943`).

## 1. Bối cảnh ảnh hưởng tới ngưỡng

| Giới hạn | Giá trị |
|---|---|
| Reserved Concurrency | Redirect 4, Create 2, Stats 2, ArchiveExpiredLink 1 (tổng 9, giới hạn Lab là 10) |
| Lambda Timeout / Memory | 10 giây / 128 MB |
| DynamoDB | `PAY_PER_REQUEST` mặc định; `PROVISIONED` chỉ dùng để thử nghiệm |
| Lưu lượng dự kiến | Thấp (đồ án, demo), phần lớn thời gian không có request |

Vì lưu lượng thấp và concurrency nhỏ, chỉ vài lỗi cũng đã đáng chú ý, và quá tải xảy ra sớm.

## 2. Bốn CloudWatch Alarms

Cấu hình chung: `Statistic = Sum`, `Period = 60s`, `EvaluationPeriods = 1`, `ComparisonOperator = GreaterThanOrEqualToThreshold`, `TreatMissingData = notBreaching`, `AlarmActions = AlertTopic` (SNS).

| Alarm | Namespace / MetricName | Dimension | Threshold | Tham số |
|---|---|---|---|---|
| `LambdaErrorsAlarm` | `AWS/Lambda` / `Errors`, cộng 4 hàm bằng Metric Math `SUM([...])` | `FunctionName` | 1 | `LambdaErrorsThreshold` |
| `ApiGateway4xxAlarm` | `AWS/ApiGateway` / `4XXError` | `ApiName`, `Stage=Prod` | 10 | `Api4xxThreshold` |
| `ApiGateway5xxAlarm` | `AWS/ApiGateway` / `5XXError` | `ApiName`, `Stage=Prod` | 1 | `Api5xxThreshold` |
| `DynamoDBWriteThrottleAlarm` | `AWS/DynamoDB` / `WriteThrottleEvents` | `TableName` | 1 | `DdbWriteThrottleThreshold` |

### 2.1. Cơ sở chọn ngưỡng

- **Lambda Errors ≥ 1:** các hàm API đã bắt lỗi dự kiến và trả mã HTTP phù hợp. Vì vậy `Errors` chỉ tăng khi có exception không được xử lý, timeout hoặc lỗi khi chạy hàm. Mọi trường hợp đều bất thường.
- **API 4xx ≥ 10/phút:** `400`, `404`, `410` là hành vi bình thường (gõ sai mã, link hết hạn) nên không cảnh báo từ lỗi đầu tiên. Từ 10 lỗi trong một phút có thể là dò quét mã hoặc một link hỏng đang được truy cập nhiều.
- **API 5xx ≥ 1:** lỗi phía hệ thống không được phép xảy ra khi vận hành bình thường. Đây cũng là tín hiệu sớm khi request vượt concurrency và bị throttle.
- **DynamoDB Write Throttle ≥ 1:** với `PAY_PER_REQUEST`, ở lưu lượng của đồ án gần như không có throttle. Nếu có thì lượt click hoặc link mới có nguy cơ không được ghi.

### 2.2. Vì sao chọn các tham số chung

- **Period 60s, EvaluationPeriods 1:** phát hiện nhanh và dễ kiểm chứng khi demo. Đánh đổi là alarm dễ nhảy qua lại giữa `OK` và `ALARM`, mỗi lần vào `ALARM` gửi một email. Môi trường thật nên cân nhắc yêu cầu nhiều datapoint (ví dụ 3/5).
- **TreatMissingData = notBreaching:** các metric lỗi không có datapoint khi không có request hoặc không có lỗi. Không có dữ liệu được coi là bình thường.

### 2.3. Điều mỗi alarm không bắt được

- Lỗi được hàm bắt và trả `500` **không** tăng `Lambda Errors`, chỉ tăng `5XXError`.
- Lambda bị throttle **không** tăng `Lambda Errors` (nằm ở metric `Throttles`); API Gateway trả lỗi 5xx.

## 3. Kết quả thử nghiệm

Giờ Việt Nam (UTC+7). Ảnh console hiển thị giờ UTC.

| Alarm | Cách kích hoạt | Quan sát | Vào `ALARM` | Ảnh |
|---|---|---|---|---|
| API 4xx | 15 request tới mã không tồn tại, tiếp đó là bài test 5xx | 15 × `404` | 13:29 | [ảnh](evidence/week3/alarm-api-4xx.jpg) |
| API 5xx | 500 request song song (tối đa 100) | 451 × `500`, 49 × `404`; `RedirectLink Throttles` = 451 | 13:29 (lần 2 lúc 13:36 do bài test DynamoDB) | [ảnh](evidence/week3/alarm-api-5xx.jpg) |
| Lambda Errors | Invoke trực tiếp `ArchiveExpiredLink` với payload `[1]` | `FunctionError: Unhandled` (`AttributeError`) | 13:29 (lần 2 lúc 13:35 do bài test DynamoDB) | [ảnh](evidence/week3/alarm-lambda-errors.jpg) |
| DynamoDB Write Throttle | `ProvisionedWriteCapacity=1`, gọi redirect liên tục | 133–171 throttle events/phút | 13:37 | [ảnh](evidence/week3/alarm-ddb-write-throttle.jpg) |

Các ảnh trên đều cho thấy action gửi SNS đã chạy thành công. Lịch sử dạng văn bản: [`alarm-history.txt`](evidence/week3/alarm-history.txt). Danh sách alarm: [ảnh](evidence/week3/alarms-list.jpg). Email cảnh báo nhận được: [ảnh](evidence/week3/Alarm-email-SNS.jpg).

**Phát hiện thêm từ bài test DynamoDB:** khi ghi bị throttle, `RedirectFunction` chạy quá 10 giây và bị timeout (log ghi `Status: timeout`, 46 lỗi) thay vì trả `500`. Nguyên nhân nhiều khả năng là AWS SDK tự retry kèm backoff lâu hơn Lambda Timeout. Vì vậy `LambdaErrorsAlarm` và `5XXError` cùng kêu lại trong bài test này. Hướng cải thiện (chưa thực hiện): giảm số lần retry của SDK để hàm trả lỗi trước khi hết thời gian.

Sau thử nghiệm, bảng đã được trả về `PAY_PER_REQUEST`.

### 3.1. Cách chạy lại

```powershell
# 4xx
1..15 | ForEach-Object { curl.exe -s -o NUL -w "%{http_code} " "<ApiEndpoint>/khongco$_" }

# 5xx
curl.exe -s -Z --parallel-immediate --parallel-max 100 -o NUL -w "%{http_code}\n" "<ApiEndpoint>/khongco[1-500]"

# Lambda Errors
aws lambda invoke --function-name <ArchiveExpiredLinkFunction> --cli-binary-format raw-in-base64-out --payload "[1]" out.json

# DynamoDB: hạ 1 WCU, bắn tải, rồi trả về on-demand
sam deploy --parameter-overrides AlertEmail=<email1> AlertEmail2=<email2> DynamoDBBillingMode=PROVISIONED ProvisionedWriteCapacity=1
curl.exe -s -Z --parallel-max 4 -o NUL -w "%{http_code}\n" "<ApiEndpoint>/<short_id>?n=[1-2000]"
sam deploy --parameter-overrides AlertEmail=<email1> AlertEmail2=<email2> DynamoDBBillingMode=PAY_PER_REQUEST
```

## 4. Thông báo qua SNS

- `AlertTopic` có hai subscription email, khai báo bằng tham số `AlertEmail` và `AlertEmail2` (để trống thì không tạo).
- Mỗi người nhận phải bấm **Confirm subscription** mới nhận được cảnh báo.
- Email không ghi vào `samconfig.toml`; truyền khi deploy và phải truyền đủ ở mỗi lần deploy.

## 5. Custom Metric bằng Embedded Metric Format (EMF)

Khi trả `301`, `RedirectFunction` in một dòng log JSON theo chuẩn EMF. CloudWatch tự trích ra metric:

- Namespace `ServerlessURLShortener`, Metric `TotalLinkClicks` (`Count`), Dimension `Environment`.
- `short_id` và `request_id` chỉ là trường trong log, không phải dimension, nên không làm tăng số lượng metric.

So với gọi `PutMetricData`: EMF không thêm lời gọi API đồng bộ trong đường redirect, nên không cộng thêm độ trễ mạng và không phải xử lý lỗi của lời gọi đó. Vẫn phát sinh chi phí log và custom metric.

Trong lần thử, metric ghi nhận 648 click trong 30 phút: [ảnh](evidence/week3/metric-totallinkclicks.jpg).

## 6. CloudWatch Dashboard

Dashboard `<stack>-<Environment>-dashboard`, link nằm ở Output `DashboardURL`. Ảnh: [nửa trên](evidence/week3/dashboard-1.jpg), [nửa dưới](evidence/week3/dashboard-2.jpg).

| Widget | Dùng để |
|---|---|
| Lambda Invocations & Errors | Xem hàm nào đang được gọi và đang lỗi |
| Lambda Throttles & ConcurrentExecutions | Xem đã chạm giới hạn concurrency chưa |
| API Gateway Count, 4XX & 5XX | Tổng request và tỷ lệ lỗi |
| API Gateway Latency p50/p95/p99 | Độ trễ, nhất là phần đuôi |
| DynamoDB WriteThrottleEvents & TTL Deleted | Nghẽn ghi và hoạt động của TTL |
| TotalLinkClicks | Metric nghiệp vụ từ EMF |

## 7. Ghi chú bảo mật

- Compute dùng IAM Role có sẵn `LabRole` (giới hạn của Learner Lab), nên chưa tách được quyền tối thiểu cho từng hàm.
- DynamoDB mã hóa at rest bằng khóa do AWS sở hữu (mặc định).
- `RedirectFunction` kiểm tra định dạng `short_id` trước khi truy vấn DynamoDB.
- CORS đang cho phép mọi origin (`*`) và API không yêu cầu xác thực; chấp nhận được cho đồ án, cần siết nếu dùng thật.
- Bucket frontend cho đọc công khai; endpoint S3 Static Website chỉ hỗ trợ HTTP, API Gateway dùng HTTPS.

## 8. Kiểm toán bằng CloudTrail

CloudTrail ghi lại ai đã gọi thao tác ghi nào trên `LinksTable`, để truy vết được việc tạo link (`create`) và chuyển hướng (`redirect`). Code IaC do Nguyễn Thành Tiến viết (`T3.1`); triển khai và lấy log ngày 22/12/2026 do Nguyễn Đặng Cao Tường chạy trên Learner Lab.

```text
POST /links      -> CreateLink         -> PutItem    ─┐
GET /{short_id}  -> RedirectLink       -> UpdateItem ─┼─> LinksTable ─> CloudTrail (data events) ─> S3 AuditLogsBucket
TTL xóa bản ghi  -> ArchiveExpiredLink -> PutItem    ─┘
```

### 8.1. Cấu hình

Trail `serverless-url-shortener-audit`, bucket `url-shortener-audit-prod-735566488943`.

| Thiết lập | Giá trị | Lý do |
|---|---|---|
| Loại sự kiện | `eventCategory = Data`, `resources.type = AWS::DynamoDB::Table` | `PutItem`/`UpdateItem` là data event, trail mặc định không ghi |
| Phạm vi | `resources.ARN` = ARN của `LinksTable`; `eventName` = `PutItem`, `UpdateItem` | Chỉ ghi `create` và `redirect`, giảm phí data event |
| `GET /{short_id}/stats` | Không ghi (`GetItem`) | Thao tác chỉ đọc |
| Management events | Không ghi | Trail này chỉ phục vụ kiểm toán dữ liệu |
| Bucket log | Chặn public; chỉ trail này được ghi; tự xóa sau 30 ngày | Log kiểm toán không được công khai |
| `EnableLogFileValidation` | `true` | Phát hiện file log bị sửa hoặc xóa |
| Tham số `EnableCloudTrail` | `true` / `false` | Tắt ghi log mà không xóa trail |

### 8.2. Kết quả

File log nhận lúc 22:15 (giờ Việt Nam) có 11 bản ghi, phát sinh từ lượt chạy integration test (9/9 pass) và một link tạo tay:

| `eventName` | Hàm gọi | Kết quả | Số bản ghi |
|---|---|---|---|
| `PutItem` | `CreateLink` | Thành công | 5 |
| `UpdateItem` | `RedirectLink` | Thành công | 4 |
| `UpdateItem` | `RedirectLink` | `ConditionalCheckFailedException` | 2 |

- Lượt truy cập link không tồn tại hoặc đã hết hạn vẫn được ghi, kèm `errorCode = ConditionalCheckFailedException`.
- Request tạo link bị từ chối (`400`) không gọi `PutItem` nên không xuất hiện trong log.
- Chưa quan sát bản ghi `PutItem` của `ArchiveExpiredLink` (ghi tombstone khi TTL xóa bản ghi).
- Log chứa khóa `short_id` và tên các thuộc tính được ghi, không chứa giá trị `long_url`.
- CloudTrail giao log vào S3 trễ vài phút, không phải thời gian thực.

### 8.3. Trích log của link `WCrnHqX`

Đã lược bớt trường; giờ trong log là UTC.

Tạo link (`PutItem`):

```json
{
  "eventTime": "2026-12-22T15:10:08Z",
  "eventSource": "dynamodb.amazonaws.com",
  "eventName": "PutItem",
  "awsRegion": "us-east-1",
  "eventCategory": "Data",
  "userIdentity": {
    "type": "AssumedRole",
    "arn": "arn:aws:sts::735566488943:assumed-role/LabRole/serverless-url-shortener-CreateLinkFunction-9S8qZHA4nSUi"
  },
  "requestParameters": {
    "tableName": "serverless-url-shortener-LinksTable-QRF4JA5EPVCY",
    "key": { "short_id": "WCrnHqX" },
    "conditionExpression": "attribute_not_exists(short_id)",
    "items": ["created_at", "ttl_expire", "short_id", "long_url", "status", "clicks"]
  }
}
```

Chuyển hướng (`UpdateItem`):

```json
{
  "eventTime": "2026-12-22T15:10:15Z",
  "eventSource": "dynamodb.amazonaws.com",
  "eventName": "UpdateItem",
  "awsRegion": "us-east-1",
  "eventCategory": "Data",
  "userIdentity": {
    "type": "AssumedRole",
    "arn": "arn:aws:sts::735566488943:assumed-role/LabRole/serverless-url-shortener-RedirectFunction-LOVfip1TCiX7"
  },
  "requestParameters": {
    "tableName": "serverless-url-shortener-LinksTable-QRF4JA5EPVCY",
    "key": { "short_id": "WCrnHqX" },
    "updateExpression": "ADD clicks :inc",
    "conditionExpression": "attribute_exists(short_id) AND #st = :active AND (attribute_not_exists(ttl_expire) OR ttl_expire > :now)"
  }
}
```

Cách đọc lại log: tải file từ bucket rồi chạy [`scripts/show_audit_log.py`](../scripts/show_audit_log.py).

### 8.4. Ảnh minh chứng

| Nội dung | Ảnh |
|---|---|
| Cấu hình trail, đang ghi log | [ảnh](evidence/week3/cloudtrail-trail.jpg) |
| Data events chọn `PutItem`/`UpdateItem` trên `LinksTable` | [ảnh](evidence/week3/cloudtrail-data-events.jpg) |
| File log trong bucket audit | [ảnh](evidence/week3/cloudtrail-s3-logs.jpg) |
| Hai bản ghi của link `WCrnHqX` | [ảnh](evidence/week3/cloudtrail-events.jpg) |
| Integration test 9/9 pass (lượt chạy lại lúc 22:26) | [ảnh](evidence/week3/integration-test.jpg) |
