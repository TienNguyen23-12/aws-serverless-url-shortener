# Ghi Chú Kiểm Chứng Dịch Vụ Trên AWS Learner Lab (T1.5)

- **Đề tài:** Serverless URL Shortener Service (Đợt 2 – HK1 2026–2027)
- **Người thực hiện:** Nguyễn Đặng Cao Tường – MSSV: `24110375` *(Nhiệm vụ T1.5 – Tuần 1)*
- **Ngày thực hiện:** 08/12/2026, khoảng 18:20 – 18:35 (UTC+07:00)
- **Môi trường:** AWS Learner Lab, tài khoản `735566488943`, region `us-east-1`
- **Quy ước gắn nhãn:** `Project = ServerlessURLShortener`, `Owner = 24110352_24110375`

---

## 1. Mục Đích

Kiểm tra bằng thao tác thật xem tài khoản Learner Lab có cho phép các dịch vụ thuộc trụ cột Data/TTL & Observability hay không, trước khi viết IaC ở Tuần 2 và Tuần 3: **DynamoDB (TTL, Streams `OLD_IMAGE`)**, **SNS Topic** và **CloudWatch Alarm**. Toàn bộ tài nguyên thử có tiền tố `tuong-w1-` và đã được xóa ngay sau khi kiểm chứng.

## 2. Danh Tính Phiên CLI

| Mục | Giá trị |
| :--- | :--- |
| Lệnh | `aws sts get-caller-identity --region us-east-1` |
| Account | `735566488943` |
| ARN phiên | `arn:aws:sts::735566488943:assumed-role/voclabs/user5687635=24110375@student.hcmute.edu.vn` |
| ARN `LabRole` | `arn:aws:iam::735566488943:role/LabRole` (lấy bằng `aws iam get-role --role-name LabRole`) |

> **Lưu ý:** khóa CLI của Learner Lab thuộc role phiên `voclabs`, **không phải** `LabRole`. `LabRole` là role mà các dịch vụ (Lambda, CodeBuild...) dùng khi chạy, nên trong `template.yaml` phải khai báo `arn:aws:iam::<AccountId>:role/LabRole` thay vì tạo role mới.

## 3. Kết Quả Kiểm Chứng Từng Lệnh

| # | Lệnh (rút gọn) | Kết quả | Ghi nhận |
| :-: | :--- | :---: | :--- |
| 1 | `sts get-caller-identity` | Được | Role phiên `voclabs`, region `us-east-1` |
| 2 | `iam get-role --role-name LabRole` | Được | Có ARN `LabRole` |
| 3 | `dynamodb create-table` (`PAY_PER_REQUEST`, Stream `OLD_IMAGE`, tag `Project`/`Owner`) | Được | `TableStatus: CREATING` rồi `ACTIVE`; có `LatestStreamArn` |
| 4 | `dynamodb update-time-to-live` (`ttl_expire`) | Được | `describe-time-to-live` trả về `TimeToLiveStatus: ENABLED` |
| 5 | `dynamodb describe-table` | Được | Stream `StreamEnabled: true`, `StreamViewType: OLD_IMAGE` |
| 6 | `dynamodbstreams describe-stream` | Được | `StreamStatus: ENABLED`, 4 shard |
| 7 | `sns create-topic` (kèm tag) | Được | `list-tags-for-resource` trả về đủ `Project`, `Owner` |
| 8 | `cloudwatch put-metric-alarm` (`AWS/DynamoDB` `WriteThrottleEvents`, `--alarm-actions` trỏ tới SNS Topic) | Được | `describe-alarms` trả về `INSUFFICIENT_DATA` (bình thường vì chưa có traffic), `AlarmActions` đúng ARN topic |
| 9 | Dọn dẹp: `delete-alarms`, `sns delete-topic`, `dynamodb delete-table` | Được | `list-tables` rỗng, `describe-alarms --alarm-name-prefix tuong-w1` rỗng, topic thử đã biến mất |

**Chưa có lệnh nào bị `AccessDenied`.**

## 4. Kết Luận Cho Thiết Kế

1. Bảng DynamoDB bật được **TTL** trên `ttl_expire` và **Stream `OLD_IMAGE`**, đọc được Stream. Thiết kế `LinksTable` trong [`dynamodb-schema.md`](./dynamodb-schema.md) khả thi trên Learner Lab.
2. Tạo được **SNS Topic** có tag và **CloudWatch Alarm** gắn vào topic. Bộ 4 Alarm ở Tuần 3 khả thi về mặt quyền.
3. Bảng ở chế độ `PAY_PER_REQUEST` tạo được, nên tham số hóa `DynamoDBBillingMode` (xem [`dynamodb-sns-template-draft.yaml`](./dynamodb-sns-template-draft.yaml)) không bị chặn ở bước tạo bảng.

## 5. Lưu Ý Thực Tế Rút Ra

- Token phiên Learner Lab hết hạn theo phiên, phải dán lại `aws_session_token` mỗi lần Start Lab.
- Tài khoản Lab có sẵn một số tài nguyên không phải của nhóm (ví dụ SNS Topic `RedshiftSNS`), **không xóa** các tài nguyên này khi dọn dẹp, chỉ xóa tài nguyên `tuong-w1-*`.
- Ngay sau lệnh `delete-table`, `list-tables` vẫn có thể liệt kê bảng trong lúc đang xóa. Cần chạy `aws dynamodb wait table-not-exists` rồi kiểm tra lại trước khi kết luận đã sạch.
- Alarm vừa tạo ở trạng thái `INSUFFICIENT_DATA` cho đến khi có dữ liệu metric; đây không phải lỗi.

## 6. Phạm Vi Chưa Kiểm Chứng (Để Các Tuần Sau)

| Nội dung | Tuần dự kiến |
| :--- | :---: |
| Lambda đọc Stream qua Event Source Mapping và ghi Tombstone | Tuần 2 (T2.4, T2.5) |
| DynamoDB TTL thực sự xóa bản ghi và `410 Gone` thực tế | Tuần 2 (T2.6) |
| Mã HTTP client nhận được khi Lambda bị throttle (`429` hay `500`) | Tuần 2 (Light Load Test) |
| Đăng ký email SNS và nhận cảnh báo thật; Alarm chuyển `IN ALARM` | Tuần 3 |
| `WriteThrottleEvents` thật (cần bảng `PROVISIONED` dung lượng thấp) | Tuần 3 |

## 7. Minh Chứng

Ảnh lưu trong `docs/evidence/week1/` (mỗi ảnh phải thấy `Account ID`, `us-east-1` và thời gian):

| Ảnh | Nội dung |
| :--- | :--- |
| `sts-caller-identity-tuong.png` | `sts get-caller-identity`, `aws configure list`, `Get-Date` |
| `iam-labrole-arn-tuong.png` | ARN của `LabRole` |
| `ddb-create-table-tuong.png` | Tạo bảng có Stream và tag |
| `ddb-ttl-enabled-tuong.png` | Bật và kiểm tra TTL |
| `ddb-stream-tuong.png` | `describe-table` và `dynamodbstreams describe-stream` |
| `sns-topic-tuong.png` | Tạo topic và kiểm tra tag |
| `alarm-tuong.png` | Tạo và kiểm tra Alarm |
| `console-alarm-tuong.png` | Alarm trên CloudWatch Console |
| `cleanup-tuong.png` | Xóa tài nguyên và kiểm tra sạch |

**Chi phí phát sinh khi thử nghiệm:** `$0.00`. Trang Learner Lab hiển thị `Used $0 of $50` lúc 18:36 ngày 08/12/2026. *Lưu ý: số liệu trên trang Lab có thể cập nhật chậm; tổng chi phí cuối cùng sẽ đối soát trên AWS Billing ở Tuần 4.*
