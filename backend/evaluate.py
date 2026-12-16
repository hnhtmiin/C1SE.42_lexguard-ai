"""Compare local OCR configs on images and matching UTF-8 reference transcripts."""

import argparse
import re
import unicodedata
from collections import Counter
from dataclasses import replace
from pathlib import Path
from time import perf_counter

from app.services.extraction_service import extract_contract
from app.services.ocr_fields import FIELD_NAMES, extract_values
from app.services.ocr_service import OCRConfig, OCRUnavailable, configured_ocr, read_image_result

IMAGES = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".dng"}
DEFAULT_CONFIGS = (
    "gray=tsv,perspective,deskew,background,scale,psm:4",
    "adaptive=tsv,perspective,deskew,background,scale,adaptive,psm:4",
)


def normalize(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).split())


def distance(expected, actual) -> int:
    """Levenshtein distance in linear space, with common prefixes/suffixes removed."""
    start = 0
    end = min(len(expected), len(actual))
    while start < end and expected[start] == actual[start]:
        start += 1
    left, right = len(expected), len(actual)
    while left > start and right > start and expected[left - 1] == actual[right - 1]:
        left -= 1
        right -= 1
    expected, actual = expected[start:left], actual[start:right]
    if len(expected) > len(actual):
        expected, actual = actual, expected
    row = list(range(len(expected) + 1))
    for i, token in enumerate(actual, 1):
        next_row = [i]
        for j, goal in enumerate(expected, 1):
            next_row.append(min(next_row[-1] + 1, row[j] + 1, row[j - 1] + (goal != token)))
        row = next_row
    return row[-1]


def config_arg(raw: str, base: OCRConfig) -> tuple[str, OCRConfig]:
    name, equals, value = raw.partition("=")
    if not equals or not re.fullmatch(r"[A-Za-z0-9_-]+", name):
        raise ValueError(f"Cấu hình không hợp lệ: {raw}. Dùng tên=cờ,psm:4,lang:vie.")
    changes = {}
    flags = set()
    for item in filter(None, map(str.strip, value.split(","))):
        if item.startswith("psm:"):
            changes["psm"] = int(item.removeprefix("psm:"))
        elif item.startswith("lang:"):
            changes["language"] = item.removeprefix("lang:")
        else:
            flags.add(item)
    return name, replace(base, flags=frozenset(flags), **changes)


def evaluate(pairs, config: OCRConfig, debug_dir: Path | None) -> tuple:
    counts = Counter()
    start = perf_counter()
    for image, expected_text, fields in pairs:
        if image.suffix.lower() == ".pdf":
            result = extract_contract(image.read_bytes(), image.name, config)
        else:
            def debug(step, photo):
                target = debug_dir / image.name
                target.mkdir(parents=True, exist_ok=True, mode=0o700)
                photo.save(target / f"{step}.png")
            result = read_image_result(
                image.read_bytes(), image.suffix.lower(), config, debug if debug_dir else None
            )
        actual = normalize(result.text)
        counts["characters"] += len(expected_text)
        counts["character_errors"] += distance(expected_text, actual)
        counts["words"] += len(expected_text.split())
        counts["word_errors"] += distance(expected_text.split(), actual.split())
        counts["retake"] += bool(result.quality)
        counts["review"] += bool(result.issues)
        values = extract_values(result.text)
        for key, want in fields.items():
            got = values[key]
            if want or got:
                counts[f"{key}_ok"] += want == got
                counts[f"{key}_fail"] += want != got
    return counts, perf_counter() - start


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Ảnh và .txt cùng tên")
    parser.add_argument("--refs", type=Path, help="Thư mục .txt riêng, UTF-8")
    parser.add_argument("--live", action="store_true", help="So sánh với cấu hình backend đang dùng")
    parser.add_argument("--compare-cuda", action="store_true", help="So sánh Tesseract và EasyOCR CUDA")
    parser.add_argument("--config", action="append", help="Tên=cờ1,cờ2,psm:4,lang:vie. Có thể lặp lại.")
    parser.add_argument("--tesseract", default="tesseract", help="Đường dẫn executable đã cài")
    parser.add_argument("--lang", default="vie+eng")
    parser.add_argument("--tessdata")
    parser.add_argument("--best-data")
    parser.add_argument("--user-words")
    parser.add_argument("--user-patterns")
    parser.add_argument("--debug-dir", type=Path, help="Chủ động lưu ảnh trung gian ở thư mục cục bộ này")
    args = parser.parse_args()
    try:
        base = OCRConfig(language=args.lang, command=args.tesseract, tessdata=args.tessdata,
                         best_data=args.best_data, words=args.user_words, patterns=args.user_patterns)
        configs = [("baseline", replace(base, flags=frozenset({"no-auto-orient"})))]
        if args.live:
            configs.append(("backend", configured_ocr()))
        if args.compare_cuda:
            current = configured_ocr()
            configs.extend([
                ("Tesseract", replace(current, flags=current.flags - {"cuda"})),
                ("CUDA+fallback", replace(current, flags=current.flags | {"cuda"})),
            ])
        configs.extend(config_arg(s, base) for s in args.config or (() if args.live or args.compare_cuda else DEFAULT_CONFIGS))
        if len({name for name, _ in configs}) != len(configs):
            raise ValueError("Mỗi cấu hình phải có tên riêng. Tên baseline đã được dành sẵn.")
        pairs = []
        refs = args.refs or args.folder
        for image in sorted(args.folder.iterdir()):
            if image.is_file() and image.suffix.lower() in IMAGES | {".pdf"}:
                reference = refs / (image.stem + ".txt")
                if not reference.is_file():
                    raise ValueError(f"Thiếu đáp án {reference.name}.")
                text = reference.read_text(encoding="utf-8-sig")
                expected = normalize(text)
                if not expected:
                    raise ValueError(f"Đáp án trống: {reference.name}.")
                pairs.append((image, expected, extract_values(text)))
        if not pairs:
            raise ValueError("Không tìm thấy ảnh hoặc PDF có đáp án trong thư mục.")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    print(f"Mẫu: {len(pairs)}. CER/WER tính trên toàn bộ tập. Trường số: số tài liệu đúng/sai hoàn toàn.")
    columns = "".join(f"{FIELD_NAMES[k]:>14}" for k in FIELD_NAMES)
    print(f"{'Cấu hình':<20}{'CER':>8}{'WER':>8}{columns}{'Chụp lại':>10}{'Xác nhận':>10}{'Giây':>8}")
    failed = False
    for name, config in configs:
        if "cuda" in config.flags:
            from app.services.ocr_gpu import usage
            previous, attempts = usage()
            try:
                import torch
                gpu_active = torch.cuda.is_available()
            except ImportError:
                gpu_active = False
            if gpu_active:
                torch.cuda.reset_peak_memory_stats()
        try:
            counts, elapsed = evaluate(pairs, config, args.debug_dir / name if args.debug_dir else None)
        except (OSError, OCRUnavailable, ValueError, ImportError) as exc:
            print(f"{name:<20} LỖI: {exc}")
            failed = True
            continue
        cer = 100 * counts["character_errors"] / counts["characters"]
        wer = 100 * counts["word_errors"] / counts["words"]
        metrics = [f'{counts[k+"_ok"]}/{counts[k+"_fail"]}' if counts[k+"_ok"] or counts[k+"_fail"] else "—"
                   for k in FIELD_NAMES]
        print(f"{name:<20}{cer:>7.1f}%{wer:>7.1f}%"
              + "".join(f"{value:>14}" for value in metrics)
              + f"{counts['retake']:>10}{counts['review']:>10}{elapsed:>8.1f}")
        if "cuda" in config.flags:
            used, calls = usage()
            print(f"  Lượt dùng kết quả GPU: {used - previous}/{calls - attempts}")
            if gpu_active:
                print(f"  {torch.cuda.get_device_name()} | batch={config.gpu_batch_size} | "
                      f"canvas={config.gpu_canvas_size} | PyTorch peak={torch.cuda.max_memory_allocated()/2**30:.2f} GiB")
            failed |= used == previous
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())

