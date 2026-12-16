# Thử nghiệm OCR hợp đồng

Xem [hướng dẫn cập nhật máy backend sau khi pull code](SETUP_RTX_5060_TI.md) để cài đặt và kiểm tra GPU.

## GPU NVIDIA trên máy backend

### RTX 5060 Ti 16 GB

Trong môi trường backend thử nghiệm riêng trên Windows hoặc Linux, kiểm tra driver bằng `nvidia-smi`. Ví dụ cài wheel CUDA 12.8 theo [PyTorch](https://pytorch.org/get-started/previous-versions/), trước bước cài EasyOCR bên dưới.

~~~shell
python -m pip install torch==2.11.0 torchvision==0.26.0 --index-url https://download.pytorch.org/whl/cu128
~~~

Để thử trên GPU 16 GB, đặt hai biến sau trong .env trước khi chạy `--compare-cuda`. Cờ đo tự bật CUDA cho lượt so sánh. Chưa cần bật CUDA cho dịch vụ.

~~~dotenv
OCR_GPU_BATCH_SIZE=16
OCR_GPU_CANVAS_SIZE=2560
~~~

So sánh batch 8 và 16 cùng kích thước ảnh, sau đó thử 3200 px cho trang có chữ nhỏ. Batch là số vùng chữ mỗi lượt nhận dạng. Giá trị peak là bộ nhớ cấp phát cao nhất của PyTorch trong tiến trình đo, không bao gồm các ứng dụng khác. Kiểm tra cả số lượt dùng GPU để phát hiện chuyển về CPU.

Tùy chọn `cuda` dùng EasyOCR tiếng Việt và Anh qua PyTorch. Giữ cấu hình mặc định khi chưa đo hiệu năng. Chạy trong môi trường thử nghiệm riêng có các phụ thuộc backend. Kiểm tra `nvidia-smi`, rồi cài cặp torch và torchvision cho CUDA theo [bộ chọn PyTorch](https://pytorch.org/get-started/locally/) phù hợp driver và hệ điều hành. Từ thư mục backend chạy với Python của môi trường đó:

~~~shell
python -m pip install easyocr==1.7.2
python -m pip check
python -c "import torch, torchvision; assert torch.cuda.is_available(); print(torch.cuda.get_device_name(0), torch.version.cuda)"
python -m app.services.ocr_gpu
python evaluate.py .ocr/images --refs .ocr/truth --compare-cuda
~~~

Lệnh khởi tạo tải trọng số vào `.ocr/easyocr`. Giữ thư mục này khi triển khai. Máy chủ không tải mô hình trong lúc xử lý hợp đồng. Mỗi tiến trình nạp riêng một mô hình, nên bắt đầu với một worker cho mỗi GPU. [EasyOCR](https://www.jaided.ai/easyocr/documentation/) đọc từng nhóm 8 vùng chữ. Tiền xử lý và kiểm tra trường số vẫn chạy CPU. Khi thiếu CUDA, thiếu mô hình, lỗi suy luận hoặc đa số dòng dưới 0,45, Tesseract xử lý thay. Nhánh GPU thành công không chạy lượt kiểm tra chéo của Tesseract.

Đo cùng ảnh thật, so sánh CER, WER, trường số, thời gian và số lượt thực sự dùng GPU. Thời gian gồm nạp mô hình lần đầu. Công cụ trả mã lỗi khi không dùng được kết quả GPU nào. Nếu kết quả phù hợp, đặt `OCR_FEATURES=auto,cuda` trong .env và khởi động lại backend. Đổi về `OCR_FEATURES=auto` để tắt.

## Mặc định cho hợp đồng tiếng Việt

Chế độ auto bật `paper-focus` trước khi xác định chiều chữ. Khi phát hiện một tờ giấy sáng chiếm phần lớn vùng giữa ảnh trên nền tối hơn, chương trình cắt nền, nắn phối cảnh nếu đủ bốn góc và giữ nguyên tỷ lệ khi giấy bị khuất mép. Nếu thiếu tương phản hoặc không xác định được vùng giấy, ảnh được giữ nguyên. Ảnh debug `00-gray` cho thấy vùng được chọn. Không cần bật thêm `perspective` vì có thể cắt lần hai.

Backend dùng `OCR_FEATURES=auto`, `OCR_LANGUAGE=vie` và `OCR_PSM=3` khi không có cấu hình ghi đè.
Để cài mô hình trên máy khác, chạy từ thư mục backend có Tesseract CLI và môi trường Python của dự án.

~~~powershell
.\venv\Scripts\python.exe setup_ocr.py --best-vie
.\venv\Scripts\python.exe evaluate.py 'D:\ocr-ab\images' --refs 'D:\ocr-ab\truth' --live
~~~

Mô hình nằm ngoài Git trong `.ocr/tessdata_best`. Lệnh cài kiểm tra SHA-256.
Chế độ auto dùng mô hình best khi có đủ ngôn ngữ, nếu thiếu sẽ dùng mô hình thường kèm điều chỉnh kích thước chữ.
Khi thiếu CLI, cấu hình mặc định dùng OCR tích hợp, không có TSV và các lượt đọc lại.
Với hợp đồng song ngữ có thể đặt `OCR_LANGUAGE=vie+eng`. Để khôi phục cấu hình trước đây, đặt thêm `OCR_FEATURES=` và `OCR_PSM=3`. Khởi động lại backend sau khi đổi biến môi trường.

Auto kiểm tra chất lượng, chỉnh nghiêng, chuẩn hóa NFC và kiểm tra trường số. Khi trang trống hoặc có dòng dưới 75 điểm tin cậy, worker thử cách chia vùng khác. Dòng yếu và vùng mã số được đọc lại trong giới hạn thời gian. Nếu số liệu hoặc từ khóa như “không” thay đổi, ứng dụng giữ bản đầu và cảnh báo. Chỉ bật `numeric-cleanup` riêng nếu muốn cho phép sửa số tự động.

Tùy chọn `--live` so sánh cấu hình backend với baseline của công cụ (tắt tự xoay). Đo trên ảnh thực tế và đối chiếu cả CER, WER, trường số và thời gian.

## Chẩn đoán

1. Ảnh đi thẳng vào OCR sau khi xoay EXIF và chuyển xám. Vật thể và bóng quanh giấy ảnh hưởng đến việc chia vùng. Ảnh mẫu còn mất mép bên, nên không thể giả định có đủ bốn góc.
2. Pipeline cũ thiếu nắn phối cảnh, deskew và giảm bóng. Giới hạn cạnh dài ở 4096 px cũng không đưa chữ về kích thước thích hợp.
3. Dữ liệu đi kèm thuộc tessdata_fast. Pipeline cũ trả văn bản sau một lần nhận dạng. TSV giúp lấy box và confidence để thử lại từng vùng.
4. Các trường quan trọng trước đây đi thẳng vào trình sửa văn bản. Chương trình chưa chỉ ra ngày sai hoặc nhóm số cần đối chiếu.

## Chạy A/B trên máy

Chạy từ thư mục backend trong môi trường Python của dự án. Cài Tesseract executable cục bộ để chạy nhánh pytesseract. Baseline dùng Tesseract theo cách gọi cũ với cờ no-auto-orient. Cấu hình thử mặc định tìm dòng chữ bị xoay ngang sau khi đọc EXIF, cắt nền ngoài giấy và thử xoay 90° theo hai hướng. Nếu chưa chọn tiền xử lý, nhánh này tăng kích thước chữ và dùng CLAHE nhẹ. Mỗi ảnh có một tệp cùng tên đuôi .txt mã hóa UTF-8 chứa bản chép đúng. Có thể đặt đáp án ở thư mục riêng qua --refs. Đặt ảnh và đáp án ngoài Git.

~~~powershell
.\venv\Scripts\python.exe evaluate.py 'D:\ocr-ab\images' --refs 'D:\ocr-ab\truth'
~~~

Mỗi lần chạy có baseline. Cấu hình tùy chỉnh có dạng tên=cờ,cờ,psm:4,lang:vie. CER/WER tính trên cả tập sau NFC và gộp khoảng trắng. Cột đúng/sai của mỗi trường đếm số tài liệu có toàn bộ danh sách giá trị khớp theo thứ tự. Tài liệu không có trường ở cả hai phía không tính điểm. Giá trị thiếu hoặc xuất hiện thêm làm tài liệu không khớp. Bộ đo nhận dạng cùng một tập nhãn trong đáp án và kết quả. Các dấu phân nhóm hợp lệ được chuẩn hóa, còn dấu hai chấm chèn vào CCCD bị tính sai.

### Thứ tự thử

1. So sánh baseline với tsv để tách tác động của nhánh nhận dạng khỏi tác động của tiền xử lý.
2. Thêm lần lượt perspective, deskew và quality. Kiểm tra từng ảnh trung gian để bảo đảm cắt trang không mất dòng. Thử no-exif nếu cần đo ảnh hưởng của metadata xoay.
3. Thêm từng cờ glare, background, clahe, scale và unsharp. So sánh ảnh xám với adaptive bằng cách thay đúng một cờ. CLAHE dùng clipLimit 2.0. Scale nhắm chữ khoảng 35 px, giới hạn chiều rộng 2500 px và chiều cao 4200 px. Ảnh nhỏ có thể không đạt cả mục tiêu kích thước lẫn độ nét.
4. Giữ tiền xử lý giống nhau và thử PSM 3, 4, 6. PSM 3 tự chia vùng, PSM 4 phù hợp để thử cột văn bản chính, PSM 6 giả định một khối đồng nhất. Thử riêng preserve-spaces, line-retry và digit-retry.
5. So sánh vie với vie+eng, sau đó tessdata_fast đi kèm với tessdata_best cục bộ. Khi so dữ liệu ngôn ngữ, giữ nguyên lang. Cờ best yêu cầu thư mục --best-data có tệp traineddata cho từng ngôn ngữ đã chọn.
6. Thử user-words và user-patterns riêng. Dùng tệp UTF-8 có một từ hoặc một mẫu mỗi dòng. Ví dụ từ Duẩn. Ví dụ mẫu CCCD là chuỗi \d lặp 12 lần. Cuối cùng đo tác động của từng cờ nfc, spacing, numeric-cleanup, validate và headers.

~~~powershell
.\venv\Scripts\python.exe evaluate.py 'D:\ocr-ab\images' --refs 'D:\ocr-ab\truth' --config 'tsv=tsv' --config 'paper=tsv,perspective' --config 'gray=tsv,perspective,deskew,background,scale,psm:4' --config 'adaptive=tsv,perspective,deskew,background,scale,adaptive,psm:4' --debug-dir 'D:\ocr-ab\intermediate'

.\venv\Scripts\python.exe evaluate.py 'D:\ocr-ab\images' --best-data 'D:\models\tessdata_best' --config 'fast=tsv,perspective,deskew,background,scale,psm:4,lang:vie' --config 'best=tsv,best,perspective,deskew,background,scale,psm:4,lang:vie'
~~~

## Bật trên backend sau khi chọn cấu hình

Ví dụ cấu hình thử trong backend/.env. Khởi động lại backend sau khi đổi cấu hình. Đặt OCR_FEATURES=no-auto-orient và OCR_PSM=3 để dùng luồng cũ cho ảnh.

~~~dotenv
OCR_FEATURES=tsv,perspective,deskew,quality,background,scale,preserve-spaces,line-retry,digit-retry,nfc,spacing,numeric-cleanup,validate,headers
OCR_PSM=4
OCR_LANGUAGE=vie+eng
TESSERACT_CMD=tesseract
~~~

Backend tự OCR trang PDF thiếu lớp chữ. Khi quét nhiều ảnh trên Android, app gửi một PDF gồm các ảnh theo thứ tự chọn hoặc chụp. Mỗi hồ sơ quét tối đa 12 ảnh. Choose file giới hạn 10 MB cho từng tệp nguồn. Ảnh chụp và PDF ghép bởi app có thể vượt 10 MB. Backend vẫn trả thông tin chất lượng theo trang. Màn Review & Edit cho phép chỉnh sửa và phân tích trực tiếp, không hiện cảnh báo hoặc yêu cầu xác nhận.

Upload chạy cục bộ. Ảnh tiền xử lý, vùng cắt và TSV của pytesseract dùng thư mục tạm riêng và được dọn sau khi xử lý. Debug chỉ xuất ảnh khi người chạy evaluator truyền --debug-dir. Dữ liệu tessdata_best và từ điển cần được chuẩn bị cục bộ trước khi chạy.

## Giới hạn và xác nhận

Nắn phối cảnh không khôi phục phần giấy đã mất khỏi khung. Vá lóa làm đều vùng sáng nhỏ, nhưng không khôi phục nét chữ bị mất. OCR lại dòng cần box của lần đọc đầu, nên dòng bị bỏ sót hoàn toàn cần thay cách chia vùng hoặc chụp lại. Confidence dùng để ưu tiên kiểm tra. Một CCCD, MST hoặc số tài khoản hợp lệ về định dạng vẫn có thể sai chữ số. Nếu hai lượt OCR bất đồng về một chuỗi số đang hợp lệ, app đánh dấu để đối chiếu.

Trước khi bấm phân tích, đối chiếu CCCD, MST, số tài khoản, ngày, số tiền, phần bằng chữ và tên riêng với bản gốc. Cảnh báo OCR đi cùng phản hồi upload. Khi mở lại phiên, người dùng vẫn có thể kiểm tra và sửa bản trích xuất.

