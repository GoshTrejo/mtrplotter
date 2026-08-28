"""
Data models
"""

from __future__ import annotations

import math
import statistics
import datetime
from collections import deque
from typing import Deque, List, Optional

from .config import DEFAULT_MAX_HISTORY


class HopStats:
    """Statistics for a single hop in the path."""

    def __init__(self, ip: str, hop_number: int) -> None:
        self.ip: str = ip
        self.hop_number: int = hop_number
        self.sent: int = 0
        self.recv: int = 0
        self.rtts: Deque[float] = deque(maxlen=DEFAULT_MAX_HISTORY)
        self.timestamps: Deque[datetime.datetime] = deque(maxlen=DEFAULT_MAX_HISTORY)
        self.last: Optional[float] = None
        self.is_destination: bool = False

    def record(self, rtt_ms: Optional[float]) -> None:
        now = datetime.datetime.now()
        self.timestamps.append(now)
        self.sent += 1

        is_valid = (
            rtt_ms is not None
            and not math.isnan(rtt_ms)
            and not math.isinf(rtt_ms)
            and rtt_ms > 0
        )

        if is_valid:
            self.recv += 1
            self.rtts.append(rtt_ms)  # type: ignore[arg-type]
            self.last = rtt_ms
        else:
            self.rtts.append(float("nan"))
            self.last = None

    def loss_percent(self) -> float:
        if self.sent == 0:
            return 0.0
        return ((self.sent - self.recv) / self.sent) * 100.0

    def current(self) -> Optional[float]:
        return self.last

    def get_valid_rtts(self) -> List[float]:
        return [v for v in self.rtts if not math.isnan(v)]

    def stats_min(self) -> Optional[float]:
        vals = self.get_valid_rtts()
        return min(vals) if vals else None

    def stats_max(self) -> Optional[float]:
        vals = self.get_valid_rtts()
        return max(vals) if vals else None

    def stats_avg(self) -> Optional[float]:
        vals = self.get_valid_rtts()
        return statistics.mean(vals) if vals else None

    def stats_jitter(self) -> Optional[float]:
        vals = self.get_valid_rtts()
        if len(vals) < 2:
            return None
        return statistics.stdev(vals)

    def recent_for_plot(self) -> List[float]:
        return list(self.rtts)
