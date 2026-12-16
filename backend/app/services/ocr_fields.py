"""Critical-field recognition and conservative transcript cleanup."""

import re
import unicodedata
from collections import defaultdict
from datetime import date
from difflib import SequenceMatcher

NUMERIC_LABELS = {
    "cccd": r"(?:số\s*)?(?:cmtnd\s*/\s*cccd|cmnd\s*/\s*cccd|cccd|căn\s*cước(?:\s*công\s*dân)?)",
    "mst": r"(?:mã\s*số\s*thuế|mst)",
    "account": r"số\s*tài\s*khoản",
}
NUMERIC = re.compile(
    r"(?<!\w)(?:" + "|".join(f"(?P<{kind}>{label})" for kind, label in NUMERIC_LABELS.items())
    + r")\s*[:：]?\s*(?P<value>[0-9OlI][0-9OlI \t.:\-]*[0-9OlI]|[0-9OlI])(?!\w)",
    re.IGNORECASE,
)
DATE = re.compile(
    r"(?<!\w)(?:(?:ngày\s+)?(?P<d>[0-9OlI]{1,2})\s*[/.-]\s*(?P<m>[0-9OlI]{1,2})"
    r"\s*[/.-]\s*(?P<y>[0-9OlI]{4})|ngày\s+(?P<dt>[0-9OlI]{1,2})\s+tháng\s+"
    r"(?P<mt>[0-9OlI]{1,2})\s+năm\s+(?P<yt>[0-9OlI]{4}))(?!\w)", re.I,
)
MONEY = re.compile(
    r"(?<!\w)(?P<value>[0-9OlI][0-9OlI., \t]*?)\s*(?:VNĐ|VND|đồng|₫)(?!\w)",
    re.IGNORECASE,
)
IN_WORDS = re.compile(r"(?:số\s*tiền\s*)?bằng\s*chữ\s*[:：]?\s*([^)\n;]*)", re.I)
DATE_LABEL = re.compile(r"\bngày\s*(?:tháng\s*năm\s*)?(?:sinh|cấp|ký)\s*[:：]", re.I)
CORRECTIONS = str.maketrans("OoIil", "00111")
HEADERS = (
    "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM",
    "Độc lập - Tự do - Hạnh phúc",
    "HỢP ĐỒNG LAO ĐỘNG",
)
FIELD_NAMES = {"cccd": "CCCD", "mst": "MST", "account": "Số tài khoản", "date": "Ngày tháng", "money": "Số tiền"}
WORD_VALUES = dict(zip("không một hai ba bốn năm sáu bảy tám chín".split(), range(10)))
WORD_VALUES.update({"mốt": 1, "tư": 4, "lăm": 5, "linh": 0, "lẻ": 0})


def numeric_matches(line: str):
    for match in NUMERIC.finditer(line):
        kind = next(k for k in NUMERIC_LABELS if match.group(k) is not None)
        yield kind, match


def canonical_id(value: str, correct: bool = False) -> str:
    if correct:
        value = value.translate(CORRECTIONS).replace(":", "")
    return re.sub(r"[ \t.\-]", "", value)


def valid_id(kind: str, value: str) -> bool:
    limits = {"cccd": (12,), "mst": (10, 13), "account": range(6, 35)}
    return bool(re.fullmatch(r"[0-9]+", value)) and len(value) in limits[kind]


def date_parts(match: re.Match, correct: bool = False) -> tuple[str, str, str]:
    parts = tuple(match.group(k) or match.group(k + "t") for k in ("d", "m", "y"))
    if correct:
        return tuple(part.translate(CORRECTIONS) for part in parts)
    return parts


def money_value(value: str) -> int | None:
    # VND integer amounts. A trailing .xx or ,xx is not a thousands group.
    raw = " ".join(value.strip().split())
    if not re.fullmatch(r"(?:[0-9]+|[0-9]{1,3}(?:[., ][0-9]{3})+)", raw):
        return None
    return int(re.sub(r"[., ]", "", raw))


def money_in_words(value: str) -> int | None:
    tokens = re.findall(r"[^\W\d_]+", value.casefold())
    while tokens and tokens[-1] in {"đồng", "chẵn"}:
        tokens.pop()
    if not tokens:
        return None
    group = total = 0
    saw_number = False
    last_scale = 10**12
    scales = {"nghìn": 1000, "ngàn": 1000, "triệu": 10**6, "tỷ": 10**9, "tỉ": 10**9}
    for token in tokens:
        if token in WORD_VALUES:
            group += WORD_VALUES[token]
            saw_number = True
        elif token == "trăm" and saw_number and 0 <= group <= 9:
            group *= 100
        elif token in {"mươi", "mười"}:
            if token == "mười":
                group += 10
            elif group % 100 in range(2, 10):
                group += (group % 100) * 9
            else:
                return None
            saw_number = True
        elif token in scales and group and scales[token] < last_scale:
            last_scale = scales[token]
            total += group * last_scale
            group = 0
        else:
            return None
    return total + group if saw_number else None


def extract_values(text: str) -> dict[str, list[str]]:
    values: dict[str, list[str]] = defaultdict(list)
    for line in unicodedata.normalize("NFC", text).splitlines():
        # Keep invalid values in the candidate output so the evaluator counts them.
        for kind, match in numeric_matches(line):
            values[kind].append(canonical_id(match.group("value")))
        # A label without a value has no match, so it is counted as missing.
        for match in DATE.finditer(line):
            d, m, y = date_parts(match)
            values["date"].append(f"{d.zfill(2)}/{m.zfill(2)}/{y}")
        for match in MONEY.finditer(line):
            amount = money_value(match.group("value"))
            values["money"].append(str(amount) if amount is not None else match.group("value"))
    return {key: values[key] for key in FIELD_NAMES}


def finalize(text: str, flags: set[str], reread_lines: set[int] | None = None) -> tuple[str, list[str]]:
    if "nfc" in flags:
        text = unicodedata.normalize("NFC", text)
    if "spacing" in flags:
        for old, new in {
            "Sốtàikhoản": "Số tài khoản", "Sốtài": "Số tài", "Bộphận": "Bộ phận",
            "Mãsốthuế": "Mã số thuế", "Mãsố": "Mã số", "Hợpđồng": "Hợp đồng",
        }.items():
            text = re.sub(rf"(?<!\w){old}(?!\w)", lambda m: new.upper() if m[0].isupper() else
                          new.lower() if m[0].islower() else new, text, flags=re.I)
    result = []
    issues = []
    last_amount: tuple[int, int] | None = None
    pending_words: tuple[int, int] | None = None

    def issue(n: int, label: str, reason: str) -> None:
        message = f"Dòng {n} · {FIELD_NAMES[label]} · {reason}"
        if message not in issues:
            issues.append(message)

    for n, original in enumerate(text.splitlines(), 1):
        line = original
        if "headers" in flags and n <= 15:
            canonical = re.sub(r"\W", "", line.casefold())
            if len(canonical) >= 13 and not any(c.isdigit() for c in line):
                for header in HEADERS:
                    target = re.sub(r"\W", "", header.casefold())
                    if SequenceMatcher(None, canonical, target, autojunk=False).ratio() >= .90:
                        line = header
                        break
        for kind, match in reversed(list(numeric_matches(line))):
            raw = match.group("value")
            original_id = canonical_id(raw)
            candidate = canonical_id(raw, correct=True)
            if "numeric-cleanup" in flags and candidate != original_id and valid_id(kind, candidate):
                start, end = match.span("value")
                line = line[:start] + candidate + line[end:]
                issue(n, kind, "Đã chuẩn hóa ký tự OCR, hãy đối chiếu bản gốc.")
            elif "validate" in flags and not valid_id(kind, original_id):
                issue(n, kind, "Thiếu hoặc sai định dạng chữ số.")
            if n in (reread_lines or ()):
                issue(n, kind, "Đã OCR lại vùng số, hãy đối chiếu bản gốc.")
        if "validate" in flags:
            for kind, label in NUMERIC_LABELS.items():
                if re.search(rf"(?<!\w)(?:{label})(?=\s|:|$)", line, re.I) and not any(
                    found == kind for found, _ in numeric_matches(line)
                ):
                    issue(n, kind, "Chưa nhận dạng được giá trị.")
        dates = list(DATE.finditer(line))
        if "validate" in flags and not dates and DATE_LABEL.search(line):
            issue(n, "date", "Chưa nhận dạng được giá trị.")
        for match in reversed(dates):
            before = date_parts(match)
            parts = date_parts(match, correct="numeric-cleanup" in flags)
            try:
                d, m, y = map(int, parts)
                date(y, m, d)
            except ValueError:
                if "validate" in flags:
                    issue(n, "date", "Ngày không hợp lệ.")
                continue
            if parts != before:
                corrected = match[0].translate(CORRECTIONS) if match.group("d") else (
                    f"ngày {parts[0]} tháng {parts[1]} năm {parts[2]}"
                )
                line = line[:match.start()] + corrected + line[match.end():]
                issue(n, "date", "Đã sửa ký tự số OCR, hãy đối chiếu bản gốc.")
        for match in reversed(list(MONEY.finditer(line))):
            raw = match.group("value")
            candidate = raw.translate(CORRECTIONS) if "numeric-cleanup" in flags else raw
            value = money_value(candidate)
            if value is None and "validate" in flags:
                issue(n, "money", "Định dạng số tiền không rõ.")
            if value is not None and candidate != raw:
                start, end = match.span("value")
                line = line[:start] + candidate + line[end:]
                issue(n, "money", "Đã sửa ký tự số OCR, hãy đối chiếu bản gốc.")
        if "validate" in flags:
            if pending_words and line.strip():
                number_line, amount = pending_words
                if money_in_words(line.split(")")[0]) != amount:
                    issue(number_line, "money", "Phần bằng chữ không khớp hoặc chưa đọc được.")
                pending_words = None
            words = IN_WORDS.search(line)
            amounts = list(MONEY.finditer(line[:words.start()] if words else line))
            if amounts and (value := money_value(amounts[-1].group("value"))) is not None:
                last_amount = (n, value)
            if words and last_amount and n - last_amount[0] <= 2:
                if not words[1].strip():
                    pending_words = (n, last_amount[1])
                elif money_in_words(words[1]) != last_amount[1]:
                    issue(n, "money", "Phần bằng chữ không khớp hoặc chưa đọc được.")
                last_amount = None
        result.append(line)
    if pending_words:
        issue(pending_words[0], "money", "Chưa đọc được phần bằng chữ.")
    return "\n".join(result), issues

