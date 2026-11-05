"""Sinh bộ hợp đồng mẫu + nhãn ground truth cho task G6.

Chạy một lần (từ `backend/` hoặc bất kỳ đâu):
    .venv/bin/python ../data/scripts/tao_du_lieu_danh_gia.py

Ghi ra:
    data/evaluation/contracts/<contract_id>.txt   — văn bản hợp đồng
    data/evaluation/labels/<contract_id>.json     — nhãn ground truth (định dạng plan G6)

Toàn bộ hợp đồng là VĂN BẢN TỰ SOẠN, không phải hợp đồng thật của ai
(AGENTS.md hard rule #2). Nhãn chỉ trỏ vào 56 Điều đang có trong kho:
    labor 13–48, 62, 91, 95, 96, 97, 98, 99, 105, 106
    civil 472–482
Điều khoản nào không có Điều tương ứng trong kho thì `expected: []`
(dùng để đo ngưỡng "không đủ căn cứ" của RAG_MIN_SCORE).
"""

import json
from pathlib import Path

_GOC = Path(__file__).resolve().parents[2]
_THU_MUC_HOP_DONG = _GOC / "data" / "evaluation" / "contracts"
_THU_MUC_NHAN = _GOC / "data" / "evaluation" / "labels"
_DAI_TRICH_NOI_DUNG = 160


def _d(noi_dung, expected, risk="LOW", vi_pham=False, ghi_chu=""):
    """Một điều khoản: nội dung + các Điều kỳ vọng + mức rủi ro + có vi phạm hay không."""
    return {
        "t": noi_dung,
        "e": expected,
        "r": risk,
        "v": vi_pham,
        "g": ghi_chu,
    }


LAO_DONG = [
    {
        "id": "lao_dong_01",
        "tieu_de": "HỢP ĐỒNG LAO ĐỘNG (số 01/2026/HĐLĐ)",
        "mo_dau": [
            "Bên A (Bên sử dụng lao động): Công ty TNHH Thương mại Minh Phát",
            "Địa chỉ: 25 Lý Thường Kiệt, quận Hoàn Kiếm, thành phố Hà Nội",
            "Người đại diện: Ông Nguyễn Văn Hùng - Chức vụ: Giám đốc",
            "Bên B (Người lao động): Bà Trần Thị Mai, sinh ngày 12/03/1998",
            "Căn cứ Bộ luật Lao động 2019 và nhu cầu sử dụng lao động của Bên A,",
            "Hai bên thống nhất ký kết hợp đồng lao động với các điều khoản sau:",
        ],
        "dieu": [
            _d(
                "Điều 1. Công việc và địa điểm làm việc: Bên B làm nhân viên kế toán tổng hợp tại văn phòng số 25 Lý Thường Kiệt, quận Hoàn Kiếm, thành phố Hà Nội.",
                [("labor", "Điều 21")],
                ghi_chu="nội dung hợp đồng lao động theo Điều 21",
            ),
            _d(
                "Điều 2. Loại hợp đồng: Hợp đồng lao động xác định thời hạn 24 tháng, kể từ ngày 05/01/2026 đến ngày 04/01/2028.",
                [("labor", "Điều 20")],
            ),
            _d(
                "Điều 3. Thời gian thử việc: 60 ngày đối với vị trí kế toán tổng hợp yêu cầu trình độ cao đẳng trở lên.",
                [("labor", "Điều 25")],
            ),
            _d(
                "Điều 4. Tiền lương thử việc: bằng 85% mức lương của công việc theo hợp đồng, tương đương 7.650.000 đồng/tháng.",
                [("labor", "Điều 26")],
            ),
            _d(
                "Điều 5. Mức lương chính thức: 9.000.000 đồng/tháng theo chức danh công việc, không thấp hơn mức lương tối thiểu vùng.",
                [("labor", "Điều 91")],
            ),
            _d(
                "Điều 6. Hình thức trả lương: Bên A trả lương trực tiếp bằng tiền mặt hoặc chuyển khoản vào tài khoản của Bên B.",
                [("labor", "Điều 95"), ("labor", "Điều 96")],
            ),
            _d(
                "Điều 7. Kỳ hạn trả lương: trả một lần vào ngày 05 hằng tháng cho tiền lương của tháng liền trước.",
                [("labor", "Điều 97")],
            ),
            _d(
                "Điều 8. Thời giờ làm việc: 8 giờ/ngày, 48 giờ/tuần, từ thứ Hai đến thứ Sáu và buổi sáng thứ Bảy.",
                [("labor", "Điều 105")],
            ),
            _d(
                "Điều 9. Tiền lương làm thêm giờ: ngày thường 150%, ngày nghỉ hằng tuần 200%, ngày lễ tết 300%, làm việc ban đêm cộng thêm 30%.",
                [("labor", "Điều 98")],
            ),
            _d(
                "Điều 10. Bảo hiểm xã hội, bảo hiểm y tế, bảo hiểm thất nghiệp: hai bên thực hiện theo quy định của pháp luật và ghi rõ trong hợp đồng lao động.",
                [("labor", "Điều 21")],
            ),
            _d(
                "Điều 11. Trang bị bảo hộ lao động và điều kiện làm việc: Bên A trang bị đầy đủ cho Bên B theo quy định.",
                [("labor", "Điều 21")],
            ),
            _d(
                "Điều 12. Chấm dứt hợp đồng lao động: Bên A phải báo trước cho Bên B ít nhất 45 ngày khi đơn phương chấm dứt hợp đồng lao động.",
                [("labor", "Điều 36")],
                ghi_chu="thỏa thuận thời hạn báo trước dài hơn mức tối thiểu của Điều 36",
            ),
        ],
        "ket": [
            "Hợp đồng này được lập thành 02 bản, mỗi bên giữ 01 bản có giá trị pháp lý như nhau.",
            "ĐẠI DIỆN BÊN A",
            "ĐẠI DIỆN BÊN B",
        ],
    },
    {
        "id": "lao_dong_02",
        "tieu_de": "HỢP ĐỒNG LAO ĐỘNG",
        "mo_dau": [
            "Bên A: Công ty Cổ phần Thương mại Sài Gòn Xanh",
            "Địa chỉ: số 8 Nguyễn Huệ, quận 1, thành phố Hồ Chí Minh",
            "Người đại diện: Bà Lê Thị Hồng - Chức vụ: Giám đốc",
            "Bên B: Ông Phạm Quốc Bảo, sinh ngày 20/07/1996",
            "Hai bên thống nhất ký kết hợp đồng lao động với các nội dung sau:",
        ],
        "dieu": [
            _d(
                "Điều 1. Công việc và địa điểm làm việc: Bên B làm nhân viên kinh doanh tại số 8 Nguyễn Huệ, quận 1, thành phố Hồ Chí Minh.",
                [("labor", "Điều 21")],
            ),
            _d(
                "Điều 2. Loại hợp đồng: Hợp đồng lao động xác định thời hạn 12 tháng.",
                [("labor", "Điều 20")],
            ),
            _d(
                "Điều 3. Thời gian thử việc: 90 ngày.",
                [("labor", "Điều 25")],
                risk="HIGH",
                vi_pham=True,
                ghi_chu="vị trí yêu cầu trình độ cao đẳng trở lên nên thử việc tối đa 60 ngày theo Điều 25",
            ),
            _d(
                "Điều 4. Tiền lương thử việc: bằng 80% mức lương của công việc theo hợp đồng.",
                [("labor", "Điều 26")],
                risk="MEDIUM",
                vi_pham=True,
                ghi_chu="Điều 26 yêu cầu tối thiểu 85%",
            ),
            _d(
                "Điều 5. Bên A giữ bản chính bằng tốt nghiệp đại học của Bên B trong suốt thời gian thực hiện hợp đồng.",
                [("labor", "Điều 17")],
                risk="HIGH",
                vi_pham=True,
                ghi_chu="Điều 17 cấm giữ bản chính văn bằng, chứng chỉ của người lao động",
            ),
            _d(
                "Điều 6. Kỳ hạn trả lương: ngày 10 hằng tháng.",
                [("labor", "Điều 97")],
            ),
            _d(
                "Điều 7. Thời giờ làm việc: 8 giờ/ngày, 48 giờ/tuần.",
                [("labor", "Điều 105")],
            ),
            _d(
                "Điều 8. Trong 02 tháng thử việc, Bên A không đóng bảo hiểm xã hội cho Bên B.",
                [],
                risk="MEDIUM",
                vi_pham=True,
                ghi_chu="trái nghĩa vụ đóng bảo hiểm xã hội; kho luật hiện tại không có Điều tương ứng",
            ),
            _d(
                "Điều 9. Trợ cấp thôi việc: Bên B được hưởng 1/2 tháng tiền lương cho mỗi năm làm việc.",
                [("labor", "Điều 46")],
            ),
        ],
        "ket": [
            "Hợp đồng lập thành 02 bản, mỗi bên giữ 01 bản.",
            "ĐẠI DIỆN BÊN A",
            "ĐẠI DIỆN BÊN B",
        ],
    },
    {
        "id": "lao_dong_03",
        "tieu_de": "HỢP ĐỒNG LAO ĐỘNG",
        "mo_dau": [
            "Bên A: Công ty TNHH Bán lẻ Miền Trung",
            "Địa chỉ: số 12 Trần Phú, thành phố Đà Nẵng",
            "Người đại diện: Ông Đỗ Minh Tuấn - Chức vụ: Giám đốc",
            "Bên B: Bà Nguyễn Thị Lan, sinh ngày 03/11/1999",
            "Hai bên thống nhất ký kết hợp đồng lao động với các điều khoản sau:",
        ],
        "dieu": [
            _d(
                "Điều 1. Công việc và địa điểm làm việc: Bên B làm nhân viên bán hàng tại cửa hàng số 12 Trần Phú, thành phố Đà Nẵng.",
                [("labor", "Điều 21")],
            ),
            _d(
                "Điều 2. Loại hợp đồng: Hợp đồng lao động không xác định thời hạn.",
                [("labor", "Điều 20")],
            ),
            _d(
                "Điều 3. Bên B phải nộp cho Bên A số tiền bảo đảm 5.000.000 đồng ngay khi ký hợp đồng.",
                [("labor", "Điều 17")],
                risk="HIGH",
                vi_pham=True,
                ghi_chu="Điều 17 cấm yêu cầu người lao động bảo đảm bằng tiền",
            ),
            _d(
                "Điều 4. Thời gian thử việc: 30 ngày.",
                [("labor", "Điều 25")],
            ),
            _d(
                "Điều 5. Tiền lương thử việc bằng 85% mức lương của công việc theo hợp đồng.",
                [("labor", "Điều 26")],
            ),
            _d(
                "Điều 6. Mức lương: 7.500.000 đồng/tháng, không thấp hơn mức lương tối thiểu vùng do Chính phủ quy định.",
                [("labor", "Điều 91")],
            ),
            _d(
                "Điều 7. Kỳ hạn trả lương: trả hai lần trong tháng vào ngày 05 và ngày 20.",
                [("labor", "Điều 97")],
            ),
            _d(
                "Điều 8. Chi phí đào tạo nghề: Bên B cam kết làm việc 24 tháng sau khóa đào tạo; nếu nghỉ trước hạn thì phải hoàn trả chi phí đào tạo theo hợp đồng đào tạo nghề.",
                [("labor", "Điều 62")],
            ),
            _d(
                "Điều 9. Nếu Bên B đơn phương chấm dứt hợp đồng lao động trái pháp luật thì phải bồi thường cho Bên A theo quy định.",
                [("labor", "Điều 40")],
            ),
            _d(
                "Điều 10. Khi chấm dứt hợp đồng lao động, Bên A có trách nhiệm hoàn thành các thủ tục và thanh toán đầy đủ các khoản cho Bên B trong thời hạn luật định.",
                [("labor", "Điều 48")],
            ),
        ],
        "ket": [
            "Hợp đồng lập thành 02 bản, mỗi bên giữ 01 bản có giá trị như nhau.",
            "ĐẠI DIỆN BÊN A",
            "ĐẠI DIỆN BÊN B",
        ],
    },
    {
        "id": "lao_dong_04",
        "tieu_de": "HỢP ĐỒNG LAO ĐỘNG",
        "mo_dau": [
            "Bên A: Công ty TNHH Sản xuất Tân Tạo",
            "Địa chỉ: Lô C3 Khu công nghiệp Tân Tạo, quận Bình Tân, thành phố Hồ Chí Minh",
            "Người đại diện: Ông Vũ Văn Thành - Chức vụ: Giám đốc",
            "Bên B: Ông Nguyễn Văn Dũng, sinh ngày 15/09/1994",
            "Hai bên thống nhất ký kết hợp đồng lao động với các nội dung sau:",
        ],
        "dieu": [
            _d(
                "Điều 1. Công việc: Bên B làm công nhân đóng gói tại xưởng sản xuất trong Khu công nghiệp Tân Tạo, quận Bình Tân.",
                [("labor", "Điều 21")],
            ),
            _d(
                "Điều 2. Thời giờ làm việc: 10 giờ/ngày, 52 giờ/tuần.",
                [("labor", "Điều 105")],
                risk="HIGH",
                vi_pham=True,
                ghi_chu="Điều 105 quy định tối đa 8 giờ/ngày và 48 giờ/tuần",
            ),
            _d(
                "Điều 3. Tiền lương làm thêm giờ: trả bằng 100% tiền lương của ngày làm việc bình thường.",
                [("labor", "Điều 98")],
                risk="HIGH",
                vi_pham=True,
                ghi_chu="Điều 98 yêu cầu tối thiểu 150% vào ngày thường",
            ),
            _d(
                "Điều 4. Mức lương: 4.200.000 đồng/tháng.",
                [("labor", "Điều 91")],
                risk="HIGH",
                vi_pham=True,
                ghi_chu="thấp hơn mức lương tối thiểu vùng",
            ),
            _d(
                "Điều 5. Kỳ hạn trả lương: Bên A có thể trả chậm tối đa 45 ngày so với kỳ hạn đã thỏa thuận.",
                [("labor", "Điều 95")],
                risk="MEDIUM",
                vi_pham=True,
                ghi_chu="Điều 95 yêu cầu trả lương đầy đủ, đúng hạn",
            ),
            _d(
                "Điều 6. Trường hợp phải ngừng việc vì lỗi của Bên A, Bên B không được trả lương cho thời gian ngừng việc.",
                [("labor", "Điều 99")],
                risk="MEDIUM",
                vi_pham=True,
                ghi_chu="Điều 99: ngừng việc do lỗi người sử dụng lao động thì phải trả đủ lương",
            ),
            _d(
                "Điều 7. Thời gian thử việc: 06 ngày làm việc.",
                [("labor", "Điều 25")],
            ),
            _d(
                "Điều 8. Loại hợp đồng: Hợp đồng lao động xác định thời hạn 36 tháng.",
                [("labor", "Điều 20")],
            ),
            _d(
                "Điều 9. Nghỉ hằng năm: Bên B được nghỉ 12 ngày làm việc mỗi năm.",
                [],
                ghi_chu="Điều 113 Bộ luật Lao động chưa có trong kho hiện tại",
            ),
        ],
        "ket": [
            "Hợp đồng lập thành 02 bản, mỗi bên giữ 01 bản.",
            "ĐẠI DIỆN BÊN A",
            "ĐẠI DIỆN BÊN B",
        ],
    },
    {
        "id": "lao_dong_05",
        "tieu_de": "HỢP ĐỒNG LAO ĐỘNG",
        "mo_dau": [
            "Bên A: Công ty Cổ phần Cơ khí Long Thành",
            "Địa chỉ: Khu công nghiệp Long Thành, huyện Long Thành, tỉnh Đồng Nai",
            "Người đại diện: Ông Trần Văn Khánh - Chức vụ: Giám đốc",
            "Bên B: Ông Lê Hoàng Nam, sinh ngày 08/05/1993",
            "Hai bên thống nhất ký kết hợp đồng lao động với các điều khoản sau:",
        ],
        "dieu": [
            _d(
                "Điều 1. Công việc và địa điểm làm việc: Bên B làm kỹ thuật viên bảo trì tại nhà máy ở huyện Long Thành, tỉnh Đồng Nai.",
                [("labor", "Điều 21")],
            ),
            _d(
                "Điều 2. Loại hợp đồng: Hợp đồng lao động xác định thời hạn 12 tháng.",
                [("labor", "Điều 20")],
            ),
            _d(
                "Điều 3. Bên A phải báo trước cho Bên B ít nhất 30 ngày khi đơn phương chấm dứt hợp đồng lao động.",
                [("labor", "Điều 36")],
            ),
            _d(
                "Điều 4. Bên A không được đơn phương chấm dứt hợp đồng lao động với Bên B khi Bên B đang nuôi con nhỏ dưới 12 tháng tuổi.",
                [("labor", "Điều 37")],
            ),
            _d(
                "Điều 5. Khi thay đổi cơ cấu, công nghệ hoặc vì lý do kinh tế, Bên A phải xây dựng phương án sử dụng lao động.",
                [("labor", "Điều 44")],
            ),
            _d(
                "Điều 6. Trường hợp thay đổi cơ cấu dẫn đến phải cho thôi việc, Bên B được hưởng trợ cấp mất việc làm theo quy định.",
                [("labor", "Điều 47")],
            ),
            _d(
                "Điều 7. Trợ cấp thôi việc: 1/2 tháng tiền lương cho mỗi năm làm việc.",
                [("labor", "Điều 46")],
            ),
            _d(
                "Điều 8. Trong thời hạn 14 ngày làm việc kể từ ngày chấm dứt hợp đồng lao động, hai bên phải thanh toán đầy đủ các khoản tiền liên quan.",
                [("labor", "Điều 48")],
            ),
            _d(
                "Điều 9. Khi tạm thời chuyển Bên B làm công việc khác so với hợp đồng, Bên A không được chuyển quá 60 ngày cộng dồn trong một năm.",
                [("labor", "Điều 29")],
            ),
            _d(
                "Điều 10. Hợp đồng lao động chấm dứt khi hết thời hạn, khi hai bên thỏa thuận chấm dứt hoặc theo quy định của pháp luật.",
                [("labor", "Điều 34")],
            ),
        ],
        "ket": [
            "Hợp đồng lập thành 02 bản, mỗi bên giữ 01 bản có giá trị pháp lý như nhau.",
            "ĐẠI DIỆN BÊN A",
            "ĐẠI DIỆN BÊN B",
        ],
    },
    {
        "id": "lao_dong_06",
        "tieu_de": "HỢP ĐỒNG LAO ĐỘNG",
        "mo_dau": [
            "Bên A: Công ty TNHH Dịch vụ Hành chính Hải Phòng",
            "Địa chỉ: số 3 Điện Biên Phủ, quận Hồng Bàng, thành phố Hải Phòng",
            "Người đại diện: Bà Phạm Thu Hà - Chức vụ: Giám đốc",
            "Bên B: Bà Hoàng Thị Nhung, sinh ngày 27/02/1997",
            "Hai bên thống nhất ký kết hợp đồng lao động với các điều khoản sau:",
        ],
        "dieu": [
            _d(
                "Điều 1. Công việc: Bên B làm nhân viên hành chính nhân sự tại văn phòng số 3 Điện Biên Phủ, quận Hồng Bàng.",
                [("labor", "Điều 21")],
            ),
            _d(
                "Điều 2. Loại hợp đồng: Hợp đồng lao động không xác định thời hạn, có hiệu lực kể từ ngày ký.",
                [("labor", "Điều 20"), ("labor", "Điều 23")],
            ),
            _d(
                "Điều 3. Phụ lục hợp đồng lao động: các nội dung sửa đổi, bổ sung được lập thành phụ lục và có hiệu lực như nội dung của hợp đồng lao động.",
                [("labor", "Điều 22")],
            ),
            _d(
                "Điều 4. Sửa đổi, bổ sung hợp đồng lao động: hai bên sửa đổi bằng văn bản trên cơ sở thỏa thuận.",
                [("labor", "Điều 33")],
            ),
            _d(
                "Điều 5. Bên B được giao kết nhiều hợp đồng lao động với nhiều người sử dụng lao động nhưng phải bảo đảm thời giờ làm việc theo quy định.",
                [("labor", "Điều 19")],
            ),
            _d(
                "Điều 6. Làm việc không trọn thời gian: Bên B làm việc 6 giờ/ngày và hưởng các quyền như người lao động làm việc toàn thời gian.",
                [("labor", "Điều 32")],
            ),
            _d(
                "Điều 7. Tạm hoãn thực hiện hợp đồng lao động: hai bên thỏa thuận tạm hoãn trong thời gian Bên B thực hiện nghĩa vụ quân sự.",
                [("labor", "Điều 30")],
            ),
            _d(
                "Điều 8. Khi hết thời hạn tạm hoãn, Bên A phải nhận Bên B trở lại làm việc.",
                [("labor", "Điều 31")],
            ),
            _d(
                "Điều 9. Người có thẩm quyền giao kết hợp đồng lao động là Giám đốc hoặc người được Giám đốc ủy quyền bằng văn bản.",
                [("labor", "Điều 18")],
            ),
            _d(
                "Điều 10. Nghĩa vụ cung cấp thông tin: hai bên cung cấp đầy đủ, trung thực thông tin liên quan đến việc giao kết hợp đồng lao động.",
                [("labor", "Điều 16")],
            ),
        ],
        "ket": [
            "Hợp đồng lập thành 02 bản, mỗi bên giữ 01 bản.",
            "ĐẠI DIỆN BÊN A",
            "ĐẠI DIỆN BÊN B",
        ],
    },
    {
        "id": "lao_dong_07",
        "tieu_de": "HỢP ĐỒNG LAO ĐỘNG",
        "mo_dau": [
            "Bên A: Công ty Cổ phần Tư vấn Tài chính Thăng Long",
            "Địa chỉ: số 88 Trần Duy Hưng, quận Cầu Giấy, thành phố Hà Nội",
            "Người đại diện: Ông Bùi Quang Huy - Chức vụ: Giám đốc",
            "Bên B: Bà Đặng Thị Yến, sinh ngày 19/06/2000",
            "Hai bên thống nhất ký kết hợp đồng lao động với các nội dung sau:",
        ],
        "dieu": [
            _d(
                "Điều 1. Công việc: Bên B làm nhân viên tư vấn tại trung tâm dịch vụ ở quận Cầu Giấy, thành phố Hà Nội.",
                [("labor", "Điều 21")],
            ),
            _d(
                "Điều 2. Bên A giữ bản chính thẻ căn cước của Bên B trong suốt thời gian làm việc và chỉ trả lại khi chấm dứt hợp đồng lao động.",
                [("labor", "Điều 17")],
                risk="HIGH",
                vi_pham=True,
                ghi_chu="Điều 17 cấm giữ bản chính giấy tờ tùy thân của người lao động",
            ),
            _d(
                "Điều 3. Bên B đi muộn phải nộp phạt 200.000 đồng mỗi lần.",
                [],
                risk="HIGH",
                vi_pham=True,
                ghi_chu="khoản phạt tiền đi muộn; kho luật hiện tại không có Điều tương ứng",
            ),
            _d(
                "Điều 4. Thời gian thử việc: 180 ngày đối với vị trí nhân viên tư vấn.",
                [("labor", "Điều 25")],
                risk="HIGH",
                vi_pham=True,
                ghi_chu="công việc khác chỉ được thử việc tối đa 06 ngày làm việc theo Điều 25",
            ),
            _d(
                "Điều 5. Tiền lương thử việc bằng 70% mức lương của công việc theo hợp đồng.",
                [("labor", "Điều 26")],
                risk="HIGH",
                vi_pham=True,
                ghi_chu="Điều 26 yêu cầu tối thiểu 85%",
            ),
            _d(
                "Điều 6. Loại hợp đồng: lần thứ ba liên tiếp hai bên tiếp tục ký hợp đồng lao động xác định thời hạn 12 tháng.",
                [("labor", "Điều 20")],
                risk="MEDIUM",
                vi_pham=True,
                ghi_chu="Điều 20: chỉ được ký hợp đồng xác định thời hạn tối đa 02 lần, lần thứ ba phải là không xác định thời hạn",
            ),
            _d(
                "Điều 7. Hình thức trả lương: 70% bằng tiền và 30% bằng sản phẩm của công ty.",
                [("labor", "Điều 96")],
                risk="MEDIUM",
                vi_pham=True,
                ghi_chu="Điều 96: trả lương bằng tiền mặt hoặc chuyển khoản",
            ),
            _d(
                "Điều 8. Thời giờ làm việc: 8 giờ/ngày, 48 giờ/tuần.",
                [("labor", "Điều 105")],
            ),
            _d(
                "Điều 9. Trợ cấp thôi việc: 1/2 tháng tiền lương cho mỗi năm làm việc.",
                [("labor", "Điều 46")],
            ),
        ],
        "ket": [
            "Hợp đồng lập thành 02 bản, mỗi bên giữ 01 bản.",
            "ĐẠI DIỆN BÊN A",
            "ĐẠI DIỆN BÊN B",
        ],
    },
    {
        "id": "lao_dong_08",
        "tieu_de": "HỢP ĐỒNG LAO ĐỘNG",
        "mo_dau": [
            "Bên A: Công ty TNHH Nhà hàng Biển Xanh",
            "Địa chỉ: số 77 Võ Nguyên Giáp, thành phố Huế",
            "Người đại diện: Ông Ngô Văn Lâm - Chức vụ: Giám đốc",
            "Bên B: Ông Trương Công Định, sinh ngày 11/12/1995",
            "Hai bên thống nhất ký kết hợp đồng lao động với các điều khoản sau:",
        ],
        "dieu": [
            _d(
                "ĐIỀU 1. Công việc và địa điểm làm việc: Bên B làm phụ bếp tại nhà hàng ở số 77 Võ Nguyên Giáp, thành phố Huế.",
                [("labor", "Điều 21")],
            ),
            _d(
                "ĐIỀU 2. Loại hợp đồng lao động: xác định thời hạn 12 tháng.",
                [("labor", "Điều 20")],
            ),
            _d(
                "ĐIỀU 3. Bên A được huy động Bên B làm thêm 04 giờ mỗi ngày và không phải trả thêm tiền lương cho giờ làm thêm đó.",
                [("labor", "Điều 98"), ("labor", "Điều 105")],
                risk="HIGH",
                vi_pham=True,
                ghi_chu="vượt thời giờ làm việc bình thường và không trả tiền lương làm thêm giờ theo Điều 98",
            ),
            _d(
                "ĐIỀU 4. Mức lương: 5.000.000 đồng/tháng.",
                [("labor", "Điều 91")],
                risk="HIGH",
                vi_pham=True,
                ghi_chu="thấp hơn mức lương tối thiểu vùng",
            ),
            _d(
                "ĐIỀU 5. Hình thức trả lương: trả theo khối lượng công việc hoàn thành.",
                [("labor", "Điều 96")],
            ),
            _d(
                "ĐIỀU 6. Khi ngừng việc do sự cố về điện, Bên B chỉ được trả 300.000 đồng cho cả tháng ngừng việc.",
                [("labor", "Điều 99")],
                risk="MEDIUM",
                vi_pham=True,
                ghi_chu="Điều 99: tiền lương ngừng việc không được thấp hơn mức lương tối thiểu vùng",
            ),
            _d(
                "ĐIỀU 7. Giờ làm việc ban đêm của nhà hàng được tính từ 22 giờ đến 06 giờ sáng hôm sau.",
                [("labor", "Điều 106")],
            ),
            _d(
                "ĐIỀU 8. Nghỉ hằng tuần: Bên B được nghỉ 01 ngày mỗi tuần.",
                [],
                ghi_chu="Điều 111 Bộ luật Lao động chưa có trong kho hiện tại",
            ),
            _d(
                "ĐIỀU 9. Khi chấm dứt hợp đồng lao động, hai bên thanh toán đầy đủ các khoản trong thời hạn 14 ngày làm việc.",
                [("labor", "Điều 48")],
            ),
        ],
        "ket": [
            "Hợp đồng lập thành 02 bản, mỗi bên giữ 01 bản có giá trị như nhau.",
            "ĐẠI DIỆN BÊN A",
            "ĐẠI DIỆN BÊN B",
        ],
    },
    {
        "id": "lao_dong_09",
        "tieu_de": "HỢP ĐỒNG LAO ĐỘNG",
        "mo_dau": [
            "Bên A: Công ty TNHH Truyền thông Sáng Tạo Việt",
            "Địa chỉ: số 19 Nguyễn Trãi, quận Thanh Xuân, thành phố Hà Nội",
            "Người đại diện: Bà Nguyễn Mai Phương - Chức vụ: Giám đốc",
            "Bên B: Bà Lý Thị Hương, sinh ngày 02/08/1998",
            "Hai bên thống nhất ký kết hợp đồng lao động với các nội dung sau:",
        ],
        "dieu": [
            _d(
                "Điều 1. Công việc: Bên B làm nhân viên thiết kế đồ họa tại số 19 Nguyễn Trãi, quận Thanh Xuân, thành phố Hà Nội.",
                [("labor", "Điều 21")],
            ),
            _d(
                "Điều 2. Nội dung hợp đồng không ghi mức lương theo chức danh công việc, không ghi chế độ nâng lương và không ghi chế độ bảo hiểm xã hội.",
                [("labor", "Điều 21")],
                risk="MEDIUM",
                vi_pham=True,
                ghi_chu="Điều 21 khoản 1 bắt buộc ghi mức lương, chế độ nâng lương và bảo hiểm xã hội",
            ),
            _d(
                "Điều 3. Loại hợp đồng: Hợp đồng lao động xác định thời hạn 24 tháng.",
                [("labor", "Điều 20")],
            ),
            _d(
                "Điều 4. Hai bên thỏa thuận thử việc 30 ngày bằng lời nói, không ghi trong hợp đồng lao động.",
                [("labor", "Điều 24")],
                risk="MEDIUM",
                vi_pham=True,
                ghi_chu="Điều 24: nội dung thử việc phải được ghi trong hợp đồng lao động",
            ),
            _d(
                "Điều 5. Hết thời gian thử việc, Bên A không thông báo kết quả thử việc cho Bên B.",
                [("labor", "Điều 27")],
                risk="MEDIUM",
                vi_pham=True,
                ghi_chu="Điều 27: phải thông báo kết quả thử việc cho người lao động",
            ),
            _d(
                "Điều 6. Tiền lương thử việc bằng 85% mức lương của công việc theo hợp đồng.",
                [("labor", "Điều 26")],
            ),
            _d(
                "Điều 7. Mức lương chính thức 8.000.000 đồng/tháng, không thấp hơn mức lương tối thiểu vùng.",
                [("labor", "Điều 91")],
            ),
            _d(
                "Điều 8. Kỳ hạn trả lương: trả một lần vào ngày 10 hằng tháng.",
                [("labor", "Điều 97")],
            ),
            _d(
                "Điều 9. Thời giờ làm việc: 8 giờ/ngày, 48 giờ/tuần.",
                [("labor", "Điều 105")],
            ),
            _d(
                "Điều 10. Nếu Bên B đơn phương chấm dứt hợp đồng lao động trái pháp luật thì phải bồi thường theo quy định của Bộ luật Lao động.",
                [("labor", "Điều 40")],
            ),
        ],
        "ket": [
            "Hợp đồng lập thành 02 bản, mỗi bên giữ 01 bản.",
            "ĐẠI DIỆN BÊN A",
            "ĐẠI DIỆN BÊN B",
        ],
    },
]

THUE_NHA = [
    {
        "id": "thue_nha_01",
        "tieu_de": "HỢP ĐỒNG THUÊ NHÀ Ở",
        "mo_dau": [
            "Bên A (Bên cho thuê): Ông Đinh Văn Sơn, số CCCD 001090xxxxxx",
            "Địa chỉ: phường Dịch Vọng, quận Cầu Giấy, thành phố Hà Nội",
            "Bên B (Bên thuê): Bà Chu Thị Ngọc, số CCCD 038198xxxxxx",
            "Hai bên thống nhất ký kết hợp đồng thuê nhà ở với các điều khoản sau:",
        ],
        "dieu": [
            _d(
                "Điều 1. Bên A cho Bên B thuê căn hộ số 1205 tại tòa nhà Sunrise, phường Dịch Vọng, quận Cầu Giấy, thành phố Hà Nội.",
                [("civil", "Điều 472")],
            ),
            _d(
                "Điều 2. Giá thuê: 8.000.000 đồng/tháng, do hai bên thỏa thuận và cố định trong suốt thời hạn thuê.",
                [("civil", "Điều 473")],
            ),
            _d(
                "Điều 3. Thời hạn thuê: 12 tháng, kể từ ngày 01/02/2026 đến ngày 31/01/2027.",
                [("civil", "Điều 474")],
            ),
            _d(
                "Điều 4. Bên A giao căn hộ cho Bên B đúng thời hạn, đúng hiện trạng, kèm danh mục nội thất đã liệt kê.",
                [("civil", "Điều 476")],
            ),
            _d(
                "Điều 5. Bên A bảo đảm quyền sử dụng căn hộ cho Bên B trong suốt thời hạn thuê.",
                [("civil", "Điều 478")],
            ),
            _d(
                "Điều 6. Bên B có nghĩa vụ bảo quản căn hộ như tài sản của chính mình.",
                [("civil", "Điều 479")],
            ),
            _d(
                "Điều 7. Bên B sử dụng căn hộ đúng công dụng là để ở, không sử dụng vào mục đích khác.",
                [("civil", "Điều 480")],
            ),
            _d(
                "Điều 8. Bên B trả tiền thuê đầy đủ, đúng kỳ hạn vào ngày 05 hằng tháng.",
                [("civil", "Điều 481")],
            ),
            _d(
                "Điều 9. Hết thời hạn thuê, Bên B trả lại căn hộ cho Bên A theo đúng hiện trạng đã nhận.",
                [("civil", "Điều 482")],
            ),
            _d(
                "Điều 10. Bên B không được cho thuê lại căn hộ nếu không có sự đồng ý bằng văn bản của Bên A.",
                [("civil", "Điều 475")],
            ),
            _d(
                "Điều 11. Bên B đặt cọc cho Bên A 16.000.000 đồng; khi hết hạn hợp đồng Bên A hoàn trả đủ tiền đặt cọc.",
                [],
                ghi_chu="đặt cọc theo Điều 328 Bộ luật Dân sự, chưa có trong kho hiện tại",
            ),
        ],
        "ket": [
            "Hợp đồng lập thành 02 bản, mỗi bên giữ 01 bản có giá trị pháp lý như nhau.",
            "BÊN CHO THUÊ",
            "BÊN THUÊ",
        ],
    },
    {
        "id": "thue_nha_02",
        "tieu_de": "HỢP ĐỒNG THUÊ NHÀ Ở",
        "mo_dau": [
            "Bên A: Bà Hồ Thị Bích, số CCCD 079196xxxxxx",
            "Địa chỉ: phường Hiệp Phú, quận 9, thành phố Hồ Chí Minh",
            "Bên B: Ông Mai Xuân Trường, số CCCD 079199xxxxxx",
            "Hai bên thống nhất ký kết hợp đồng thuê nhà ở với các nội dung sau:",
        ],
        "dieu": [
            _d(
                "Điều 1. Bên A cho Bên B thuê nhà ở tại số 45/2 đường Lê Văn Việt, quận 9, thành phố Hồ Chí Minh.",
                [("civil", "Điều 472")],
            ),
            _d(
                "Điều 2. Bên B được tự do cho thuê lại nhà ở cho người khác mà không cần sự đồng ý của Bên A.",
                [("civil", "Điều 475")],
                risk="MEDIUM",
                vi_pham=True,
                ghi_chu="Điều 475: bên thuê chỉ được cho thuê lại khi được bên cho thuê đồng ý",
            ),
            _d(
                "Điều 3. Giá thuê: 6.500.000 đồng/tháng.",
                [("civil", "Điều 473")],
            ),
            _d(
                "Điều 4. Thời hạn thuê: 24 tháng.",
                [("civil", "Điều 474")],
            ),
            _d(
                "Điều 5. Khi nhà bị dột hoặc hư hỏng kết cấu, Bên A không có trách nhiệm sửa chữa.",
                [("civil", "Điều 477")],
                risk="MEDIUM",
                vi_pham=True,
                ghi_chu="Điều 477: bên cho thuê phải bảo đảm giá trị sử dụng của tài sản thuê",
            ),
            _d(
                "Điều 6. Bên B có nghĩa vụ bảo quản nhà ở và các trang thiết bị đi kèm.",
                [("civil", "Điều 479")],
            ),
            _d(
                "Điều 7. Bên B sử dụng nhà ở đúng mục đích là để ở.",
                [("civil", "Điều 480")],
            ),
            _d(
                "Điều 8. Bên B trả tiền thuê đầy đủ, đúng kỳ hạn vào ngày 01 hằng tháng.",
                [("civil", "Điều 481")],
            ),
            _d(
                "Điều 9. Hết thời hạn thuê, Bên B trả lại nhà ở trong tình trạng bình thường.",
                [("civil", "Điều 482")],
            ),
            _d(
                "Điều 10. Bên nào vi phạm hợp đồng phải chịu phạt 02 tháng tiền thuê.",
                [],
                ghi_chu="phạt vi phạm hợp đồng theo Điều 418 Bộ luật Dân sự, chưa có trong kho hiện tại",
            ),
        ],
        "ket": [
            "Hợp đồng lập thành 02 bản, mỗi bên giữ 01 bản.",
            "BÊN CHO THUÊ",
            "BÊN THUÊ",
        ],
    },
    {
        "id": "thue_nha_03",
        "tieu_de": "HỢP ĐỒNG THUÊ NHÀ Ở",
        "mo_dau": [
            "Bên A: Ông Bùi Đức Long, số CCCD 001197xxxxxx",
            "Địa chỉ: phường Cổ Nhuế 2, quận Bắc Từ Liêm, thành phố Hà Nội",
            "Bên B: Bà Vũ Thị Thanh, số CCCD 001199xxxxxx",
            "Hai bên thống nhất ký kết hợp đồng thuê nhà ở với các điều khoản sau:",
        ],
        "dieu": [
            _d(
                "Điều 1. Bên A cho Bên B thuê nhà ở tại số 8 ngõ 128 đường Cầu Diễn, quận Bắc Từ Liêm, thành phố Hà Nội.",
                [("civil", "Điều 472")],
            ),
            _d(
                "Điều 2. Giá thuê: 7.000.000 đồng/tháng; Bên A được tăng giá thuê bất kỳ lúc nào mà không cần thông báo trước.",
                [("civil", "Điều 473")],
                risk="MEDIUM",
                vi_pham=True,
                ghi_chu="tăng giá thuê đơn phương, không phù hợp thỏa thuận về giá thuê tại Điều 473",
            ),
            _d(
                "Điều 3. Thời hạn thuê: 12 tháng.",
                [("civil", "Điều 474")],
            ),
            _d(
                "Điều 4. Bên A giao nhà cho Bên B đúng thời hạn đã thỏa thuận.",
                [("civil", "Điều 476")],
            ),
            _d(
                "Điều 5. Bên A bảo đảm quyền sử dụng nhà ở của Bên B.",
                [("civil", "Điều 478")],
            ),
            _d(
                "Điều 6. Bên B có nghĩa vụ bảo quản nhà ở.",
                [("civil", "Điều 479")],
            ),
            _d(
                "Điều 7. Bên B được tự ý sử dụng tầng một của nhà ở làm cửa hàng kinh doanh dịch vụ ăn uống.",
                [("civil", "Điều 480")],
                risk="MEDIUM",
                vi_pham=True,
                ghi_chu="Điều 480: phải sử dụng tài sản thuê đúng công dụng, mục đích",
            ),
            _d(
                "Điều 8. Bên B trả tiền thuê vào ngày 10 hằng tháng.",
                [("civil", "Điều 481")],
            ),
            _d(
                "Điều 9. Hết thời hạn thuê, Bên B trả lại nhà ở nguyên trạng.",
                [("civil", "Điều 482")],
            ),
            _d(
                "Điều 10. Bên B được quyền ưu tiên thuê tiếp nhà ở nếu Bên A tiếp tục cho thuê.",
                [],
                ghi_chu="quyền ưu tiên thuê tiếp chưa có Điều tương ứng trong kho hiện tại",
            ),
        ],
        "ket": [
            "Hợp đồng lập thành 02 bản, mỗi bên giữ 01 bản.",
            "BÊN CHO THUÊ",
            "BÊN THUÊ",
        ],
    },
    {
        "id": "thue_nha_04",
        "tieu_de": "HỢP ĐỒNG THUÊ NHÀ Ở",
        "mo_dau": [
            "Bên A: Ông Nguyễn Hữu Phước, số CCCD 001195xxxxxx",
            "Địa chỉ: phường Vĩnh Tuy, quận Hai Bà Trưng, thành phố Hà Nội",
            "Bên B: Bà Trịnh Mai Anh, số CCCD 001200xxxxxx",
            "Hai bên thống nhất ký kết hợp đồng thuê nhà ở với các nội dung sau:",
        ],
        "dieu": [
            _d(
                "Điều 1. Bên A cho Bên B thuê căn hộ số 302 chung cư Hoa Sen, phường Vĩnh Tuy, quận Hai Bà Trưng, thành phố Hà Nội.",
                [("civil", "Điều 472")],
            ),
            _d(
                "Điều 2. Giá thuê: 10.000.000 đồng/tháng, thanh toán vào ngày 05 hằng tháng.",
                [("civil", "Điều 473")],
            ),
            _d(
                "Điều 3. Thời hạn thuê: 24 tháng, kể từ ngày 01/03/2026.",
                [("civil", "Điều 474")],
            ),
            _d(
                "Điều 4. Bên A giao căn hộ cho Bên B đúng thời hạn, kèm theo biên bản bàn giao hiện trạng.",
                [("civil", "Điều 476")],
            ),
            _d(
                "Điều 5. Bên A cam kết căn hộ không có tranh chấp với bất kỳ bên thứ ba nào.",
                [("civil", "Điều 478")],
            ),
            _d(
                "Điều 6. Bên B có nghĩa vụ bảo quản căn hộ và trang thiết bị như tài sản của chính mình.",
                [("civil", "Điều 479")],
            ),
            _d(
                "Điều 7. Bên B sử dụng căn hộ đúng mục đích là để ở, không kinh doanh dịch vụ.",
                [("civil", "Điều 480")],
            ),
            _d(
                "Điều 8. Bên B trả tiền thuê đầy đủ và đúng kỳ hạn đã thỏa thuận.",
                [("civil", "Điều 481")],
            ),
            _d(
                "Điều 9. Hết thời hạn thuê, Bên B trả lại căn hộ cho Bên A và hai bên lập biên bản bàn giao trả.",
                [("civil", "Điều 482")],
            ),
            _d(
                "Điều 10. Bên B đặt cọc 20.000.000 đồng; Bên A hoàn trả tiền đặt cọc trong thời hạn 07 ngày kể từ ngày nhận lại căn hộ.",
                [],
                ghi_chu="đặt cọc theo Điều 328 Bộ luật Dân sự, chưa có trong kho hiện tại",
            ),
            _d(
                "Điều 11. Tiền điện, tiền nước do Bên B thanh toán theo giá quy định của nhà nước.",
                [],
                ghi_chu="giá điện, nước chưa có trong kho hiện tại",
            ),
        ],
        "ket": [
            "Hợp đồng lập thành 02 bản, mỗi bên giữ 01 bản có giá trị như nhau.",
            "BÊN CHO THUÊ",
            "BÊN THUÊ",
        ],
    },
    {
        "id": "thue_nha_05",
        "tieu_de": "HỢP ĐỒNG THUÊ NHÀ XƯỞNG",
        "mo_dau": [
            "Bên A: Công ty TNHH Hạ tầng Long Hậu",
            "Địa chỉ: lô B5 Khu công nghiệp Long Hậu, huyện Cần Giuộc, tỉnh Long An",
            "Người đại diện: Ông Lâm Chí Cường - Chức vụ: Giám đốc",
            "Bên B: Công ty Cổ phần Cơ khí Đồng Tâm",
            "Người đại diện: Bà Phan Thị Diệu - Chức vụ: Tổng Giám đốc",
            "Hai bên thống nhất ký kết hợp đồng thuê nhà xưởng với các điều khoản sau:",
        ],
        "dieu": [
            _d(
                "Điều 1. Bên A cho Bên B thuê nhà xưởng tại lô B5 Khu công nghiệp Long Hậu, huyện Cần Giuộc, tỉnh Long An.",
                [("civil", "Điều 472")],
            ),
            _d(
                "Điều 2. Giá thuê: 60.000.000 đồng/tháng, điều chỉnh tăng không quá 10% mỗi năm.",
                [("civil", "Điều 473")],
            ),
            _d(
                "Điều 3. Thời hạn thuê: 36 tháng; hai bên thỏa thuận gia hạn khi hết hạn.",
                [("civil", "Điều 474")],
            ),
            _d(
                "Điều 4. Bên A giao nhà xưởng cho Bên B đúng thời hạn, kèm bản vẽ và giấy tờ liên quan.",
                [("civil", "Điều 476")],
            ),
            _d(
                "Điều 5. Bên A có trách nhiệm sửa chữa các hư hỏng lớn về kết cấu trong thời hạn thuê.",
                [("civil", "Điều 477")],
            ),
            _d(
                "Điều 6. Bên A cam kết có quyền cho thuê nhà xưởng và bảo đảm quyền sử dụng cho Bên B.",
                [("civil", "Điều 478")],
            ),
            _d(
                "Điều 7. Bên B có nghĩa vụ bảo quản nhà xưởng, không đục phá kết cấu chịu lực.",
                [("civil", "Điều 479")],
            ),
            _d(
                "Điều 8. Bên B sử dụng nhà xưởng đúng công dụng để sản xuất cơ khí.",
                [("civil", "Điều 480")],
            ),
            _d(
                "Điều 9. Bên B trả tiền thuê vào ngày 05 hằng tháng; chậm quá 15 ngày thì Bên A có quyền đơn phương chấm dứt hợp đồng.",
                [("civil", "Điều 481")],
            ),
            _d(
                "Điều 10. Nếu Bên A chuyển nhượng nhà xưởng cho người khác, Bên B tiếp tục trả tiền thuê cho chủ sở hữu mới.",
                [],
                ghi_chu="chuyển nhượng tài sản đang cho thuê (Điều 486 Bộ luật Dân sự) chưa có trong kho hiện tại",
            ),
            _d(
                "Điều 11. Hết thời hạn thuê, Bên B trả lại nhà xưởng trong tình trạng đã thỏa thuận.",
                [("civil", "Điều 482")],
            ),
        ],
        "ket": [
            "Hợp đồng lập thành 02 bản, mỗi bên giữ 01 bản có giá trị pháp lý như nhau.",
            "ĐẠI DIỆN BÊN CHO THUÊ",
            "ĐẠI DIỆN BÊN THUÊ",
        ],
    },
    {
        "id": "thue_nha_06",
        "tieu_de": "HỢP ĐỒNG THUÊ MẶT BẰNG KINH DOANH",
        "mo_dau": [
            "Bên A: Công ty TNHH Đầu tư Bất động sản Nguyễn Văn Cừ",
            "Địa chỉ: số 150 đường Nguyễn Văn Cừ, quận Long Biên, thành phố Hà Nội",
            "Người đại diện: Ông Trần Đình Khoa - Chức vụ: Giám đốc",
            "Bên B: Công ty Cổ phần Dịch vụ Tài chính An Bình",
            "Người đại diện: Bà Nguyễn Thị Bảo - Chức vụ: Giám đốc",
            "Hai bên thống nhất ký kết hợp đồng thuê mặt bằng với các nội dung sau:",
        ],
        "dieu": [
            _d(
                "Điều 1. Bên A cho Bên B thuê mặt bằng kinh doanh tại số 150 đường Nguyễn Văn Cừ, quận Long Biên, thành phố Hà Nội.",
                [("civil", "Điều 472")],
            ),
            _d(
                "Điều 2. Giá thuê: 25.000.000 đồng/tháng, thanh toán theo quý.",
                [("civil", "Điều 473")],
            ),
            _d(
                "Điều 3. Thời hạn thuê: 36 tháng, kể từ ngày 01/04/2026.",
                [("civil", "Điều 474")],
            ),
            _d(
                "Điều 4. Bên A giao mặt bằng cho Bên B theo biên bản bàn giao có liệt kê hiện trạng.",
                [("civil", "Điều 476")],
            ),
            _d(
                "Điều 5. Bên A bảo đảm mặt bằng đủ điều kiện sử dụng và có giấy tờ hợp pháp về quyền sử dụng đất.",
                [("civil", "Điều 478")],
            ),
            _d(
                "Điều 6. Bên B có nghĩa vụ bảo quản mặt bằng và không tự ý cải tạo kết cấu.",
                [("civil", "Điều 479")],
            ),
            _d(
                "Điều 7. Bên B sử dụng mặt bằng đúng mục đích làm văn phòng giao dịch.",
                [("civil", "Điều 480")],
            ),
            _d(
                "Điều 8. Bên B trả tiền thuê đúng kỳ hạn đã thỏa thuận; nếu chậm quá 15 ngày, Bên A có quyền đơn phương chấm dứt hợp đồng.",
                [("civil", "Điều 481")],
            ),
            _d(
                "Điều 9. Trước khi cho thuê lại mặt bằng, Bên B phải có văn bản đồng ý của Bên A.",
                [("civil", "Điều 475")],
            ),
            _d(
                "Điều 10. Hết thời hạn thuê, Bên B trả lại mặt bằng nguyên trạng.",
                [("civil", "Điều 482")],
            ),
            _d(
                "Điều 11. Sự kiện bất khả kháng: hai bên miễn trừ trách nhiệm cho nhau khi không thực hiện được nghĩa vụ do thiên tai, dịch bệnh.",
                [],
                ghi_chu="bất khả kháng (Điều 351 Bộ luật Dân sự) chưa có trong kho hiện tại",
            ),
        ],
        "ket": [
            "Hợp đồng lập thành 02 bản, mỗi bên giữ 01 bản có giá trị pháp lý như nhau.",
            "ĐẠI DIỆN BÊN CHO THUÊ",
            "ĐẠI DIỆN BÊN THUÊ",
        ],
    },
]

TAT_CA = LAO_DONG + THUE_NHA


def _van_ban_hop_dong(hd: dict) -> str:
    dong = [hd["tieu_de"], ""]
    dong += hd["mo_dau"]
    dong.append("")
    for dieu in hd["dieu"]:
        dong.append(dieu["t"])
        dong.append("")
    dong += hd["ket"]
    return "\n".join(dong) + "\n"


def _nhan_hop_dong(hd: dict) -> dict:
    return {
        "contract_id": hd["id"],
        "contract_type": "labor" if hd["id"].startswith("lao_dong") else "lease",
        "clauses": [
            {
                "clause_no": i + 1,
                "content": dieu["t"][:_DAI_TRICH_NOI_DUNG],
                "expected": [
                    {"law_type": lt, "article_number": art} for lt, art in dieu["e"]
                ],
                "expected_risk": dieu["r"],
                "co_vi_pham": dieu["v"],
                "ghi_chu": dieu["g"],
            }
            for i, dieu in enumerate(hd["dieu"])
        ],
    }


def main() -> None:
    _THU_MUC_HOP_DONG.mkdir(parents=True, exist_ok=True)
    _THU_MUC_NHAN.mkdir(parents=True, exist_ok=True)

    tong_dieu = 0
    tong_vi_pham = 0
    for hd in TAT_CA:
        (_THU_MUC_HOP_DONG / f"{hd['id']}.txt").write_text(
            _van_ban_hop_dong(hd), encoding="utf-8"
        )
        (_THU_MUC_NHAN / f"{hd['id']}.json").write_text(
            json.dumps(_nhan_hop_dong(hd), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        tong_dieu += len(hd["dieu"])
        tong_vi_pham += sum(1 for d in hd["dieu"] if d["v"])

    so_lao_dong = len(LAO_DONG)
    print(f"Đã ghi {len(TAT_CA)} hợp đồng vào {_THU_MUC_HOP_DONG}")
    print(f"Đã ghi {len(TAT_CA)} file nhãn vào {_THU_MUC_NHAN}")
    print(
        f"lao động: {so_lao_dong} ({so_lao_dong * 100 // len(TAT_CA)}%) | "
        f"thuê nhà: {len(THUE_NHA)}"
    )
    print(f"Tổng điều khoản: {tong_dieu} | trong đó có vi phạm: {tong_vi_pham}")


if __name__ == "__main__":
    main()
