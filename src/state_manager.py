"""
Persistent state manager.

Keeps track of channels across runs so that:
- Active channels are preserved
- New channels are added
- Inactive channels are removed only after MAX_FAILURES consecutive failures
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

MAX_FAILURES = 6  # Remove only after 6 consecutive failed updates


class StateManager:
    def __init__(self, state_path: Path | str):
        self.path = Path(state_path)
        self.data: dict[str, Any] = {
            "version": 1,
            "last_update": None,
            "channels": {},  # id -> channel record
        }
        self._load()

    def _load(self) -> None:
        if self.path.exists():
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    self.data = json.load(f)
                logger.info(
                    "Loaded state with %d channels (last update: %s)",
                    len(self.data.get("channels", {})),
                    self.data.get("last_update"),
                )
            except (json.JSONDecodeError, OSError) as e:
                logger.warning("Could not load state file, starting fresh: %s", e)
                self.data = {"version": 1, "last_update": None, "channels": {}}
        else:
            logger.info("No existing state file – starting fresh")

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # Backup previous state
        if self.path.exists():
            bak = self.path.with_suffix(".json.bak")
            try:
                self.path.replace(bak)
            except OSError:
                pass
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)
        logger.info("State saved (%d channels)", len(self.data["channels"]))

    def update(
        self,
        fetched: list[dict[str, Any]],
        alive_map: dict[str, bool],
    ) -> list[dict[str, Any]]:
        """
        Merge newly fetched channels with persistent state.

        Rules:
        - Channel found + stream alive  → reset fail_count = 0, update metadata
        - Channel found + stream dead   → fail_count += 1
        - Channel not found in this run → fail_count += 1
        - fail_count >= MAX_FAILURES    → remove from playlist
        - Brand new channel             → add with fail_count = 0 (or 1 if dead)

        Returns the list of channels that should appear in the M3U.
        """
        now = datetime.now(timezone.utc).isoformat()
        existing = self.data.setdefault("channels", {})
        seen_ids: set[str] = set()

        # Process channels returned by the API
        for ch in fetched:
            cid = ch["id"]
            seen_ids.add(cid)
            is_alive = alive_map.get(cid, False)

            if cid in existing:
                rec = existing[cid]
                rec["name"] = ch["name"]
                rec["slug"] = ch["slug"]
                rec["logo"] = ch["logo"]
                rec["stream_url"] = ch["stream_url"]
                rec["category"] = ch["category"]
                rec["category_slug"] = ch.get("category_slug", "")
                rec["city"] = ch.get("city", "")
                rec["state"] = ch.get("state", "")
                rec["channel_number"] = ch.get("channel_number")
                rec["last_seen"] = now
                if is_alive:
                    rec["fail_count"] = 0
                    rec["last_ok"] = now
                else:
                    rec["fail_count"] = rec.get("fail_count", 0) + 1
            else:
                # New channel
                existing[cid] = {
                    "id": cid,
                    "name": ch["name"],
                    "slug": ch["slug"],
                    "logo": ch["logo"],
                    "stream_url": ch["stream_url"],
                    "category": ch["category"],
                    "category_slug": ch.get("category_slug", ""),
                    "city": ch.get("city", ""),
                    "state": ch.get("state", ""),
                    "channel_number": ch.get("channel_number"),
                    "fail_count": 0 if is_alive else 1,
                    "first_seen": now,
                    "last_seen": now,
                    "last_ok": now if is_alive else None,
                }
                logger.info("New channel added: %s", ch["name"])

        # Channels that disappeared from the API
        for cid, rec in list(existing.items()):
            if cid not in seen_ids:
                rec["fail_count"] = rec.get("fail_count", 0) + 1
                logger.info(
                    "Channel missing from API: %s (fail_count=%d)",
                    rec.get("name"),
                    rec["fail_count"],
                )

        # Build final playlist list (only channels under the failure threshold)
        playlist: list[dict[str, Any]] = []
        to_remove: list[str] = []

        for cid, rec in existing.items():
            fails = rec.get("fail_count", 0)
            if fails >= MAX_FAILURES:
                to_remove.append(cid)
                logger.info(
                    "Removing channel after %d failures: %s",
                    fails,
                    rec.get("name"),
                )
            else:
                playlist.append(rec)

        for cid in to_remove:
            del existing[cid]

        # Sort by channel_number (when available) then by name
        def sort_key(c: dict) -> tuple:
            num = c.get("channel_number")
            try:
                num = int(num) if num is not None else 9999
            except (TypeError, ValueError):
                num = 9999
            return (num, c.get("name", "").lower())

        playlist.sort(key=sort_key)

        self.data["last_update"] = now
        self.data["channels"] = existing
        return playlist
