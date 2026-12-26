# Giám sát phiên tải và chi phí (Tuần 4: T4.4, T4.5)

Ảnh trong tài liệu này do Claude Code chụp trên máy và phiên lab của Nguyễn Đặng Cao Tường (`24110375`) tối 26/12, commit [`046c083`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/046c083). Số liệu Locust do Tường cung cấp. Giờ ghi theo UTC, giờ Việt Nam bằng UTC + 7.

## 1. Phiên tải

Locust, 100 người dùng, 10 phút, khoảng 14:52 đến 15:02 (21:52 đến 22:02 giờ Việt Nam), trước đó chạy thử 1 phút lúc 14:50.

| Chỉ số | Giá trị |
| :--- | :--- |
| Tổng request | 25.185 (trung bình khoảng 42/giây, đỉnh 44/giây) |
| Độ trễ đo từ máy chạy tải | p50 310 ms, p95 790 ms, p99 810 ms |
| Lỗi | 2.318 (9,2%), tất cả HTTP 500 |

CloudTrail đã [tắt ghi log](evidence/week4/cloudtrail-logging-off.jpg) để phiên tải không sinh data event.

## 2. Nhận xét giám sát

### 2.1. Lỗi 500 đến từ throttle của Lambda

Trong khung 14:50 đến 15:05 (gồm cả chạy thử), hàm redirect bị throttle 2.230 lần, create 89 lần, stats 11 lần. Tổng là 2.330, bằng số `5XXError` của API Gateway ([ảnh tổng](evidence/week4/cloudwatch-load-test-totals.jpg)). Alarm `lambda-errors` vẫn `OK`. Vậy lỗi không đến từ code mà từ giới hạn concurrency: request bị từ chối trước khi hàm được chạy.

### 2.2. Concurrency chạm trần

Redirect đạt 4, create đạt 2, stats đạt 2, đúng bằng Reserved Concurrency đã đặt ([ảnh](evidence/week4/cloudwatch-concurrency-duration.jpg)). Lambda chạy trung bình khoảng 46 đến 51 ms.

Ước tính redirect nhận khoảng 36 request/giây, mỗi request khoảng 0,05 giây, nên trung bình chỉ cần khoảng 2 môi trường cùng lúc. Vẫn có throttle vì request đến không đều, có lúc cần hơn 4.

### 2.3. Độ trễ

Lambda chỉ chiếm khoảng 50 ms trong p50 310 ms. Phần còn lại nằm ngoài hàm, chủ yếu có thể là đường truyền từ Việt Nam sang `us-east-1`; ảnh không tách riêng được phần này. Biểu đồ độ trễ trên [dashboard](evidence/week4/cloudwatch-dashboard-load-test-1.jpg) có đỉnh khoảng 3,5 giây ở đầu phiên, trùng thời điểm cold start.

### 2.4. Cold start

Hàm redirect có [4 cold start](evidence/week4/cloudwatch-cold-start-logs.jpg) lúc 14:50:55, trong lần chạy thử. Mỗi lần chạy khoảng 2,8 đến 3 giây, thêm khởi tạo khoảng 0,32 đến 0,37 giây. Trong khoảng 30 phút được lọc không có cold start nào khác, nên 10 phút tải chính chạy trên môi trường đã khởi động sẵn.

### 2.5. DynamoDB và số lượt click

Bảng tiêu thụ khoảng 21.800 WCU và 1.220 RCU (gồm chạy thử), không có write throttle. Ở chế độ On-Demand, DynamoDB không phải điểm nghẽn trong phiên này.

Metric `TotalLinkClicks` đạt khoảng 1.950 mỗi phút, khớp với số lần hàm redirect được gọi trên [dashboard](evidence/week4/cloudwatch-dashboard-load-test-2.jpg).

### 2.6. Cảnh báo

Alarm `api-5xx` chuyển `OK` sang `ALARM` lúc 14:52:14 và [gửi sang SNS thành công](evidence/week4/cloudwatch-alarm-5xx-history-sns.jpg). Thời điểm này chỉ sau mốc bắt đầu tải chính 14 giây, nên dữ liệu làm bật alarm nhiều khả năng là lỗi của lần chạy thử. Ba alarm còn lại [giữ `OK`](evidence/week4/cloudwatch-alarms.jpg). Lúc chụp, `api-5xx` chưa trở về `OK`.

### 2.7. Hướng cải thiện

Tăng Reserved Concurrency cho redirect sẽ giảm throttle, nhưng tổng đang là 9 trên giới hạn 10 của đề tài nên chỉ còn 1. Muốn tăng nhiều hơn phải bớt của hàm khác. Cách này chưa được thử.

## 3. Chi phí

Cost Explorer từ 01/12 đến 26/12, chụp **trước** phiên tải ([tổng](evidence/week4/cost-explorer-total.jpg), [theo dịch vụ](evidence/week4/cost-explorer-by-service.jpg)):

| Dịch vụ | Chi phí (USD) |
| :--- | ---: |
| CloudWatch | 0,59 |
| API Gateway | 0,01 |
| Lambda, DynamoDB, S3, CloudTrail, SNS và các mục khác | 0,00 |
| **Tổng** | **0,60** |

[Panel Learner Lab](evidence/week4/learner-lab-budget.jpg) cũng ghi đã dùng 0,6 trên 50 USD.

- CloudWatch chiếm gần hết chi phí. Ảnh chưa cho biết khoản nào (alarm, dashboard, metric hay log).
- Ước tính riêng DynamoDB của phiên tải: 21.800 × 0,625 / 1.000.000 + 1.220 × 0,125 / 1.000.000 ≈ 0,014 USD (đơn giá lấy theo kế hoạch tuần 4). Con số này chưa gồm API Gateway, Lambda và CloudWatch.

## 4. Còn thiếu

- Ảnh email cảnh báo SNS.
- Chụp lại Cost Explorer cuối đợt, nhóm thêm theo Tag `Project`, `Owner` và theo Usage type.
- Ảnh tổng và ảnh concurrency bị cắt tên hàm, nên số liệu chia theo từng hàm dựa vào số Tường ghi. Nên chụp lại nếu còn mở được lab.
