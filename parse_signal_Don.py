import re
from dataclasses import dataclass, field
from typing import Optional

NUM = r"\d+(?:[.,]\d+)?"

HEADER_RE = re.compile(r"^\s*(BUY|SELL)\b(?:\s+(LIMIT|STOP))?\s+([A-Z0-9./_-]+)", re.IGNORECASE)
RANGE_RE = re.compile(rf"({NUM})\s*[-–—]\s*({NUM})")
NUMBER_RE = re.compile(NUM)
TP_RE = re.compile(rf"take\s*profit\s*\d*\s*[:=]?\s*({NUM})", re.IGNORECASE)
SL_RE = re.compile(rf"stop\s*loss[^:\d]*[:=]?\s*({NUM})", re.IGNORECASE)


@dataclass
class Signal:
    direction: str                 # "BUY" or "SELL"
    asset: str                     # e.g. "XAUUSD"
    entry_low: float
    entry_high: float
    take_profits: list[float] = field(default_factory=list)
    stop_loss: Optional[float] = None


def _num(s: str) -> float:
    return float(s.replace(",", "."))


def parse_signal(text: Optional[str]) -> Optional[Signal]:
    """Return a Signal, or None if the text isn't a trade signal."""
    if not text or not text.strip():
        return None

    lines = [line.strip() for line in text.strip().splitlines() if line.strip()]

    header = HEADER_RE.match(lines[0])
    if not header:
        return None
    direction = header.group(1).upper()
    asset = header.group(3).upper()

    # Entry: first line after the header that has a number and isn't a TP/SL line
    entry_low = entry_high = None
    for line in lines[1:]:
        if TP_RE.search(line) or SL_RE.search(line):
            continue
        rng = RANGE_RE.search(line)
        if rng:
            a, b = _num(rng.group(1)), _num(rng.group(2))
            entry_low, entry_high = min(a, b), max(a, b)
            break
        single = NUMBER_RE.search(line)
        if single:
            entry_low = entry_high = _num(single.group())
            break
    if entry_low is None:
        return None

    take_profits = [_num(m.group(1)) for m in TP_RE.finditer(text)]
    sl = SL_RE.search(text)
    stop_loss = _num(sl.group(1)) if sl else None

    return Signal(direction, asset, entry_low, entry_high, take_profits, stop_loss)