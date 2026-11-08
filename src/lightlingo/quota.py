"""Per-provider call caps (daily and monthly).

Counters are kept in memory. If a `path` is given, they are also saved to that JSON file after every
counted call and reloaded on startup, so caps survive a restart. Counters from past days and months are dropped.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable


class QuotaExceeded(Exception):
    """The provider's daily or monthly cap has been reached."""


class QuotaGuard:
    def __init__(
        self,
        daily_cap: int = 20,
        monthly_cap: int = 80,
        now: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
        path: str | os.PathLike | None = None,
    ) -> None:
        self.daily_cap = daily_cap
        self.monthly_cap = monthly_cap
        self._now = now
        self._path = Path(path) if path is not None else None
        # Keys look like "provider|2026-11-08" (daily) or "provider|2026-11" (monthly).
        self._counts: dict[str, int] = {}
        if self._path is not None and self._path.exists():
            self._counts = {str(k): int(v) for k, v in json.loads(self._path.read_text()).items()}

    def consume(self, provider: str) -> None:
        """Count one call for provider, or raise QuotaExceeded without counting it."""
        t = self._now()
        day = t.strftime("%Y-%m-%d")
        month = t.strftime("%Y-%m")
        day_key = f"{provider}|{day}"
        month_key = f"{provider}|{month}"
        if self._counts.get(day_key, 0) >= self.daily_cap:
            raise QuotaExceeded(f"{provider}: daily cap reached")
        if self._counts.get(month_key, 0) >= self.monthly_cap:
            raise QuotaExceeded(f"{provider}: monthly cap reached")
        self._counts[day_key] = self._counts.get(day_key, 0) + 1
        self._counts[month_key] = self._counts.get(month_key, 0) + 1
        self._prune(day, month)
        self._save()

    def _prune(self, day: str, month: str) -> None:
        keep = {day, month}
        self._counts = {k: v for k, v in self._counts.items() if k.split("|", 1)[1] in keep}

    def _save(self) -> None:
        if self._path is None:
            return
        self._path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._path.with_name(self._path.name + ".tmp")
        tmp.write_text(json.dumps(self._counts, sort_keys=True))
        os.replace(tmp, self._path)
