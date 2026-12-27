# Kiểm thử tải và phân tích chi phí DynamoDB (Tuần 4: T4.1, T4.2)

Người phụ trách: Nguyễn Đặng Cao Tường (`24110375`). Bản nháp, phép tính và ảnh bảng giá do Claude Code thực hiện theo yêu cầu của người phụ trách.

## 1. Số liệu đo

Phiên Locust ngày 26/12: 100 người dùng, 10 phút, tỷ lệ redirect : create : stats khoảng 85 : 10 : 5, vùng `us-east-1`, bảng ở chế độ On-Demand (`PAY_PER_REQUEST`). Script: [`tests/load/locustfile.py`](../tests/load/locustfile.py). Kết quả: [`locust_stats.csv`](evidence/week4/locust_stats.csv), [`locust-report.html`](evidence/week4/locust-report.html). Nhận xét giám sát: [`monitoring-and-cost-week4.md`](monitoring-and-cost-week4.md).

| Chỉ số | Giá trị |
| :--- | ---: |
| Tổng request | 25.185 |
| Request thành công | 22.867 |
| Lỗi HTTP 500 (do Lambda bị throttle) | 2.318 (9,2%) |
| Thành công trung bình | 38,1 request/giây |
| Thành công đỉnh (cửa sổ 1 giây) | 49 request/giây |
| Độ trễ p50 / p95 / p99 (đo từ máy chạy tải) | 310 / 790 / 810 ms |
| `WriteThrottleEvents` | 0 |

Request bị Lambda throttle không tới được DynamoDB nên không tốn đơn vị đọc ghi.

## 2. Mỗi request tốn bao nhiêu ở DynamoDB

Item nhỏ hơn 1 KB.

| Thao tác | Lệnh DynamoDB | Đơn vị | Số thành công trong phiên |
| :--- | :--- | :--- | ---: |
| `GET /{short_id}` | `UpdateItem` tăng `clicks` | 1 WRU | 19.156 |
| `POST /links` | `PutItem` có điều kiện | 1 WRU | 2.495 |
| `GET /{short_id}/stats` | `GetItem`, `ConsistentRead=True` | 1 RRU | 1.216 |
| TTL xóa link | do DynamoDB làm | 0 | |
| Ghi tombstone `EXPIRED` sau khi TTL xóa | `PutItem` từ Lambda | 1 WRU | ngoài khung đo |

Tổng phiên chính: **21.651 WRU và 1.216 RRU**. CloudWatch đo khoảng 21.800 WCU và 1.220 RCU, tính cả lần chạy thử 1 phút, nên hai cách tính khớp nhau.

Ba điểm rút ra:

- Người dùng gọi `GET` nhưng DynamoDB phải **ghi**, vì mỗi lượt chuyển hướng tăng bộ đếm. Phần ghi chiếm khoảng 99% chi phí request.
- Trang thống kê dùng đọc strongly consistent nên tốn 1 RRU mỗi lần. Ghi chú [`dynamodb-pricing-notes.md`](architecture/dynamodb-pricing-notes.md) viết ở tuần 1 giả định 0,5 RRU. Tài liệu này dùng theo code.
- `GET` vào link không tồn tại hoặc đã hết hạn vẫn tốn 1 WCU, vì `UpdateItem` có điều kiện bị từ chối vẫn tính đơn vị ghi.

## 3. Đơn giá `us-east-1`, bảng Standard

Chụp ngày 27/12/2026 từ [trang giá DynamoDB](https://aws.amazon.com/dynamodb/pricing/).

| Hạng mục | On-Demand | Provisioned |
| :--- | :--- | :--- |
| Ghi | 0,625 USD / triệu WRU | 0,00065 USD / WCU-giờ |
| Đọc | 0,125 USD / triệu RRU | 0,00013 USD / RCU-giờ |
| Lưu trữ | 0,25 USD / GB-tháng | 0,25 USD / GB-tháng |

![Bảng giá On-Demand](evidence/week4/dynamodb-pricing-on-demand.jpg)

![Bảng giá Provisioned](evidence/week4/dynamodb-pricing-provisioned.jpg)

Lưu trữ giống nhau ở hai chế độ và dữ liệu của đồ án chỉ vài MB trở xuống, nên không đưa vào phép so sánh.

## 4. Chi phí của phiên tải

21.651 × 0,625 / 1.000.000 + 1.216 × 0,125 / 1.000.000 ≈ **0,014 USD**.

Đây là ước tính theo đơn giá, chỉ gồm request DynamoDB. Ảnh Cost Explorer hiện có được chụp trước phiên tải nên chưa phản ánh khoản này.

## 5. Điểm hòa vốn

Xét 1 WCU cấp phát suốt một tháng (730 giờ):

- Provisioned: 730 × 0,00065 = **0,4745 USD**, dùng hay không cũng trả.
- 1 WCU ghi được tối đa 2.628.000 lần một tháng. Nếu dùng tỷ lệ U công suất đó, On-Demand tốn U × 2.628.000 × 0,625 / 1.000.000 = **U × 1,6425 USD**.
- Hai bên bằng nhau khi U = 0,4745 / 1,6425 ≈ **28,89%**. Phần đọc cũng ra đúng tỷ lệ này.

```mermaid
xychart-beta
    title "Chi phí 1 WCU trong 1 tháng (USD)"
    x-axis "Mức sử dụng (%)" [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
    y-axis "USD" 0 --> 1.8
    line [0, 0.164, 0.329, 0.493, 0.657, 0.821, 0.986, 1.150, 1.314, 1.478, 1.643]
    line [0.4745, 0.4745, 0.4745, 0.4745, 0.4745, 0.4745, 0.4745, 0.4745, 0.4745, 0.4745, 0.4745]
```

Đường dốc là On-Demand, đường ngang là Provisioned. Dưới khoảng 29% thì On-Demand rẻ hơn, trên mức đó thì Provisioned rẻ hơn.

## 6. So sánh ba kịch bản (một tháng)

Giả định chung: lưu lượng lấy đúng theo phiên đo (trung bình 36,1 WCU/s và 2,0 RCU/s; đỉnh 46,4 WCU/s và 2,6 RCU/s), không tính bậc miễn phí và gói cam kết.

- **Cấp phát tĩnh:** đỉnh × 1,25 = **58 WCU, 4 RCU**, giữ cả tháng.
- **Auto Scaling 70%:** khi có tải là trung bình / 0,7 = **52 WCU, 3 RCU**; khi không có tải là 1 WCU, 1 RCU.

| Kịch bản | WRU / tháng | On-Demand | Provisioned tĩnh | Provisioned + Auto Scaling | Rẻ nhất |
| :--- | ---: | ---: | ---: | ---: | :--- |
| **1. Đồ án:** một phiên 10 phút, còn lại nhàn rỗi | 21.651 | **0,014** | 27,90 | 0,57 (*) | On-Demand |
| **2. Giờ hành chính:** 8 giờ × 22 ngày = 176 giờ | 22,86 triệu | 14,45 | 27,90 | **6,45** | Auto Scaling |
| **3. Liên tục 24/7:** 730 giờ | 94,83 triệu | 59,94 | 27,90 | **24,96** | Auto Scaling |

Đơn vị: USD/tháng.

(*) 0,57 USD là giá của mức tối thiểu 1 WCU, 1 RCU. Auto Scaling cần vài phút mới tăng công suất, nên với một đợt tải ngắn 10 phút bảng sẽ bị throttle phần lớn thời gian. Con số này không tương đương với hai cột kia.

Nhận xét:

- Ở kịch bản 2, cấp phát tĩnh chỉ dùng khoảng 15% công suất cả tháng, dưới điểm hòa vốn, nên đắt gần gấp đôi On-Demand. Auto Scaling hạ công suất ngoài giờ nên rẻ hơn On-Demand khoảng 55%.
- Ở kịch bản 3, mức sử dụng của cấp phát tĩnh khoảng 62%, Provisioned rẻ hơn On-Demand hơn một nửa.
- Với mức cấp phát tĩnh 58 WCU, điểm hòa vốn theo thời gian là khoảng **340 giờ có tải mỗi tháng** (hơn 11 giờ mỗi ngày).
- Nếu mọi link tạo ra đều hết hạn, số lần ghi tăng thêm khoảng 11,5% do tombstone, áp dụng cho cả hai chế độ.

## 7. Đề xuất

1. **Giữ On-Demand cho đồ án.** Tải ngắn, không đều, chi phí request không đáng kể và không có write throttle trong phiên đo.
2. **Chỉ chuyển sang Provisioned có Auto Scaling khi tải đều và kéo dài**, tính theo cả tháng vượt khoảng 29% công suất cấp phát.
3. **Trước khi chuyển cần sửa template.** `template.yaml` đã có tham số `DynamoDBBillingMode` nhưng chưa có tài nguyên Auto Scaling. Công suất mặc định 5 WCU thấp hơn nhiều so với 36 WCU/s đo được, nên chỉ đổi tham số sẽ gây throttle.
4. **Nếu cần giảm chi phí hơn nữa,** hướng đáng xét là đếm click gộp (không ghi ở mỗi lượt chuyển hướng), vì đó là khoản ghi lớn nhất. Đổi lại, bộ đếm không còn tức thời. Đọc eventually consistent ở trang thống kê chỉ tiết kiệm phần rất nhỏ. Cả hai cách đều chưa được thử.

## 8. Giới hạn của phân tích

- Số liệu từ một phiên 10 phút, và tải bị chặn bởi Reserved Concurrency của Lambda. Nếu nâng giới hạn này, số ghi mỗi giây sẽ cao hơn.
- Kịch bản 2 và 3 là ngoại suy, giả định tải không đổi trong giờ hoạt động. Tải thật dao động sẽ làm Provisioned kém lợi hơn.
- Bậc miễn phí 25 WCU, 25 RCU của DynamoDB không được trừ, vì chưa kiểm tra tài khoản Learner Lab có được hưởng hay không. Nếu có, hai cột Provisioned sẽ thấp hơn.
- Chỉ so sánh DynamoDB. Trong chi phí thực tế của đợt này, CloudWatch mới là khoản lớn nhất.
