# AI-Powered Smart Crowd Monitoring and Emergency Alert System

Dự án giám sát đám đông thông minh bằng Django, YOLOv8, OpenCV và MySQL. Hệ thống hỗ trợ đăng nhập theo vai trò, quản lý camera, nhận diện người từ ảnh/video/realtime, dashboard thống kê, log phát hiện, cảnh báo email và xuất báo cáo CSV.

## 1. Công nghệ sử dụng
- Python 3.12 (Khuyên dùng)
- Django 4.2
- MySQL qua `mysqlclient`
- YOLOv8 `ultralytics`
- OpenCV
- Bootstrap 5 & Chart.js
- **Docker & Docker Compose (Hỗ trợ triển khai nhanh)**

---

## 2. Chuẩn bị mã nguồn
Clone repo về máy:
```powershell
git clone https://github.com/Mal0511/ProjectDesign-Architechture.git
cd ProjectDesign-Architechture\crowd_monitor
```

Tạo file cấu hình môi trường `.env` từ file mẫu:
```powershell
copy .env.example .env
```
Mở file `.env` và điền cấu hình (Ví dụ: Email gửi cảnh báo).

---

## 3. CÁCH 1: Chạy bằng Docker (🌟 Khuyên dùng - Nhanh nhất)
Đóng gói Docker giúp bạn bỏ qua các bước cài đặt Python, MySQL và các thư viện phức tạp. Hệ thống sẽ tự động cấu hình Database, chạy Migration và tạo dữ liệu mẫu.

### Yêu cầu:
- Đã cài đặt **Docker Desktop** trên máy.

### Các bước chạy:
1. Mở Terminal / PowerShell tại thư mục `crowd_monitor`.
2. Khởi chạy hệ thống bằng 1 lệnh duy nhất:
   ```powershell
   docker compose up -d --build
   ```
3. Đợi khoảng 1-2 phút cho lần chạy đầu tiên. Kiểm tra trạng thái hệ thống:
   ```powershell
   docker compose ps
   ```
   *(Đảm bảo cả 3 container: `web`, `db`, `nginx` đều đang có trạng thái Up)*
4. Mở trình duyệt và truy cập: **http://localhost**
   *(Lưu ý: Chạy bằng Docker thì không cần thêm port `:8000`)*

### Lệnh Docker hữu ích:
- Xem log để biết tình trạng hệ thống: `docker compose logs -f web`
- Dừng hệ thống: `docker compose down`
- Dừng và Xóa toàn bộ dữ liệu (Reset hệ thống): `docker compose down -v`

---

## 4. CÁCH 2: Chạy trực tiếp (Local - Dành cho phát triển)
Nếu bạn muốn lập trình và sửa code trực tiếp trên máy, hãy dùng cách này.

### Chuẩn bị môi trường:
1. Tạo virtual environment (yêu cầu Python 3.10 - 3.12):
   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\activate
   ```
2. Cài đặt thư viện:
   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

### Cấu hình MySQL Local:
1. Bạn phải tự tạo Database trên máy của bạn:
   ```sql
   CREATE DATABASE crowd_monitor CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```
2. Mở file `.env` vừa copy ở Bước 2, sửa lại thông tin Database cho khớp với máy của bạn. Chú ý: **Đổi `DB_HOST=db` thành `DB_HOST=localhost`**.

### Khởi chạy hệ thống:
1. Chạy migration và tạo dữ liệu mẫu (chỉ làm 1 lần):
   ```powershell
   python manage.py migrate
   python manage.py seed_data
   ```
2. Khởi chạy server:
   ```powershell
   python manage.py runserver
   ```
3. Mở trình duyệt và truy cập: **http://127.0.0.1:8000**

---

## 5. Tài khoản Đăng nhập Mẫu
Sau khi hệ thống (Docker hoặc Local) chạy lệnh `seed_data` thành công, bạn có thể đăng nhập bằng:
- **Username:** `admin`
- **Password:** `Admin@1234`

(Hệ thống có 3 Role: ADMIN, OPERATOR, VIEWER. Admin có toàn quyền).

---

## 6. Hướng dẫn sử dụng Camera (Realtime Detection)
- **Nếu chạy Docker:** Docker KHÔNG thể truy cập trực tiếp vào Webcam USB (nguồn `0`) của máy tính.
- **Cách Test Realtime:** 
  1. Tải app **IP Webcam** trên điện thoại (đảm bảo điện thoại chung Wifi với máy tính).
  2. Bật app, lấy đường link (Ví dụ: `http://192.168.1.5:8080/video`).
  3. Vào web > phần quản lý **Cameras** > Chỉnh sửa Camera.
  4. Đổi **Source Type** thành **File**, và dán đường link trên vào ô **Source URL**. 
  5. Bấm Lưu và sang trang Realtime để sử dụng.

---

## 7. Cấu hình Email Alert (Cảnh báo đám đông)
Để hệ thống tự động gửi email khi mật độ đám đông ở mức HIGH, bạn cần cấu hình SMTP trong `.env` bằng App Password của Gmail.
1. Tạo Mật khẩu ứng dụng (App Password) trong cài đặt bảo mật của Google.
2. Sửa file `.env`:
   ```env
   EMAIL_HOST=smtp.gmail.com
   EMAIL_PORT=587
   EMAIL_HOST_USER=email_cua_ban@gmail.com
   EMAIL_HOST_PASSWORD=mat_khau_ung_dung_16_ki_tu
   ```
3. Nếu dùng Docker, hãy khởi động lại container: `docker compose up -d`
4. Vào web mục **`/alerts/config/`** để điền Email người nhận cảnh báo.

---

## 8. Lỗi thường gặp
### Lỗi khi chạy Docker:
- **Port 80 hoặc 3306 đã bị chiếm dụng:** Tắt các ứng dụng web server cục bộ (như XAMPP, WAMP) hoặc Skype đi.
- **Mở Realtime camera bị xoay tròn không lên hình:** Kiểm tra lại Camera URL xem đã nhập đúng IP của điện thoại hay chưa, hoặc điện thoại có đang chung Wifi với máy tính không.

### Lỗi khi chạy Local:
- **Lỗi MySQL access denied:** Kiểm tra lại thông tin `DB_USER` và `DB_PASSWORD` trong file `.env`.
- **Lỗi không cài được `mysqlclient`:** Đảm bảo bạn đang cài trong `.venv` và đã cài Build Tools cho C++ trên Windows.
