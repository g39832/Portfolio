# The goals of the Stage 1 test. Not an exam of the full course: it has no grade, and path.yaml names it.

@examination scripts :: Bash scripting and automation :: scripting :: 90 :: 0 :: 80 :: text shell scripting
Six goals about scripts.
@setup
S=${SEED:-1}; B=$W/stage; rm -rf $B /tmp/stage; rm -rf /etc/systemd/system/stage-night.*; systemctl disable --now stage-night.timer >/dev/null 2>&1; systemctl daemon-reload; rm -rf /var/backups/stage
K=$((S % 4 + 3)); H=$((S % 5 + 1)); M=$((S % 50 + 10)); mk $B "$B/inbox" $B/site; echo "page $S" > $B/site/index.html
cat > /usr/local/bin/stage-log <<'X'
#!/usr/bin/env python3
import random, sys
r = random.Random(int(sys.argv[1]))
for i in range(700): print(f"2026-12-{r.randint(1,28):02d}T{r.randint(0,23):02d}:{r.randint(0,59):02d} host={r.choice('abc')} path=/{r.choice(['cart','login','home','pay','search'])} code={r.choice([200]*8+[404,500,503])} ms={int(r.expovariate(1/300))}")
X
chmod 755 /usr/local/bin/stage-log; stage-log $S > $B/requests.log
for d in 2026-11-03 2026-11-28 2026-12-01; do echo "$d" > "$B/inbox/app $d.log"; echo "$d" > "$B/inbox/web-$d.log"; done; echo keep > "$B/inbox/notes.txt"
cat > $B/publish.sh <<'X'
#!/bin/bash
# publish.sh SOURCE TARGET: copies all files of the folder SOURCE into TARGET
src=$1
target=$2
mkdir -p $target
cp $src/* $target/
echo "published"
X
own $B; echo "SET K=$K"; echo "SET H=$H"; echo "SET M=$M"
@task Count the errors
Write `~/work/stage/errors.sh FILE`. For a log like `~/work/stage/requests.log`, it counts the answers with a code from 500 to 599 for each path. It prints one line per path, `COUNT PATH`, like `21 /cart`, with the most errors first. If FILE is missing or doesn't exist, it writes a message to stream 2, prints nothing else, and ends with code 2.
@check
P=$W/stage/errors.sh; f $P; mk /tmp/stage; L="/tmp/stage/other log"; stage-log 77 > "$L"; own /tmp/stage
for x in $W/stage/requests.log "$L"; do o="$(st "bash $P '$x'" 2>/dev/null)" || no "It fails with a good log."; w="$(grep -E 'code=5[0-9]{2} ' "$x" | grep -o 'path=[^ ]*' | cut -d= -f2 | sort | uniq -c | awk '{print $1,$2}' | sort)"
[ "$(awk '{print $1,$2}' <<<"$o" | sort)" = "$w" ] || no "The counts aren't right for $x."; [ "$(awk '{print $1}' <<<"$o")" = "$(awk '{print $1}' <<<"$o" | sort -rn)" ] || no "The most errors should come first."; done
for x in "" /tmp/stage/nope; do o="$(st "bash $P $x 2>/dev/null")"; [ $? = 2 ] && [ -z "$o" ] || no "Without a good file: nothing on stream 1, and code 2."; [ -n "$(st "bash $P $x 2>&1 >/dev/null")" ] || no "There's no message on stream 2."; done
@solve
cat > ~/work/stage/errors.sh <<'X'
#!/bin/bash
file="${1:-}"
if [ ! -f "$file" ]; then
  echo "usage: errors.sh FILE" >&2
  exit 2
fi
grep 'code=5' "$file" | grep -o 'path=[^ ]*' | cut -d= -f2 | sort | uniq -c | sort -rn | awk '{print $1, $2}'
X
@task The script that lies
`~/work/stage/publish.sh SOURCE TARGET` copies a folder's files. Your colleague says: "It always says published, even when nothing was copied. And it breaks when a folder has a space in its name." Repair it. When something goes wrong, it must not print `published`, and it must end with a code other than 0.
@check
P=$W/stage/publish.sh; T=/tmp/stage/pub; rm -rf $T; mk /tmp/stage $T "$T/my site"; echo 1 > "$T/my site/a b.html"; echo 2 > "$T/my site/c.html"; own /tmp/stage
o="$(st "bash $P '$T/my site' '$T/new place'" 2>/dev/null)" && grep -q published <<<"$o" || no "With good folders it should work, and say published."
[ "$(cat "$T/new place/a b.html" "$T/new place/c.html" 2>/dev/null | xargs)" = "1 2" ] || no "Not all files arrive when the names have spaces."
o="$(st "bash $P $T/nope $T/x" 2>/dev/null)" && no "With a missing source, it still ends with code 0."; grep -q published <<<"$o" && no "With a missing source, it still says published."
o="$(st "bash $P '$T/my site' /proc/nope" 2>/dev/null)" && no "When it can't write to the target, it still ends with code 0."; grep -q published <<<"$o" && no "When it can't write to the target, it still says published."; true
@solve
cat > ~/work/stage/publish.sh <<'X'
#!/bin/bash
# publish.sh SOURCE TARGET: copies all files of the folder SOURCE into TARGET
set -euo pipefail
src="$1"
target="$2"
[ -d "$src" ] || { echo "publish: no such folder: $src" >&2; exit 1; }
mkdir -p "$target"
cp "$src"/* "$target"/
echo "published"
X
@task A folder for each month
In `~/work/stage/inbox` there are logs with a date in their names, like `web-2026-11-03.log`. Each name ends with the date and `.log`. Write `~/work/stage/bymonth.sh FOLDER`, which moves each of those logs into a folder for its month, so `FOLDER/2026-11/web-2026-11-03.log`. All other files stay where they are. It can be run again at any time, also when there's nothing to move. Then run it on the inbox.
@check
P=$W/stage/bymonth.sh; f $P; T="/tmp/stage/in box"; rm -rf "$T"; mk /tmp/stage "$T"; for n in "a b-2025-02-09.log" "x 2025-02-10.log" "y-2024-12-31.log" "todo.txt" "plain.log"; do echo "$n" > "$T/$n"; done; own /tmp/stage
for i in 1 2; do st "bash $P '$T'" >/dev/null 2>&1 || no "Run number $i fails on a folder of my own."; done
[ "$(cd "$T"; find . -type f | sort)" = "$(printf '%s\n' "./2024-12/y-2024-12-31.log" "./2025-02/a b-2025-02-09.log" "./2025-02/x 2025-02-10.log" ./plain.log ./todo.txt | sort)" ] || no "In a folder of my own, I get: $(cd "$T"; find . -type f | sort | tr '\n' ';')"
I=$W/stage/inbox; [ "$(ls $I/2026-11 2>/dev/null | wc -l)/$(ls $I/2026-12 2>/dev/null | wc -l)" = 4/2 ] && [ -f $I/notes.txt ] || no "Run it on the inbox too."
@solve
cat > ~/work/stage/bymonth.sh <<'X'
#!/bin/bash
set -euo pipefail
for f in "$1"/*.log; do
  [ -f "$f" ] || continue
  name="$(basename "$f" .log)"
  month="$(echo "$name" | grep -oE '[0-9]{4}-[0-9]{2}-[0-9]{2}$' | cut -d- -f1,2 || true)"
  [ -n "$month" ] || continue
  mkdir -p "$1/$month"
  mv "$f" "$1/$month/"
done
X
bash ~/work/stage/bymonth.sh ~/work/stage/inbox
@task Wait, but not forever
A program writes a file when it's ready, and your next step needs it. Write `~/work/stage/waitfor.sh FILE SECONDS`. It looks once a second. As soon as FILE exists, it ends with code 0. If the file still isn't there after SECONDS, it writes a message to stream 2 and ends with code 1.
@check
P=$W/stage/waitfor.sh; f $P; F="/tmp/stage/is ready"; mk /tmp/stage; rm -f "$F"; touch /tmp/stage/there; own /tmp/stage; t(){ date +%s; }
a=$(t); st "timeout 9 bash $P /tmp/stage/there 8" >/dev/null 2>&1 || no "The file is there, and it doesn't end with 0."; [ $(($(t) - a)) -le 2 ] || no "The file is there, and it still waits."
a=$(t); ( sleep 2; touch "$F" ) & st "timeout 12 bash $P '$F' 10" >/dev/null 2>&1 || no "The file came after 2 seconds, and it didn't end with 0."; [ $(($(t) - a)) -le 5 ] || no "The file came after 2 seconds, and it waited much longer."
a=$(t); st "timeout 12 bash $P /tmp/stage/never 3" >/dev/null 2>&1; c=$?; n=$(($(t) - a)); [ $c = 1 ] || no "The file never comes. I expect code 1, and got $c."; [ $n -ge 2 ] && [ $n -le 6 ] || no "It should give up after 3 seconds. It took $n."
[ -n "$(st "timeout 12 bash $P /tmp/stage/never 1 2>&1 >/dev/null")" ] || no "There's no message on stream 2 when it gives up."
@solve
cat > ~/work/stage/waitfor.sh <<'X'
#!/bin/bash
file="$1" limit="$2" n=0
until [ -e "$file" ]; do
  if (( n >= limit )); then
    echo "waitfor: $file didn't come in $limit seconds" >&2
    exit 1
  fi
  sleep 1
  n=$((n + 1))
done
X
@task Keep the last {K}
Write `~/work/stage/backup.sh SOURCE TARGET`. It packs the folder SOURCE into `TARGET/backup-DATE.tar.gz` (today's date, like 2026-12-29), and makes TARGET if it isn't there. Then it removes old backups, so that only the newest {K} are left. If SOURCE doesn't exist, it ends with a code other than 0, and no backup is removed. Names may have spaces. `shellcheck` has nothing to say.
@check
P=$W/stage/backup.sh; f $P; shellcheck $P >/dev/null 2>&1 || no "shellcheck finds something."; T="/tmp/stage/b k"; rm -rf "$T"; mk /tmp/stage "$T" "$T/my src"; echo hi > "$T/my src/file one"; own /tmp/stage
st "bash $P '$T/my src' '$T/new'" >/dev/null 2>&1 || no "It fails with a good source, and a target that doesn't exist yet."
tar -tzf "$T/new/backup-$(date +%F).tar.gz" 2>/dev/null | grep -q 'file one' || no "I can't find the file in today's backup."
for i in 1 2 3 4 5 6 7 8 9; do echo old > "$T/new/backup-2020-01-0$i.tar.gz"; done; own "$T/new"
st "bash $P '$T/nope' '$T/new'" >/dev/null 2>&1 && no "With a missing source, it still says success."; [ "$(ls "$T/new" | wc -l)" = 10 ] || no "With a missing source, the backups should stay as they were."
st "bash $P '$T/my src' '$T/new'" >/dev/null 2>&1 || no "The second run on one day fails."
[ "$(ls -A "$T/new" | sort -r)" = "$({ echo "backup-$(date +%F).tar.gz"; for i in 9 8 7 6 5 4 3 2 1; do echo "backup-2020-01-0$i.tar.gz"; done; } | head -$K)" ] || no "I added 9 old backups and ran it. Now these are left: $(ls -A "$T/new" | xargs)"
@solve
cat > ~/work/stage/backup.sh <<X
#!/bin/bash
set -euo pipefail
keep=$K
X
cat >> ~/work/stage/backup.sh <<'X'
src="$1" dir="$2"
[ -d "$src" ] || { echo "backup: no such folder: $src" >&2; exit 1; }
mkdir -p "$dir"
tmp="$(mktemp "$dir/.tmp.XXXXXX")"
trap 'rm -f "$tmp"' EXIT
tar -czf "$tmp" -C "$(dirname "$src")" "$(basename "$src")"
mv "$tmp" "$dir/backup-$(date +%F).tar.gz"
n=0
for f in "$dir"/backup-*.tar.gz; do n=$((n + 1)); done
for f in "$dir"/backup-*.tar.gz; do
  if (( n > keep )); then
    rm "$f"
    n=$((n - 1))
  fi
done
X
@task While you sleep
Make `stage-night.timer`. Each night at 0{H}:{M} it runs your `backup.sh`, and packs `/home/student/work/stage/site` into `/var/backups/stage`. If the server was off at that time, it catches up. The timer is on now and after each restart. Run the job once by hand.
@check
s(){ systemctl show "$1" -p "$2" --value; }; T=stage-night.timer; [ "$(systemctl is-active $T)/$(systemctl is-enabled $T 2>/dev/null)" = active/enabled ] || no "The timer should be running and enabled."
s $T TimersCalendar | grep -q "0$H:$M:00" || no "The time isn't 0$H:$M."; [ "$(s $T Persistent)" = yes ] || no "It wouldn't catch up."
N="/var/backups/stage/backup-$(date +%F).tar.gz"; tar -tzf "$N" 2>/dev/null | grep -q index.html || no "There's no good backup in /var/backups/stage yet. Run the job once."
systemctl cat stage-night.service | grep -q backup.sh || no "The service doesn't use your backup.sh."; rm -f "$N"; systemctl start stage-night.service || no "The service fails."; tar -tzf "$N" 2>/dev/null | grep -q index.html || no "I ran the service, and there's no new backup."
@solve
printf '[Unit]\nDescription=Nightly backup\n[Service]\nType=oneshot\nExecStart=/bin/bash /home/student/work/stage/backup.sh /home/student/work/stage/site /var/backups/stage\n' | sudo tee /etc/systemd/system/stage-night.service >/dev/null
printf "[Unit]\nDescription=Nightly backup\n[Timer]\nOnCalendar=*-*-* 0$H:$M:00\nPersistent=true\n[Install]\nWantedBy=timers.target\n" | sudo tee /etc/systemd/system/stage-night.timer >/dev/null
sudo systemctl daemon-reload; sudo systemctl enable --now stage-night.timer 2>/dev/null; sudo systemctl start stage-night.service
