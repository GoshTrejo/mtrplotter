"""
Background worker that monitors a single host (Hybrid probing)
"""

from __future__ import annotations

import threading
import time
import logging
from typing import Callable, Dict, List, Optional, Tuple

from .models import HopStats
from .utils import run_tracert, ping_host
from .config import (
    DEFAULT_PROBE_INTERVAL,
    DEFAULT_PING_TIMEOUT,
    MAX_HOPS,
    ROUTE_REDISCOVER_INTERVAL,
)

# Optional Scapy fallback
try:
    from scapy.all import IP, ICMP, sr1, conf  # type: ignore
    conf.verb = 0
    conf.warning = False
    logging.getLogger("scapy.runtime").setLevel(logging.ERROR)
    SCAPY_AVAILABLE = True
except Exception:
    SCAPY_AVAILABLE = False


class HostWorker(threading.Thread):
    """Monitors one target using hybrid probing (direct ping to each hop)."""

    def __init__(
        self,
        host: str,
        update_callback: Callable,
        state_changed_callback: Callable,
        probe_interval: float = DEFAULT_PROBE_INTERVAL,
        ping_timeout: float = DEFAULT_PING_TIMEOUT,
    ) -> None:
        super().__init__(daemon=True)
        self.host = host
        self.update_callback = update_callback
        self.state_changed_callback = state_changed_callback
        self.probe_interval = probe_interval
        self.ping_timeout = ping_timeout

        self._stop = threading.Event()
        self._pause = threading.Event()
        self.hops: List[HopStats] = []
        self.last_rediscover: float = 0.0
        self.lock = threading.Lock()

    def update_route(self, new_hops: List[Tuple[int, str]]) -> None:
        with self.lock:
            old_map: Dict[str, HopStats] = {h.ip: h for h in self.hops}
            self.hops = []
            for hop_num, ip in new_hops:
                if ip in old_map:
                    hop = old_map[ip]
                    hop.hop_number = hop_num
                else:
                    hop = HopStats(ip, hop_num)
                if hop_num == len(new_hops):
                    hop.is_destination = True
                self.hops.append(hop)

    def probe_hop(self, hop: HopStats) -> Optional[float]:
        """Hybrid: prefer direct ping to the hop IP."""
        if "No_Response" in hop.ip or "Error" in hop.ip:
            return None

        # Primary method: direct ping
        rtt = ping_host(hop.ip, self.ping_timeout)
        if rtt is not None:
            return rtt

        # Fallback: Scapy (only if available)
        if SCAPY_AVAILABLE:
            try:
                packet = IP(dst=hop.ip, ttl=64) / ICMP()
                start = time.time()
                reply = sr1(packet, timeout=self.ping_timeout, verbose=0)
                if reply is not None:
                    return (time.time() - start) * 1000
            except Exception:
                pass

        return None

    def run(self) -> None:
        self.update_callback(self.host, "Discovering route with tracert...")
        discovered = run_tracert(self.host, MAX_HOPS)

        if not discovered:
            self.update_callback(self.host, "Failed to discover route")
            return

        self.update_route(discovered)
        self.last_rediscover = time.time()
        self.update_callback(
            self.host, f"Route discovered ({len(discovered)} hops) – monitoring..."
        )

        while not self._stop.is_set():
            if self._pause.is_set():
                time.sleep(0.4)
                continue

            # Periodic re-discovery
            if time.time() - self.last_rediscover > ROUTE_REDISCOVER_INTERVAL:
                self.update_callback(self.host, "Re-discovering route...")
                new_hops = run_tracert(self.host, MAX_HOPS)
                if new_hops:
                    self.update_route(new_hops)
                self.last_rediscover = time.time()
                self.update_callback(self.host, "Route updated")

            # Probe all hops
            for hop in list(self.hops):
                if self._stop.is_set() or self._pause.is_set():
                    break
                rtt = self.probe_hop(hop)
                hop.record(rtt)
                self.update_callback(self.host)

            time.sleep(self.probe_interval)

        self.state_changed_callback(self.host, False)

    def stop(self) -> None:
        self._stop.set()

    def pause(self) -> None:
        self._pause.set()
        self.state_changed_callback(self.host, True)

    def resume(self) -> None:
        self._pause.clear()
        self.state_changed_callback(self.host, True)

    def is_paused(self) -> bool:
        return self._pause.is_set()

    def update_intervals(
        self,
        probe_interval: Optional[float] = None,
        ping_timeout: Optional[float] = None,
    ) -> None:
        if probe_interval is not None:
            self.probe_interval = probe_interval
        if ping_timeout is not None:
            self.ping_timeout = ping_timeout
