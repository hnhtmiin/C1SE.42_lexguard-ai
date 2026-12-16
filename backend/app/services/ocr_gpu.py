"""Opt-in CUDA OCR. Model downloads are confined to the explicit setup command."""

import logging
from pathlib import Path
from threading import Lock

import numpy as np

MODELS = Path(__file__).resolve().parents[2] / ".ocr" / "easyocr"
_lock = Lock()
_reader = None
_disabled = False
_calls = _successes = 0
logger = logging.getLogger(__name__)


def usage():
    return _successes, _calls


def load_reader(*, download=False):
    import torch

    if not torch.cuda.is_available():
        raise RuntimeError("PyTorch CUDA unavailable")
    # Exercise a CUDA kernel before downloading models on a new GPU architecture.
    torch.ones(1, device="cuda").add_(1).item()
    from easyocr import Reader

    return Reader(["vi", "en"], gpu=True, model_storage_directory=str(MODELS),
                  download_enabled=download, verbose=False)


def _lines(boxes):
    # Group boxes sharing a baseline before checking fields like 'CCCD: 123...'.
    spans = []
    for box, text, score in boxes:
        if not text.strip():
            continue
        xs, ys = zip(*box)
        spans.append(((min(ys) + max(ys)) / 2, min(xs), max(ys) - min(ys), text.strip(), score))
    rows = []
    for y, x, height, text, score in sorted(spans):
        if not rows or abs(y - anchor) > .5 * min(height, row_height):
            rows.append([])
            anchor, row_height = y, height
        rows[-1].append((x, text, score))
    return [(" ".join(t for _, t, _ in sorted(row)), min(s for _, _, s in row)) for row in rows]


def recognize_gpu(image, *, batch_size=8, canvas_size=2560):
    """Return None for CPU fallback. One resident reader per server process."""
    global _reader, _disabled, _calls, _successes
    with _lock:
        _calls += 1
        if _disabled:
            return None
        if _reader is None:
            try:
                _reader = load_reader()
            except Exception as exc:
                _disabled = True
                logger.warning("CUDA OCR unavailable (%s), using Tesseract until restart", type(exc).__name__)
                return None
        try:
            rows = _lines(_reader.readtext(np.array(image), batch_size=batch_size, canvas_size=canvas_size, detail=1))
        except Exception as exc:
            logger.warning("CUDA OCR failed (%s), using Tesseract for this page", type(exc).__name__)
            return None
        if not rows or sum(score < .45 for _, score in rows) > len(rows) / 2:
            return None
        _successes += 1
    warnings = [f"Dòng {i}: Độ tin cậy thấp, hãy đối chiếu bản gốc."
                for i, (_, score) in enumerate(rows, 1) if score < .65]
    return "\n".join(text for text, _ in rows), warnings


if __name__ == "__main__":
    import torch

    reader = load_reader(download=True)
    print("CUDA OCR ready:", torch.cuda.get_device_name(0), reader.device, MODELS)
