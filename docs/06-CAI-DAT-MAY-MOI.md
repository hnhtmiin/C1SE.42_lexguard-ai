# 06 — CÀI ĐẶT MÁY MỚI (Windows & Linux)

> Dành cho người **vừa `git clone` lần đầu** trên máy mới. Mỗi bước đều có **✅ Thành công khi** — thấy đúng kết quả rồi mới đi tiếp.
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

> Để web gọi được API thật thì backend phải đang chạy (Phần 2). `NEXT_PUBLIC_API_BASE_URL` mặc định `http://localhost:8000/api` là đúng.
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

# PHẦN 6 — LỖI HAY GẶP Ở MÁY MỚI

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

# PHẦN 7 — BA ĐIỀU KHÔNG ĐƯỢC QUÊN

1. **Không commit `.env`, khoá API, keystore.** Chúng đã được gitignore — đừng dùng `git add -f`.
2. **Không commit hợp đồng thật** của người dùng vào `data/evaluation/contracts/`. Nguyên tắc sản phẩm: không lưu hợp đồng người dùng.
3. **Không commit thẳng lên `main`.** Nhánh `feature/LEX-0NN-ten-ngan`, tạo PR, cần 1 người review. Commit theo dạng `type(scope): mô tả ngắn`.

Đọc thêm: `docs/00-BAT-DAU-TU-DAY.md` (đọc đầu tiên), `docs/04-GIAI-THICH-ENV.md` (nghĩa từng biến), `AGENTS.md` (quy ước repo).
