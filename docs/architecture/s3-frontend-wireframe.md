# Đặc Tả Bố Cục Wireframe Giao Diện S3 Static Website

- **Đề tài:** Serverless URL Shortener Service (Đợt 2 – HK1 2026–2027)
- **Người phụ trách phác thảo:** Nguyễn Đặng Cao Tường – MSSV: `24110375` *(Nhiệm vụ T1.8)*
- **Triển khai mã nguồn (`frontend/`):** Tuần 2 (Tiến xây phần Form tạo link & script sync S3; Tường hoàn thiện phần Tra cứu thống kê & hiển thị trạng thái `410 Gone`).

---

## 1. Mục Tiêu Thiết Kế Giao Diện

1. **Thuần tĩnh (Static HTML/CSS/Vanilla JS):** Không dùng framework nặng, dễ đồng bộ trực tiếp lên **S3 Static Website Hosting** qua lệnh `aws s3 sync` trong CI/CD (CodeBuild).
2. **Đọc cấu hình động từ `config.js`:** URL của API Gateway (`API_BASE_URL`) được script deploy/CodeBuild tự động sinh ra từ CloudFormation Outputs, tránh hardcode thủ công.
3. **Thể hiện trực quan toàn bộ yêu cầu cốt lõi & nâng cao khi Demo:**
   - Chọn linh hoạt thời hạn **TTL** (có sẵn tùy chọn `60 giây – Demo TTL` để quay Video Demo cơ chế `410 Gone` nhanh chóng).
   - Tra cứu thống kê lượt nhấp (`clicks`) theo thời gian thực.
   - Phân biệt rõ ràng bằng màu sắc và thông điệp giữa **`200 Đang hoạt động`**, **`410 Gone (Đã hết hạn TTL)`** và **`404 Không tìm thấy`**.

---

## 2. Sơ Đồ Bố Cục Tổng Thể (Desktop Wireframe)

```text
+----------------------------------------------------------------------------------+
|  [Icon] Serverless URL Shortener             Region: us-east-1 | AWS Serverless  |
|  Dich vu rut gon lien ket kem thong ke luot click & tu dong het han (TTL)        |
+----------------------------------------------------------------------------------+

+----------------------------------------------------------------------------------+
|  1. TAO LIEN KET RUT GON (POST /links)                                           |
|                                                                                  |
|  URL goc (bat buoc, <= 2048 ky tu):                                              |
|  [ https://hcmute.edu.vn/tin-tuc/dien-toan-dam-may                           ]   |
|                                                                                  |
|  Thoi han tu dong het han (TTL):                Custom Alias (tuy chon):         |
|  [ 60 giay (Demo 410 Gone)       v ]            [ vd: dtdm-2026              ]   |
|    (Tuy chon: Khong het han | 60s Demo | 1 gio | 24 gio | 7 ngay | Tuy chinh)    |
|                                                                                  |
|  [  Rut gon lien ket  ]                                                          |
|                                                                                  |
|  +-- Ket qua tao thanh cong (hien thi khi HTTP 201) --------------------------+  |
|  |  Link rut gon: https://<api-id>.execute-api.us-east-1.amazonaws.com/Prod/aB3x9Z
|  |  [ Sao chep ]   [ Mo thu (301) ]   [ Xem thong ke ]                        |  |
|  |  Trang thai: ACTIVE | Het han sau: 00:59 (Dem nguoc TTL)                   |  |
|  +----------------------------------------------------------------------------+  |
+----------------------------------------------------------------------------------+

+----------------------------------------------------------------------------------+
|  2. TRA CUU THONG KE & KIEM TRA TRANG THAI (GET /{short_id}/stats)               |
|                                                                                  |
|  Nhap ma short_id hoac dan link rut gon:                                         |
|  [ aB3x9Z                                                  ]  [ Tra cuu ngay ]   |
|                                                                                  |
|  +-- Bang ket qua thong ke ---------------------------------------------------+  |
|  |  Ma rut gon : aB3x9Z                  Trang thai : [ * ACTIVE ] (Mau xanh) |  |
|  |  URL goc    : https://hcmute.edu.vn/tin-tuc/dien-toan-dam-may              |  |
|  |  Luot click : 42                      Tao luc    : 2026-12-07 08:00:00 UTC |  |
|  |  Het han TTL: 2026-12-07 08:01:00 UTC                                      |  |
|  +----------------------------------------------------------------------------+  |
|                                                                                  |
|  +-- Mau hien thi khi link het han (HTTP 410 Gone) ---------------------------+  |
|  |  [ ! HTTP 410 GONE - LIEN KET DA HET HAN ]  (Nen do nhat, vien do)         |  |
|  |  Lien ket "aB3x9Z" da qua han TTL vao luc 2026-12-07 08:01:00 UTC va da    |  |
|  |  bi he thong vo hieu hoa. Tong luot click truoc khi het han: 42.           |  |
|  +----------------------------------------------------------------------------+  |
+----------------------------------------------------------------------------------+
```

---

## 3. Ma Trận Trạng Thái UI & Xử Lý Phản Hồi API

| Khu vực UI | Mã HTTP từ API | Trạng thái hiển thị | Màu sắc / Huy hiệu | Thông điệp hướng dẫn người dùng |
| :--- | :---: | :--- | :---: | :--- |
| **Tạo link (`POST /links`)** | `201 Created` *(chờ chốt với Tiến: roadmap T3.3 ghi `200`)* | Thành công | Xanh lá (`#2E7D32`) | Hiển thị link rút gọn, nút Copy, nút mở thử `301` và đồng hồ đếm ngược TTL nếu có đặt hạn. |
| **Tạo link (`POST /links`)** | `400 Bad Request` | Dữ liệu đầu vào sai | Cam/Đỏ (`#D32F2F`) | Hiển thị rõ lỗi validate (URL quá 2048 ký tự, sai giao thức `http/https`, private IP/localhost...). |
| **Tạo link (`POST /links`)** | `409 Conflict` | Trùng Custom Alias | Cam (`#E65100`) | Báo mã rút gọn đã tồn tại (hoặc từng hết hạn), gợi ý nhập mã khác hoặc để hệ thống tự sinh. |
| **Tra cứu (`GET /{id}/stats`)** | `200 OK` (`ACTIVE`) | Đang hoạt động | Xanh lá (`#2E7D32`) | Hiển thị đầy đủ URL đích, tổng `clicks`, `created_at` và mốc `ttl_expire`. |
| **Tra cứu / Mở link** | **`410 Gone`** | **Hết hạn TTL** | **Đỏ đậm (`#B71C1C`)** | Hiển thị nổi bật mã **`410 Gone`**, thời điểm hết hạn `expired_at` và tổng click lịch sử (nếu còn). |
| **Tra cứu (`GET /{id}/stats`)** | `404 Not Found` | Không tồn tại | Xám đậm (`#455A64`) | Thông báo mã `short_id` chưa từng được tạo trên hệ thống (phân biệt rõ với `410 Gone`). |
| **Mọi thao tác** | `429 Too Many Requests` hoặc `500` | Đang bị giới hạn tải | Vàng cam (`#F57F17`) | Thông báo hệ thống đang chạm ngưỡng giới hạn (API Gateway throttle trả `429`; Lambda Reserved Concurrency throttle thường hiện ra là `500`, xem `api-redirect-draft.md` mục 3.5). Gợi ý thử lại sau vài giây. |
| **Mọi thao tác** | Lỗi mạng / CORS (`fetch` bị từ chối, không có mã HTTP) | Không kết nối được | Xám (`#455A64`) | Response do chính API Gateway sinh ra (`429`, `500`) thường thiếu header CORS nên trình duyệt chỉ báo lỗi mạng. Hiển thị thông điệp chung "Hệ thống đang quá tải hoặc không kết nối được, thử lại sau" thay vì để trống. |

---

## 4. Phân Công Triển Khai `frontend/` Sang Tuần 2

- **Nguyễn Thành Tiến (`24110352` – T2.3):** Khởi tạo khung `frontend/index.html`, `frontend/style.css`, logic gọi `POST /links` ở Card 1 và script `scripts/deploy_frontend.ps1` tự động đổ `ApiEndpoint` vào `frontend/config.js` rồi đồng bộ lên S3 Bucket.
- **Nguyễn Đặng Cao Tường (`24110375` – T2.6):** Hoàn thiện logic Card 2 trong `frontend/app.js` (tra cứu `GET /{short_id}/stats`, bộ đếm ngược TTL trực tiếp, màn hình cảnh báo **`410 Gone`** vs `404 Not Found`) và kiểm thử thực tế trên S3 Static Website URL.
