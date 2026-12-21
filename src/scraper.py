"""
Scraper for CentralTV (https://redecentraltv.com.br/)
Uses the public Supabase-like REST API exposed by the site.
"""

from __future__ import annotations

import logging
from typing import Any

import requests

logger = logging.getLogger(__name__)

API_BASE = "https://redecentraltv.com.br/rest/v1"
CHANNELS_ENDPOINT = (
    f"{API_BASE}/ctv_channels"
    "?select=id,name,slug,logo_url,stream_url,city,state,channel_number,"
    "stream_status,is_active,ctv_categories(id,name,slug)"
    "&is_active=eq.true"
    "&order=channel_number.asc.nullslast"
)

HEADERS = {
    "Accept": "application/json",
    "User-Agent": (
        "Mozilla/5.0 (compatible; CentralTV-M3U/1.0; "
        "+https://github.com/your-user/centraltv-m3u)"
    ),
}


def fetch_channels(timeout: int = 30) -> list[dict[str, Any]]:
    """
    Fetch all active channels from the CentralTV API.

    Returns a list of normalized channel dicts.
    """
    logger.info("Fetching channels from CentralTV API...")
    try:
        resp = requests.get(CHANNELS_ENDPOINT, headers=HEADERS, timeout=timeout)
        resp.raise_for_status()
        raw = resp.json()
    except requests.RequestException as e:
        logger.error("Failed to fetch channels: %s", e)
        raise

    channels: list[dict[str, Any]] = []
    for item in raw:
        cat = item.get("ctv_categories") or {}
        channel = {
            "id": str(item.get("id")),
            "name": (item.get("name") or "").strip(),
            "slug": (item.get("slug") or "").strip(),
            "logo": item.get("logo_url") or "",
            "stream_url": (item.get("stream_url") or "").strip(),
            "city": item.get("city") or "",
            "state": item.get("state") or "",
            "channel_number": item.get("channel_number"),
            "stream_status": item.get("stream_status") or "unknown",
            "category": (cat.get("name") or "Outros").strip(),
            "category_slug": (cat.get("slug") or "outros").strip(),
        }
        if channel["name"] and channel["stream_url"]:
            channels.append(channel)
        else:
            logger.warning("Skipping incomplete channel: %s", item.get("id"))

    logger.info("Fetched %d active channels", len(channels))
    return channels
