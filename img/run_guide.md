# Hướng dẫn chạy LexGuard AI (Backend + Mobile)

## 1. Bật Docker (DB + Redis + Neo4j)
```bash
cd C:\Users\hana\.cache\C1SE.42_lexguard-ai
docker compose up -d
```

## 2. Chạy Backend (FastAPI)

**Chạy cho máy thật (điện thoại):** phải bind `0.0.0.0`, không dùng `--reload` mặc định 127.0.0.1.
```bash
cd backend
./venv/Scripts/uvicorn app.main:app --host 0.0.0.0 --port 8000
```

**Chỉ test trên emulator/máy tính:**
```bash
./venv/Scripts/uvicorn app.main:app --reload
```

Kiểm tra backend chạy:
```bash
curl http://localhost:8000/health
curl http://192.168.1.49:8000/health   # qua LAN
```

## 3. Chạy Mobile (Flutter)

**Trước khi chạy trên máy thật:** sửa **duy nhất 1 chỗ** — `mobile/.env` → dòng `API_BASE_URL=http://192.168.1.49:8000/api` (đã bỏ 2 hằng hardcode trong code; giờ đọc qua `flutter_dotenv`).

Nếu IP đổi (router cấp lại), kiểm tra bằng `ipconfig | findstr IPv4` rồi cập nhật dòng đó. Emulator dùng `10.0.2.2`.

```bash
cd mobile
flutter devices                 # xem danh sách thiết bị
flutter run -d R83L504XA3Z      # điện thoại Samsung
flutter run                     # chọn thiết bị tương tác
```

Hot reload trong khi app chạy: bấm **r**. Hot restart: **R**. Thoát: **q**.

## 4. Lỗi build Android (JDK 26 quá mới)

Máy cài JDK 26 → Gradle build fail (`JdkImageTransform` / `jlink`). Fix: dùng JDK 17 tải sẵn ở `~/.cache/jdks/jdk-17.0.21+9`:

```bash
export JAVA_HOME="C:\Users\hana\.cache\jdks\jdk-17.0.21+9"
export PATH="$JAVA_HOME/bin:$PATH"
cd mobile && flutter run -d R83L504XA3Z
```

(PowerShell: `$env:JAVA_HOME="C:\Users\hana\.cache\jdks\jdk-17.0.21+9"` rồi chạy flutter.)

## 5. Chạy test backend
```bash
cd backend
./venv/Scripts/pytest tests/test_business_flows.py -v   # 6 tests, cần Docker bật
```

## Thứ tự khởi động
1. `docker compose up -d` (đợi db healthy ~10s)
2. Backend: uvicorn `--host 0.0.0.0`
3. Mobile: flutter run
