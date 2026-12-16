from PIL import Image
from app.services import ocr_gpu, ocr_service


def test_gpu_reuses_reader_and_orders_boxes(monkeypatch):
    calls = []

    class Reader:
        def readtext(self, image, **kwargs):
            assert kwargs["batch_size"] == 16
            assert kwargs["canvas_size"] == 3200
            return [([[80, 10], [180, 30]], "012345678901", .98),
                    ([[10, 11], [70, 31]], "CCCD:", .91),
                    ([[10, 50], [70, 71]], "Ngày", .54)]

    monkeypatch.setattr(ocr_gpu, "_reader", None)
    monkeypatch.setattr(ocr_gpu, "_disabled", False)
    monkeypatch.setattr(ocr_gpu, "load_reader", lambda: calls.append(1) or Reader())
    config = ocr_service.OCRConfig(flags=frozenset({"cuda", "validate", "no-auto-orient"}),
                                   gpu_batch_size=16, gpu_canvas_size=3200)
    for _ in range(2):
        result = ocr_service.read_page(Image.new("L", (300, 200)), config)
        assert result.text == "CCCD: 012345678901\nNgày"
        assert any("Dòng 2" in message for message in result.issues)
    assert calls == [1]


def test_unavailable_gpu_falls_back(monkeypatch):
    def unavailable():
        raise RuntimeError("No CUDA")

    monkeypatch.setattr(ocr_gpu, "_reader", None)
    monkeypatch.setattr(ocr_gpu, "_disabled", False)
    monkeypatch.setattr(ocr_gpu, "load_reader", unavailable)
    monkeypatch.setattr(ocr_service, "_advanced", lambda *_: ("CPU", set(), []))
    config = ocr_service.OCRConfig(flags=frozenset({"cuda", "tsv", "no-auto-orient"}))
    assert ocr_service.read_page(Image.new("L", (300, 200)), config).text == "CPU"
    assert ocr_gpu._disabled
