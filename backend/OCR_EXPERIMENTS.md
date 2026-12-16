# Thử nghiệm OCR hợp đồng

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

Backend tự OCR trang PDF thiếu lớp chữ. Khi quét nhiều ảnh trên Android, app gửi một PDF gồm các ảnh theo thứ tự chọn hoặc chụp. Mỗi hồ sơ quét tối đa 12 ảnh. Choose file giới hạn 10 MB cho từng tệp nguồn. Ảnh chụp và PDF ghép bởi app có thể vượt 10 MB. Nếu một trang quét không đọc được, màn Review & edit hiển thị cảnh báo theo trang khi các trang còn lại có chữ.

Upload chạy cục bộ. Ảnh tiền xử lý, vùng cắt và TSV của pytesseract dùng thư mục tạm riêng và được dọn sau khi xử lý. Debug chỉ xuất ảnh khi người chạy evaluator truyền --debug-dir. Dữ liệu tessdata_best và từ điển cần được chuẩn bị cục bộ trước khi chạy.

## Giới hạn và xác nhận

Nắn phối cảnh không khôi phục phần giấy đã mất khỏi khung. Vá lóa làm đều vùng sáng nhỏ, nhưng không khôi phục nét chữ bị mất. OCR lại dòng cần box của lần đọc đầu, nên dòng bị bỏ sót hoàn toàn cần thay cách chia vùng hoặc chụp lại. Confidence dùng để ưu tiên kiểm tra. Một CCCD, MST hoặc số tài khoản hợp lệ về định dạng vẫn có thể sai chữ số. Nếu hai lượt OCR bất đồng về một chuỗi số đang hợp lệ, app đánh dấu để đối chiếu.

Trước khi bấm phân tích, đối chiếu CCCD, MST, số tài khoản, ngày, số tiền, phần bằng chữ và tên riêng với bản gốc. Cảnh báo OCR đi cùng phản hồi upload. Khi mở lại phiên, người dùng vẫn có thể kiểm tra và sửa bản trích xuất.

