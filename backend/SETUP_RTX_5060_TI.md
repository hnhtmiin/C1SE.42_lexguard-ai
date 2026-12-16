# Cập nhật LexGuard AI trên máy backend RTX 5060 Ti 16 GB

Hướng dẫn dành cho máy đã chạy backend. Ví dụ dùng Windows PowerShell và Python 3.12. Giữ nguyên môi trường cũ để có thể quay lại. Nếu máy dùng Linux, thay bước tạo môi trường bằng `python3.12 -m venv .venv-ocr`, sau đó `source .venv-ocr/bin/activate` và dùng `python` thay cho `& $py`.

## 1. Kiểm tra mã nguồn và driver

Từ thư mục gốc repo, sau khi pull đúng nhánh có bản cập nhật, chạy

```powershell
git log -1 --oneline
git ls-files backend/app/services/ocr_gpu.py
nvidia-smi
py -0p
```

Nếu không thấy đường dẫn `ocr_gpu.py`, kiểm tra lại nhánh hoặc commit. Nếu không thấy RTX 5060 Ti, kiểm tra driver NVIDIA trước khi cài. Dùng driver hỗ trợ CUDA 12.8 hoặc mới hơn.

Nếu dự án đang dùng Docker Compose cho PostgreSQL, Redis và Neo4j, chạy `docker compose up -d` và `docker compose ps` ở thư mục gốc. Giữ các dịch vụ ngoài Docker đang dùng nếu máy đã cấu hình riêng. Bản cập nhật OCR này không thêm migration. Nếu lần pull có cả thay đổi DB khác, kiểm tra `alembic current` và `alembic heads` trước khi áp dụng migration theo quy trình của nhóm.

## 2. Tạo môi trường GPU riêng

```powershell
Set-Location backend
py -3.12 -m venv .venv-ocr
$py = ".\.venv-ocr\Scripts\python.exe"
& $py -m pip install --upgrade pip
& $py -m pip install torch==2.11.0 torchvision==0.26.0 --index-url https://download.pytorch.org/whl/cu128
& $py -m pip install -r requirements.txt easyocr==1.7.2
& $py -m pip check
& $py -c "import torch, torchvision, cv2; print(torch.__version__, torch.version.cuda); assert torch.cuda.is_available(), 'CUDA unavailable'; print(torch.cuda.get_device_name(0)); print(torch.ones(1,device='cuda').sum().item())"
```

Kiểm tra tên GPU và kết quả phép tính `1.0`. Nếu hiện `+cpu`, kiểm tra `& $py -m pip show torch` và cài lại đúng bản [PyTorch cu128](https://pytorch.org/get-started/previous-versions/) trong môi trường mới. Không thay thư viện của backend đang phục vụ người dùng.

## 3. Cấu hình backend/.env

Giữ nguyên file hiện có, đặc biệt là kết nối DB, JWT, LLM và đường dẫn dữ liệu. Nếu chưa có file thì sao chép `../.env.example` thành `.env` và điền các thiết lập riêng của máy. Sửa từng biến tại chỗ, tránh khai báo trùng.

```dotenv
OCR_LANGUAGE=vie
OCR_FEATURES=auto,cuda
OCR_PSM=3
OCR_GPU_BATCH_SIZE=16
OCR_GPU_CANVAS_SIZE=2560
```

Nếu Tesseract đang chạy tốt, giữ cấu hình đường dẫn cũ. Khi cài mới, dùng `TESSERACT_CMD=tesseract`, để trống `TESSDATA_PREFIX` và `OCR_TESSDATA_BEST` để tự tìm. Biến `OCR_PROVIDER` cũ không bật CUDA. Không đưa .env, môi trường Python, mô hình hay ảnh hợp đồng lên Git.

## 4. Cài OCR dự phòng và tải mô hình GPU

Chạy từ thư mục backend trong cùng cửa sổ PowerShell. Cần Internet cho lần tải đầu. Trên Windows, script dùng WinGet nếu chưa có Tesseract.

```powershell
& $py setup_ocr.py
& $py setup_ocr.py --check
& $py setup_ocr.py --best-vie
& $py -m app.services.ocr_gpu
& $py -c "from app.services.ocr_service import configured_ocr; c=configured_ocr(); print(c.flags,c.language,c.gpu_batch_size,c.gpu_canvas_size); assert 'cuda' in c.flags"
```

Mong đợi `Tesseract is ready`, `CUDA OCR ready` và cờ `cuda`. Hai thư mục `.ocr/easyocr` và `.ocr/tessdata_best` cần được giữ lại trên máy. Nếu backend chạy bằng tài khoản dịch vụ, tài khoản đó cần đọc được mô hình.

## 5. Kiểm tra GPU thực sự đọc ảnh

Đặt một ảnh hợp đồng mẫu rõ chữ, không chứa thông tin nhạy cảm, tại `backend/.ocr/test.jpg`. Chạy

```powershell
& $py -c "from pathlib import Path; from app.services.ocr_gpu import usage; from app.services.ocr_service import configured_ocr,read_image_result; r=read_image_result(Path('.ocr/test.jpg').read_bytes(),'.jpg',configured_ocr()); print('Characters:',len(r.text),'GPU used/attempts:',usage()); assert r.text.strip() and usage()[0]>0"
```

Kết quả `(1, 1)` nghĩa là một lượt OCR dùng kết quả GPU. Nếu số đầu là 0, xem log CUDA và thử ảnh rõ hơn. Khi thiếu VRAM, giảm batch xuống 8 rồi khởi động lại. Tesseract có thể trả văn bản ngay cả khi GPU không hoạt động.

Để so sánh độ chính xác và tốc độ, đặt các ảnh vào `.ocr/images`, bản chép đúng cùng tên đuôi .txt UTF-8 vào `.ocr/truth`, rồi chạy `& $py evaluate.py .ocr/images --refs .ocr/truth --compare-cuda`. Xem CER, WER, thời gian, bộ nhớ và số lượt GPU. Batch 16 là mức thử ban đầu.

## 6. Khởi động và kiểm tra API

Nếu đã có dịch vụ quản lý backend, cập nhật đường dẫn Python sang môi trường mới và khởi động lại dịch vụ. Nếu chạy thủ công, dừng tiến trình cũ trên cổng 8000 trước rồi chạy từ backend

```powershell
& $py -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1
```

Chỉ dùng địa chỉ trên trong mạng nội bộ được phép truy cập. Nếu chỉ kiểm tra tại máy, dùng `127.0.0.1`. Mở PowerShell thứ hai và chạy

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
nvidia-smi
```

API cần trả `status = ok`. Dùng app tải thử một trang và kiểm tra log server. Để tắt GPU, đổi về `OCR_FEATURES=auto` rồi khởi động lại. Nếu mở cửa sổ PowerShell mới, vào lại thư mục backend và gán lại biến `$py`.

## 7. Cập nhật ứng dụng Flutter

Trên máy build mobile, pull cùng phiên bản. Kiểm tra `mobile/.env` có `API_BASE_URL=http://<IP-LAN-máy-BE>:8000/api` khi dùng điện thoại thật trong cùng mạng thử nghiệm. Giữ URL hiện tại nếu đã dùng tên miền HTTPS. Từ thư mục mobile chạy `flutter pub get` rồi `flutter run` hoặc build và cài bản app mới. Màn hình Review & Edit chỉ hiện phần văn bản chỉnh sửa và nút phân tích. Sau khi chụp, chọn Dùng ảnh để thêm vào danh sách hoặc Chụp lại để bỏ ảnh tạm.
