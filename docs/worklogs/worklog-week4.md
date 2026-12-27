# NHẬT KÝ LÀM VIỆC TUẦN 4 (WORKLOG – WEEK 4)
## Giai đoạn: Đề xuất CI/CD thay thế (GitHub Actions), Kiểm thử tải Locust (100 users / 10 phút), Giám sát & Phân tích chi phí FinOps

- **Môn học:** Điện toán đám mây (Cloud Computing) – Đợt 2, HK1 2026–2027
- **Giảng viên hướng dẫn:** TS. Huỳnh Xuân Phụng
- **Thời gian thực hiện:** `24/12/2026` – `30/12/2026` *(Cập nhật đến `27/12/2026`)*
- **GitHub Repository:** [https://github.com/TienNguyen23-12/aws-serverless-url-shortener](https://github.com/TienNguyen23-12/aws-serverless-url-shortener)
- **Region / Account:** `us-east-1` / `735566488943` (AWS Learner Lab, chạy trên tài khoản của Tường)
- **Stack đã triển khai:** `serverless-url-shortener` (giữ nguyên tổng `ReservedConcurrentExecutions = 9 <= 10`)
  - **API Endpoint:** `https://u9avu14gu6.execute-api.us-east-1.amazonaws.com/Prod`
  - **S3 Frontend URL:** `http://url-shortener-frontend-prod-735566488943.s3-website-us-east-1.amazonaws.com`
  - **CloudTrail:** `serverless-url-shortener-audit` *(đã tắt ghi log trước khi chạy tải)*
  - **CloudWatch Dashboard:** `serverless-url-shortener-prod-dashboard`
- **Quy ước gắn nhãn (Tagging):** `Project = ServerlessURLShortener`, `Owner = 24110352_24110375`, `Environment = prod`

---

## 1. MỤC TIÊU TUẦN 4

1. Đề xuất và chạy thử nghiệm phương án **thay thế CI/CD bằng GitHub Actions** ([`.github/workflows/pipeline.yml`](../../.github/workflows/pipeline.yml)): CI tự động khi `push`/`pull_request` lên `main` và CD kích hoạt thủ công (`workflow_dispatch`) kèm `sam deploy`, đồng bộ S3 và kiểm thử tích hợp API (`9/9` pass), trình bày trong báo cáo tuần 4 để GVHD xem xét duyệt.
2. Thực thi bài **kiểm thử tải Locust** với **100 người dùng đồng thời trong 10 phút** (`allow_redirects=False`, tỷ lệ `redirect : create : stats = 85 : 10 : 5`), thu thập đầy đủ `p50`, `p95`, `p99`, RPS và số lượng lỗi.
3. Giám sát trực tiếp hạ tầng trên **Amazon CloudWatch** trong suốt phiên chạy tải để đối chiếu nguyên nhân lỗi HTTP 500, mức concurrency, hành vi cold start, trạng thái alarm/SNS và tổng hợp chi phí thực tế từ **Cost Explorer** / Learner Lab Budget.
4. Hoàn thành **báo cáo phân tích tối ưu hóa chi phí DynamoDB** ([`docs/load-test-and-cost-analysis.md`](../load-test-and-cost-analysis.md)) so sánh định lượng chế độ **On-Demand** và **Provisioned Throughput** (tĩnh và Auto Scaling 70%), xác định điểm hòa vốn (`28,89%`) và đề xuất cấu hình tối ưu.

---

## 2. BẢNG TỔNG HỢP PHÂN CÔNG & SỐ GIỜ LÀM VIỆC TUẦN 4
*(Yêu cầu tối thiểu $\ge 8.0$ giờ/tuần/sinh viên)*

| Thành viên | MSSV | Mã việc | Công việc chính Tuần 4 | Giờ cá nhân | Họp nhóm / Phối hợp | Tổng số giờ |
| :--- | :---: | :--- | :--- | :---: | :---: | :---: |
| **Nguyễn Thành Tiến** | `24110352` | T4.0a, T4.4, T4.5, T4.6 | Đưa workflow CI/CD GitHub Actions vào repo, thêm 3 secrets AWS, chạy kiểm chứng CI và CD (`9/9` integration test); tổng hợp ảnh giám sát CloudWatch, viết nhận xét giám sát & chi phí (`docs/monitoring-and-cost-week4.md`); soạn nội dung và rà soát báo cáo tuần 4. | `8.5 giờ` | `1.5 giờ` | **`10.0 giờ`** |
| **Nguyễn Đặng Cao Tường** | `24110375` | T4.0b, T4.1, T4.2, T4.3 | Lập và cập nhật kế hoạch tuần 4; viết script Locust và chạy phiên tải 100 người dùng trong 10 phút; mở phiên Learner Lab, kiểm tra stack/website sau CD; lập báo cáo phân tích chi phí DynamoDB (`docs/load-test-and-cost-analysis.md`); tổng hợp báo cáo tuần 4, cập nhật worklog và đẩy lên GitHub. | `8.5 giờ` | `1.5 giờ` | **`10.0 giờ`** |

---

## 3. CHI TIẾT CÔNG VIỆC THEO NGÀY CỦA TỪNG THÀNH VIÊN

### 3.1. Sinh viên 1: Nguyễn Thành Tiến (MSSV: `24110352`) — Tổng: `10.0 giờ`

- **Ngày `26/12/2026` — `[T4.0a]` Workflow CI/CD GitHub Actions, thêm Secrets, chạy CI và CD (`2.5 giờ`):**
  - **Commit [`3013d76`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/3013d76) & [`0466a31`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/0466a31):** Đối chiếu và đưa `.github/workflows/pipeline.yml` vào repo, kiểm tra CI chạy xanh khi push lên `main` (`100/100` unit test, `sam validate --lint`, `sam build`); cập nhật bước kiểm tra phiên lab thành `--query Account` để không in ARN phiên trong log repo công khai; thiết lập 3 khóa tạm AWS vào GitHub Secrets và chạy CD thành công (lần chạy `51961447429`, `9/9` integration test pass).
    - File cụ thể: [`.github/workflows/pipeline.yml`](../../.github/workflows/pipeline.yml).
  - **Commit [`2088da9`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/2088da9) & [`da2f154`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/da2f154):** Lưu và đẩy bộ ảnh minh chứng CI/CD trên GitHub Actions (CI xanh, thêm Secrets được che, kích hoạt CD qua CLI, 2 job xanh, log 9 integration test, lịch sử chạy workflow).
    - File cụ thể: [`ci-actions.png`](../evidence/week4/ci-actions.png), [`github-secrets-set.png`](../evidence/week4/github-secrets-set.png), [`cd-trigger.png`](../evidence/week4/cd-trigger.png), [`cd-actions.png`](../evidence/week4/cd-actions.png), [`cd-integration-tests.png`](../evidence/week4/cd-integration-tests.png), [`cd-run-view.png`](../evidence/week4/cd-run-view.png), [`actions-run-history.png`](../evidence/week4/actions-run-history.png).

- **Ngày `26/12/2026` — `[T4.4, T4.5]` Ảnh giám sát CloudWatch, nhận xét phiên tải và tổng hợp chi phí AWS (`4.0 giờ`):**
  - **Commit [`046c083`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/046c083):** Đối chiếu và đẩy bộ 12 ảnh giám sát CloudWatch trong khung giờ chạy tải (`14:50–15:05 UTC`) cùng ảnh Cost Explorer và ngân sách Learner Lab (`0,60/50 USD`, chụp trước phiên tải).
    - File cụ thể: [`cloudtrail-logging-off.jpg`](../evidence/week4/cloudtrail-logging-off.jpg), [`cloudwatch-dashboard-load-test-1.jpg`](../evidence/week4/cloudwatch-dashboard-load-test-1.jpg), [`cloudwatch-dashboard-load-test-2.jpg`](../evidence/week4/cloudwatch-dashboard-load-test-2.jpg), [`cloudwatch-load-test-totals.jpg`](../evidence/week4/cloudwatch-load-test-totals.jpg), [`cloudwatch-concurrency-duration.jpg`](../evidence/week4/cloudwatch-concurrency-duration.jpg), [`cloudwatch-alarms.jpg`](../evidence/week4/cloudwatch-alarms.jpg), [`cloudwatch-alarm-5xx-graph.jpg`](../evidence/week4/cloudwatch-alarm-5xx-graph.jpg), [`cloudwatch-alarm-5xx-history-sns.jpg`](../evidence/week4/cloudwatch-alarm-5xx-history-sns.jpg), [`cloudwatch-cold-start-logs.jpg`](../evidence/week4/cloudwatch-cold-start-logs.jpg), [`cost-explorer-total.jpg`](../evidence/week4/cost-explorer-total.jpg), [`cost-explorer-by-service.jpg`](../evidence/week4/cost-explorer-by-service.jpg), [`learner-lab-budget.jpg`](../evidence/week4/learner-lab-budget.jpg).
  - **Commit [`397f40f`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/397f40f):** Soạn `docs/monitoring-and-cost-week4.md` phân tích nguyên nhân lỗi HTTP 500 từ `2.330` lượt Lambda Throttles khớp `2.330` lỗi `5XXError`, hành vi chạm trần concurrency (`4/2/2`), 4 lần cold start, trạng thái alarm `api-5xx` gửi SNS và tổng hợp chi phí dịch vụ (`CloudWatch 0,59 USD`, `API Gateway 0,01 USD`).
    - File cụ thể: [`docs/monitoring-and-cost-week4.md`](../monitoring-and-cost-week4.md).

- **Ngày `27/12/2026` — `[T4.6]` Soạn nội dung và rà soát báo cáo tuần 4 (`3.5 giờ`):**
  - Soạn phần nội dung CI/CD, giám sát phiên tải, chi phí thực tế và rà soát toàn bộ báo cáo tuần 4 ([`docs/evidence/week4/BaoCaoTuan4.docx`](../evidence/week4/BaoCaoTuan4.docx)) cùng nhật ký khai báo AI tuần 4.

---

### 3.2. Sinh viên 2: Nguyễn Đặng Cao Tường (MSSV: `24110375`) — Tổng: `10.0 giờ`

- **Ngày `26–27/12/2026` — Lập và cập nhật kế hoạch tuần 4 (`1.0 giờ`):**
  - **Commit [`07f5c62`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/07f5c62), [`b3f6012`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/b3f6012) & [`e14a63d`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/e14a63d):** Lập kế hoạch phân chia đầu việc, kịch bản demo, quản trị rủi ro và cập nhật tiến độ đề xuất thay thế CI/CD (`T4.0`) theo phản hồi ngày `26/12` của GVHD.
    - File cụ thể: [`docs/week4-plan.md`](../week4-plan.md).

- **Ngày `26/12/2026` — `[T4.1]` Xây dựng kịch bản Locust và chạy phiên tải 100 người dùng / 10 phút (`3.5 giờ`):**
  - **Commit [`8d85211`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/8d85211):** Xây dựng kịch bản `tests/load/locustfile.py` (tỷ lệ `85:10:5`, pool `30 short_id`, TTL `3600s`, `allow_redirects=False`, phân loại lỗi theo mã HTTP) và danh sách thư viện `tests/load/requirements.txt`.
    - File cụ thể: [`tests/load/locustfile.py`](../../tests/load/locustfile.py), [`tests/load/requirements.txt`](../../tests/load/requirements.txt).
  - **Commit [`ff075ad`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/ff075ad):** Tắt ghi log CloudTrail, chạy thử 1 phút (10 users) rồi chạy chính thức 10 phút với 100 concurrent users (`14:52–15:02 UTC`), thu được `25.185` request (`22.867` thành công, `2.318` lỗi HTTP `500` = `9,2%`), RPS trung bình ~`42`/s, `p50/p95/p99 = 310/790/810 ms`.
    - File cụ thể: [`locust_stats.csv`](../evidence/week4/locust_stats.csv), [`locust_stats_history.csv`](../evidence/week4/locust_stats_history.csv), [`locust_failures.csv`](../evidence/week4/locust_failures.csv), [`locust_exceptions.csv`](../evidence/week4/locust_exceptions.csv), [`locust-report.html`](../evidence/week4/locust-report.html).

- **Ngày `26/12/2026` — `[T4.0b]` Mở phiên Learner Lab và kiểm tra stack, website sau CD (`1.0 giờ`):**
  - **Commit [`5f20d45`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/5f20d45):** Cung cấp phiên Learner Lab cho luồng CD GitHub Actions, kiểm tra trạng thái CloudFormation stack (`UPDATE_COMPLETE`) và kiểm chứng website S3 tạo link rút gọn hoạt động bình thường sau triển khai, đóng phiên Lab sau khi hoàn tất.
    - File cụ thể: [`cloudformation-stack.jpg`](../evidence/week4/cloudformation-stack.jpg), [`website-create-link.jpg`](../evidence/week4/website-create-link.jpg).

- **Ngày `27/12/2026` — `[T4.2]` Phân tích tối ưu chi phí DynamoDB (`3.0 giờ`):**
  - **Commit [`50cfa8d`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/50cfa8d):** Đối chiếu và chụp ảnh bảng giá chính thức AWS DynamoDB tại `us-east-1` (`On-Demand` & `Provisioned`), quy đổi phiên tải (`21.651 WRU`, `1.216 RRU`, `~0,014 USD`), tính điểm hòa vốn (`28,89%`), so sánh 3 kịch bản (Đồ án / Giờ hành chính / 24-7) và đưa ra khuyến nghị giữ On-Demand cho đồ án.
    - File cụ thể: [`docs/load-test-and-cost-analysis.md`](../load-test-and-cost-analysis.md), [`dynamodb-pricing-on-demand.jpg`](../evidence/week4/dynamodb-pricing-on-demand.jpg), [`dynamodb-pricing-provisioned.jpg`](../evidence/week4/dynamodb-pricing-provisioned.jpg).

- **Ngày `27/12/2026` — `[T4.3]` Tổng hợp báo cáo tuần 4, cập nhật worklog và đẩy lên GitHub (`1.5 giờ`):**
  - Tổng hợp, đối chiếu số liệu Locust, CloudWatch và phân tích chi phí DynamoDB trong [`docs/evidence/week4/BaoCaoTuan4.docx`](../evidence/week4/BaoCaoTuan4.docx), cập nhật [`worklog-week4.md`](./worklog-week4.md), [`ai-usage-log-week4.md`](../evidence/week4/ai-usage-log-week4.md) và đẩy lên nhánh `main`.

---

## 4. BẢNG TRA CỨU NHANH COMMIT TUẦN 4

| Ngày | Commit | Thành viên | Mô tả ngắn | File chính |
| :---: | :---: | :--- | :--- | :--- |
| `26/12` | [`07f5c62`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/07f5c62) | Cao Tường | Khởi tạo kế hoạch thực hiện Tuần 4 | [`docs/week4-plan.md`](../week4-plan.md) |
| `26/12` | [`3013d76`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/3013d76) | Thành Tiến | Thêm workflow CI/CD GitHub Actions | [`.github/workflows/pipeline.yml`](../../.github/workflows/pipeline.yml) |
| `26/12` | [`0466a31`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/0466a31) | Thành Tiến | Cập nhật bước kiểm tra phiên AWS (`--query Account`) trong workflow | [`.github/workflows/pipeline.yml`](../../.github/workflows/pipeline.yml) |
| `26/12` | [`2088da9`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/2088da9) | Thành Tiến | Thêm ảnh minh chứng CI/CD tuần 4 | [`docs/evidence/week4/`](../evidence/week4/) |
| `26/12` | [`da2f154`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/da2f154) | Thành Tiến | Bổ sung ảnh minh chứng chạy CD tuần 4 | [`docs/evidence/week4/`](../evidence/week4/) |
| `26/12` | [`046c083`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/046c083) | Thành Tiến | Thêm 12 ảnh giám sát CloudWatch và chi phí Cost Explorer | [`docs/evidence/week4/`](../evidence/week4/) |
| `26/12` | [`8d85211`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/8d85211) | Cao Tường | Thêm script kiểm thử tải Locust | [`tests/load/locustfile.py`](../../tests/load/locustfile.py), [`tests/load/requirements.txt`](../../tests/load/requirements.txt) |
| `26/12` | [`397f40f`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/397f40f) | Thành Tiến | Thêm nhận xét giám sát phiên tải và chi phí tuần 4 | [`docs/monitoring-and-cost-week4.md`](../monitoring-and-cost-week4.md) |
| `26/12` | [`ff075ad`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/ff075ad) | Cao Tường | Thêm dữ liệu CSV/HTML kết quả chạy tải 100 users / 10 phút | [`locust_stats.csv`](../evidence/week4/locust_stats.csv), [`locust-report.html`](../evidence/week4/locust-report.html) |
| `26/12` | [`5f20d45`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/5f20d45) | Cao Tường | Thêm ảnh minh chứng stack `UPDATE_COMPLETE` và website sau CD | [`cloudformation-stack.jpg`](../evidence/week4/cloudformation-stack.jpg), [`website-create-link.jpg`](../evidence/week4/website-create-link.jpg) |
| `26/12` | [`b3f6012`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/b3f6012) | Cao Tường | Cập nhật tiến độ kế hoạch tuần 4 | [`docs/week4-plan.md`](../week4-plan.md) |
| `27/12` | [`50cfa8d`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/50cfa8d) | Cao Tường | Thêm phân tích chi phí DynamoDB và ảnh bảng giá `us-east-1` | [`docs/load-test-and-cost-analysis.md`](../load-test-and-cost-analysis.md) |
| `27/12` | [`e14a63d`](https://github.com/TienNguyen23-12/aws-serverless-url-shortener/commit/e14a63d) | Cao Tường | Cập nhật kế hoạch tuần 4 sau phân tích chi phí | [`docs/week4-plan.md`](../week4-plan.md) |

---

## 5. MINH CHỨNG & QUẢN LÝ TÀI NGUYÊN TUẦN 4

- [x] **CI/CD thay thế bằng GitHub Actions (`T4.0`):** CI xanh khi push lên `main`; CD chạy thành công lần chạy `51961447429` với `9/9` integration test pass, stack `UPDATE_COMPLETE` và website hoạt động bình thường ([`ci-actions.png`](../evidence/week4/ci-actions.png), [`cd-actions.png`](../evidence/week4/cd-actions.png), [`cd-integration-tests.png`](../evidence/week4/cd-integration-tests.png), [`cloudformation-stack.jpg`](../evidence/week4/cloudformation-stack.jpg), [`website-create-link.jpg`](../evidence/week4/website-create-link.jpg)). *Đang chờ GVHD xem xét duyệt đề xuất.*
- [x] **Kiểm thử tải Locust (100 users / 10 phút):** Đủ báo cáo CSV/HTML (`25.185` request, `p50/p95/p99 = 310/790/810 ms`, `2.318` lỗi HTTP `500` = `9,2%`) ([`locust_stats.csv`](../evidence/week4/locust_stats.csv), [`locust-report.html`](../evidence/week4/locust-report.html)).
- [x] **Giám sát CloudWatch trong phiên tải:** CloudTrail đã tắt trước khi tải; chứng minh `2.330` Lambda Throttles khớp `2.330` lỗi `5XXError`, concurrency chạm trần `4/2/2`, DynamoDB không gặp write throttle, alarm `api-5xx` kích hoạt gửi SNS ([`cloudtrail-logging-off.jpg`](../evidence/week4/cloudtrail-logging-off.jpg), [`cloudwatch-load-test-totals.jpg`](../evidence/week4/cloudwatch-load-test-totals.jpg), [`cloudwatch-concurrency-duration.jpg`](../evidence/week4/cloudwatch-concurrency-duration.jpg), [`cloudwatch-alarm-5xx-history-sns.jpg`](../evidence/week4/cloudwatch-alarm-5xx-history-sns.jpg)). *(Chưa có ảnh email hộp thư SNS.)*
- [x] **Phân tích chi phí DynamoDB & Chi phí AWS:** Đủ ảnh bảng giá `us-east-1`, điểm hòa vốn `28,89%`, so sánh 3 kịch bản và ảnh Cost Explorer / Learner Lab Budget (`0,60 / 50 USD`, chụp trước phiên tải) ([`dynamodb-pricing-on-demand.jpg`](../evidence/week4/dynamodb-pricing-on-demand.jpg), [`dynamodb-pricing-provisioned.jpg`](../evidence/week4/dynamodb-pricing-provisioned.jpg), [`cost-explorer-total.jpg`](../evidence/week4/cost-explorer-total.jpg), [`cost-explorer-by-service.jpg`](../evidence/week4/cost-explorer-by-service.jpg), [`learner-lab-budget.jpg`](../evidence/week4/learner-lab-budget.jpg)).
- [x] **Báo cáo tuần 4 & Khai báo AI:** Hoàn thiện [`BaoCaoTuan4.docx`](../evidence/week4/BaoCaoTuan4.docx) và [`ai-usage-log-week4.md`](../evidence/week4/ai-usage-log-week4.md).
- [ ] **Video Demo ($\le 10$ phút) & Resource Cleanup:** Chưa thực hiện vì cần giữ stack trên AWS để quay demo live và chờ phản hồi của GVHD về đề xuất CI/CD trước khi dọn dẹp tài nguyên (`sam delete`, xóa sạch S3 buckets).

---

## 6. CÔNG VIỆC CÒN LẠI ĐỂ HOÀN THIỆN CUỐI KỲ

- **Nộp báo cáo tuần 4 lên website môn học (chậm nhất `28/12/2026`):** Chờ TS. Huỳnh Xuân Phụng duyệt hoặc định hướng lại đề xuất thay thế CI/CD bằng GitHub Actions.
- **Quay & hậu kỳ Video Demo ($\le 10$ phút, dự kiến `29/12/2026`):** Cả hai thành viên cùng trình bày trực tiếp trên AWS; chụp bổ sung Cost Explorer cuối đợt (nhóm theo Tag `Project`, `Owner` và `Usage type`).
- **Dọn dẹp tài nguyên & Đóng gói hồ sơ cuối kỳ (chậm nhất `30/12/2026`):** Tắt CloudTrail, làm rỗng các S3 buckets, chạy `sam delete` và chụp ảnh Console sạch tài nguyên; cập nhật `README.md`, hoàn thiện Báo cáo cuối kỳ (PDF + DOCX) và ôn tập chuẩn bị Authorship Check.
