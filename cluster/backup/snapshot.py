"""Step 1 of the nightly off-site backup: make a safe copy of an app's /data in /snapshot/data.

SQLite databases are copied with SQLite's own backup API (a consistent copy even while the app
is writing), then checked with PRAGMA integrity_check. Every other file is copied as-is.
Runs inside the app's own image (python:3.11-slim), as the app's user.

This step never fails the pod: it writes /snapshot/STATUS ("ok" or the error), and the restic
step reads it, so a broken snapshot still gets reported to Discord.
"""
import os
import shutil
import stat
import sqlite3
import sys
import traceback

SRC = "/data"
DST = "/snapshot/data"
STATUS = "/snapshot/STATUS"
DB_ENDINGS = (".sqlite3", ".sqlite", ".db")
SKIP_ENDINGS = ("-wal", "-shm", "-journal")   # folded into the database copy by the backup API
SKIP_DIRS = {"lost+found"}
# Optional: extra file or folder names to leave out, comma-separated (e.g. a Pi-hole's query log:
# SKIP_NAMES=pihole-FTL.db). Matched against the plain name anywhere under /data.
SKIP_NAMES = {n.strip() for n in os.environ.get("SKIP_NAMES", "").split(",") if n.strip()}
# Optional: databases that are NOT SQLite even though they end in .db (Portainer's BoltDB);
# they are copied as plain files.
NOT_SQLITE = {n.strip() for n in os.environ.get("NOT_SQLITE", "").split(",") if n.strip()}


def copy_db(src, dst):
    source = sqlite3.connect(src, timeout=60)
    try:
        target = sqlite3.connect(dst)
        try:
            source.backup(target)
            result = target.execute("PRAGMA integrity_check").fetchone()[0]
            if result != "ok":
                raise RuntimeError(f"integrity check failed for {src}: {result}")
        finally:
            target.close()
    finally:
        source.close()


def is_sqlite(path):
    """True only for real SQLite files (anything else ending in .db is copied as a plain file)."""
    try:
        with open(path, "rb") as fh:
            return fh.read(16) == b"SQLite format 3\x00"
    except OSError:
        return False


def main():
    files = dbs = size = 0
    for root, dirs, names in os.walk(SRC):
        out = os.path.join(DST, os.path.relpath(root, SRC))
        os.makedirs(out, exist_ok=True)
        # Symlinks (files or folders) are saved as links, not followed: their targets may only
        # make sense inside the app's container (CrowdSec's hub links point at /etc/crowdsec/...).
        links = [d for d in dirs if os.path.islink(os.path.join(root, d))]
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and d not in SKIP_NAMES and d not in links)
        for name in sorted(names + links):
            if name.endswith(SKIP_ENDINGS) or name in SKIP_NAMES:
                continue
            src, dst = os.path.join(root, name), os.path.join(out, name)
            if os.path.islink(src):
                os.symlink(os.readlink(src), dst)
                files += 1
                continue
            if not stat.S_ISREG(os.lstat(src).st_mode):
                continue        # sockets, pipes and devices (e.g. code-server's IPC socket) can't be copied
            if name.endswith(DB_ENDINGS) and name not in NOT_SQLITE and is_sqlite(src):
                copy_db(src, dst)
                dbs += 1
            else:
                shutil.copy2(src, dst)
            files += 1
            size += os.path.getsize(dst)
    if files == 0:
        raise RuntimeError(f"{SRC} is empty, refusing to back up nothing")
    print(f"snapshot ok: {files} files ({dbs} databases), {size / 1048576:.1f} MB")


if __name__ == "__main__":
    os.makedirs("/snapshot", exist_ok=True)
    try:
        main()
        status = "ok"
    except Exception as exc:  # reported by the restic step
        traceback.print_exc()
        status = f"snapshot failed: {exc}"
    with open(STATUS, "w") as fh:
        fh.write(status)
    sys.exit(0)
