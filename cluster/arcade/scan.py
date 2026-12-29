# Scans the whole library, using the local gamelist.xml files first. Run inside the RomM container.
import asyncio, sys
sys.path.insert(0, "/backend")
from endpoints.sockets.scan import scan_platforms
from handler.database import db_platform_handler
from handler.scan.sources import ScanType, get_enabled_metadata_sources
from config import LIBRARY_BASE_PATH
import os
roms = os.path.join(LIBRARY_BASE_PATH, "roms")
known = {p.fs_slug: p.id for p in db_platform_handler.get_platforms()}
folders = [d for d in sorted(os.listdir(roms)) if os.path.isdir(os.path.join(roms, d))]
print(asyncio.run(scan_platforms(
    platform_ids=[known[d] for d in folders if d in known],
    platform_fs_slugs=[d for d in folders if d not in known],
    metadata_sources=["gamelist", *get_enabled_metadata_sources()],
    scan_type=ScanType.COMPLETE)))
