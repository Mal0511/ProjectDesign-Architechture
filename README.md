# AI-Powered Smart Crowd Monitoring and Emergency Alert System

Du an giam sat dam dong thong minh bang Django, YOLOv8, OpenCV va MySQL. He thong ho tro dang nhap theo vai tro, quan ly camera, nhan dien nguoi tu anh/video/realtime, dashboard thong ke, log phat hien, canh bao email va xuat bao cao CSV.

## 1. Cong nghe su dung

- Python 3.10+ khuyen nghi 3.10 den 3.12
- Django 4.2
- MySQL qua `mysqlclient`
- YOLOv8 `ultralytics`
- OpenCV
- Bootstrap 5
- Chart.js

Luu y: Neu dung Windows, nen dung Python 3.10/3.11/3.12. Python 3.13 co the khong phu hop voi mot so dependency duoc pin trong `requirements.txt`.

## 2. Cau truc thu muc

```text
ProjectDesign-Architechture/
|-- README.md
`-- crowd_monitor/
    |-- manage.py
    |-- requirements.txt
    |-- .env.example
    |-- crowd_monitor/
    |-- apps/
    |-- templates/
    |-- static/
    `-- media/uploads/
```

Tat ca lenh Django ben duoi chay trong thu muc:

```powershell
cd crowd_monitor
```

## 3. Chuan bi moi truong

Clone repo:

```powershell
git clone https://github.com/Mal0511/ProjectDesign-Architechture.git
cd ProjectDesign-Architechture\crowd_monitor
```

Tao virtual environment:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\activate
```

Neu may khong co Python 3.12, dung Python 3.10 hoac 3.11:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\activate
```

Cai thu vien:

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 4. Cau hinh MySQL

Tao database trong MySQL:

```sql
CREATE DATABASE crowd_monitor CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

Co the tao user rieng cho project:

```sql
CREATE USER 'crowd_user'@'localhost' IDENTIFIED BY 'Crowd@1234Local';
GRANT ALL PRIVILEGES ON crowd_monitor.* TO 'crowd_user'@'localhost';
FLUSH PRIVILEGES;
```

Copy file cau hinh:

```powershell
copy .env.example .env
```

Sua `.env` theo MySQL tren may:

```env
SECRET_KEY=dev-secret-key-change-me
DEBUG=True
DB_NAME=crowd_monitor
DB_USER=crowd_user
DB_PASSWORD=Crowd@1234Local
DB_HOST=localhost
DB_PORT=3306
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=your@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
YOLO_MODEL_PATH=yolov8n.pt
YOLO_CONFIDENCE=0.5
```

Neu ban dung MySQL khac cong mac dinh, doi `DB_PORT` cho dung.

## 5. Chay database migration va tao du lieu mau

```powershell
python manage.py migrate
python manage.py seed_data
```

Lenh `seed_data` se tao:

- Tai khoan admin mac dinh
- Cau hinh alert mac dinh
- 2 camera mau

Tai khoan dang nhap:

```text
Username: admin
Password: Admin@1234
```

## 6. Chay server

```powershell
python manage.py runserver
```

Mo trinh duyet:

```text
http://127.0.0.1:8000/accounts/login/
```

Sau khi dang nhap, he thong chuyen ve:

```text
http://127.0.0.1:8000/dashboard/
```

## 7. Cac trang chinh

- `/accounts/login/` dang nhap
- `/dashboard/` dashboard thong ke
- `/detection/image/` phat hien tu anh
- `/detection/video/` phat hien tu video
- `/detection/realtime/` phat hien realtime tu webcam/RTSP
- `/detection/logs/` lich su phat hien
- `/reports/` bao cao va export CSV
- `/cameras/` quan ly camera, chi admin
- `/alerts/config/` cau hinh canh bao, chi admin
- `/accounts/users/` quan ly user/role, chi admin

## 8. Phan quyen

He thong co 3 role:

| Role | Quyen |
|---|---|
| ADMIN | Toan quyen: users, cameras, detection, dashboard, reports, alert config |
| OPERATOR | Chay detection, xem dashboard/logs/reports |
| VIEWER | Chi xem dashboard, logs va reports |

## 9. Ghi chu ve YOLOv8

Mac dinh project dung model:

```text
yolov8n.pt
```

Lan dau chay detection, `ultralytics` co the tu tai model neu may co internet. Neu muon dung model local, tai file `.pt` ve va cap nhat:

```env
YOLO_MODEL_PATH=duong_dan_den_model.pt
```

He thong chi detect class `person`, khong co face recognition, khong tracking danh tinh.

## 10. Cau hinh email alert

Neu dung Gmail, can tao App Password, khong dung password dang nhap Gmail thong thuong.

Trong `.env`:

```env
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=your@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
```

Sau do vao:

```text
/alerts/config/
```

de cau hinh email nhan canh bao va nguong LOW/MEDIUM/HIGH.

## 11. Loi thuong gap

### Loi MySQL access denied

Kiem tra lai `.env`:

```env
DB_USER=
DB_PASSWORD=
DB_HOST=
DB_PORT=
```

Thu dang nhap bang MySQL client:

```powershell
mysql -u crowd_user -p -h localhost -P 3306
```

### Loi chua tao database

Tao database:

```sql
CREATE DATABASE crowd_monitor CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### Loi khong co `mysqlclient`

Hay dam bao dang dung Python trong `.venv`, sau do cai lai:

```powershell
.\.venv\Scripts\activate
pip install -r requirements.txt
```

### Port 8000 da duoc su dung

Chay port khac:

```powershell
python manage.py runserver 127.0.0.1:8001
```

### Webcam khong mo duoc

- Kiem tra camera khong bi app khac chiem.
- Thu source URL la `0` cho webcam mac dinh.
- Vao `/cameras/` va bam test camera.

## 12. Lenh nhanh de chay lai tu dau

```powershell
cd ProjectDesign-Architechture\crowd_monitor
.\.venv\Scripts\activate
python manage.py migrate
python manage.py seed_data
python manage.py runserver
```

Mo:

```text
http://127.0.0.1:8000/accounts/login/
```

Dang nhap:

```text
admin / Admin@1234
```
