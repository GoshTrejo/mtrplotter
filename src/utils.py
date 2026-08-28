"""
Utility helpers (traceroute + ping)
"""

from __future__ import annotations

import re
import subprocess
import sys
import time
from typing import List, Optional, Tuple


def run_tracert(host: str, max_hops: int = 30, timeout: int = 2000) -> List[Tuple[int, str]]:
    """Run system traceroute and return list of (hop_number, ip)."""
    try:
        if sys.platform == "win32":
            cmd = ["tracert", "-d", "-h", str(max_hops), "-w", str(timeout), host]
        else:
            cmd = ["traceroute", "-n", "-m", str(max_hops), "-w", "2", host]

        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
        )
        out, _ = proc.communicate(timeout=30)

        hops: List[Tuple[int, str]] = []
        for line in out.splitlines():
            line = line.strip()
            if not line:
                continue
            parts = line.split()
            if parts and parts[0].isdigit():
                hop_num = int(parts[0])
                ip: Optional[str] = None
                for token in parts:
                    if re.match(r"^\d+\.\d+\.\d+\.\d+$", token):
                        ip = token
                        break
                if not ip:
                    ip = f"Hop_{hop_num}_No_Response"
                hops.append((hop_num, ip))
        return hops
    except Exception as e:
        print(f"Traceroute error: {e}")
        return []


def ping_host(ip: str, timeout: float = 1.5) -> Optional[float]:
    """Ping a host and return RTT in ms, or None on failure."""
    try:
        if sys.platform == "win32":
            cmd = ["ping", "-n", "1", "-w", str(int(timeout * 1000)), ip]
        else:
            cmd = ["ping", "-c", "1", "-W", str(int(timeout)), ip]

        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout + 1.5,
        )

        if proc.returncode != 0:
            return None

        match = re.search(
            r"(?:tiempo|time)\s*[=<>]\s*(\d+(?:[.,]\d+)?)",
            proc.stdout,
            re.IGNORECASE,
        )
        if match:
            return float(match.group(1).replace(",", "."))

        return None
    except Exception:
        return None
