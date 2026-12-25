# LexGuard AI

Công cụ AI hỗ trợ chẩn đoán và bóc tách vi phạm hợp đồng lao động / hợp đồng thuê nhà cho doanh nghiệp nhỏ.

**Nhóm C1SE.42** · Capstone Project · International School, Duy Tan University

---

## Đây là gì

Người dùng tải lên (hoặc chụp ảnh) hợp đồng → hệ thống trích xuất văn bản, tách thành từng điều khoản, đối chiếu với Bộ luật Lao động 2019 / Bộ luật Dân sự 2015 bằng kỹ thuật RAG → trả về báo cáo rủi ro kèm **trích dẫn điều luật cụ thể**.

**Nguyên tắc cốt lõi:** hệ thống **không lưu trữ hợp đồng của người dùng**. Dữ liệu phân tích tự xoá sau 24 giờ, chỉ giữ lại số liệu tổng hợp.

---

## Cấu trúc thư mục

```
lexguard-ai/
├── backend/     FastAPI — toàn bộ xử lý AI (GraphRAG) nằm ở đây
├── mobile/      Flutter (Android) — ứng dụng cho người dùng
├── admin/       Next.js — dashboard cho quản trị viên
├── data/        Dữ liệu luật và bộ hợp đồng kiểm thử
├── docs/        Tài liệu thiết kế (đọc trước khi code!)
└── docker-compose.yml
```

---

## Bắt đầu từ đâu

### 👉 Mở `docs/00-BAT-DAU-TU-DAY.md` trước tiên.

Toàn bộ tài liệu nằm trong `docs/`, đánh số theo thứ tự nên đọc:

```
docs/
├── 00-BAT-DAU-TU-DAY.md        ← đọc đầu tiên (5 phút)
├── 01-CAI-DAT-MOI-TRUONG.md    ← cài đặt máy, chia theo vai trò
├── 02-NHAN-TASK-LAM-SAO.md     ← nhận việc thì bắt đầu từ đâu
├── 03-GIAI-THICH-TUNG-FILE.md  ← tra cứu: file này để làm gì
├── 04-GIAI-THICH-ENV.md        ← tra cứu: biến cấu hình nghĩa là gì
├── 05-KIEM-THU-SAU-TASK.md     ← kiểm thử trước khi tạo Pull Request
└── thiet-ke/
    ├── API_CONTRACT_LexGuardAI.md       ← quan trọng nhất khi code
    ├── GRAPHRAG_SPEC.md                 ← bắt buộc với AI Dev (Track B)
    ├── DATABASE_ERD_LexGuardAI.md
    ├── HUONG_DAN_THUC_HIEN_LexGuardAI.md
    └── erd.png
```

**Công nghệ chính:** Flutter (app) · Next.js (web admin) · FastAPI (server) · PostgreSQL + Neo4j + FAISS (GraphRAG) · LLM API

Xem thêm `REPO_GUIDE.md` để biết quy ước làm việc với repo.

---

## Cài đặt và chạy dự án (Linux & Windows 11)

> Hướng dẫn nhanh cho cả **backend**, **admin** và **mobile** trên cả **Linux** lẫn **Windows 11**.
> Chi tiết từng bước, giải thích biến môi trường và bảng lỗi thường gặp: `docs/01-CAI-DAT-MOI-TRUONG.md` và `docs/04-GIAI-THICH-ENV.md`.

### 1. Công cụ cần cài

| Công cụ | Phiên bản | Dùng cho | Ghi chú |
|---|---|---|---|
| Git | mới nhất | Tất cả | https://git-scm.com/downloads |
| Docker + Docker Compose | 24+ | Tất cả — chạy PostgreSQL, Neo4j, Redis | Windows 11: **Docker Desktop + WSL2** · Linux: **docker engine + compose plugin** |
| Python | 3.11+ (hỗ trợ 3.10–3.13) | Backend | Có thể để `uv` tự tải Python |
| uv | mới nhất | Backend — quản lý thư viện Python | https://docs.astral.sh/uv |
| Node.js + npm | 18.17+ (khuyên dùng LTS 20/22) | Admin | https://nodejs.org |
| Flutter SDK | 3.19+ (Dart ≥ 3.3 theo `pubspec.yaml`) | Mobile — chỉ Android | https://docs.flutter.dev/get-started/install |
| Android Studio | mới nhất | Mobile — Android SDK + máy ảo | https://developer.android.com/studio |

**Mỗi người chỉ cần cài công cụ cho phần mình phụ trách, cộng Git + Docker** (bắt buộc với mọi vai trò vì cả ba phần đều cần database chạy trong Docker). Không ai phải cài cả ba.

### 2. Bước chung — Git, Docker và mã nguồn

**Cài Git:** Windows tải installer từ trang chủ; Linux: `sudo apt install git` (Debian-based) hoặc `sudo pacman -S git` (Arch-based). Kiểm tra: `git --version`.

**Cài Docker:**

- **Windows 11:** cài [Docker Desktop](https://www.docker.com/products/docker-desktop/), chọn backend **WSL2**. Nếu chưa có WSL2, mở PowerShell **quyền Administrator**: `wsl --install` rồi khởi động lại. Phải **mở Docker Desktop** (biểu tượng báo "Running") thì lệnh `docker` mới hoạt động.
  - ⚠️ Lỗi *"Virtualization support not detected"*: bật **Virtualization** trong BIOS (Intel Virtualization Technology / AMD SVM Mode) — xem Task Manager → Performance → CPU.
- **Linux (Debian-based — Ubuntu, Debian, Mint…):**
  ```bash
  sudo apt update
  sudo apt install -y docker.io docker-compose-v2   # bản Debian không có gói này thì thay bằng docker-compose
  sudo usermod -aG docker $USER    # đăng xuất rồi đăng nhập lại để khỏi cần sudo
  ```
- **Linux (Arch-based — Arch, Manjaro, EndeavourOS…):**
  ```bash
  sudo pacman -Syu docker docker-compose
  sudo systemctl enable --now docker   # Arch không tự bật service sau khi cài
  sudo usermod -aG docker $USER        # đăng xuất rồi đăng nhập lại để khỏi cần sudo
  ```
  Distro khác: làm theo https://docs.docker.com/engine/install/.

Kiểm tra: `docker --version` và `docker compose version`.

**Lấy mã nguồn và bật database** (mọi vai trò đều làm):

```bash
git clone <đường-dẫn-repo-của-nhóm>
cd C1SE.42_lexguard-ai
docker compose up -d        # lần đầu tải image, vài phút
docker compose ps           # phải thấy db, neo4j, redis đều Up/running
```

> ⚠️ **Mỗi người chạy database riêng trên máy mình** — không dùng chung khi đang code.

Các cổng sử dụng:

| Dịch vụ | Cổng | Truy cập |
|---|---|---|
| PostgreSQL | 5432 | `postgresql://lexguard:lexguard123@localhost:5432/lexguard` |
| Neo4j Browser | 7474 | http://localhost:7474 — đăng nhập `neo4j` / `lexguard123` |
| Neo4j Bolt (code) | 7687 | `bolt://localhost:7687` |
| Redis | 6379 | `redis://localhost:6379/0` |
| Backend API | 8000 | http://localhost:8000/docs (Swagger) |
| Admin web | 3000 | http://localhost:3000 |

### 3. Backend (FastAPI + AI/GraphRAG)

**Cài công cụ:**

- **Python 3.11+:** Windows tải từ https://www.python.org/downloads — nhớ **tick "Add Python to PATH"**. Debian-based: `sudo apt install python3.11 python3.11-venv`. Arch-based: Python hệ thống có thể mới hơn khoảng hỗ trợ (3.10–3.13) — nên để `uv` tự tải bản phù hợp: `uv python install 3.12` (cách này dùng được trên mọi Linux).
- **uv:**
  ```bash
  # Linux
  curl -LsSf https://astral.sh/uv/install.sh | sh
  # Windows (PowerShell)
  powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
  ```

**Cài thư viện và cấu hình** (từ thư mục gốc repo):

```bash
cd backend
uv sync --extra cpu          # máy không có GPU NVIDIA (phổ biến nhất)
# uv sync --extra gpu        # Linux + GPU NVIDIA
# uv sync --extra gpu-win    # Windows 11 + GPU NVIDIA
```

Ba extra `cpu` / `gpu` / `gpu-win` **loại trừ nhau** — chỉ chọn một. Máy không GPU vẫn chạy bình thường với `cpu`.

Tạo file cấu hình rồi điền các giá trị còn trống:

```bash
cp ../.env.example .env      # Windows (cmd): copy ..\.env.example .env
```

- `JWT_SECRET`: tự sinh bằng `python -c "import secrets; print(secrets.token_urlsafe(32))"` (Linux có thể là `python3`).
- `LLM_API_KEY`, `LLM_MODEL`, khoá Google, SMTP: **nhóm trưởng cấp** — không tự đăng ký, không commit file `.env`.
- OCR tiếng Việt/Anh đã kèm sẵn trong repo (`backend/app/services/tessdata/`) — **không cần cài Tesseract riêng**.
- Lần chạy đầu mô hình embedding tự tải về (~100MB–1.2GB, cần mạng); các lần sau không cần.

**Tạo bảng và seed cơ sở dữ liệu:**

```bash
uv run alembic upgrade head                # tạo/cập nhật bảng — KHÔNG gõ SQL tay
uv run python -m app.rag.build_graph       # nạp luật: PostgreSQL → dựng FAISS → dựng Neo4j → kiểm đồng bộ 3 kho
```

`build_graph` nạp toàn bộ `data/laws/*.json` bằng **một lệnh** (cần Docker đang bật, đã tự gồm bước `load_laws.py`); cuối lệnh in số lệch giữa 3 kho — phải bằng **0**. Lần đầu chạy sẽ tải mô hình embedding (xem ghi chú ở trên).

**Nạp tài khoản demo + dữ liệu mẫu** (để đăng nhập admin/mobile, có sẵn phiên phân tích, chat, lịch sử). Chạy từ **thư mục gốc repo**:

```bash
# Linux (bash)
docker compose exec -T db psql -U lexguard -d lexguard < backend/tests/seed_chat_test.sql
```
```powershell
# Windows (PowerShell — không hỗ trợ dấu <)
Get-Content -Raw backend\tests\seed_chat_test.sql | docker compose exec -T db psql -v ON_ERROR_STOP=1 -U lexguard -d lexguard
```

Chạy lại nhiều lần không sao (`ON CONFLICT DO NOTHING`). Danh sách tài khoản seed: xem bảng ở mục Admin.

**Chạy server** (đứng trong `backend/`):

```bash
uv run uvicorn app.main:app --reload
```

✅ Mở http://localhost:8000/docs thấy Swagger; gọi `GET /health` trả về `{"status": "ok", ...}`.

**Kiểm thử nhanh** (không cần Docker): `uv run pytest -m "not integration"`. Test tích hợp (cần Docker): `uv run pytest -m integration -s`.

<details>
<summary>Cách thay thế bằng pip (legacy — chỉ dùng khi không cài được uv)</summary>

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Linux
# .venv\Scripts\activate         # Windows cmd (PowerShell: .venv\Scripts\Activate.ps1)
pip install -r requirements.txt
alembic upgrade head
python -m app.rag.build_graph
uvicorn app.main:app --reload
```

Nhớ kích hoạt lại môi trường ảo mỗi lần mở terminal mới.
</details>

### 4. Admin (Next.js 14)

**Cài Node.js 18.17+** (khuyên LTS 20/22): Windows tải installer từ https://nodejs.org; Linux cài qua [nvm](https://github.com/nvm-sh/nvm) (mọi distro) hoặc `sudo pacman -S nodejs npm` (Arch-based). Kiểm tra: `node --version`, `npm --version`.

```bash
cd admin
npm install
cp .env.example .env.local     # Windows (cmd): copy .env.example .env.local
npm run dev
```

> ⚠️ Next.js dùng tên file **`.env.local`** (không phải `.env`). Giữ nguyên `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api`.

✅ Mở http://localhost:3000. **Backend phải đang chạy** thì admin mới gọi được API.

**Tài khoản để đăng nhập** — có sẵn sau khi nạp seed ở bước **"Tạo bảng và seed cơ sở dữ liệu"** (mục Backend):

| Vai trò | Email | Mật khẩu |
|---|---|---|
| Admin | `admin@lexguard.vn` | `MatKhau@123` |
| User demo | `user1@example.com` | `MatKhau@123` |

Muốn tự tạo tài khoản admin riêng: chạy `uv run python create_admin.py` trong `backend/` với biến môi trường `ADMIN_EMAIL` + `ADMIN_PASSWORD` (mật khẩu ≥ 8 ký tự).

### 5. Mobile (Flutter — chỉ Android)

**Cài công cụ:**

1. **Flutter SDK** (3.19+, Dart ≥ 3.3): làm theo https://docs.flutter.dev/get-started/install.
   - **Windows 11:** giải nén vào thư mục **không dấu cách, không tiếng Việt** (ví dụ `C:\src\flutter`), thêm `flutter\bin` vào **PATH**.
   - **Linux:** giải nén (ví dụ `~/development/flutter`), thêm vào PATH: `export PATH="$PATH:$HOME/development/flutter/bin"` trong `~/.bashrc`.
2. **Android Studio:** cài chế độ **Standard** (tự tải Android SDK) → cài plugin **Flutter** (kèm Dart) → Settings → Android SDK → SDK Tools → tick **Android SDK Command-line Tools**.
3. Chấp nhận license và kiểm tra:
   ```bash
   flutter doctor --android-licenses    # gõ y cho từng license
   flutter doctor                       # cần ✓ ở Flutter, Android toolchain, Android Studio
   ```
   Mục ✗ Chrome / Visual Studio không sao — dự án chỉ làm Android.
4. **Thiết bị chạy app:** tạo máy ảo trong Android Studio → **Device Manager** → Create Device (Pixel, API 34).
   - **Linux:** emulator cần KVM — `sudo apt install qemu-kvm` (Debian-based) hoặc `sudo pacman -S qemu-desktop` (Arch-based), rồi thêm user vào group `kvm`.
   - Hoặc cắm **điện thoại Android thật**, bật Developer options → USB debugging (máy yếu nên dùng cách này).

**Cài và chạy app:**

```bash
cd mobile
flutter pub get
cp .env.example .env           # Windows (cmd): copy .env.example .env
flutter run                    # bật máy ảo trước, hoặc cắm điện thoại thật
```

> ⚠️ **Bắt buộc có `mobile/.env` trước khi build** — app nạp file này như một asset, thiếu là build lỗi.
> Thư mục `android/` đã có sẵn trong repo — **không cần** chạy `flutter create .`.
> Mở Android Studio thì mở thư mục **`mobile/`**, không mở thư mục gốc repo.

**Điền `API_BASE_URL` trong `mobile/.env`** — chỗ hay sai nhất:

| Chạy app trên | Giá trị |
|---|---|
| Máy ảo Android (emulator) | `http://10.0.2.2:8000/api` |
| Waydroid (Linux) | `http://192.168.240.1:8000/api` |
| Điện thoại thật, chung Wi-Fi | `http://<IP-LAN-máy-chạy-backend>:8000/api` — xem IP bằng `ipconfig` (Windows) hoặc `hostname -I` (Linux) |

❌ **Không dùng `localhost`** — với điện thoại/máy ảo, "localhost" là chính thiết bị đó. Lần build đầu tiên có thể 5–15 phút (Gradle tải dependency), đừng tắt giữa chừng.

Đăng nhập thử bằng tài khoản demo `user1@example.com` / `MatKhau@123` — có sẵn sau khi nạp seed (xem bước seed ở mục Backend).

### 6. Chạy lại hằng ngày

```bash
docker compose up -d           # bật database nếu đã tắt máy
git pull                       # lấy code mới của nhóm
```

| Phần | Lệnh | Cài lại thư viện khi |
|---|---|---|
| Backend | `cd backend && uv run alembic upgrade head && uv run uvicorn app.main:app --reload` | `uv.lock`/`pyproject.toml` đổi → `uv sync --extra cpu` |
| Admin | `cd admin && npm run dev` | `package.json` đổi → `npm install` |
| Mobile | `cd mobile && flutter run` | `pubspec.yaml` đổi → `flutter pub get` |

Sau `git pull`, nếu thấy file mới trong `backend/alembic/versions/` thì **luôn chạy `alembic upgrade head`**; nếu `data/laws/` thay đổi thì chạy lại `uv run python -m app.rag.build_graph` để đồng bộ PostgreSQL + FAISS + Neo4j.

### 7. Điền file .env — nhập những gì?

Đa số biến **giữ nguyên mặc định** trong `.env.example`; chỉ vài chỗ phải điền. Giải thích chi tiết từng biến: `docs/04-GIAI-THICH-ENV.md`.

**Backend — `backend/.env`** (copy từ `.env.example` ở thư mục gốc repo):

| Biến | Nhập gì |
|---|---|
| `JWT_SECRET` | **Bắt buộc.** Tự sinh chuỗi riêng của bạn: `python -c "import secrets; print(secrets.token_urlsafe(32))"` |
| `LLM_API_KEY`, `LLM_MODEL` | **Bắt buộc** để phân tích hợp đồng / chat. Khoá do **nhóm trưởng cấp** — không tự đăng ký, không chia sẻ ra ngoài |
| `SMTP_USERNAME`, `SMTP_PASSWORD` | Chỉ cần khi test chức năng "quên mật khẩu" (gửi OTP qua email). Nhóm trưởng cấp (Gmail app password) |
| `GOOGLE_CLIENT_ID` | Đã điền sẵn trong mẫu — giữ nguyên |

Giữ nguyên mặc định, không cần sửa:
- `DATABASE_URL`, `REDIS_URL`, `NEO4J_*` — đã khớp với docker compose.
- `LLM_PROVIDER=anthropic`, `LLM_BASE_URL`, `LLM_MAX_TOKENS`, `LLM_TEMPERATURE`, `LLM_TIMEOUT_SECONDS`.
- `EMBEDDING_MODEL` + `EMBEDDING_DIMENSION` — mặc định MiniLM/384. Máy mạnh/có GPU có thể đổi sang `Qwen/Qwen3-Embedding-0.6B` + `1024` (chỉ đổi cấu hình, FAISS tự dựng lại).
- `RAG_*` — tham số GraphRAG đã chốt trong spec, không tự đổi.
- `TESSERACT_CMD`, `OCR_LANGUAGE=vie`, `TESSDATA_PREFIX` để trống — OCR + tessdata đã kèm sẵn trong repo.
- `SESSION_TTL_HOURS=24`, `MAX_UPLOAD_MB=10`, `CHAT_MAX_QUESTIONS=20` — quy tắc nghiệp vụ, chỉ đổi khi cả nhóm thống nhất.
- `ENVIRONMENT`, `DEBUG`, `CORS_ORIGINS=http://localhost:3000`.

**Admin — `admin/.env.local`** (bắt buộc tên `.env.local`, không phải `.env`):

| Biến | Nhập gì |
|---|---|
| `NEXT_PUBLIC_API_BASE_URL` | `http://localhost:8000/api` khi chạy local — giữ nguyên. Chỉ đổi khi backend chạy ở máy/server khác |

`NEXT_PUBLIC_APP_NAME`, `NEXT_PUBLIC_ENVIRONMENT`: giữ nguyên.

**Mobile — `mobile/.env`** (bắt buộc có trước khi build):

| Biến | Nhập gì |
|---|---|
| `API_BASE_URL` | **Quan trọng nhất** — chọn theo thiết bị chạy app: emulator `http://10.0.2.2:8000/api` · Waydroid `http://192.168.240.1:8000/api` · điện thoại thật chung Wi-Fi `http://<IP-LAN-máy-backend>:8000/api` · khác mạng Wi-Fi: Tailscale `http://<IP-tailscale>:8000/api` (xem `tailscale ip -4`) hoặc URL server cloud. ❌ Không dùng `localhost` |
| `GOOGLE_CLIENT_ID_ANDROID` | Đã điền sẵn trong mẫu — giữ nguyên (Client ID Android, khác của backend) |

`API_TIMEOUT_SECONDS=90`, `POLLING_INTERVAL_SECONDS=3`, `MAX_UPLOAD_MB=10`: giữ nguyên.

> ⚠️ Cả ba file `.env` đều **không được commit** (đã chặn trong `.gitignore`). Khoá LLM / Google / SMTP: xin nhóm trưởng, không tự đăng ký.

---

## Ba quy tắc không được vi phạm

1. **Không commit file `.env`** hay bất kỳ khoá API nào. Dùng `.env.example` làm mẫu.
2. **Không commit hợp đồng thật của người dùng** vào `data/evaluation/contracts/`.
3. **Không sửa API Contract một mình.** Mọi thay đổi phải được cả ba nhóm (Backend, Mobile, AI) đồng ý.
