#!/bin/sh
# Step 2 of the nightly off-site backup: send /snapshot/data to Backblaze B2 with restic
# (encrypted on the Pi before upload; only the restic password can read it).
# Env (from the offsite-backup Secret): B2_ACCOUNT_ID, B2_ACCOUNT_KEY, RESTIC_REPOSITORY,
# RESTIC_PASSWORD, optional DISCORD_WEBHOOK_URL. APP is set in the CronJob.
# Keeps 7 daily, 4 weekly and 12 monthly copies. Any failure is posted to Discord.
set -u

notify() {
  [ -n "${DISCORD_WEBHOOK_URL:-}" ] || return 0
  msg=$(printf '%s' "$1" | sed 's/\\/\\\\/g; s/"/\\"/g')
  wget -q -O /dev/null --header 'Content-Type: application/json' \
    --post-data "{\"content\":\"$msg\"}" "$DISCORD_WEBHOOK_URL" || echo "(could not reach Discord)"
}
fail() {
  echo "FAILED: $1"
  notify ":x: Off-site backup of **$APP** failed: $1. Logs on the Pi 5: \`kubectl -n $NAMESPACE logs job/${JOB_NAME:-offsite-backup} --all-containers\`"
  exit 1
}

# Optional REPO_NAME: keep this app in its own folder of the same bucket (b2:<bucket>:<REPO_NAME>)
# instead of the namespace's default, so several apps can share one namespace's secret.
if [ -n "${REPO_NAME:-}" ]; then RESTIC_REPOSITORY="${RESTIC_REPOSITORY%:*}:$REPO_NAME"; export RESTIC_REPOSITORY; fi
echo "Repository: $RESTIC_REPOSITORY"

status=$(cat /snapshot/STATUS 2>/dev/null || echo "snapshot step did not run")
[ "$status" = "ok" ] || fail "$status"

if ! restic cat config >/dev/null 2>&1; then
  echo "No repository yet at $RESTIC_REPOSITORY, creating it"
  restic init || fail "could not open or create the B2 repository (key, bucket name or password wrong?)"
fi

# A job killed mid-run (node reboot, timeout) leaves its lock behind, and the next night's prune then
# refuses to run. `unlock` only removes locks restic itself judges stale, so a live job is never touched.
restic unlock || echo "(could not clear stale locks, carrying on)"

restic backup /snapshot/data --host "$APP" --tag nightly || fail "upload to B2 did not finish"
# Pruning and the full check read a lot back from B2, and B2's free daily downloads are limited
# (they ran out on 2026-12-17 and blocked a restore), so those two run once a week, on Sundays.
if [ "$(date +%u)" = 7 ] || [ "${FULL:-}" = 1 ]; then
  restic forget --host "$APP" --keep-daily 7 --keep-weekly 4 --keep-monthly 12 --prune || fail "cleaning up old copies"
  restic check || fail "repository check found a problem"
else
  restic forget --host "$APP" --keep-daily 7 --keep-weekly 4 --keep-monthly 12 || fail "cleaning up old copies"
fi
restic snapshots --host "$APP" --compact
echo "Off-site backup of $APP done."
