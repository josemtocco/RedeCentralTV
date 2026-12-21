"""
Stream health checker.
Validates that an HLS (m3u8) URL responds and contains valid playlist data.
"""

from __future__ import annotations

import logging
import re
from typing import Optional

import requests

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "*/*",
}

# Simple patterns that indicate a valid HLS playlist
M3U8_MARKERS = re.compile(
    r"#EXTM3U|#EXT-X-STREAM-INF|#EXTINF|#EXT-X-TARGETDURATION",
    re.IGNORECASE,
)


def is_stream_alive(
    url: str,
    timeout: int = 12,
    max_bytes: int = 8192,
) -> bool:
    """
    Check if a stream URL is reachable and looks like a valid HLS playlist.

    Returns True if the stream appears to be working.
    """
    if not url or not url.startswith(("http://", "https://")):
        return False

    try:
        with requests.get(
            url,
            headers=HEADERS,
            timeout=timeout,
            stream=True,
            allow_redirects=True,
        ) as resp:
            if resp.status_code != 200:
                logger.debug("Stream %s returned HTTP %s", url[:80], resp.status_code)
                return False

            # Read a small chunk to verify content
            content = b""
            for chunk in resp.iter_content(chunk_size=1024):
                content += chunk
                if len(content) >= max_bytes:
                    break

            text = content.decode("utf-8", errors="ignore")
            if M3U8_MARKERS.search(text):
                return True

            # Some servers return the media playlist directly or redirect
            # to a .ts segment – still consider it alive if we got 200
            content_type = resp.headers.get("Content-Type", "").lower()
            if any(
                t in content_type
                for t in ("mpegurl", "m3u8", "application/vnd.apple", "video/", "audio/")
            ):
                return True

            logger.debug("Stream %s has no recognizable HLS markers", url[:80])
            return False

    except requests.Timeout:
        logger.debug("Stream timeout: %s", url[:80])
        return False
    except requests.RequestException as e:
        logger.debug("Stream error (%s): %s", type(e).__name__, url[:80])
        return False


def check_streams(
    channels: list[dict],
    timeout: int = 12,
) -> dict[str, bool]:
    """
    Check multiple streams. Returns a dict {channel_id: is_alive}.
    """
    results: dict[str, bool] = {}
    total = len(channels)
    for i, ch in enumerate(channels, 1):
        cid = ch["id"]
        url = ch.get("stream_url", "")
        alive = is_stream_alive(url, timeout=timeout)
        results[cid] = alive
        status = "OK" if alive else "FAIL"
        logger.info("[%d/%d] %s → %s", i, total, ch.get("name", cid), status)
    return results
