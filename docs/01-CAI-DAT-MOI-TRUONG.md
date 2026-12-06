# 01 — CÀI ĐẶT MÔI TRƯỜNG

> Làm theo từng bước, không nhảy cóc. Mỗi bước đều có mục **✅ Thành công khi** — phải thấy đúng kết quả đó rồi mới đi tiếp.

---

## PHẦN 0 — BẠN CẦN ĐỌC PHẦN NÀO

Tài liệu chia theo **vai trò**. Ai làm phần nào chỉ đọc phần của mình, **cộng thêm Phần 1 (bắt buộc với tất cả)**.

| Vai trò | Đọc phần nào | Thời gian cài đặt |
|---|---|---|
| **Admin Dev** (web quản trị) | Phần 1 → **Phần 2** | ~30 phút |
| **Backend Dev + AI Dev** (server) | Phần 1 → **Phần 3** → **Phần 4** | ~1,5 giờ |
| **Mobile Dev** (app Android) | Phần 1 → **Phần 5** | ~2 giờ (Android Studio tải rất nặng) |

**Ba phần chạy độc lập nhau.** Admin Dev không cần cài Python, Mobile Dev không cần cài Node.js. Không ai phải cài cả ba.

> 💡 Nhưng **Phần 1 thì ai cũng phải làm** — vì cả ba phần đều cần database chạy trong Docker.

### Tóm tắt phần mềm cần cài

| Phần mềm | Admin | Backend + AI | Mobile |
|---|:---:|:---:|:---:|
| Git | ✔ | ✔ | ✔ |
| Docker Desktop | ✔ | ✔ | ✔ |
| Node.js 18+ | ✔ | — | — |
| Python 3.11+ | — | ✔ | — |
| Flutter SDK | — | — | ✔ |
| Android Studio | — | — | ✔ |

---
---

# PHẦN 1 — CÀI ĐẶT CHUNG

> **Mọi vai trò đều phải làm phần này.**

## 1.1 Cài Git

Git là công cụ quản lý mã nguồn, để cả nhóm cùng sửa code mà không đè lên nhau.

- Tải tại: https://git-scm.com/downloads
- Cài xong mở **Terminal** (macOS/Linux) hoặc **PowerShell** (Windows), gõ:

```bash
git --version
```

✅ **Thành công khi:** hiện ra dòng kiểu `git version 2.43.0`.

---

## 1.2 Cài Docker Desktop

Docker giúp chạy **PostgreSQL**, **Neo4j** và **Redis** mà không phải cài từng cái thủ công — tránh được rất nhiều lỗi vặt.

- Tải tại: https://www.docker.com/products/docker-desktop
- Cài xong **mở ứng dụng Docker Desktop lên** (phải đang chạy thì lệnh `docker` mới hoạt động).

```bash
docker --version
```

✅ **Thành công khi:** hiện `Docker version 24.x.x` trở lên, và biểu tượng Docker ở thanh trạng thái báo **"Running"**.

### ⚠️ Nếu Docker báo lỗi *"Virtualization support not detected"*

Đây là lỗi **rất hay gặp trên Windows**. Docker cần tính năng ảo hoá (virtualization) của CPU, mặc định nhiều máy tắt sẵn.

**Bước 1 — kiểm tra:** Mở Task Manager → tab **Performance** → **CPU** → tìm dòng **Virtualization**.

**Bước 2 — nếu đang `Disabled`, bật trong BIOS:**
1. Khởi động lại máy, bấm liên tục **F2** hoặc **Del** lúc mới bật (máy Dell thường là **F2**)
2. Tìm mục **Intel Virtualization Technology** (máy AMD: **SVM Mode**)
3. Chuyển thành **Enabled** → Save & Exit

**Bước 3 — bật WSL2 trên Windows.** Mở PowerShell **với quyền Administrator**:
```powershell
dism.exe /online /enable-feature /featurename:Microsoft-Windows-Subsystem-Linux /all /norestart
dism.exe /online /enable-feature /featurename:VirtualMachinePlatform /all /norestart
```
Khởi động lại máy, rồi:
```powershell
wsl --set-default-version 2
```

> 💡 **Mobile Dev chú ý:** máy ảo Android (emulator) **cũng cần** virtualization. Bật một lần ở đây thì Phần 5 sau này đỡ lỗi.

---

## 1.3 Lấy mã nguồn về máy

```bash
git clone <đường-dẫn-repo-của-nhóm>
cd lexguard-ai
```

✅ **Thành công khi:** gõ `ls` (macOS/Linux) hoặc `dir` (Windows) thấy các thư mục `backend`, `mobile`, `admin`, `docs`.

---

## 1.4 Bật database, Neo4j và Redis

Ở thư mục gốc `lexguard-ai`:

```bash
docker compose up -d
```

*Lệnh này đọc file `docker-compose.yml`, tự tải PostgreSQL, Neo4j, Redis về rồi chạy nền. Lần đầu hơi lâu (vài phút).*

```bash
docker compose ps
```

✅ **Thành công khi:** thấy **3 dịch vụ** `db`, `neo4j`, `redis` ở trạng thái `running` / `Up`.

### Kiểm tra Neo4j (làm ngay để phát hiện sớm nếu lỗi)

M�� trình duyệt vào **http://localhost:7474** → đăng nhập:
- Connect URL: `bolt://localhost:7687`
- Username: `neo4j`
- Password: `lexguard123`

Vào được rồi thì gõ thử câu lệnh sau vào ô lệnh phía trên, bấm ▶:
```cypher
RETURN "Neo4j da chay" AS ket_qua;
```

✅ **Thành công khi:** hiện bảng kết quả với dòng chữ `Neo4j da chay`.

> 💡 **Neo4j Browser là công cụ học Cypher tốt nhất** — gõ câu lệnh xong nó **vẽ đồ thị ra hình**. AI Dev nên dùng nó để học thay vì chỉ đọc tài liệu.

> ⚠️ **Mỗi người chạy database riêng trên máy mình.** Không dùng chung database khi đang code — người này xoá bảng, người kia mất dữ liệu.

---
---

# PHẦN 2 — WEB QUẢN TRỊ (ADMIN)

> **Dành cho: Admin Dev.** Làm xong Phần 1 rồi mới làm phần này.
> Không cần cài Python hay Flutter.

## 2.1 Cài Node.js

Cần **Node.js 18 trở lên**. Tải bản **LTS** tại: https://nodejs.org

```bash
node --version
npm --version
```

✅ **Thành công khi:** Node hiện `v18.x` trở lên.

---

## 2.2 Cài thư viện

```bash
cd admin
npm install
```

*Lệnh này đọc `package.json` và tải toàn bộ thư viện về thư mục `node_modules/`. Lần đầu khá lâu (vài phút).*

✅ **Thành công khi:** chạy xong xuất hiện thư mục `node_modules/`, không có dòng `ERROR`.

---

## 2.3 Tạo file cấu hình

```bash
# Windows
copy .env.example .env.local
# macOS / Linux
cp .env.example .env.local
```

> ⚠️ Next.js dùng tên file là **`.env.local`** (không phải `.env` như backend). Đây là quy ước riêng của Next.js.

M�� file vừa tạo, kiểm tra `NEXT_PUBLIC_API_BASE_URL` trỏ đúng `http://localhost:8000/api`.

> Giải thích từng biến: xem `04-GIAI-THICH-ENV.md`.

---

## 2.4 Chạy web

```bash
npm run dev
```

M�� trình duyệt: **http://localhost:3000**

✅ **Thành công khi:** thấy trang có dòng chữ **"Cài đặt thành công"** và danh sách các route.

Thử vào thêm **http://localhost:3000/login** — phải ra trang "Đăng nhập" (chưa có nội dung, đúng như dự kiến Sprint 0).

---

## 2.5 Quy ước thư mục route — đọc trước khi tạo trang mới

Next.js dùng **App Router**: mỗi đường dẫn web là **một thư mục** chứa file tên đúng là `page.tsx`.

```
Đường dẫn web              File tương ứng
/                     →    src/app/page.tsx
/login                →    src/app/login/page.tsx
/accounts             →    src/app/accounts/page.tsx
/legal-corpus         →    src/app/legal-corpus/page.tsx
```

❌ **Đặt phẳng kiểu `src/app/login.tsx` thì Next.js KHÔNG nhận là route** — truy cập sẽ ra lỗi 404.

M��i file `page.tsx` bắt buộc phải có `export default` một component:

```tsx
export default function LoginPage() {
  return <main>...</main>;
}
```

---
---

# PHẦN 3 — SERVER (BACKEND + AI)

> **Dành cho: Backend Dev và AI Dev.** Làm xong Phần 1 rồi mới làm phần này.
> Làm xong phần này thì đọc tiếp **Phần 4** (tạo bảng trong database).

## 3.1 Cài Python

Cần **Python 3.11 trở lên**. Tải tại: https://www.python.org/downloads

- ⚠️ **Windows:** khi cài nhớ **tick ô "Add Python to PATH"** ở màn hình đầu tiên. Quên là sau đó gõ `python` sẽ báo không tìm thấy.

```bash
python --version
```

✅ **Thành công khi:** hiện `Python 3.11.x` trở lên. (macOS/Linux có thể phải gõ `python3`.)

---

## 3.2 Tạo môi trường ảo

**Môi trường ảo (virtual environment)** là một "hộp riêng" chứa thư viện của dự án này, không lẫn với dự án khác trên máy.

```bash
cd backend
python -m venv venv
```

Kích hoạt:

```bash
# Windows (PowerShell)
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

✅ **Thành công khi:** đầu dòng lệnh xuất hiện chữ `(venv)`.

> 💡 **Nhớ:** mỗi lần mở Terminal mới để làm việc với backend, phải kích hoạt lại môi trường ảo. Quên bước này là **nguyên nhân số một** của lỗi "không tìm thấy thư viện".

---

## 3.3 Cài thư viện

```bash
pip install -r requirements.txt
```

✅ **Thành công khi:** chạy xong không có dòng `ERROR`.

---

## 3.4 Tạo file cấu hình

```bash
# Windows
copy ..\.env.example .env
# macOS / Linux
cp ../.env.example .env
```

M�� file `.env` vừa tạo, điền các giá trị còn trống.

Tự sinh `JWT_SECRET` bằng lệnh:
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

> 🔑 Khoá API (LLM, Google) do **nhóm trưởng cấp**, hỏi trong nhóm chat. Đừng tự đăng ký lung tung.
> Giải thích từng biến: xem `04-GIAI-THICH-ENV.md`.

---

## 3.5 Chạy server

```bash
uvicorn app.main:app --reload
```

M�� trình duyệt: **http://localhost:8000/docs**

✅ **Thành công khi:** thấy trang tài liệu API tự động (nền trắng, có nút "Try it out"), trong đó có endpoint **`GET /health`**.

Bấm thử "Try it out" → "Execute" ở `/health`, phải nhận về:
```json
{ "status": "ok", "service": "lexguard-ai-backend", "environment": "development" }
```

> 💡 Trang `/docs` **cực kỳ hữu ích**: nó tự sinh từ code, ai cũng mở được để xem server hiện có API nào và thử gọi ngay trên trình duyệt. Không cần đi hỏi nhau "API xong chưa".

> 📌 **Sprint 0 chỉ có `/health` và `/` là bình thường.** Các nhóm endpoint thật (auth, contracts, analysis...) sẽ được bật dần ở Sprint 1 — xem phần "GẮN ROUTER" đã comment sẵn cuối file `app/main.py`.

---

## 3.6 OCR cho ảnh hợp đồng

Sau khi lấy đủ mã nguồn và cài các thư viện Python, backend có thể đọc ảnh tiếng Việt và tiếng Anh. PyMuPDF cung cấp Tesseract tích hợp, còn mã nguồn đi kèm dữ liệu `vie` và `eng`. [Tài liệu PyMuPDF](https://pymupdf.readthedocs.io/en/latest/installation.html#enabling-integrated-ocr-support)

Chọn lệnh cài phù hợp trong thư mục `backend`.

```bash
pip install -r requirements.txt
```

```bash
pip install .
```

```bash
uv sync --extra gpu
```

Lệnh `uv` ở trên dùng cấu hình GPU đã khai báo trong `pyproject.toml`. OCR ảnh dùng CPU ở cả hai cách cài. Nếu cần thêm ngôn ngữ, đặt `OCR_LANGUAGE` và `TESSDATA_PREFIX` trong `backend/.env` để trỏ tới bộ `.traineddata` tương ứng. Mặc định `OCR_LANGUAGE=vie+eng`.

New scan nhận PDF, DOCX, JPG/JPEG, PNG, HEIC/HEIF và DNG, tối đa 10 MB mỗi tệp.

---

## PHẦN 3B — CÔNG CỤ RIÊNG CHO AI DEV (GraphRAG)

> **Chỉ AI Dev cần làm**, sau khi đã xong Phần 3.

### 3B.1 Kiểm tra thư viện đã cài

Các thư viện GraphRAG nằm sẵn trong `requirements.txt`, nhưng nên kiểm tra riêng vì chúng khá nặng và hay lỗi khi cài:

```bash
cd backend
source venv/bin/activate      # Windows: venv\Scripts\activate

python -c "import faiss; print('FAISS OK')"
python -c "from sentence_transformers import SentenceTransformer; print('sentence-transformers OK')"
python -c "import neo4j; print('neo4j driver OK')"
```

✅ **Thành công khi:** cả ba dòng đều in ra `OK`.

**Nếu `faiss` báo lỗi khi cài:**
```bash
pip install faiss-cpu --no-cache-dir
```
*Cài bản `faiss-cpu`, **không** cài `faiss-gpu` (cần card NVIDIA và cấu hình phức tạp, không cần cho đồ án).*

### 3B.2 Tải mô hình embedding về máy (lần đầu, cần mạng)

M� hình tự tải lần đầu chạy (~100MB), nên chạy thử trước cho chắc:

```bash
python -c "
from sentence_transformers import SentenceTransformer
m = SentenceTransformer('all-MiniLM-L6-v2')
v = m.encode('Thời gian thử việc là 90 ngày')
print('Mô hình đã tải. Kích thước vector:', len(v))
"
```

✅ **Thành công khi:** in ra `Kích thước vector: 384`.

> 💰 **Hoàn toàn miễn phí** — mô hình chạy tại máy, không gọi API. Các lần sau không cần mạng.

### 3B.3 ⚠️ Kiểm thử quan trọng nhất — chất lượng tiếng Việt

**Làm ngay trong tuần đầu, đừng để muộn.** Mô hình `all-MiniLM-L6-v2` huấn luyện chủ yếu trên tiếng Anh, phải kiểm tra xem nó hiểu tiếng Việt tới đâu:

```bash
python -c "
from sentence_transformers import SentenceTransformer, util
m = SentenceTransformer('all-MiniLM-L6-v2')

cau_hoi = 'thời gian thử việc của người lao động'
cac_dieu_luat = [
    'Thời gian thử việc không quá 60 ngày đối với công việc có chức danh nghề',
    'Mức lương tối thiểu vùng được Chính phủ quy định',
    'Người sử dụng lao động phải đóng bảo hiểm xã hội'
]

v_hoi = m.encode(cau_hoi)
for dl in cac_dieu_luat:
    diem = util.cos_sim(v_hoi, m.encode(dl)).item()
    print(f'{diem:.3f} — {dl[:50]}')
"
```

✅ **Đạt:** dòng về *thử việc* có điểm **cao nhất** (cách biệt rõ với hai dòng kia).
❌ **Không đạt:** ba dòng điểm gần bằng nhau, hoặc dòng sai lại cao nhất.

**Nếu không đạt — đổi mô hình (chỉ sửa 1 dòng trong `.env`, không sửa code):**
```
EMBEDDING_MODEL=paraphrase-multilingual-MiniLM-L12-v2
EMBEDDING_DIMENSION=384
```

> ⚠️ **Đây là rủi ro kỹ thuật lớn nhất của Track B.** Phát hiện ở tuần 1 thì đổi mô hình mất 10 phút. Phát hiện ở Sprint 4 (khi đo độ chính xác) thì phải dựng lại toàn bộ chỉ mục và chạy lại tất cả thí nghiệm — mất vài ngày.

### 3B.4 Đọc đặc tả trước khi code

Trước khi viết dòng code GraphRAG đầu tiên, **đọc hết** `docs/thiet-ke/GRAPHRAG_SPEC.md`. Tài liệu đó đã chốt sẵn: node có thuộc tính gì, quan hệ nào dùng, mở rộng mấy bước, gộp kết quả ra sao — **không phải tự quyết định**.

---
---

# PHẦN 4 — TẠO BẢNG TRONG DATABASE (ALEMBIC)

> **Chỉ Backend Dev + AI Dev cần.** Admin Dev và Mobile Dev bỏ qua phần này.
> Đặt riêng vì đây là thứ **làm đi làm lại nhiều lần trong suốt dự án**, không phải cài một lần là xong.

Đến đây bạn đã có một PostgreSQL **trống rỗng** chạy trong Docker (chưa có bảng nào). Phần này hướng dẫn tạo bảng đúng theo `docs/thiet-ke/DATABASE_ERD_LexGuardAI.md`.

> ⚠️ **Không tự gõ lệnh SQL `CREATE TABLE` bằng tay.** Cả nhóm dùng chung công cụ **Alembic** để mọi máy có cấu trúc bảng giống hệt nhau. Gõ tay sẽ khiến máy bạn lệch với máy đồng đội mà không ai biết.

## 4.1 Cách hoạt động (đọc trước khi làm)

```
Bước 1: Ai đó viết Model          (app/models/user.py — khai báo bảng users
                                    bằng code Python, giống hệt ERD)
              ↓
Bước 2: Sinh file công thức       alembic revision --autogenerate -m "..."
              ↓                   (Alembic tự so sánh Model với database,
                                    thấy thiếu bảng nào thì viết ra một file)
M��t file mới xuất hiện trong
backend/alembic/versions/
              ↓
Bước 3: Chạy file công thức đó    alembic upgrade head
              ↓
Database THẬT SỰ có bảng
```

**Bước 1 chỉ làm MỘT LẦN cho mỗi bảng** — do người phụ trách bảng đó viết. **Bước 2 và 3 thì MỌI NGƯỜI đều làm** mỗi khi `git pull` về thấy có file công thức mới.

---

## 4.2 Nếu bạn là người viết Model lần đầu (thường là Backend Dev, Sprint 1)

**1. Khai báo bảng trong Model.** Mở đúng file (ví dụ `app/models/user.py` cho bảng `users`), viết class Python mô tả bảng — tên cột, kiểu dữ liệu, khoá chính/khoá ngoại — **copy đúng y hệt** những gì ghi trong `DATABASE_ERD_LexGuardAI.md`. Không tự thêm bớt cột.

**2. Cho Alembic "nhìn thấy" Model đó.** Mở `backend/alembic/env.py`, thêm dòng `import` trỏ tới file Model vừa viết (đã có sẵn khung, chỉ cần bỏ dấu `#`).

**3. Sinh file công thức tự động:**
```bash
alembic revision --autogenerate -m "tao bang users"
```

**4. Mở file vừa sinh ra, đọc lại bằng mắt** — kiểm tra đúng ý mình chưa (Alembic đoán khá tốt nhưng không phải lúc nào cũng hoàn hảo).

**5. Áp dụng vào database:**
```bash
alembic upgrade head
```

**6. Kiểm tra bảng đã có chưa:**
```bash
docker compose exec db psql -U lexguard -d lexguard -c "\dt"
```
✅ **Thành công khi:** thấy tên bảng `users` trong danh sách.

**7. Commit file công thức** (trong `alembic/versions/`) lên Git kèm Model vừa viết, rồi **báo trong nhóm** — vì bước tiếp theo mọi người đều phải làm.

---

## 4.3 Nếu bạn KHÔNG phải người viết Model (trường hợp thường gặp nhất)

M��i khi `git pull` về thấy có file mới trong `backend/alembic/versions/`, chạy đúng một lệnh:

```bash
alembic upgrade head
```

Lệnh này tự nhận ra "có công thức mới mà máy mình chưa chạy", áp dụng vào database **trên máy bạn** — không đụng gì tới database người khác.

> 💡 Coi `alembic upgrade head` giống như `git pull` — nhưng dành cho **cấu trúc database** thay vì code.

---

## 4.4 Nếu Sprint 0 bạn thấy `alembic/versions/` vẫn trống

**Bình thường** — nghĩa là chưa ai viết Model nào cả. Không cần chạy gì thêm; quay lại phần này khi có Model đầu tiên (thường ngay đầu Sprint 1).

---
---

# PHẦN 5 — APP DI ĐỘNG (FLUTTER + ANDROID STUDIO)

> **Dành cho: Mobile Dev.** Làm xong Phần 1 rồi mới làm phần này.
> Không cần cài Python hay Node.js.
> ⏱️ Phần này lâu nhất (~2 giờ) vì Android Studio và Android SDK tải rất nặng (vài GB). Cắm sạc, nối mạng ổn định.

## 5.1 Cài Flutter SDK

- Làm theo hướng dẫn chính thức: https://docs.flutter.dev/get-started/install
- **Windows:** giải nén Flutter vào thư mục **không có dấu cách và không có tiếng Việt**, ví dụ `C:\src\flutter`. ❌ Tránh `C:\Program Files\` và `C:\Users\Tên Của Bạn\`.
- Thêm `flutter\bin` vào biến môi trường **PATH**.

```bash
flutter --version
```

✅ **Thành công khi:** hiện phiên bản Flutter (cần **3.3.0 trở lên** theo `pubspec.yaml` của dự án).

---

## 5.2 Cài Android Studio

Cần để có **Android SDK** và **trình giả lập** (máy ảo Android).

- Tải tại: https://developer.android.com/studio
- Cài bằng lựa chọn mặc định (**Standard**) — nó tự tải Android SDK về.

✅ **Thành công khi:** mở được Android Studio tới màn hình chào (Welcome screen).

---

## 5.3 Cài plugin Flutter và Dart trong Android Studio

Không có hai plugin này thì Android Studio không hiểu code Dart, không có nút Run cho Flutter.

1. Mở Android Studio → màn hình Welcome → **Plugins** (hoặc **Settings → Plugins**)
2. Tab **Marketplace** → tìm **"Flutter"** → **Install**
3. Nó sẽ hỏi cài kèm **Dart** → đồng ý
4. **Restart IDE** khi được hỏi

✅ **Thành công khi:** ở màn hình Welcome xuất hiện mục **"New Flutter Project"**.

---

## 5.4 Cài Android SDK Command-line Tools (bước hay bị bỏ sót)

Thiếu bước này, `flutter doctor` sẽ báo lỗi về Android licenses.

1. Android Studio → **Settings** → **Languages & Frameworks** → **Android SDK**
2. Sang tab **SDK Tools**
3. Tick vào **Android SDK Command-line Tools (latest)**
4. Bấm **Apply** → chờ tải xong

---

## 5.5 Chấp nhận Android licenses

```bash
flutter doctor --android-licenses
```

Gõ `y` rồi Enter cho **từng** giấy phép hiện ra (có vài cái).

---

## 5.6 Kiểm tra tổng thể

```bash
flutter doctor
```

✅ **Thành công khi:** ba mục sau có dấu ✓:
```
[✓] Flutter
[✓] Android toolchain - develop for Android devices
[✓] Android Studio
```

> 💡 Mục `[✗] Chrome` hoặc `[!] Visual Studio` **không sao** — dự án này chỉ làm app Android, không làm web/desktop.

Nếu mục nào còn ✗, `flutter doctor` in ra luôn cách sửa ngay bên dưới — đọc kỹ dòng đó trước khi hỏi nhóm.

---

## 5.7 Tạo máy ảo Android (Emulator)

1. Android Studio → **Device Manager** (biểu tượng điện thoại ở thanh bên phải)
2. **Create Device** → chọn **Pixel 6** (hoặc Pixel bất kỳ) → **Next**
3. Chọn system image: **API 34 (Android 14)** → bấm **Download** nếu chưa có → **Next** → **Finish**
4. Bấm nút ▶ để khởi động máy ảo

✅ **Thành công khi:** một màn hình điện thoại Android hiện lên trên máy tính.

### ⚠️ Máy ảo không khởi động được?

Emulator **cần virtualization giống Docker**. Nếu đã làm mục 1.2 ở Phần 1 thì thường đã ổn. Nếu vẫn lỗi:
- Kiểm tra lại Task Manager → Performance → CPU → **Virtualization: Enabled**
- Windows: đảm bảo đã bật **Virtual Machine Platform** (lệnh PowerShell ở mục 1.2)

> 💡 **Không có máy ảo cũng làm việc được:** cắm **điện thoại Android thật** qua cáp USB, bật **Developer options** → **USB debugging** trong Cài đặt điện thoại. Cách này thậm chí nhanh hơn emulator trên máy yếu.

---

## 5.8 Mở dự án trong Android Studio — ĐÚNG CÁCH

> ⚠️ **Đây là chỗ sai phổ biến nhất.**

**Mở thư mục `mobile/`, KHÔNG mở thư mục gốc `lexguard-ai/`.**

```
❌ SAI:  File → Open → chọn  lexguard-ai/
✅ ĐÚNG: File → Open → chọn  lexguard-ai/mobile/
```

**Vì sao:** Android Studio nhận diện một project Flutter bằng file `pubspec.yaml` nằm ngay thư mục gốc được mở. Mở `lexguard-ai/` thì nó không thấy file đó (vì `pubspec.yaml` nằm trong `mobile/`), nên sẽ coi đây là project thường — không có nút Run, không nhận Dart, báo lỗi lung tung.

Sau khi mở đúng, Android Studio sẽ tự chạy `pub get` và hiện thanh chọn thiết bị ở góc trên bên phải.

---

## 5.9 Sinh thư mục `android/` và `ios/` (BẮT BUỘC — làm một lần)

Repo chỉ chứa code Dart (`lib/`), **chưa có thư mục nền tảng** `android/`. Thiếu nó thì `flutter run` không build được APK.

Ở thư mục `mobile/`:

```bash
cd mobile
flutter create .
```

*Dấu chấm nghĩa là "tạo ngay tại thư mục hiện tại". Lệnh này chỉ **thêm** những gì còn thiếu (`android/`, `ios/`, file cấu hình build) — **không xoá** `lib/` hay `pubspec.yaml` đang có.*

> ⚠️ **Sau khi chạy, kiểm tra ngay `pubspec.yaml`** xem còn đủ các dependency (`http`, `provider`, `flutter_dotenv`...) không. Nếu bị rút gọn, khôi phục bằng:
> ```bash
> git checkout pubspec.yaml
> ```

✅ **Thành công khi:** thư mục `mobile/` xuất hiện thêm `android/` và `ios/`.

> 📌 **Người làm bước này commit `android/` lên Git** để các thành viên khác clone về không phải làm lại. Nếu bạn clone về mà đã thấy sẵn thư mục `android/` thì **bỏ qua mục 5.9 này**.

---

## 5.10 Cài thư viện của dự án

```bash
cd mobile
flutter pub get
```

✅ **Thành công khi:** hiện `Got dependencies!`, không có dòng đỏ.

---

## 5.11 Tạo file cấu hình

```bash
# Windows
copy .env.example .env
# macOS / Linux
cp .env.example .env
```

M�� `.env`, quan trọng nhất là `API_BASE_URL` — **địa chỉ server**:

| Bạn chạy app trên | Điền giá trị |
|---|---|
| Máy ảo Android (emulator) | `http://10.0.2.2:8000/api` |
| Điện thoại thật, chung Wi-Fi | `http://192.168.1.XXX:8000/api` (IP máy tính) |

❌ **KHÔNG dùng `localhost`** — với điện thoại, "localhost" nghĩa là chính điện thoại đó, không phải máy tính của bạn.

> Giải thích kỹ hơn: xem mục "Địa chỉ server" trong `04-GIAI-THICH-ENV.md`. Đây là chỗ người mới hay sai nhất.

---

## 5.12 Chạy app

Bật máy ảo trước, rồi:

```bash
flutter run
```

Hoặc bấm nút ▶ **Run** trong Android Studio.

✅ **Thành công khi:** app hiện lên máy ảo với dòng chữ **"Cài đặt thành công"**.

> 💡 Lần build đầu tiên rất lâu (Gradle tải dependency, có thể 5–15 phút). Các lần sau nhanh hơn nhiều. Đừng tắt giữa chừng.

---
---

# PHẦN 6 — LỖI THƯỜNG GẶP

## 6.1 Chung (mọi vai trò)

| Lỗi | Nguyên nhân | Cách sửa |
|---|---|---|
| `Cannot connect to the Docker daemon` | Docker Desktop chưa mở | Mở ứng dụng Docker Desktop lên |
| `Virtualization support not detected` | CPU chưa bật ảo hoá | Xem mục **1.2** |
| `port is already allocated` | Cổng 5432/7474/6379 đang bị chiếm | Tắt chương trình đang dùng cổng đó, hoặc đổi cổng trong `docker-compose.yml` |

## 6.2 Web admin

| Lỗi | Nguyên nhân | Cách sửa |
|---|---|---|
| `Could not read package.json` | Đang đứng sai thư mục | `cd admin` rồi chạy lại |
| `npm install` lỗi lung tung | Thư viện tải hỏng | Xoá `node_modules/` và `package-lock.json`, chạy `npm install` lại |
| Vào `/login` ra 404 | File đặt sai chuẩn App Router | Phải là `src/app/login/page.tsx` — xem mục **2.5** |
| Trang trắng, console báo lỗi component | File `page.tsx` thiếu `export default` | Thêm `export default function ...` |
| Port 3000 đã bị dùng | Chương trình khác đang chiếm | `npm run dev -- -p 3001` |

## 6.3 Backend + AI

| Lỗi | Nguyên nhân | Cách sửa |
|---|---|---|
| `command not found: python` | Chưa cài hoặc quên tick "Add to PATH" | Cài lại Python, nhớ tick ô đó |
| `ModuleNotFoundError: No module named 'fastapi'` | Quên kích hoạt môi trường ảo | Chạy lại lệnh `activate` ở mục **3.2** |
| `AttributeError: module 'app.main' has no attribute 'app'` | Đang đứng sai thư mục khi chạy uvicorn | Phải `cd backend` rồi mới `uvicorn app.main:app --reload` |
| `connection refused` khi gọi database | Database chưa bật | `docker compose up -d` |
| `Target database is not up to date` | Có file công thức mới chưa chạy | `alembic upgrade head` |
| `Can't locate revision` | File công thức thiếu hoặc database lệch | Hỏi nhóm — thường do ai đó xoá nhầm file trong `alembic/versions/` |
| `relation "users" already exists` | Bảng đã có, chạy lại migration cũ | Thường không sao — kiểm tra bằng `docker compose exec db psql -U lexguard -d lexguard -c "\dt"` |
| Port 8000 đã bị dùng | Chương trình khác đang chiếm | `uvicorn app.main:app --reload --port 8001` |

## 6.4 App mobile

| Lỗi | Nguyên nhân | Cách sửa |
|---|---|---|
| `No pubspec.yaml file found` | Đang đứng sai thư mục | `cd mobile` rồi chạy lại |
| Android Studio không có nút Run / không hiểu Dart | Mở sai thư mục | Mở `mobile/`, không mở `lexguard-ai/` — xem mục **5.8** |
| `No Android SDK found` | Chưa cài Android Studio xong | Xem mục **5.2**–**5.4** |
| `Android license status unknown` | Chưa chấp nhận license | `flutter doctor --android-licenses` |
| `No devices found` | Chưa bật máy ảo | Device Manager → bấm ▶ |
| Emulator không khởi động | Chưa bật virtualization | Xem mục **1.2** và **5.7** |
| `Gradle task assembleDebug failed` | Build lần đầu lỗi vặt | `flutter clean` rồi `flutter pub get`, chạy lại |
| App báo lỗi mạng khi gọi API | Sai `API_BASE_URL` | Emulator phải dùng `10.0.2.2`, không dùng `localhost` — mục **5.11** |
| Thiếu thư mục `android/` | Chưa chạy `flutter create .` | Xem mục **5.9** |

---
---

# PHẦN 7 — MỖI NGÀY BẮT ĐẦU LÀM VIỆC

Sau khi đã cài xong một lần, mỗi ngày chỉ cần:

```bash
# 1. Bật database (nếu đã tắt máy)
docker compose up -d

# 2. Lấy code mới nhất của nhóm
git pull origin main
```

Rồi chạy phần mình phụ trách:

**Admin Dev**
```bash
cd admin
npm install        # chỉ khi package.json vừa thay đổi
npm run dev
```

**Backend / AI Dev**
```bash
cd backend
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt   # chỉ khi requirements.txt vừa thay đổi
alembic upgrade head              # chỉ khi có file mới trong alembic/versions/
uvicorn app.main:app --reload
```

**Mobile Dev**
```bash
cd mobile
flutter pub get    # chỉ khi pubspec.yaml vừa thay đổi
flutter run
```

> 💡 Nếu `git pull` về thấy `requirements.txt`, `package.json` hoặc `pubspec.yaml` có thay đổi, nhớ chạy lại lệnh cài thư viện tương ứng — vì có người vừa thêm thư viện mới.

> ⚠️ **Mobile Dev và Admin Dev:** muốn thử gọi API thật thì cần **backend đang chạy trên máy mình** (làm Phần 3), hoặc dùng địa chỉ server chung mà nhóm trưởng cấp.
