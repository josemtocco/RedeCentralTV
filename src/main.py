#!/usr/bin/env python3
"""
CentralTV → M3U Generator
=========================
Fetches free Brazilian TV channels from https://redecentraltv.com.br/,
validates streams, maintains a persistent state (remove only after 6
consecutive failures) and writes an SS-IPTV-optimized playlist.
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from checker import check_streams
from m3u_generator import generate_m3u
from scraper import fetch_channels
from state_manager import StateManager

# Default paths (relative to project root)
ROOT = Path(__file__).resolve().parent.parent
DEFAULT_STATE = ROOT / "data" / "state.json"
DEFAULT_PLAYLIST = ROOT / "playlist.m3u"


def setup_logging(verbose: bool = False) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate CentralTV M3U playlist for SS IPTV"
    )
    parser.add_argument(
        "--state",
        type=Path,
        default=DEFAULT_STATE,
        help="Path to persistent state JSON",
    )
    parser.add_argument(
        "--output",
        "-o",
        type=Path,
        default=DEFAULT_PLAYLIST,
        help="Output M3U file path",
    )
    parser.add_argument(
        "--skip-check",
        action="store_true",
        help="Skip live stream validation (faster, less accurate)",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=12,
        help="Timeout in seconds for each stream check",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Debug logging",
    )
    args = parser.parse_args()
    setup_logging(args.verbose)
    logger = logging.getLogger("main")

    try:
        # 1. Fetch current channels from the site API
        fetched = fetch_channels()
        if not fetched:
            logger.error("No channels returned by API – aborting")
            return 1

        # 2. Validate streams (optional but recommended)
        if args.skip_check:
            logger.warning("Skipping stream checks (--skip-check)")
            alive_map = {ch["id"]: True for ch in fetched}
        else:
            logger.info("Checking %d streams...", len(fetched))
            alive_map = check_streams(fetched, timeout=args.timeout)
            ok = sum(1 for v in alive_map.values() if v)
            logger.info("Stream check: %d/%d alive", ok, len(alive_map))

        # 3. Merge with persistent state
        state = StateManager(args.state)
        playlist_channels = state.update(fetched, alive_map)
        state.save()

        # 4. Generate M3U
        generate_m3u(playlist_channels, args.output)

        logger.info(
            "Done. Playlist has %d channels → %s",
            len(playlist_channels),
            args.output,
        )
        return 0

    except Exception as e:
        logger.exception("Fatal error: %s", e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
