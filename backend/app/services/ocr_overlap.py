"""Remove repeated lines at the seam between consecutive contract photos."""

import re
import unicodedata
from difflib import SequenceMatcher

_EDGE_LINES = 16
_MAX_EDGE_CHARS = 1600
_NUMBER_SEPARATOR = re.compile(r"(?<=\d)[.,:/-](?=\d)")


def _compare_text(line: str) -> str:
    folded = unicodedata.normalize("NFD", line.casefold().replace("đ", "d"))
    # Changes to decimal marks and date separators matter as well as digits.
    numeric_separators = {match.start() for match in _NUMBER_SEPARATOR.finditer(folded)}
    return "".join(char for i, char in enumerate(folded) if char.isalnum() or i in numeric_separators)


def trim_overlap(previous: str, current: str) -> tuple[str, bool]:
    """Compare only the previous suffix and current prefix; keep numeric conflicts."""
    tail = [key for line in previous.splitlines() if (key := _compare_text(line))][-_EDGE_LINES:]
    lines = current.splitlines()
    head = [(i, key) for i, line in enumerate(lines) if (key := _compare_text(line))][:_EDGE_LINES]
    if len(tail) < 2 or len(head) < 2:
        return current, False

    for count in range(len(head), 1, -1):
        prefix = "".join(key for _, key in head[:count])
        if not 48 <= len(prefix) <= _MAX_EDGE_CHARS:
            continue
        last = head[count - 1][1]
        if len(last) < 6 or SequenceMatcher(None, tail[-1], last, autojunk=False).ratio() < .88:
            continue
        for first in range(len(tail) - 2, -1, -1):
            suffix = "".join(tail[first:])
            if len(suffix) > min(_MAX_EDGE_CHARS, len(prefix) * 1.30):
                break
            if len(suffix) < len(prefix) * .89:
                continue
            match = SequenceMatcher(None, suffix, prefix, autojunk=False)
            blocks = match.get_matching_blocks()
            if sum(block.size for block in blocks) < len(prefix) * .92:
                continue
            if match.ratio() < .86:
                continue
            matched = set()
            for block in blocks:
                matched.update(range(block.b, block.b + block.size))
            conflicts = [
                (start, max(start + 1, end))
                for tag, left, right, start, end in match.get_opcodes()
                if tag != "equal" and (
                    any(c.isnumeric() or c in ".,:/-" for c in prefix[start:end])
                    or (start >= len(head[0][1])
                        and any(c.isnumeric() or c in ".,:/-" for c in suffix[left:right]))
                )
            ]
            distinct = [
                (start, max(start + 1, end))
                for tag, left, right, start, end in match.get_opcodes()
                if tag != "equal" and (end - start >= 5 or (start >= len(head[0][1]) and right - left >= 5))
            ]

            dropped = set()
            needs_review = False
            start = 0
            for index, key in head[:count]:
                end = start + len(key)
                if sum(pos in matched for pos in range(start, end)) >= len(key) * .75:
                    if any(start < conflict_end and end > conflict_start
                           for conflict_start, conflict_end in conflicts):
                        needs_review = True
                    elif not any(start < change_end and end > change_start
                                 for change_start, change_end in distinct):
                        dropped.add(index)
                start = end
            if len(dropped) >= 2:
                return "\n".join(line for i, line in enumerate(lines) if i not in dropped), needs_review
    return current, False
