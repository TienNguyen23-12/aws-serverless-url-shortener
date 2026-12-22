# Giám sát và bảo mật — Serverless URL Shortener

Tài liệu mô tả phần Observability của hệ thống (khai báo trong [`template.yaml`](../template.yaml)), cơ sở chọn ngưỡng cảnh báo và kết quả thử nghiệm ngày 21/12/2026 trên AWS Learner Lab (`us-east-1`, Account `735566488943`).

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

> Phần này do Nguyễn Thành Tiến bổ sung sau khi làm `T3.1`.

- Cấu hình Trail và S3 bucket lưu log: _chưa có_.
- Log JSON của `PutItem` (tạo link) và `UpdateItem` (redirect): _chưa có_.
- Ảnh minh chứng: _chưa có_.
