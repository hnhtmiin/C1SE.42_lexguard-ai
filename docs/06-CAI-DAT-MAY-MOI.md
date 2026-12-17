# 06 — CÀI ĐẶT MÁY MỚI & TRIỂN KHAI (Windows & Linux)

> Dành cho người **vừa `git clone` lần đầu** trên máy mới. Mỗi bước đều có **✅ Thành công khi** — thấy đúng kết quả rồi mới đi tiếp.
>
> **Phần 1 → 5 là cài đặt** (chạy trên máy mình). **Phần 6 là triển khai** (đưa backend + web admin + app ra cho người khác dùng). Nếu bạn chỉ cần code chạy trên máy mình thì dừng ở Phần 5.
>
> File này là bản **copy-paste, cập nhật theo repo hiện tại** (dùng `uv`, có nhánh OCR GPU). Muốn hiểu *vì sao* từng bước làm vậy thì đọc `01-CAI-DAT-MOI-TRUONG.md` — file đó giải thích khái niệm kỹ, nhưng phần backend đã cũ (còn hướng dẫn `python -m venv` + `pip install -r requirements.txt`).

**Máy mới cần cài gì:**

| Phần mềm | Admin Dev | Backend / AI Dev | Mobile Dev |
|---|:---:|:---:|:---:|
| Git | ✔ | ✔ | ✔ |
| Docker (Desktop trên Windows) | ✔ | ✔ | ✔ |
| uv | — | ✔ | — |
| Node.js 18+ | ✔ | — | — |
| Flutter + Android Studio | — | — | ✔ |

Bạn **không cần tự cài Python** — `uv` tự tải đúng bản 3.12 về dùng. Ba vai trò độc lập: Admin không cần uv, Mobile không cần Node.

---

# PHẦN 1 — CHUNG (mọi vai trò)

## 1.1 Git

- Windows: https://git-scm.com/download/win (cài xong dùng **PowerShell**; muốn dùng lệnh kiểu Linux thì mở **Git Bash**).
- Linux: `sudo pacman -S git` (Arch/CachyOS) hoặc `sudo apt install git` (Ubuntu/Debian).

```bash
git --version
```
✅ Hiện `git version 2.x`.

## 1.2 Docker

- **Windows:** tải **Docker Desktop** tại https://www.docker.com/products/docker-desktop rồi **mở ứng dụng lên** (phải đang chạy thì lệnh `docker` mới hoạt động). Nếu báo *"Virtualization support not detected"* → làm đúng mục **1.2 của `docs/01`** (bật ảo hoá trong BIOS + WSL2).
- **Linux:**
  ```bash
  sudo pacman -S docker docker-compose        # Ubuntu/Debian: sudo apt install docker.io docker-compose-v2
  sudo systemctl enable --now docker
  sudo usermod -aG docker $USER               # xong thì đăng xuất/đăng nhập lại
  ```

```bash
docker --version
docker compose version
```
✅ Hiện `Docker version 24.x` trở lên và `Docker Compose version v2.x`.

> ⚠️ Mỗi người chạy database **riêng trên máy mình**. Không dùng chung, không trỏ vào máy đồng đội.

## 1.3 Lấy mã nguồn

```bash
git clone <đường-dẫn-repo-của-nhóm>
cd C1SE.42_lexguard-ai
```
✅ `ls` (Linux) hoặc `dir` (Windows) thấy `backend`, `mobile`, `admin`, `data`, `docs`.

## 1.4 Bật database + Neo4j + Redis

Ở thư mục gốc:

```bash
docker compose up -d
docker compose ps
```
✅ Thấy **3 dịch vụ** `db`, `neo4j`, `redis` ở trạng thái `Up`. Neo4j cần ~30 giây mới sẵn sàng.

Kiểm tra Neo4j: mở http://localhost:7474 → `bolt://localhost:7687` / `neo4j` / `lexguard123`.

> Docker Compose ở repo này **không đọc file `.env`** (không có biến `${...}` nào), nên không cần tạo `.env` ở thư mục gốc.

---

# PHẦN 2 — BACKEND + AI (Backend Dev / AI Dev)

## 2.1 Cài uv

- **Windows (PowerShell):**
  ```powershell
  powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
  ```
  (hoặc `winget install --id=astral-sh.uv -e`)
- **Linux:**
  ```bash
  curl -LsSf https://astral.sh/uv/install.sh | sh
  ```
  (Arch cũng có: `sudo pacman -S uv`)

Mở lại terminal rồi kiểm tra:
```bash
uv --version
```
✅ Hiện `uv 0.13.x` trở lên.

## 2.2 Cài thư viện — chọn ĐÚNG một trong ba

```bash
cd backend
```

**Máy KHÔNG có card NVIDIA** (đa số máy):
```bash
uv sync --extra cpu
```

**Máy Linux CÓ card NVIDIA** (máy backend GPU của nhóm):
```bash
uv sync --extra gpu
```

**Máy Windows CÓ card NVIDIA**:
```bash
uv sync --extra gpu-win
```

> 💡 Ba lựa chọn khác nhau ở chỗ dùng GPU hay không, **không khác kết quả phân tích**. `gpu-win` cho Windows dùng `torch` CUDA (embedding + OCR chạy trên card) nhưng FAISS bằng `faiss-cpu`, vì `faiss-gpu-cuvs` **chỉ phát hành wheel cho Linux** (đã kiểm chứng: `uv pip compile --python-platform windows` báo *"faiss-gpu-cuvs was not found in the package registry"*). Code chỉ dùng `faiss.IndexFlatIP` — tìm chính xác trên CPU — nên kết quả giống hệt bản `gpu`.
>
> ❌ **Windows đừng dùng `--extra gpu`** — sẽ lỗi không có wheel.
> ❌ Các extra **không cài chung với nhau** — `pyproject.toml` đã chặn bằng `[tool.uv] conflicts`.
> ✅ `uv` tự tải Python 3.12 về máy, không cần cài Python thủ công.

✅ **Thành công khi:** chạy xong không có dòng `error`, và có thư mục `backend/.venv`.

```bash
uv pip check
```
✅ `All installed packages are compatible`.

## 2.3 Tạo file cấu hình

```powershell
# Windows (PowerShell), đang ở backend/
Copy-Item ..\.env.example .env
```
```bash
# Linux, đang ở backend/
cp ../.env.example .env
```

Mở `backend/.env` và điền:

| Biến | Điền gì |
|---|---|
| `JWT_SECRET` | để trống, sinh ở bước dưới rồi dán vào |
| `LLM_API_KEY`, `LLM_MODEL` | **nhóm trưởng cấp** — hỏi trong nhóm chat, đừng tự đăng ký |
| `SMTP_USERNAME`, `SMTP_PASSWORD` | không bắt buộc để chạy máy; chỉ cần khi test quên mật khẩu |
| các biến `DATABASE_URL`, `NEO4J_*`, `REDIS_URL`, `GOOGLE_CLIENT_ID` | **giữ nguyên** — đã khớp `docker-compose.yml` |

Sinh `JWT_SECRET`:
```powershell
# Windows
.venv\Scripts\python -c "import secrets; print(secrets.token_urlsafe(32))"
```
```bash
# Linux
.venv/bin/python -c "import secrets; print(secrets.token_urlsafe(32))"
```

> ⚠️ File `.env` **không bao giờ** được commit. Giải thích từng biến: `docs/04-GIAI-THICH-ENV.md`.

## 2.4 Tạo bảng trong database

Database Docker vừa bật đang **trống rỗng**. Repo này đã có sẵn file migration trong `backend/alembic/versions/`, nên chỉ cần chạy:

```powershell
# Windows
.venv\Scripts\alembic upgrade head
```
```bash
# Linux
.venv/bin/alembic upgrade head
```
✅ Không báo lỗi. Kiểm tra:
```bash
docker compose exec db psql -U lexguard -d lexguard -c "\dt"
```
✅ Thấy danh sách bảng (`users`, `analysis_sessions`, ...).

> ❌ **Không tự gõ `CREATE TABLE`.** Cả nhóm dùng Alembic để mọi máy giống nhau.
> Sau này mỗi lần `git pull` thấy có file mới trong `alembic/versions/` thì chạy lại đúng lệnh `alembic upgrade head`.

## 2.5 Nạp kho luật + dựng chỉ mục + đồ thị (một lệnh)

Máy mới chưa có dữ liệu luật, chưa có file FAISS, chưa có đồ thị Neo4j. Một lệnh làm hết cả ba:

```powershell
# Windows
.venv\Scripts\python -m app.rag.build_graph
```
```bash
# Linux
.venv/bin/python -m app.rag.build_graph
```

Lệnh này lần lượt: nạp 11 file JSON trong `data/laws/` vào PostgreSQL → dựng chỉ mục FAISS → dựng đồ thị Neo4j → đối chiếu 3 kho xem có khớp nhau.

✅ **Thành công khi:** in `FAISS: built`, các dòng nạp luật, và phần kiểm đồng bộ không báo lệch.

> ⏱️ Lần đầu cần mạng: tải model embedding (~100 MB với model mặc định; ~1.2 GB nếu nhóm đổi sang `Qwen/Qwen3-Embedding-0.6B`). Chỉ tải một lần.
> 🔁 Chỉ cần chạy lại lệnh này khi luật trong `data/laws/` thay đổi, hoặc khi đổi `EMBEDDING_MODEL` / `EMBEDDING_DIMENSION` trong `.env`.

## 2.6 Chạy server

```powershell
# Windows
.venv\Scripts\python -m uvicorn app.main:app --port 8000
```
```bash
# Linux
.venv/bin/python -m uvicorn app.main:app --port 8000
```

Gọi kiểu này **không cần kích hoạt môi trường ảo**. Nếu bạn thích `activate` thì:
`.venv\Scripts\activate` (Windows) hoặc `source .venv/bin/activate` (Linux), sau đó dùng `python` bình thường.

> ⚠️ **Đừng dùng `uv run` bừa.** `uv run` đồng bộ lại môi trường theo extra mặc định, nên `uv run python -m uvicorn ...` sau khi đã `uv sync --extra gpu` sẽ **gỡ luôn `easyocr`/`torch`** khỏi `.venv`. Nếu buộc phải dùng thì kèm đúng extra: `uv run --extra gpu python -m uvicorn app.main:app`.

Mở http://localhost:8000/docs → thử `GET /health`.
✅ Trả về:
```json
{ "status": "ok", "service": "lexguard-ai-backend", "environment": "development" }
```

Test nhanh không cần Docker (chỉ cần `.venv`):
```bash
.venv/bin/pytest -m "not integration"        # Windows: .venv\Scripts\pytest -m "not integration"
```

## 2.7 OCR ảnh hợp đồng

OCR **không phải service riêng** — nó chạy ngay trong tiến trình uvicorn khi bạn upload ảnh/PDF. Máy mới nên cài Tesseract để có đường dự phòng:

- **Windows:** `winget install --exact --id UB-Mannheim.TesseractOCR` (script `setup_ocr.py` của repo cũng tự gọi WinGet nếu chưa có).
- **Linux Arch/CachyOS:** `sudo pacman -S tesseract tesseract-data-vie tesseract-data-eng`
- **Linux Ubuntu/Debian:** `sudo apt install tesseract-ocr tesseract-ocr-vie tesseract-ocr-eng`

Rồi chạy trong `backend/`:

```bash
python setup_ocr.py            # kiểm tra, cài nếu thiếu
python setup_ocr.py --check    # chỉ kiểm tra
python setup_ocr.py --best-vie # tuỳ chọn: tải bản tessdata_best tiếng Việt (có kiểm SHA-256)
```
✅ In ra `Tesseract is ready with Vietnamese (vie) and English (eng).`

### OCR bằng GPU (máy có NVIDIA — Linux dùng `--extra gpu`, Windows dùng `--extra gpu-win`)

```bash
uv sync --extra gpu        # Windows: uv sync --extra gpu-win   (đã làm ở 2.2)
python -m app.services.ocr_gpu                        # tải model EasyOCR vào backend/.ocr/ (~95 MB)
```

Trong `backend/.env` đổi `OCR_FEATURES=auto` thành:
```dotenv
OCR_FEATURES=auto,cuda
```
Rồi **khởi động lại** server (`.env` chỉ đọc lúc import, `--reload` không theo dõi file `.env`).

Kiểm tra GPU thật sự đọc ảnh — đặt một ảnh mẫu (không phải hợp đồng thật) tại `backend/.ocr/test.jpg`:

```bash
python -c "from pathlib import Path; from app.services.ocr_gpu import usage; from app.services.ocr_service import configured_ocr,read_image_result; r=read_image_result(Path('.ocr/test.jpg').read_bytes(),'.jpg',configured_ocr()); print('Characters:',len(r.text),'GPU used/attempts:',usage()); assert r.text.strip() and usage()[0]>0"
```
✅ `GPU used/attempts: (1, 1)` = lượt OCR đó do GPU làm. Ra `(0, 1)` là đã âm thầm rơi về Tesseract — xem log uvicorn, thiếu VRAM thì hạ `OCR_GPU_BATCH_SIZE` (8 → 4) rồi chạy lại.

> 📌 Model EasyOCR chỉ tải **một lần** vào `backend/.ocr/`, không tải lại mỗi lần chạy uvicorn. Xoá thư mục đó thì phải chạy lại lệnh trên.
> 📌 Máy Linux đã có GPU thì xem thêm `backend/SETUP_RTX_5060_TI.md` để biết chi tiết và các biến `OCR_*`.

---

# PHẦN 3 — WEB QUẢN TRỊ (Admin Dev)

Cần **Node.js 18+**: https://nodejs.org (bản LTS) · Linux: `sudo pacman -S nodejs npm`.

```bash
cd admin
npm install
```

Tạo file cấu hình — **Next.js dùng `.env.local`, không phải `.env`**:
```powershell
Copy-Item .env.example .env.local      # Windows
```
```bash
cp .env.example .env.local             # Linux
```

```bash
npm run dev
```
Mở http://localhost:3000. ✅ Thấy trang chạy và `/login` không bị 404.

> Để web gọi được API thật thì backend phải đang chạy (Phần 2). Chạy trên máy mình thì `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api` là đúng — còn triển khai cho người khác dùng thì phải là URL công khai, xem **Phần 6**.
> Quy ước route App Router (`/login` → `src/app/login/page.tsx`, đặt phẳng là 404): mục **2.5 của `docs/01`**.

---

# PHẦN 4 — APP DI ĐỘNG (Mobile Dev)

Cài Flutter + Android Studio theo **Phần 5 của `docs/01`** (mục 5.1 → 5.7: Flutter SDK vào đường dẫn không dấu, Android Studio, plugin Flutter/Dart, Command-line Tools, `flutter doctor --android-licenses`, tạo máy ảo).

Hai điều **khác** so với `docs/01`:

- **KHÔNG cần `flutter create .`** — thư mục `mobile/android/` đã nằm trong repo.
- **Mở đúng thư mục `mobile/`** trong Android Studio (mở thư mục gốc repo là không có nút Run).

```bash
cd mobile
flutter pub get
```

Tạo file cấu hình:
```powershell
Copy-Item .env.example .env            # Windows
```
```bash
cp .env.example .env                   # Linux
```

`API_BASE_URL` — chọn **đúng một** dòng:

| Chạy app trên | Giá trị |
|---|---|
| Máy ảo Android (emulator) | `http://10.0.2.2:8000/api` |
| Waydroid (Linux) | `http://192.168.240.1:8000/api` |
| Điện thoại thật, chung Wi-Fi | `http://<IP-máy-tính>:8000/api` (`ipconfig` trên Windows) |
| Điện thoại thật qua Tailscale | `http://100.x.y.z:8000/api` (`tailscale ip -4`) |

❌ **Không bao giờ dùng `localhost`** — với điện thoại, "localhost" là chính nó.

```bash
flutter run
```
✅ App hiện lên máy ảo và gọi được API (backend phải đang chạy, cùng Wi-Fi/LAN).

### Build APK để cài thật

```bash
flutter build apk --release
```
→ `mobile/build/app/outputs/flutter-apk/app-release.apk`

Cần file `mobile/android/key.properties` + keystore nhóm trưởng (không có trong git). Thiếu là build báo lỗi thiếu `storePassword`.

> ⚠️ Điện thoại đang cài bản **debug cũ** thì phải gỡ trước, nếu không sẽ lỗi `INSTALL_FAILED_UPDATE_INCOMPATIBLE` (khác khoá ký nên không ghi đè được):
> `adb uninstall com.example.lexguard_mobile`
> ⚠️ Bản APK release ký bằng keystore riêng nên **SHA-1 khác bản debug**. Nhờ nhóm trưởng thêm SHA-1 đó vào Android OAuth Client trên Google Cloud Console, không thì Đăng nhập Google báo `ApiException 10 (DEVELOPER_ERROR)`.

---

# PHẦN 5 — MỖI NGÀY BẮT ĐẦU LÀM

```bash
git pull origin main
docker compose up -d
```

Rồi chạy phần mình phụ trách:

**Backend / AI Dev** — trong `backend/`:
```bash
uv sync --extra cpu            # chỉ khi uv.lock vừa thay đổi (máy không có NVIDIA)
uv sync --extra gpu            # chỉ khi uv.lock vừa thay đổi (Linux có NVIDIA)
uv sync --extra gpu-win        # chỉ khi uv.lock vừa thay đổi (Windows có NVIDIA)
.venv/bin/alembic upgrade head # chỉ khi có file mới trong alembic/versions/
.venv/bin/python -m uvicorn app.main:app --port 8000
```

**Admin Dev** — trong `admin/`: `npm install` (chỉ khi `package.json` đổi) rồi `npm run dev`.

**Mobile Dev** — trong `mobile/`: `flutter pub get` (chỉ khi `pubspec.yaml` đổi) rồi `flutter run`.

> 💡 Thấy `uv.lock`, `package.json` hoặc `pubspec.yaml` vừa thay đổi trong `git pull` thì chạy lại lệnh cài tương ứng — có người vừa thêm thư viện mới.

---

# PHẦN 6 — TRIỂN KHAI (backend + admin + mobile)

Ba thứ cần triển khai:

| Thành phần | Chạy ở đâu | Người dùng truy cập bằng |
|---|---|---|
| Backend API | máy này, cổng 8000 (uvicorn) | `https://<máy>.ts.net/api` |
| Web admin | máy này, cổng 3000 (Next.js) | `https://<máy>.ts.net:8443` |
| App mobile | trên điện thoại (file APK/AAB) | gọi thẳng API ở trên |

Cách nhóm đang dùng: **Tailscale Funnel** — lấy máy cá nhân làm server, Funnel phơi 2 cổng ra Internet công khai bằng HTTPS. Không cần VPS, không cần mở cổng router, không cần tên miền riêng.

```
Điện thoại / trình duyệt
        │
        ├── https://khoadeptrai-useniri-btw.tail2a0e61.ts.net/api   (Funnel 443)  ─→ 127.0.0.1:8000  backend
        │
        └── https://khoadeptrai-useniri-btw.tail2a0e61.ts.net:8443  (Funnel 8443) ─→ 127.0.0.1:3000  admin
```

Tên miền là **cố định theo từng máy** — máy khác sẽ có tên khác, lấy bằng `tailscale funnel status`. Funnel chỉ cho phép HTTPS ở cổng **443, 8443 hoặc 10000**. Trong tài liệu này, chỗ nào ghi `khoadeptrai-useniri-btw.tail2a0e61.ts.net` thì bạn thay bằng tên máy của bạn.

## 6.1 Chuẩn bị Funnel (làm một lần)

```bash
sudo tailscale set --operator=$USER    # để lần sau không phải gõ sudo cho mọi lệnh tailscale
tailscale funnel status                # xem Funnel đang trỏ đi đâu
```

Bật 2 nhánh Funnel:

```bash
tailscale funnel --bg 8000                 # cổng 443  → backend
tailscale funnel --bg --https=8443 3000    # cổng 8443 → admin
```

✅ **Thành công khi** `tailscale funnel status` in ra:
```
https://khoadeptrai-useniri-btw.tail2a0e61.ts.net (Funnel on)
|-- / proxy http://127.0.0.1:8000

https://khoadeptrai-useniri-btw.tail2a0e61.ts.net:8443 (Funnel on)
|-- / proxy http://127.0.0.1:3000
```

> ⚠️ Nếu lệnh báo `Access denied: serve config denied` → chạy lại kèm `sudo` (hoặc làm bước `set --operator` ở trên).
> ⚠️ Nếu báo lỗi về chứng chỉ/ACL → vào trang quản trị Tailscale bật **HTTPS certificates** cho tailnet.
> ⚠️ **Tuyệt đối không chạy `tailscale funnel 3000` thiếu `--https=8443`** — nó sẽ chiếm mất nhánh `/` của cổng 443 (đè backend), làm `https://<máy>.ts.net/api` chết và app mobile mất kết nối. Chạy sai thì bật lại đúng 2 lệnh trên.
> ⚠️ **Không dùng `tailscale funnel reset`** — xoá sạch cả 2 nhánh.

## 6.2 Triển khai backend

Ở thư mục gốc repo:

```bash
git pull origin main
docker compose up -d                 # PostgreSQL + Neo4j + Redis
```

Rồi vào `backend/` — hai lệnh dưới chỉ chạy khi thật sự cần:

```bash
uv sync --extra gpu        # CHỈ khi uv.lock vừa thay đổi. Linux+NVIDIA: --extra gpu · Windows+NVIDIA: --extra gpu-win · còn lại: --extra cpu
.venv/bin/alembic upgrade head       # CHỈ khi alembic/versions/ có file mới
```

Kiểm tra `backend/.env` có đủ (chi tiết từng biến: `docs/04-GIAI-THICH-ENV.md`):

| Biến | Giá trị cho bản triển khai |
|---|---|
| `JWT_SECRET` | chuỗi riêng của máy (đừng để trống) |
| `LLM_API_KEY`, `LLM_MODEL` | khoá thật, nhóm trưởng cấp |
| `DATABASE_URL`, `NEO4J_*`, `REDIS_URL` | giữ nguyên (khớp `docker-compose.yml`) |
| `CORS_ORIGINS` | `http://localhost:3000,https://khoadeptrai-useniri-btw.tail2a0e61.ts.net:8443` — **đủ cả 2**, không có dấu ngoặc kép, không có `/` ở cuối |
| `OCR_FEATURES` | `auto,cuda` nếu máy có GPU NVIDIA, không thì `auto` |

> `CORS_ORIGINS` là danh sách origin của **trình duyệt được phép gọi API**. Thiếu origin `:8443` thì web admin mở lên bình thường nhưng mọi nút bấm đều lỗi mạng — lỗi rất khó đoán. Sau khi sửa biến này **phải khởi động lại backend** (`.env` chỉ đọc lúc khởi động).

Chạy backend (giữ nguyên cửa sổ terminal này):

```bash
cd backend
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```
(python trên Windows: `.venv\Scripts\python -m uvicorn app.main:app --port 8000`)

- Dùng `127.0.0.1` vì Funnel proxy ngay trên máy này.
- Chỉ dùng `--host 0.0.0.0` khi muốn điện thoại trong **cùng Wi-Fi** gọi thẳng IP LAN mà không qua Funnel.

✅ **Thành công khi** cả 3 lệnh dưới đây chạy đúng:

```bash
curl -s http://127.0.0.1:8000/health                    # {"status":"ok",...}
curl -s https://khoadeptrai-useniri-btw.tail2a0e61.ts.net/health   # giống hệt (đã ra Internet được)
# CORS cho web admin (phải in ra dòng access-control-allow-origin)
curl -s -D - -o /dev/null -H "Origin: https://khoadeptrai-useniri-btw.tail2a0e61.ts.net:8443" \
  http://127.0.0.1:8000/health | grep -i access-control-allow-origin
```

> 📌 `/health` nằm ở **gốc**, không phải `/api/health`. Các API thật đều ở `/api/...` (ví dụ `/api/admin/accounts`).

## 6.3 Triển khai web admin

```bash
cd admin
npm install                          # lần đầu, hoặc khi package.json đổi
```

Tạo file cấu hình (`admin/.env`, chỉ dùng một trong `.env` / `.env.local`):

```dotenv
NEXT_PUBLIC_API_BASE_URL=https://khoadeptrai-useniri-btw.tail2a0e61.ts.net/api
```

> ⚠️ Phải là URL **công khai**, không được để `http://localhost:8000/api` — vì **trình duyệt của người dùng** gọi API này, không phải server admin gọi. Để localhost thì chỉ chính máy này mở admin mới chạy.

```bash
npm run build                        # biến NEXT_PUBLIC_* được nhúng vào bundle ở bước này
npm run start -- -H 127.0.0.1 -p 3000
```

✅ **Thành công khi**:
```bash
curl -s -o /dev/null -w "%{http_code}\n" https://khoadeptrai-useniri-btw.tail2a0e61.ts.net:8443/login   # 200
```
rồi mở `https://khoadeptrai-useniri-btw.tail2a0e61.ts.net:8443/login` trên trình duyệt và đăng nhập được (tài khoản admin hỏi nhóm trưởng). Token admin sống 30 phút (`ACCESS_TOKEN_MINUTES`), hết hạn thì đăng nhập lại.

> 📌 Đổi biến `NEXT_PUBLIC_*` **bắt buộc `npm run build` lại** (giá trị bị nhúng cứng lúc build). Chỉ sửa code trong `admin/src/` cũng phải build lại. Không sửa gì thì `npm run start` là đủ.
> 📌 Admin **không** biết gì về cổng 8443 — cổng chỉ tồn tại trong lệnh `tailscale funnel`. Ràng buộc duy nhất là chuỗi origin trong `CORS_ORIGINS` của backend phải khớp cổng đó.

## 6.4 Triển khai app mobile

`mobile/.env` — chọn theo cách người dùng sẽ kết nối:

```dotenv
# Điện thoại ở bất kỳ mạng nào (qua Funnel):
API_BASE_URL=https://khoadeptrai-useniri-btw.tail2a0e61.ts.net/api

# Hoặc chỉ trong cùng Wi-Fi (nhanh hơn, nhưng backend phải chạy --host 0.0.0.0):
# API_BASE_URL=http://192.168.1.10:8000/api
```

Build:

```bash
cd mobile
flutter build apk --release                      # gửi/cài tay → ~53 MB
flutter build apk --release --split-per-abi      # nhẹ hơn → app-release-arm64-v8a.apk ~20 MB
flutter build appbundle --release                # nộp CH Play → file .aab
```

File ra ở:
- `mobile/build/app/outputs/flutter-apk/app-release.apk`
- `mobile/build/app/outputs/bundle/release/app-release.aab`

Cài tay:
```bash
adb install -r mobile/build/app/outputs/flutter-apk/app-release.apk
```
- `INSTALL_FAILED_UPDATE_INCOMPATIBLE` → máy đang có bản cũ ký khoá khác: `adb uninstall com.example.lexguard_mobile` rồi cài lại.
- Không có cáp: copy file `.apk` sang điện thoại rồi bấm cài (bật "Cài từ nguồn không xác định").

Nộp CH Play:
- Phải **tăng versionCode mỗi lần upload**: `mobile/pubspec.yaml` đang là `version: 0.1.0+1`, lần sau đổi thành `0.1.1+2` — hoặc không sửa file: `flutter build appbundle --release --build-name=0.1.1 --build-number=2`.
- `.aab` **không cài trực tiếp được**, muốn cài tay thì dùng `.apk`.

> ⚠️ `API_BASE_URL` được nhúng vào app **lúc build** → đổi URL phải build lại, không có cách sửa sau khi đã cài.
> ⚠️ Cần `mobile/android/key.properties` + file keystore (`~/lexguard-upload-keystore.jks`) mới build release được. Mất keystore là không thể cập nhật app cũ nữa.
> ⚠️ Đăng nhập Google: phải thêm **SHA-1 của khoá ký** vào Android OAuth Client trong Google Cloud Console. Bản cài tay dùng SHA-1 khoá `upload`; bản cài từ CH Play bị Google ký lại nên cần thêm SHA-1 ở Play Console → Tính toàn vẹn ứng dụng. Thiếu là app báo `ApiException 10` dù đã cài thành công.

## 6.5 Cho chạy 24/7 (tuỳ chọn)

Docker Compose trong repo **không có `restart:`** nên sau khi reboot máy phải chạy lại `docker compose up -d`. Muốn backend và admin tự chạy lại thì tạo 2 service systemd (Linux):

```ini
# /etc/systemd/system/lexguard-backend.service
[Unit]
Description=LexGuard AI backend
After=network-online.target docker.service

[Service]
User=thoconcute1307
WorkingDirectory=/home/thoconcute1307/ScienceProject/C1SE.42_lexguard-ai/backend
ExecStart=/home/thoconcute1307/ScienceProject/C1SE.42_lexguard-ai/backend/.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
```

```ini
# /etc/systemd/system/lexguard-admin.service
[Unit]
Description=LexGuard AI admin web
After=network-online.target

[Service]
User=thoconcute1307
WorkingDirectory=/home/thoconcute1307/ScienceProject/C1SE.42_lexguard-ai/admin
ExecStart=/usr/bin/npm run start -- -H 127.0.0.1 -p 3000
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now lexguard-backend lexguard-admin
systemctl status lexguard-backend --no-pager
```
Funnel đã chạy nền (`--bg`) nên tự khôi phục sau reboot.
> ⚠️ Nếu dùng systemd thì **đừng chạy uvicorn / `npm run start` thủ công nữa** (trùng cổng, báo `address already in use`).

## 6.6 Khi có code mới thì deploy lại thế nào

| Thành phần | Các bước |
|---|---|
| Backend | `git pull` → `docker compose up -d` → (`uv sync --extra ...` nếu `uv.lock` đổi) → (`.venv/bin/alembic upgrade head` nếu có migration mới) → **khởi động lại uvicorn** |
| Admin | `git pull` → (`npm install` nếu `package.json` đổi) → **`npm run build`** → khởi động lại `npm run start` |
| Mobile | `git pull` → `flutter pub get` (nếu `pubspec.yaml` đổi) → build lại APK/AAB → phát bản mới |

Không cần chạy lại `.venv/bin/python -m app.rag.build_graph` trừ khi luật trong `data/laws/` thay đổi hoặc đổi `EMBEDDING_MODEL`.

## 6.7 Lỗi hay gặp khi deploy

| Hiện tượng | Nguyên nhân | Cách sửa |
|---|---|---|
| Trang admin mở được nhưng bấm gì cũng lỗi mạng, DevTools báo `(blocked: CORS)` | Thiếu origin `:8443` trong `CORS_ORIGINS`, hoặc sửa `.env` rồi chưa khởi động lại backend | Thêm origin vào `backend/.env` (không ngoặc kép) rồi khởi động lại backend |
| Vào `https://<máy>.ts.net:8443` trả **502** | Chưa chạy admin, hoặc chạy sai cổng | `npm run start -- -H 127.0.0.1 -p 3000`, kiểm tra lại `tailscale funnel status` |
| `npm run start` báo *Could not find a production build* | Chưa build | `npm run build` |
| Admin gọi API vào `localhost:8000` dù đã sửa `.env` | Chưa `npm run build` lại (biến nhúng lúc build) | `npm run build` rồi chạy lại |
| Điện thoại/app mất kết nối API, `https://<máy>.ts.net/api` chết | Ai đó chạy `tailscale funnel 3000` thiếu `--https=8443`, đè nhánh `/` | Bật lại đúng: `tailscale funnel --bg 8000` |
| `Access denied: serve config denied` | Chạy tailscale không có quyền | `sudo tailscale funnel ...` hoặc `sudo tailscale set --operator=$USER` một lần |
| `connection refused` khi gọi API/DB | Docker chưa chạy (nhất là sau khi reboot) | `docker compose up -d` |
| App báo `ApiException 10` khi đăng nhập Google | SHA-1 của khoá ký chưa có trong Google Cloud Console | Thêm SHA-1 (bản cài tay: khoá `upload`; bản CH Play: khoá Play App Signing) |
| `INSTALL_FAILED_UPDATE_INCOMPATIBLE` | Điện thoại còn bản cũ ký khoá khác | `adb uninstall com.example.lexguard_mobile` rồi cài lại |
| Backend 503 khi upload ảnh | Máy chưa có Tesseract và chưa cài EasyOCR GPU | Làm mục **2.7** |

> Cách này là để **demo/capstone** trên máy cá nhân: máy tắt là web tắt. Muốn chạy thật cho nhiều người thì chuyển sang VPS + Nginx + tên miền riêng — khi đó **không phải sửa code**, chỉ đổi `NEXT_PUBLIC_API_BASE_URL` trong `admin/.env` và `API_BASE_URL` trong `mobile/.env` rồi build lại.

# PHẦN 7 — LỖI HAY GẶP KHI CÀI ĐẶT MÁY MỚI

| Lỗi | Nguyên nhân | Cách sửa |
|---|---|---|
| `Cannot connect to the Docker daemon` | Docker Desktop chưa mở / service chưa chạy | Mở Docker Desktop (Windows) hoặc `sudo systemctl start docker` (Linux) |
| `ModuleNotFoundError: No module named 'app'` | Đang đứng sai thư mục | Phải `cd backend` rồi mới chạy `uvicorn app.main:app` |
| `ModuleNotFoundError: No module named 'fastapi'` | Chạy bằng `python` hệ thống thay vì `.venv` | Dùng `.venv/bin/python` / `.venv\Scripts\python`, hoặc `activate` |
| `faiss-gpu-cuvs was not found in the package registry` khi `uv sync --extra gpu` | Đang ở **Windows** | Windows có NVIDIA: `uv sync --extra gpu-win`; còn lại: `--extra cpu` (xem 2.2) |
| `Distribution torch==2.0.1 … can't be installed … only has wheels cp310, cp311` khi `uv sync` | Cache của `uv` bị hỏng, resolver chọn nhầm bản torch cũ | `uv lock --refresh` rồi `uv sync --extra ...` lại |
| `Detected that PyTorch and torchvision were compiled with different CUDA major versions` | `torchvision` bị cài từ PyPI (CUDA 12.8) trong khi `torch` là cu130 | Cài lại bằng `uv sync --extra gpu` (Linux) / `--extra gpu-win` (Windows); **không** dùng `uv pip install easyocr` — repo đã trỏ `torchvision` về index `pytorch-cu130` |
| `easyocr`/`torch` tự nhiên biến mất | Đã chạy `uv run` không kèm extra | `uv sync --extra gpu` lại, và dùng `.venv/bin/python` để chạy |
| `Target database is not up to date` | Có migration mới chưa áp dụng | `alembic upgrade head` |
| `connection refused` khi gọi database/Neo4j | Docker chưa bật | `docker compose up -d` |
| Upload ảnh trả **503** | Máy chưa có Tesseract và cũng chưa cài EasyOCR GPU | Làm mục **2.7** |
| OCR ra chữ nhưng chậm, `usage()` trả `(0, 1)` | GPU lỗi/hết VRAM nên đã rơi về Tesseract | Xem log uvicorn, giảm `OCR_GPU_BATCH_SIZE` |
| `No pubspec.yaml file found` | Đứng sai thư mục | `cd mobile` rồi chạy lại |
| Android Studio không có nút Run / không hiểu Dart | Mở sai thư mục | Mở `mobile/`, không mở thư mục gốc repo |
| App báo lỗi mạng khi gọi API | Sai `API_BASE_URL` | Dùng `10.0.2.2` cho emulator, **không** dùng `localhost` (mục 4) |
| `INSTALL_FAILED_UPDATE_INCOMPATIBLE` khi cài APK | Điện thoại còn bản debug ký khoá khác | `adb uninstall com.example.lexguard_mobile` rồi cài lại |
| Vào `/login` của admin ra 404 | File đặt sai chuẩn App Router | Phải là `src/app/login/page.tsx` |
| `port is already allocated` (5432/7474/6379/8000/3000) | Cổng đang bị chương trình khác chiếm | Tắt chương trình đó, hoặc đổi cổng (`--port 8001`, `npm run dev -- -p 3001`) |

---

# PHẦN 8 — BA ĐIỀU KHÔNG ĐƯỢC QUÊN

1. **Không commit `.env`, khoá API, keystore.** Chúng đã được gitignore — đừng dùng `git add -f`.
2. **Không commit hợp đồng thật** của người dùng vào `data/evaluation/contracts/`. Nguyên tắc sản phẩm: không lưu hợp đồng người dùng.
3. **Không commit thẳng lên `main`.** Nhánh `feature/LEX-0NN-ten-ngan`, tạo PR, cần 1 người review. Commit theo dạng `type(scope): mô tả ngắn`.

Đọc thêm: `docs/00-BAT-DAU-TU-DAY.md` (đọc đầu tiên), `docs/04-GIAI-THICH-ENV.md` (nghĩa từng biến), `AGENTS.md` (quy ước repo).
