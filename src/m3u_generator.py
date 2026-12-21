"""
Generate an M3U playlist optimized for SS IPTV.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# Preferred category order (matches the site roughly)
CATEGORY_ORDER = [
    "Nacional",
    "Regional",
    "Notícias e Jornalismo",
    "Cultura e Educação",
    "Entretenimento",
    "Esportes",
    "Religiosos",
    "Agronegócio",
    "Outros",
]


def _category_sort_key(cat: str) -> tuple[int, str]:
    try:
        idx = CATEGORY_ORDER.index(cat)
    except ValueError:
        idx = len(CATEGORY_ORDER)
    return (idx, cat.lower())


def generate_m3u(
    channels: list[dict[str, Any]],
    output_path: Path | str,
    playlist_name: str = "CentralTV Brasil",
) -> Path:
    """
    Write a clean M3U file suitable for SS IPTV / IPTV Smarters / VLC etc.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Group by category while preserving overall order
    by_cat: dict[str, list[dict]] = {}
    for ch in channels:
        cat = ch.get("category") or "Outros"
        by_cat.setdefault(cat, []).append(ch)

    sorted_cats = sorted(by_cat.keys(), key=_category_sort_key)

    lines: list[str] = [
        "#EXTM3U",
        f'#PLAYLIST:{playlist_name}',
    ]

    total = 0
    for cat in sorted_cats:
        for ch in by_cat[cat]:
            name = ch.get("name", "Canal").strip()
            logo = ch.get("logo") or ""
            url = ch.get("stream_url") or ""
            cid = ch.get("id") or ch.get("slug") or name
            tvg_id = f"centraltv.{cid}"

            # Optional location suffix for regional clarity
            loc_parts = []
            if ch.get("city"):
                loc_parts.append(ch["city"])
            if ch.get("state"):
                loc_parts.append(ch["state"])
            display_name = name
            # Keep name clean; location is already in the site cards

            extinf = (
                f'#EXTINF:-1 tvg-id="{tvg_id}" '
                f'tvg-name="{name}" '
                f'tvg-logo="{logo}" '
                f'group-title="{cat}"'
                f",{display_name}"
            )
            lines.append(extinf)
            lines.append(url)
            total += 1

    content = "\n".join(lines) + "\n"
    output_path.write_text(content, encoding="utf-8")
    logger.info("M3U written: %s (%d channels)", output_path, total)
    return output_path
