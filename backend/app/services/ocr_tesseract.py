"""Run advanced Tesseract OCR in the private upload worker."""

import json
import os
import sys
from collections import defaultdict
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import monotonic

import pytesseract
from PIL import Image, ImageOps

from app.services.ocr_fields import canonical_id, extract_values, numeric_matches, valid_id


@dataclass
class Word:
    text: str
    confidence: float
    left: int
    top: int
    width: int
    height: int


def _lines(data):
    groups = defaultdict(list)
    for i, text in enumerate(data["text"]):
        confidence = float(data["conf"][i])
        if not text.strip() or confidence < 0:
            continue
        key = tuple(data[k][i] for k in ("block_num", "par_num", "line_num"))
        groups[key].append(Word(text, confidence, *(data[k][i] for k in ("left", "top", "width", "height"))))
    return list(groups.values())


def _transcribe(words, preserve):
    if not words:
        return ""
    glyph = median(max(1, word.width / len(word.text)) for word in words)
    chunks = [words[0].text]
    for left, right in zip(words, words[1:]):
        gap = right.left - left.left - left.width
        count = min(12, max(1, round(gap / glyph))) if preserve else 1
        chunks.extend((" " * count, right.text))
    return "".join(chunks)


def _confidence(words):
    return sum(w.confidence * len(w.text) for w in words) / max(1, sum(len(w.text) for w in words))


def _crop(image, words, first_fraction=0.0, last_fraction=1.0):
    first, last = words[0], words[-1]
    left = first.left + round(first.width * first_fraction)
    right = last.left + round(last.width * last_fraction)
    top = min(w.top for w in words)
    bottom = max(w.top + w.height for w in words)
    padded = image.crop((max(0, left - 2), max(0, top - 3), min(image.width, right + 2), min(image.height, bottom + 3)))
    factor = min(3., max(1., 52 / max(1, bottom - top)), 3600 / max(1, padded.width))
    if abs(factor - 1) > .05:
        padded = padded.resize((max(1, round(padded.width * factor)), max(1, round(padded.height * factor))),
                               Image.Resampling.LANCZOS)
    return ImageOps.expand(padded, border=12, fill=255)


def _word_region(text, words, start, end):
    eligible = []
    cursor = 0
    for word in words:
        pos = text.find(word.text, cursor)
        if pos < 0:
            return None
        cursor = pos + len(word.text)
        if pos < end and cursor > start:
            eligible.append((word, max(0, start - pos) / len(word.text), min(1, (end - pos) / len(word.text))))
    if not eligible:
        return None
    return [item[0] for item in eligible], eligible[0][1], eligible[-1][2]


def recognize(image: Image.Image, options: dict) -> dict:
    flags = set(options["flags"])
    preserve = "preserve-spaces" in flags
    language = options["language"]
    pytesseract.pytesseract.tesseract_cmd = options["command"]
    if options.get("tessdata"):
        os.environ["TESSDATA_PREFIX"] = options["tessdata"]
    deadline = monotonic() + 72
    with TemporaryDirectory(prefix="lexguard-ocr-") as directory:
        original_cwd = Path.cwd()
        os.chdir(directory)
        try:
            custom = []
            for key, flag in (("words", "--user-words"), ("patterns", "--user-patterns")):
                if path := options.get(key):
                    Path(key).write_bytes(Path(path).read_bytes())
                    custom.extend((flag, key))
            base = ["--oem", "1", "--dpi", "300", *custom]
            if preserve:
                base.extend(("-c", "preserve_interword_spaces=1"))

            def run(source, mode, digits=False, retry=False):
                remaining = deadline - monotonic()
                if remaining < .8:
                    return []
                settings = [*base, "--psm", str(mode)]
                if digits:
                    settings.extend(("-c", "tessedit_char_whitelist=0123456789"))
                try:
                    raw = pytesseract.image_to_data(
                        source, lang=language, config=" ".join(settings),
                        output_type=pytesseract.Output.DICT, timeout=min(remaining, 5 if retry else 36),
                    )
                except RuntimeError:
                    if not retry:
                        raise
                    return []
                return _lines(raw)

            lines = run(image, options["psm"])
            output = []
            reread = set()
            low_count = digit_count = 0
            for index, words in enumerate(lines, 1):
                original = _transcribe(words, preserve)
                text = original
                if "line-retry" in flags and low_count < 12 and _confidence(words) < 75:
                    low_count += 1
                    retry = run(_crop(image, words), 7, retry=True)
                    if retry and _confidence(retry[0]) > _confidence(words):
                        candidate = _transcribe(retry[0], preserve)
                        # A more confident line may still have wrong identifiers.
                        # Keep originals for field-specific review.
                        if len(candidate) >= len(text) * .65 and extract_values(candidate) == extract_values(text):
                            text = candidate
                if "digit-retry" in flags and text == original:
                    for kind, match in reversed(list(numeric_matches(text))):
                        if digit_count >= 10:
                            break
                        start, end = match.span("value")
                        region = _word_region(text, words, start, end)
                        if region is None:
                            continue
                        digit_count += 1
                        area, left, right = region
                        retry = run(_crop(image, area, left, right), 7, digits=True, retry=True)
                        if not retry:
                            continue
                        candidate = canonical_id(_transcribe(retry[0], False))
                        original_id = canonical_id(match["value"])
                        if valid_id(kind, candidate) and candidate != original_id:
                            reread.add(index)
                            if not valid_id(kind, original_id) and _confidence(retry[0]) >= 60:
                                text = text[:start] + candidate + text[end:]
                output.append(text)
            return {"text": "\n".join(output), "reread": sorted(reread)}
        finally:
            os.chdir(original_cwd)


def main():
    image = Image.open(BytesIO(sys.stdin.buffer.read()))
    result = recognize(image, json.loads(sys.argv[1]))
    sys.stdout.buffer.write(json.dumps(result, ensure_ascii=False).encode("utf-8"))


if __name__ == "__main__":
    main()

