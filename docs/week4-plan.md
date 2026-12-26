# KẾ HOẠCH PHÂN CHIA CÔNG VIỆC TUẦN 4 (WEEK 4 EXECUTION PLAN)
## Giai đoạn: Kiểm thử tải Locust (100 users / 10 phút), Phân tích chi phí FinOps, Dọn dẹp tài nguyên, Báo cáo cuối kỳ & Video Demo

- **Đề tài:** Serverless URL Shortener Service (Đợt 2 – HK1 2026–2027)
- **Môn học:** Điện toán đám mây (Cloud Computing) – GVHD: TS. Huỳnh Xuân Phụng
- **Thời gian thực hiện dự kiến:** `24/12/2026` – `30/12/2026` *(khóa sổ nội bộ trước hạn nộp của GVHD tối thiểu 24 giờ)*
- **Thành viên:**
  - **Nguyễn Đặng Cao Tường** (`24110375`) – Trụ cột: **Locust Load Test (100 users / 10m), Phân tích tối ưu chi phí DynamoDB (FinOps) & Các chương kỹ thuật Data/Observability/Load/FinOps**
  - **Nguyễn Thành Tiến** (`24110352`) – Trụ cột: **Giám sát CloudWatch trong phiên tải, Báo cáo chi phí thực tế AWS Billing/Cost Explorer, Biên tập Báo cáo cuối kỳ, Hậu kỳ Demo & Resource Cleanup**
- **Môi trường triển khai:** AWS Learner Lab (`us-east-1`, Account `735566488943`, IAM Role duy nhất: `LabRole`)
- **Quy ước Tagging bắt buộc:** `Project = ServerlessURLShortener`, `Owner = 24110352_24110375`, `Environment = prod`
- **Ngân sách Lambda Reserved Concurrency ($\le 10$):** Giữ nguyên `CreateLink = 2`, `GetStats = 2`, `RedirectLink = 4`, `ArchiveExpiredLink = 1` (**Tổng = 9**)
- **Ngân sách hiện tại đầu Tuần 4:** `Used $0.20 / $50.00` (theo `docs/evidence/week3/week3-cost.png`)
- **Cam kết thời lượng:** $\ge 8.0$ giờ/tuần/thành viên (kế hoạch: **11.0 giờ/người**, tổng 4 tuần $\ge 32$ giờ/người)

---

## 1. MỤC TIÊU TRỌNG TÂM & YÊU CẦU BÀN GIAO CUỐI KỲ

Tuần 4 hoàn thiện **Yêu cầu nâng cao mục 3** (Locust Load Test 100 users / 10 phút + Phân tích tối ưu chi phí DynamoDB), thực hiện và **đề xuất giải pháp thay thế CI/CD bằng GitHub Actions** trong báo cáo tuần 4 (chờ GVHD duyệt), đồng thời đóng gói trọn bộ **Hồ sơ nộp bài cuối kỳ (Final Submission Package)** theo đúng Rubric 100 điểm trong [`Student_Project_Guide_and_Rubric.docx.md`](./Student_Project_Guide_and_Rubric.docx.md):

| Thành viên | Trụ cột Tuần 4 | Đầu việc trọng tâm & Sản phẩm bàn giao |
| :--- | :--- | :--- |
| **Nguyễn Đặng Cao Tường** (`24110375`) | **Load Testing & FinOps** | Script `tests/load/locustfile.py` (`100 users`, `10 phút`, `allow_redirects=False`), dữ liệu CSV/HTML kết quả `p50/p95/p99` & throttling; báo cáo phân tích chi phí `docs/load-test-and-cost-analysis.md` (**On-Demand vs Provisioned**); viết các chương DynamoDB/TTL/`410 Gone`, CloudWatch Alarms/SNS, Locust & FinOps trong Báo cáo cuối kỳ; đồng quay Demo & đối chiếu Cleanup. |
| **Nguyễn Thành Tiến** (`24110352`) | **Monitoring, Billing, Final Report & Cleanup** | Giám sát trực tiếp CloudWatch Dashboard/Metrics/Logs trong suốt 10 phút chạy Locust; trích xuất **AWS Billing / Cost Explorer** toàn đợt theo dịch vụ & Tag; viết các chương Kiến trúc, IaC, Bảo mật/CloudTrail, Giới hạn CI/CD, Tổng chi phí & biên tập hợp nhất **Báo cáo cuối kỳ (15–30 trang)**; dựng/hậu kỳ **Video Demo ($\le 10$ phút)**; cập nhật `README.md` (hướng dẫn deploy & cleanup) và thực hiện **Resource Cleanup** triệt để. |
| **Phối hợp chung (Tiến & Tường)** | **Thay thế CI/CD (T4.0) & Authorship Check** | **T4.0:** Chạy CI/CD bằng GitHub Actions, đề xuất trong báo cáo tuần 4 để TS. Huỳnh Xuân Phụng duyệt; luyện tập hỏi-đáp vấn đáp (Authorship Check — cả 2 thành viên hiểu rõ toàn bộ hệ thống). |

---

## 2. VIỆC CẦN CHỐT NGAY ĐẦU TUẦN 4 (TRƯỚC KHI CHẠY TẢI & QUAY DEMO)

1. **Đề xuất giải pháp thay thế CI/CD (`T4.0`):**
   - Ngày `23/12/2026`, GVHD đồng ý cho nhóm bỏ qua CodeBuild/CodePipeline do giới hạn policy `Pvoclabs2` & trust policy của `LabRole`.
   - Ngày `26/12/2026`, GVHD phản hồi: nhóm **tự tìm giải pháp và đề xuất trong báo cáo tuần 4**. Đạt yêu cầu thì thầy duyệt, chưa đạt thì thầy định hướng. Báo cáo phải được đưa lên website của môn thì thầy mới biết và hướng dẫn bước tiếp.
   - **Phương án của nhóm:** GitHub Actions (`.github/workflows/pipeline.yml`), làm lại các bước của `cicd/buildspec.yaml`. CI chạy tự động khi push (unit test, `sam validate --lint`, `sam build`); CD bấm tay (`sam deploy`, đồng bộ S3, integration test) bằng khóa tạm của Learner Lab lưu trong GitHub Secrets.
   - **Hiện trạng (26/12):** CI và CD đã chạy xanh trên GitHub (commit `c44587c`, lần chạy CD `51961447429`, integration test `9/9`). Ảnh ở `docs/evidence/week4/`. **GVHD chưa duyệt đề xuất.**
   - **Hành động:** đưa báo cáo tuần 4 có đề xuất và minh chứng lên website **chậm nhất `28/12`**, để còn thời gian sửa nếu thầy chưa duyệt.
2. **Kiểm tra trạng thái Stack & Chuẩn bị cho phiên chạy Locust 10 phút:**
   - Khởi động lại phiên AWS Learner Lab mới (đủ 4 giờ) trước khi chạy Locust để tránh hết hạn `aws_session_token` giữa chừng.
   - Đảm bảo `LinksTable` đang ở chế độ `PAY_PER_REQUEST`, `LinksAuditTrail` đang ở trạng thái **dừng ghi log** (`IsLogging: false`) trong lúc chạy Locust 100 users (tránh sinh hàng chục nghìn sự kiện CloudTrail Data Events gây tốn phí ngoài ý muốn).
   - **Bắt buộc `allow_redirects=False`** trong `locustfile.py` để đo chính xác độ trễ của API Gateway + Lambda + DynamoDB và không bắn tải sang trang web đích.
   - Chuẩn bị sẵn một vài link có TTL ngắn trước buổi quay Demo để có cả 2 lớp minh chứng: (a) link bị DynamoDB TTL xóa vật lý + biểu đồ `TimeToLiveDeletedItemCount`, và (b) link tạo trực tiếp với `ttl_seconds = 30` trả ngay **`HTTP 410 Gone`**.
3. **Thứ tự bắt buộc cuối tuần (tránh mất minh chứng):**
   > **Chạy Locust & chụp CloudWatch** $\rightarrow$ **Chạy CD GitHub Actions & nộp báo cáo tuần 4 (`T4.0`)** $\rightarrow$ **Quay Video Demo live trên AWS** $\rightarrow$ **Chụp AWS Billing / Cost Explorer** $\rightarrow$ **Chờ GVHD phản hồi đề xuất `T4.0` (chậm nhất đến sát hạn nộp)** $\rightarrow$ **Thực hiện Resource Cleanup (`sam delete`, xóa sạch S3 Buckets) & chụp ảnh Console trống**.
   *(Tuyệt đối không xóa stack trước khi quay xong Video Demo và chụp đủ ảnh CloudWatch/Billing!)*

---

## 3. BẢNG PHÂN CÔNG CHI TIẾT THEO ĐẦU VIỆC

### 3.1. Nguyễn Đặng Cao Tường (`24110375`) — Tổng dự kiến: `11.0 giờ`

| Mã việc | Nội dung công việc | Giờ | Sản phẩm đầu ra (Deliverables) |
| :--- | :--- | :---: | :--- |
| **T4.0b** | **Phối hợp chạy CD & viết đề xuất thay thế CI/CD:**<br>- Mở phiên Learner Lab, chuyển 3 khóa tạm cho Tiến để thêm vào GitHub Secrets; xong việc thì End Lab.<br>- Kiểm tra stack và website sau khi CD chạy.<br>- Viết mục "Đề xuất giải pháp thay thế CI/CD" trong báo cáo tuần 4 (lý do, cách làm, minh chứng, giới hạn) và đưa báo cáo lên website. | 1.0h | Mục đề xuất trong báo cáo tuần 4, ảnh stack/website sau khi CD chạy |
| **T4.1** | **Xây dựng & chạy Locust Load Test (`100 concurrent users` / `10 phút`):**<br>- Viết `tests/load/locustfile.py` mô phỏng lưu lượng thực tế tỷ lệ **Redirect : Create : Stats $\approx$ 85% : 10% : 5%** (hoặc 9:1 Read/Write), seed sẵn pool `short_id` khi `on_start`, bắt buộc `allow_redirects=False`, phân loại rõ `301`/`201`/`200` là thành công và đếm riêng `429`/`500`/`503` (throttling).<br>- Chạy thử ngắn 1 phút (`10 users`) kiểm tra script sạch lỗi, sau đó chạy chính thức đúng **10 phút với 100 users** (`locust -f tests/load/locustfile.py --headless -u 100 -r 10 -t 10m --host <ApiEndpoint> --csv docs/evidence/week4/locust --html docs/evidence/week4/locust-report.html`).<br>- Trích xuất đầy đủ **`p50`, `p95`, `p99`**, tổng request, Average/Peak RPS, tỷ lệ lỗi và tổng số **throttling**. | 3.5h | `tests/load/locustfile.py`, `docs/evidence/week4/locust_stats.csv`, `locust_stats_history.csv`, `locust-report.html`, ảnh chụp kết quả terminal & biểu đồ Locust |
| **T4.2** | **Phân tích tối ưu hóa chi phí DynamoDB (FinOps):**<br>- Mở lại 2 trang giá chính thức AWS DynamoDB `us-east-1` (On-Demand & Provisioned) để đối chiếu và chụp ảnh bảng giá hiện hành (`$0.625`/1M WRU, `$0.125`/1M RRU, `$0.00065`/WCU-giờ, `$0.00013`/RCU-giờ).<br>- Từ **Average RPS**, **Peak RPS** và `ConsumedWriteCapacityUnits` thực tế đo được trong T4.1 (áp dụng công thức đã dựng ở [`dynamodb-pricing-notes.md`](./architecture/dynamodb-pricing-notes.md)), so sánh định lượng **On-Demand vs Provisioned Throughput (cấp phát tĩnh & có Auto Scaling 70%)** theo **3 kịch bản**: (1) Tải đồ án/đột biến, (2) Tải giờ hành chính 8h/ngày, (3) Tải sản xuất 24/7.<br>- Trình bày rõ **điểm hòa vốn (`~28.89%`)**, phân tích vì sao `GET /{short_id}` tiêu thụ WRU (Atomic Counter) và đề xuất chiến lược chuyển đổi tối ưu. | 3.0h | `docs/load-test-and-cost-analysis.md` + ảnh chụp bảng giá AWS DynamoDB + bảng/biểu đồ so sánh chi phí |
| **T4.3** | **Viết các chương phụ trách trong Báo cáo cuối kỳ:**<br>- Soạn phần: Thiết kế DynamoDB Schema & cơ chế TTL/`410 Gone` (Streams + Tombstone), Hệ thống giám sát CloudWatch Alarms/SNS/EMF/Dashboard & giải trình ngưỡng, Kết quả kiểm thử tải Locust (`p50/p95/p99`, throttling), Phân tích tối ưu chi phí FinOps và các lỗi thực tế/bài học rút ra. | 2.0h | Nội dung hoàn chỉnh các chương phụ trách trong Báo cáo cuối kỳ |
| **T4.8a** | **Đồng quay Video Demo, đối chiếu Cleanup & Worklog Tuần 4:**<br>- Cùng Tiến quay phần Demo trực tiếp trên AWS (phần Redirect `301`, `410 Gone` TTL, CloudWatch Dashboard/Alarms/SNS, giải thích kết quả Locust & FinOps).<br>- Kiểm tra chéo quá trình Cleanup, cập nhật `docs/worklogs/worklog-week4.md`, `docs/ai-usage-log.md` và luyện tập Authorship Check. | 1.5h | Phần trình bày trong Video Demo ($\le 10$ phút) + `docs/worklogs/worklog-week4.md` |

### 3.2. Nguyễn Thành Tiến (`24110352`) — Tổng dự kiến: `11.0 giờ`

| Mã việc | Nội dung công việc | Giờ | Sản phẩm đầu ra (Deliverables) |
| :--- | :--- | :---: | :--- |
| **T4.0a** | **CI/CD bằng GitHub Actions (thay T3.2):**<br>- Đọc và commit `pipeline.yml` (Claude Code viết theo yêu cầu của Tường, ghi vào khai báo AI), push và kiểm tra CI chạy xanh.<br>- Thêm 3 secret AWS, bấm **Run workflow** để chạy CD một lần.<br>- Chụp trang lần chạy CI và CD (log 9 integration test). | 1.0h | `.github/workflows/pipeline.yml`, ảnh CI/CD chạy xanh trong `docs/evidence/week4/` |
| **T4.4** | **Giám sát CloudWatch trực tiếp trong phiên chạy Locust 10 phút:**<br>- Theo dõi real-time (qua màn hình Console Tường share) trên `ObservabilityDashboard`, CloudWatch Metrics & Logs trong suốt 10 phút chạy 100 users.<br>- Thu thập đủ bộ ảnh chụp (hiển thị rõ `Account ID`, `Region: us-east-1`, thời gian): Lambda `ConcurrentExecutions` (chạm trần `Redirect=4`, tổng $\le 9$), Lambda `Throttles`, API Gateway `Count` / `5XXError` / `Latency`, DynamoDB `ConsumedWriteCapacityUnits` / `WriteThrottleEvents` (= 0 ở On-Demand), `TotalLinkClicks` (EMF), Cold Start vs Warm Start trong CloudWatch Logs và trạng thái `ApiGateway5xxAlarm` chuyển `ALARM` + Email SNS. | 2.0h | Bộ ảnh CloudWatch trong phiên tải 100 users / 10 phút lưu tại `docs/evidence/week4/` |
| **T4.5** | **Tổng hợp Báo cáo Chi phí thực tế AWS (Billing / Cost Explorer) & cập nhật `README.md`:**<br>- Truy cập AWS Billing / Cost Explorer (và Learner Lab Budget panel), **thử mở sớm (Ngày 3)**; chỉ Tường vào được lab nên Tường mở và chụp, Tiến tổng hợp; nếu lab không cho mở Cost Explorer thì dùng số ở Budget panel và ghi rõ giới hạn. Trích xuất chi phí thực tế cả 4 tuần theo từng dịch vụ AWS và theo Tag (`Project=ServerlessURLShortener`, `Owner=24110352_24110375`).<br>- Hoàn thiện `README.md` ở thư mục gốc gồm: giới thiệu kiến trúc, cấu trúc thư mục, hướng dẫn từng bước **deploy bằng SAM + sync S3 Frontend**, chạy **Unit / Integration / Load Test**, và quy trình **Resource Cleanup**. | 1.5h | Ảnh chụp AWS Billing/Cost Explorer (`docs/evidence/week4/`) + bảng tổng kết chi phí + `README.md` hoàn chỉnh |
| **T4.6** | **Viết các chương phụ trách & Biên tập hợp nhất Báo cáo cuối kỳ (15–30 trang):**<br>- Soạn phần: Giới thiệu & phạm vi đề tài, Kiến trúc tổng thể & giới hạn Learner Lab, Triển khai IaC tham số hóa (`template.yaml`), Bảo mật Input Validation & CloudTrail Data Events, Giới hạn CI/CD trên Learner Lab và giải pháp GitHub Actions (ghép mục đề xuất của Tường), Tổng hợp chi phí thực tế & Cleanup, Bảng đóng góp nhóm (4 tuần) & Khai báo AI (Appendix B).<br>- Ghép phần của Tường, rà soát định dạng, mục lục, đánh số hình/bảng, đối chiếu 100% ảnh minh chứng và xuất bản **PDF + DOCX**. | 3.5h | File Báo cáo cuối kỳ hoàn chỉnh (`BaoCaoCuoiKy_ServerlessURLShortener.pdf` / `.docx`) |
| **T4.7** | **Kịch bản, quay/hậu kỳ Video Demo ($\le 10$ phút) & Thực hiện Resource Cleanup triệt để:**<br>- Cùng Tường lên kịch bản chia thời lượng hợp lý ($\le 10$ phút, cả 2 thành viên cùng xuất hiện/trình bày), quay & biên tập Video Demo chạy live trên AWS.<br>- Sau khi quay xong Demo, chốt đủ ảnh Billing **và GVHD đã phản hồi đề xuất `T4.0` (hoặc đã sát hạn nộp)**: dừng CloudTrail (nếu đang bật), làm rỗng toàn bộ S3 Buckets (`FrontendBucket`, `AuditLogsBucket`, SAM deployment bucket), chạy `sam delete --stack-name serverless-url-shortener`, kiểm tra lại CloudFormation / Lambda / DynamoDB / API Gateway / S3 đều sạch tài nguyên và chụp ảnh xác nhận Cleanup.<br>- Đóng gói thư mục nộp bài chuẩn **`P<ProjectNo>_24110352_24110375`** và kiểm tra toàn bộ checklist trước hạn 24h. | 3.0h | Video Demo ($\le 10$ phút), ảnh xác nhận Cleanup sạch tài nguyên, gói nộp bài hoàn chỉnh |

> [!NOTE]
> **`T4.0` chưa được duyệt:** GitHub Actions là đề xuất của nhóm. Nếu GVHD chưa chấp nhận và định hướng cách khác, nhóm chia lại việc và giờ giữa Tiến và Tường.

---

## 4. LỊCH TRÌNH PHỐI HỢP THEO NGÀY (NGÀY 1 $\rightarrow$ NGÀY 7)

| Ngày | Nguyễn Đặng Cao Tường (`24110375`) | Nguyễn Thành Tiến (`24110352`) | Điểm đồng bộ (Sync) |
| :---: | :--- | :--- | :--- |
| **Ngày 1**<br>*(24–25/12)* | Thiết kế & viết `tests/load/locustfile.py` (`allow_redirects=False`, seed link, tỷ lệ Redirect/Create/Stats); chạy thử nghiệm ngắn 1 phút (10 users) sửa lỗi script. | Kiểm tra trạng thái stack trên `us-east-1`, đảm bảo CloudTrail đã tắt ghi log và bảng DynamoDB ở `PAY_PER_REQUEST`; chuẩn bị khung mục lục Báo cáo cuối kỳ theo Rubric. | Chốt kịch bản Locust & hỏi yêu cầu thay thế CI/CD với GVHD (`T4.0`, đã có phản hồi ngày 26/12). |
| **Ngày 2**<br>*(26/12)* | Viết `tests/load/locustfile.py`, chạy thử 1 phút rồi chạy chính thức Locust 100 users / 10 phút, mở thử Cost Explorer (**đã xong**). | Commit `pipeline.yml`, thêm secrets, chạy CI và CD (`T4.0a`); giám sát phiên Locust, push ảnh CloudWatch và chi phí (**đã xong**). | CI/CD chạy xanh trên GitHub. **Mốc kỹ thuật 1:** đủ số liệu Locust + ảnh CloudWatch cùng mốc thời gian. |
| **Ngày 3**<br>*(27/12)* | Hoàn thiện `docs/load-test-and-cost-analysis.md` (đối chiếu bảng giá AWS mới nhất, tính 3 kịch bản On-Demand vs Provisioned, vẽ bảng/biểu đồ điểm hòa vốn `~28.89%`). Viết mục đề xuất (`T4.0b`). | Viết nhận xét giám sát (`T4.4`). Cập nhật hoàn chỉnh `README.md` (hướng dẫn deploy, test & cleanup) và sơ đồ kiến trúc bản cuối (nếu có thay đổi). | Chốt số liệu FinOps. |
| **Ngày 4**<br>*(28/12)* | Soạn xong các chương phụ trách trong Báo cáo cuối kỳ (DynamoDB/TTL/`410 Gone`, Alarms/SNS/EMF, Locust & FinOps). | Soạn xong các chương phụ trách trong Báo cáo cuối kỳ (Giới thiệu, Kiến trúc, IaC, Bảo mật/CloudTrail, Giới hạn CI/CD, Bài học); trích xuất báo cáo chi phí AWS Billing / Cost Explorer. | **Đưa báo cáo tuần 4 có đề xuất CI/CD lên website môn**; hoàn tất bản nháp 100% nội dung Báo cáo cuối kỳ. |
| **Ngày 5**<br>*(29/12)* | **Cùng Tiến quay Video Demo ($\le 10$ phút)** chạy live trên AWS (chuẩn bị sẵn link TTL hết hạn từ trước + tạo link TTL 30s demo `410 Gone` trực tiếp). | **Cùng Tường quay Video Demo**, biên tập hậu kỳ và kiểm tra video đạt yêu cầu; **chưa xóa stack** (chờ GVHD phản hồi `T4.0`). | **Mốc kỹ thuật 2:** Có Video Demo hoàn chỉnh. |
| **Ngày 6**<br>*(30/12)* | Review chéo toàn bộ Báo cáo cuối kỳ, kiểm tra toàn bộ ảnh minh chứng đủ `Account ID`/`Region`/thời gian; hoàn thiện `worklog-week4.md` & `ai-usage-log.md`. | Khi GVHD đã phản hồi `T4.0` (hoặc sát hạn nộp): **Resource Cleanup triệt để** (`aws s3 rm`, `sam delete`, chạy trên máy/lab của Tường) và chụp ảnh xác nhận. Biên tập hoàn chỉnh Báo cáo cuối kỳ (PDF + DOCX), gắn ảnh Cleanup cuối cùng, đóng gói thư mục chuẩn **`P<ProjectNo>_24110352_24110375`** và đối chiếu Pre-Submission Checklist. | **Khóa sổ & Nộp bài trước hạn 24 giờ.** |
| **Ngày 7**<br>*(Sau nộp)* | Đọc lại toàn bộ code, `template.yaml`, số liệu Locust/FinOps & phần việc của Tiến để chuẩn bị **Authorship Check**. | Đọc lại toàn bộ code, `template.yaml`, CloudWatch/FinOps & phần việc của Tường để chuẩn bị **Authorship Check**. | **Họp 45p:** Hỏi-đáp thử 5 câu ngẫu nhiên mỗi người theo đúng format mục 6 Rubric. |

---

## 5. KỊCH BẢN VIDEO DEMO ĐỀ XUẤT ($\le 10$ PHÚT — CẢ 2 THÀNH VIÊN CÙNG TRÌNH BÀY)

| Thời lượng | Người nói | Nội dung trình bày trực tiếp (Live trên AWS `us-east-1`) |
| :---: | :---: | :--- |
| `0:00 – 1:00` | Tiến | Giới thiệu đề tài, mục tiêu, sơ đồ kiến trúc tổng thể và các giới hạn AWS Learner Lab (`LabRole`, tổng Lambda Concurrency $= 9 \le 10$, Tagging). |
| `1:00 – 2:30` | Tiến | Demo **IaC tham số hóa** (`template.yaml`), giao diện S3 Frontend: tạo link rút gọn hợp lệ (`201`) và kiểm chứng **Input Validation** (chặn URL sai định dạng / private IP / >2048 ký tự $\rightarrow$ `400`). |
| `2:30 – 4:30` | Tường | Demo luồng **Redirect (`301`)** & tăng `clicks` trên trang thống kê (`GET /{short_id}/stats`) và DynamoDB Console; demo cơ chế **TTL & `410 Gone`** (tạo link TTL 30s + cho thấy bản ghi Tombstone `EXPIRED` do DynamoDB Streams tạo ra). |
| `4:30 – 6:00` | Tiến | Demo **CloudTrail Data Events** (truy vết bản ghi `PutItem`/`UpdateItem` trên S3 Audit Bucket) và **Automated API Integration Tests** (`pytest tests/integration` chạy xanh `9/9`), giải thích ngắn gọn giới hạn CodeBuild trên Learner Lab và cho xem lần chạy **GitHub Actions** thay thế. |
| `6:00 – 7:30` | Tường | Demo **CloudWatch Dashboard**, Custom Metric EMF (`TotalLinkClicks`), bộ **4 CloudWatch Alarms** & Email cảnh báo **SNS**. |
| `7:30 – 9:00` | Tường | Trình bày kết quả **Locust Load Test (100 users / 10 phút)**: `p50`/`p95`/`p99`, hiện tượng throttling do trần `Redirect=4` và kết luận **Phân tích chi phí DynamoDB (On-Demand vs Provisioned, điểm hòa vốn ~29%)**. |
| `9:00 – 9:45` | Tiến | Trình bày tổng chi phí thực tế AWS Billing (theo Tag), quy trình **Resource Cleanup** và tổng kết dự án. |

---

## 6. RỦI RO ĐẶC THÙ TUẦN 4 & CÁCH PHÒNG NGỪA

| Rủi ro Tuần 4 | Mức độ | Biện pháp xử lý chủ động |
| :--- | :---: | :--- |
| **1. Locust tạo quá nhiều link rác hoặc bắn sang website đích** | Cao | Seed cố định 20–30 `short_id` trong `on_start` rồi chủ yếu gọi `GET /{short_id}` với **`allow_redirects=False`**; link tạo mới trong phiên tải đặt `ttl_seconds = 3600` để DynamoDB tự dọn sau đó. |
| **2. Quên tắt CloudTrail trước khi chạy Locust 100 users** | Cao | Kiểm tra `aws cloudtrail get-trail-status --name serverless-url-shortener-audit` xác nhận `"IsLogging": false` trước khi bấm chạy Locust để không phát sinh phí ghi hàng chục nghìn Data Events. |
| **3. Xóa stack trước khi quay xong Video Demo hoặc trước khi chụp ảnh Billing** | Cao | Tuân thủ chặt thứ tự: Locust $\rightarrow$ Demo live $\rightarrow$ Chụp Billing $\rightarrow$ Cleanup. Không chạy `sam delete` cho đến khi cả 2 thành viên đã duyệt xong file Video Demo cuối cùng và GVHD đã phản hồi `T4.0`. Nếu sát hạn mà chưa có phản hồi thì vẫn cleanup; khi cần có thể deploy lại (địa chỉ API đổi, dữ liệu cũ mất). |
| **4. Mạng nội bộ / máy cá nhân nghẽn khi chạy 100 users Locust** | Trung bình | Chạy Locust ở chế độ `--headless` (tắt Web UI) trên máy có mạng ổn định; chạy thử 1 phút kiểm tra CPU/RAM trước khi chạy chính thức 10 phút. |
| **5. Video Demo vượt quá 10 phút hoặc thiếu phần nói của một thành viên** | Trung bình | Bám sát kịch bản mục 5 (mục tiêu `9:00 – 9:45`), phân chia thời lượng ~50/50 giữa Tiến và Tường, cắt bỏ các đoạn chờ load thừa. |
| **6. Chạy CD sai thời điểm (đang tải Locust, đang quay demo hoặc sau khi cleanup)** | Cao | Không bấm **Run workflow** trong lúc chạy Locust/quay demo; **sau `sam delete` tuyệt đối không chạy CD** vì sẽ tạo lại stack. Nếu CD chạy trước Locust thì kiểm tra lại `IsLogging: false`. |
| **7. CD lỗi do khóa Learner Lab hết hạn hoặc bị lộ khóa** | Trung bình | Cập nhật 3 secret ngay trước khi chạy; chỉ dán khóa vào GitHub Secrets, xóa tin nhắn chứa khóa và End Lab khi xong. |

---

## 7. CHECKLIST NGHIỆM THU TUẦN 4 & HỒ SƠ NỘP BÀI CUỐI KỲ

### 7.1. Minh chứng kỹ thuật Tuần 4 (`docs/evidence/week4/`)
- [ ] File kết quả Locust: `tests/load/locustfile.py`, `locust_stats.csv`, `locust_stats_history.csv`, `locust-report.html` (đủ **100 concurrent users trong 10 phút**, rõ `p50`, `p95`, `p99`, throttling).
- [ ] Bộ ảnh CloudWatch trong lúc chạy tải 10 phút (Dashboard, Lambda Concurrency/Throttles, API GW 5XX/Latency, DynamoDB Capacity/Throttles, EMF `TotalLinkClicks`, Alarm/SNS).
- [ ] Tài liệu `docs/load-test-and-cost-analysis.md` + ảnh chụp bảng giá AWS DynamoDB `us-east-1` hiện hành.
- [ ] CI/CD thay thế (`T4.0`): `.github/workflows/pipeline.yml`, ảnh lần chạy CI và CD trên GitHub Actions.
- [ ] Báo cáo tuần 4 có mục đề xuất thay thế CI/CD đã được đưa lên website môn.
- [ ] Ảnh chụp **AWS Billing / Cost Explorer** theo dịch vụ & Tag (`Project`, `Owner`) + Learner Lab Budget cuối đợt (nếu lab chặn Cost Explorer: ảnh thông báo bị chặn + Budget panel).
- [ ] Ảnh chụp xác nhận **Resource Cleanup** sạch tài nguyên (CloudFormation không còn stack, S3 Buckets đã xóa, Lambda/DynamoDB/API GW trống).

### 7.2. Hồ sơ nộp bài cuối kỳ (`P<ProjectNo>_24110352_24110375`)
- [ ] **1. Báo cáo cuối kỳ (PDF & DOCX):** 15–30 trang, đủ 9 mục theo cấu trúc Rubric, viết bằng văn phong tự nhiên của nhóm, khớp 100% ảnh minh chứng.
- [ ] **2. Sơ đồ kiến trúc bản cuối (`.drawio` + `.png`):** khớp hoàn toàn với những gì triển khai thực tế trên AWS.
- [ ] **3. Mã nguồn & IaC trên GitHub:** có `README.md` hướng dẫn đầy đủ deploy & cleanup, không lộ AWS credentials/secrets, lịch sử commit tự nhiên từ cả 2 thành viên.
- [ ] **4. Thư mục `evidence/` (Tuần 1 $\rightarrow$ Tuần 4):** mọi ảnh AWS Console/CLI rõ `Account ID` (`735566488943`), `Region` (`us-east-1`) và ngày/giờ, không cắt xén/chỉnh sửa.
- [ ] **5. Video Demo ($\le 10$ phút):** chạy live trên AWS, cả 2 thành viên cùng trình bày rõ các tính năng chính, giám sát và kết quả tải/chi phí.
- [ ] **6. Worklog đủ 4 tuần (`worklog-week1.md` $\rightarrow$ `worklog-week4.md`):** mỗi sinh viên $\ge 8.0$ giờ/tuần ($\ge 32$ giờ/4 tuần).
- [ ] **7. Khai báo sử dụng AI (Appendix B):** đầy đủ, minh bạch cho cả 4 tuần; cả 2 thành viên giải thích được mọi phần có hỗ trợ của AI.
- [ ] **8. Báo cáo chi phí & Minh chứng Cleanup:** kèm bảng đóng góp thành viên cuối kỳ.
