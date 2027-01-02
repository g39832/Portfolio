@homework hw1 :: A folder with a plan :: inside :: 60
You take over a messy folder from a colleague. Bring order into it, make a release that can be rolled back, and pack it up so that you can prove nothing was lost. There are no hints. Look back at the lessons when you need to.
@setup
if [ ! -e $W/hw1/.ready ]; then rm -rf $W/hw1; mk $W/hw1/inbox; cd $W/hw1/inbox; for y in 2025 2026; do for m in 01 02 03; do echo "invoice $y $m" > "invoice $y-$m.txt"; echo "photo" > photo_$y$m.JPG; done; done; touch -d '2026-03-01 12:00' "invoice 2026-03.txt"; echo draft > .draft-plan; echo tmp > scratch.tmp; echo tmp > "old scratch.tmp"; touch $W/hw1/.ready; own $W/hw1; fi
@task Sort the inbox
In `~/work/hw1/inbox`, move the invoices into folders by year: `invoices/2025` and `invoices/2026` (inside `inbox`). Move the photos to `photos`. Rename `.draft-plan` to `plan.txt`. Remove the two `.tmp` files. Dates of files must stay as they are.
@check
cd $W/hw1/inbox; [ "$(ls invoices/2025 2>/dev/null | wc -l)/$(ls invoices/2026 2>/dev/null | wc -l)/$(ls photos 2>/dev/null | wc -l)" = 3/3/6 ] || no "Not everything is in its folder."
f plan.txt "invoices/2026/invoice 2026-03.txt"; [ -z "$(find . -name '*.tmp')" ] || no "There are still .tmp files."
[ "$(ls -A | sort | xargs)" = "invoices photos plan.txt" ] || no "Something else is lying around in inbox."
[ "$(date -r 'invoices/2026/invoice 2026-03.txt' +%F)" = 2026-03-01 ] || no "The date of an invoice changed."
@solve cd ~/work/hw1/inbox; mkdir -p invoices/2025 invoices/2026 photos; mv invoice\ 2025* invoices/2025/; mv invoice\ 2026* invoices/2026/; mv *.JPG photos/; mv .draft-plan plan.txt; rm -- *.tmp
@task Releases with a way back
In `~/work/hw1/app`, make `releases/1` and `releases/2`, each with a file `VERSION` that holds `1` or `2`. Make `current` a **relative** symlink to release 2, and `previous` one to release 1. Then make `VERSION.keep` in `app` a hard link to `releases/1/VERSION`.
@check
cd $W/hw1/app 2>/dev/null || no "There's no folder app."; is releases/1/VERSION 1; is releases/2/VERSION 2
for p in current:2 previous:1; do l=${p%:*}; [ -L $l ] && [ "$(cat $l/VERSION 2>/dev/null)" = "${p#*:}" ] || no "$l isn't right."; case "$(readlink $l)" in /*) no "$l should be relative." ;; esac; done
[ VERSION.keep -ef releases/1/VERSION ] && [ ! -L VERSION.keep ] || no "VERSION.keep should be a hard link."
@solve mkdir -p ~/work/hw1/app/releases/{1,2}; cd ~/work/hw1/app; echo 1 > releases/1/VERSION; echo 2 > releases/2/VERSION; ln -sfn releases/2 current; ln -sfn releases/1 previous; ln -f releases/1/VERSION VERSION.keep
@task Pack it and prove it
Pack `inbox` into `~/work/hw1/inbox.tar.gz` (paths inside start with `inbox/`). Put its SHA-256 line into `~/work/hw1/inbox.sha256`, so that `sha256sum -c inbox.sha256` works from `~/work/hw1`. Then unpack it into `~/work/hw1/check`, so that `diff -r` between the original and the copy finds nothing.
@check
cd $W/hw1; f inbox.tar.gz inbox.sha256 check/inbox; tar -tzf inbox.tar.gz | grep -q '^inbox/' || no "The paths inside should start with inbox/."
sha256sum -c inbox.sha256 >/dev/null 2>&1 || no "sha256sum -c inbox.sha256 isn't satisfied."; diff -r inbox check/inbox >/dev/null || no "The copy differs from the original."
@solve cd ~/work/hw1; tar -czf inbox.tar.gz inbox; sha256sum inbox.tar.gz > inbox.sha256; mkdir -p check; tar -xzf inbox.tar.gz -C check

@homework hw2 :: Questions for a log :: text :: 90
You're on call, and three people ask you questions about last night. The answers are in `/srv/class/logs`. Save each answer in the file that's named. For at least one of them, also keep the pipeline you used: you'll want it for the first lab report.
@setup mk $W/hw2
@task Who's attacking?
In `auth.log`, find the three addresses with the most `Failed password` lines. Save them in `~/work/hw2/attackers.txt`, one per line, the worst first, only the address. If two have the same number, the order between them doesn't matter.
@check
f $W/hw2/attackers.txt; [ "$(wc -l < $W/hw2/attackers.txt)" = 3 ] || no "I expect 3 lines."
c(){ grep 'Failed password' /srv/class/logs/auth.log | grep -o 'from [0-9.]*' | cut -d' ' -f2 | sort | uniq -c; }
want="$(c | sort -rn | head -3 | awk '{print $1}')"; got="$(while read -r ip; do c | awk -v i="$ip" '$2==i{print $1}'; done < $W/hw2/attackers.txt)"; [ "$want" = "$got" ] || no "Those aren't the three worst, or the order is wrong."
@solve grep 'Failed password' /srv/class/logs/auth.log | grep -o 'from [0-9.]*' | cut -d' ' -f2 | sort | uniq -c | sort -rn | head -3 | awk '{print $2}' > ~/work/hw2/attackers.txt
@task What's broken on the website?
From `access.log`, save a table in `~/work/hw2/errors.txt`: for each **path** (column 7) that had answers of 500 or higher (column 9), the number of those answers and the path, as `NUMBER PATH`, the largest number first.
@check
f $W/hw2/errors.txt; w(){ awk '$9>=500{n[$7]++} END{for(p in n) print n[p], p}' /srv/class/logs/access.log | sort; }
[ "$(awk '{print $1,$2}' $W/hw2/errors.txt | sort)" = "$(w)" ] || no "The numbers per path aren't right."; awk '{print $1}' $W/hw2/errors.txt | sort -rnc 2>/dev/null || no "The largest should come first."
@solve awk '$9>=500{n[$7]++} END{for(p in n) print n[p], p}' /srv/class/logs/access.log | sort -rn > ~/work/hw2/errors.txt
@task Which service was slowest?
In `app.log`, the word before the colon (such as `billing`) is a service, and each line ends in a time in ms. Save the **average** time per service in `~/work/hw2/slow.txt`, as `SERVICE AVERAGE`, rounded to a whole number, the slowest first.
@check
f $W/hw2/slow.txt; w="$(sed -E 's/.*\] ([a-z]+): .*\(([0-9]+) ms\)$/\1 \2/' /srv/class/logs/app.log | awk '{s[$1]+=$2;n[$1]++} END{for(k in s) printf "%s %.0f\n",k,s[k]/n[k]}' | sort -k2,2nr)"; [ "$(awk '{print $1,$2}' $W/hw2/slow.txt)" = "$w" ] || no "That's not the table I get."
@solve sed -E 's/.*\] ([a-z]+): .*\(([0-9]+) ms\)$/\1 \2/' /srv/class/logs/app.log | awk '{s[$1]+=$2;n[$1]++} END{for(k in s) printf "%s %.0f\n",k,s[k]/n[k]}' | sort -k2,2nr > ~/work/hw2/slow.txt
@task Hide the private parts
Make a copy of `auth.log` that may be shared: `~/work/hw2/shared.log`. In every IPv4 address, the last number is replaced by `x`, such as `192.0.2.x`. Nothing else changes.
@check f $W/hw2/shared.log; diff -q <(sed -E 's/([0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.)[0-9]{1,3}/\1x/g' /srv/class/logs/auth.log) $W/hw2/shared.log >/dev/null || no "It's not exactly what I expect. Compare: diff /srv/class/logs/auth.log ~/work/hw2/shared.log | head"
@solve sed -E 's/([0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.)[0-9]{1,3}/\1x/g' /srv/class/logs/auth.log > ~/work/hw2/shared.log

@homework hw3 :: Your own toolbox :: shell :: 75
Good engineers build small tools for themselves. Make three, and make them available in every new shell. All of them must handle names with spaces.
@setup mk $W/hw3 $U/bin
@task A place for your tools
Every new interactive shell must have `~/bin` in its PATH, exactly once, however often `.bashrc` is read again with `source`. If an earlier lab made you add a line for `~/bin`, replace that line.
@check
p="$(st 'env -i HOME=$HOME TERM=dumb PATH=/usr/bin:/bin bash -ic "source ~/.bashrc; source ~/.bashrc; echo P=\$PATH" 2>/dev/null' | sed -n 's/^P=//p')"
n=$(tr ':' '\n' <<<"$p" | sed 's:/$::' | grep -cx "$U/bin"); [ "$n" = 1 ] || no "After reading .bashrc three times, ~/bin is in PATH $n times."
@solve
sed -i '/HOME\/bin/d' ~/.bashrc; printf '%s\n' 'case ":$PATH:" in *":$HOME/bin:"*) ;; *) PATH="$HOME/bin:$PATH" ;; esac' >> ~/.bashrc
@task extract
`extract FILE` unpacks a `.tar.gz`, `.tar` or `.gz` file into the current folder (for `.gz`: `name.gz` becomes `name`, and the original stays). For anything else, it prints a message to stream 2 and ends with code 1.
@check
[ -x $U/bin/extract ] || no "~/bin/extract isn't there, or isn't executable."; T=/tmp/h3; rm -rf $T; mk "$T/a b" $T/out; echo one > "$T/a b/f 1"; tar -czf "$T/my pack.tar.gz" -C $T "a b"; tar -cf $T/p.tar -C $T "a b"; echo z > $T/note; gzip -k $T/note; rm $T/note; echo x > $T/x.doc; own $T
st "cd $T/out && ~/bin/extract '../my pack.tar.gz'" >/dev/null 2>&1; [ -f "$T/out/a b/f 1" ] || no "It doesn't unpack a .tar.gz with a space in its name."; rm -rf $T/out/*
st "cd $T/out && ~/bin/extract ../p.tar" >/dev/null 2>&1; [ -f "$T/out/a b/f 1" ] || no "It doesn't unpack a .tar."
st "cd $T && ~/bin/extract note.gz" >/dev/null 2>&1; [ -f $T/note ] && [ -f $T/note.gz ] || no "note.gz should become note, and stay."
o="$(st "cd $T && ~/bin/extract x.doc 2>/dev/null")"; [ $? = 1 ] && [ -z "$o" ] || no "For x.doc: a message to stream 2, and code 1."
@solve
cat > ~/bin/extract <<'X'
#!/bin/bash
case "$1" in
  *.tar.gz|*.tgz) tar -xzf "$1" ;;
  *.tar) tar -xf "$1" ;;
  *.gz) gzip -dk -- "$1" ;;
  *) echo "extract: I don't know this kind of file: $1" >&2; exit 1 ;;
esac
X
chmod +x ~/bin/extract
@task biggest
`biggest FOLDER [N]` prints the N largest normal files below FOLDER, as `BYTES PATH`, the largest first. Without N, it's 5. It ends with 1 if FOLDER doesn't exist.
@check
[ -x $U/bin/biggest ] || no "~/bin/biggest isn't there, or isn't executable."; T=/tmp/h3b; rm -rf $T; mk "$T/d e"; for i in 1 2 3 4 5 6 7; do head -c $((i*1000)) /dev/zero > "$T/d e/f $i"; done; own $T
[ "$(st "~/bin/biggest $T 2")" = "$(printf '7000 %s\n6000 %s' "$T/d e/f 7" "$T/d e/f 6")" ] || no "biggest $T 2 prints: $(st "~/bin/biggest $T 2")"
[ "$(st "~/bin/biggest $T" | wc -l)" = 5 ] || no "Without a number, I expect 5 lines."; st '~/bin/biggest /nope' >/dev/null 2>&1; [ $? = 1 ] || no "For a missing folder, the code should be 1."
@solve
cat > ~/bin/biggest <<'X'
#!/bin/bash
[ -d "$1" ] || { echo "biggest: no such folder: $1" >&2; exit 1; }
find "$1" -type f -printf '%s %p\n' | sort -rn | head -n "${2:-5}"
X
chmod +x ~/bin/biggest

@homework hw4 :: Three people and a program :: processes :: 90
A small company moves onto your server. Give everyone exactly what they need, and tame a program that misbehaves. Test as the person themselves, with `sudo -u NAME`.
@setup
[ -e /srv/co/.ready ] || { mkdir -p /srv/co/design /srv/co/pay; echo logo > /srv/co/design/logo.txt; echo secret > /srv/co/pay/salaries.csv; chmod 755 /srv/co; chmod -R a+rX /srv/co; touch /srv/co/.ready; }
@task Accounts
Make the users `ines`, `omar` and `pia`, each with a home folder and `/bin/bash`. Make the group `design` with ines and omar in it, and the group `payroll` with pia.
@check for u in ines omar pia; do id $u >/dev/null 2>&1 || no "There's no user $u."; [ -d /home/$u ] && [ "$(getent passwd $u | cut -d: -f7)" = /bin/bash ] || no "$u has no home folder, or another shell."; done; for p in ines:design omar:design pia:payroll; do id -nG ${p%:*} | grep -qw ${p#*:} || no "${p%:*} isn't in ${p#*:}."; done; id -nG pia | grep -qw design && no "pia shouldn't be in design."; true
@solve sudo groupadd -f design; sudo groupadd -f payroll; for u in ines omar pia; do sudo useradd -m -s /bin/bash $u; done; sudo usermod -aG design ines; sudo usermod -aG design omar; sudo usermod -aG payroll pia
@task Two folders
`/srv/co/design`: members of `design` can add and change files, new files get the group `design`, and everyone else may only look. `/srv/co/pay`: only the group `payroll` gets in, and others can't even see the names.
@check
r(){ su -s /bin/bash "$1" -c "$2" >/dev/null 2>&1; }; id ines >/dev/null 2>&1 || no "Do the accounts first."
r ines 'touch /srv/co/design/.a' || no "ines can't add files to design."; g=$(stat -c %G /srv/co/design/.a); rm -f /srv/co/design/.a; [ "$g" = design ] || no "New files get the group $g."
r omar 'test -w /srv/co/design/logo.txt' || no "omar can't change logo.txt."; r pia 'cat /srv/co/design/logo.txt' || no "pia should be able to look at the logo."; r pia 'touch /srv/co/design/x' && no "pia can write to design."
r pia 'cat /srv/co/pay/salaries.csv' || no "pia can't read the salaries."; r ines 'ls /srv/co/pay' && no "ines can look into pay."; true
@solve sudo chgrp -R design /srv/co/design; sudo chmod 2775 /srv/co/design; sudo chmod 664 /srv/co/design/logo.txt; sudo chgrp -R payroll /srv/co/pay; sudo chmod 2770 /srv/co/pay; sudo chmod 660 /srv/co/pay/salaries.csv
@task One exception
omar must be able to **read** `/srv/co/pay/salaries.csv` for one audit. But omar may not change it, and may not be in the group payroll. ines still gets nothing.
@check
r(){ su -s /bin/bash "$1" -c "$2" >/dev/null 2>&1; }; r omar 'cat /srv/co/pay/salaries.csv' || no "omar can't read it."; r omar 'test -w /srv/co/pay/salaries.csv' && no "omar can change it."; id -nG omar | grep -qw payroll && no "omar shouldn't be in payroll."; r ines 'cat /srv/co/pay/salaries.csv' && no "ines can read it too."; true
@solve sudo setfacl -m u:omar:x /srv/co/pay; sudo setfacl -m u:omar:r /srv/co/pay/salaries.csv
@task The noisy neighbour
A program called `resizer` runs as root. It keeps the processor busy, and writes to a file that nobody knows about. Give it the niceness 15, and save the path of the file it has open for writing in `~/work/hw4-file.txt`. Then stop it cleanly, and make sure it's really gone. (Do it in this order: the check wants the niceness noted in `~/work/hw4-nice.txt`, as `ps -o ni=` shows it.)
@setup
[ -e /srv/co/.resizer ] || { mkdir -p /var/spool/resizer; printf '#!/bin/bash\nexec 8>>/var/spool/resizer/queue-77\ntrap "echo bye >&8; exit 0" TERM\nwhile :; do for i in {1..3000}; do :; done; sleep 0.02; done\n' > /usr/local/bin/resizer; chmod 755 /usr/local/bin/resizer; setsid /usr/local/bin/resizer >/dev/null 2>&1 </dev/null & touch /srv/co/.resizer; sleep 0.3; }
@check is $W/hw4-nice.txt 15; is $W/hw4-file.txt /var/spool/resizer/queue-77; pgrep -f bin/resizer >/dev/null && no "It's still running."; grep -q bye /var/spool/resizer/queue-77 || no "It's gone, but it wasn't stopped cleanly."
@solve p=$(pgrep -f bin/resizer | head -1); sudo renice -n 15 -p $p >/dev/null; ps -o ni= -p $p | tr -d ' ' > ~/work/hw4-nice.txt; sudo readlink /proc/$p/fd/8 > ~/work/hw4-file.txt; sudo kill $p; sleep 0.6

@homework hw5 :: A service with a safety net :: scripting :: 120
Put a small note server into production, properly: its own user, limits, logs, a nightly backup and a check of the disk. This is the size of a normal task in your first months at work.
@setup
mkdir -p /opt/notes; cat > /opt/notes/notes.py <<'X'
"""notes.py: PUT /name saves a note, GET /name reads it. Needs NOTES_DIR (a folder it can write to) and NOTES_PORT."""
import http.server, os, pathlib, re, sys
d = pathlib.Path(os.environ["NOTES_DIR"]); (d / ".probe").write_text("ok")
class H(http.server.BaseHTTPRequestHandler):
    def _p(self):
        n = self.path.strip("/"); return d / n if re.fullmatch(r"[a-z0-9]+", n) else None
    def _s(self, c, b=b""): self.send_response(c); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path == "/health": return self._s(200, b"ok\n")
        p = self._p(); self._s(200, p.read_bytes()) if p and p.exists() else self._s(404)
    def do_PUT(self):
        p = self._p()
        if not p: return self._s(400)
        p.write_bytes(self.rfile.read(int(self.headers.get("Content-Length", 0)))); print("saved", p.name, flush=True); self._s(201)
    def log_message(self, *a): pass
http.server.HTTPServer(("127.0.0.1", int(os.environ["NOTES_PORT"])), H).serve_forever()
X
@task The service
Read the first line of `/opt/notes/notes.py`. Then write `notes.service`: port 8701, notes in `/var/lib/notes`, a user of its own called `notes`, back after a crash, started at boot, at most 120 MB of memory, no new privileges, the program file can't be changed by the service.
@timeout 40
@check
[ "$(systemctl is-enabled notes 2>/dev/null)" = enabled ] || no "notes isn't enabled."; [ "$(curl -s -m 3 localhost:8701/health)" = ok ] || no "localhost:8701/health doesn't answer."
s(){ systemctl show notes -p "$1" --value; }; p=$(s MainPID); [ "$(ps -o user= -p $p)" = notes ] || no "It should run as the user notes."
[ "$(s MemoryMax)" = 125829120 ] || no "The memory limit isn't 120M."; [ "$(s NoNewPrivileges)" = yes ] || no "It can get new privileges."
curl -s -X PUT -d probe localhost:8701/probe1; [ "$(cat /var/lib/notes/probe1 2>/dev/null)" = probe ] || no "A saved note doesn't end up in /var/lib/notes."; rm -f /var/lib/notes/probe1
su -s /bin/bash notes -c 'test -w /opt/notes/notes.py || test -w /opt/notes' && no "The service could change its own program."
kill -9 $p; for i in $(seq 14); do sleep 0.5; [ "$(curl -s -m 1 localhost:8701/health)" = ok ] && exit 0; done; no "It didn't come back after a crash."
@solve
sudo useradd -r -s /usr/sbin/nologin notes
printf '[Unit]\nDescription=Notes\nAfter=network.target\n[Service]\nUser=notes\nStateDirectory=notes\nEnvironment=NOTES_DIR=/var/lib/notes NOTES_PORT=8701\nExecStart=/usr/bin/python3 /opt/notes/notes.py\nRestart=on-failure\nRestartSec=1\nMemoryMax=120M\nNoNewPrivileges=yes\nProtectSystem=strict\n[Install]\nWantedBy=multi-user.target\n' | sudo tee /etc/systemd/system/notes.service >/dev/null; sudo systemctl daemon-reload; sudo systemctl enable --now notes 2>/dev/null; sleep 1.2
@task The backup
Save a note called `first` in the service (with `curl -X PUT -d 'text' localhost:8701/first`). Then write a timer `notes-save.timer` that each night at 03:40 packs `/var/lib/notes` into `/var/backups/notes/notes-DATE.tar.gz` (date as 2026-12-29), and catches up if the machine was off. Only the last 7 files are kept. Run it once.
@timeout 40
@check
[ "$(systemctl is-active notes-save.timer)/$(systemctl is-enabled notes-save.timer)" = active/enabled ] || no "The timer isn't active and enabled."; systemctl show notes-save.timer -p TimersCalendar --value | grep -q 03:40:00 || no "The time isn't 03:40."; [ "$(systemctl show notes-save.timer -p Persistent --value)" = yes ] || no "It wouldn't catch up."
B=/var/backups/notes; tar -tzf $B/notes-$(date +%F).tar.gz 2>/dev/null | grep -q first || no "Today's backup is missing, or the note first isn't in it."
for i in $(seq 1 9); do [ -e $B/notes-2020-01-0$i.tar.gz ] || touch -d "2020-01-0$i" $B/notes-2020-01-0$i.tar.gz; done; systemctl start notes-save.service || no "The backup service fails."
n=$(ls $B/notes-*.tar.gz | wc -l); f $B/notes-$(date +%F).tar.gz; rm -f $B/notes-2020-*; [ $n = 7 ] || no "I added 9 old files and ran it. Now there are $n, and it should be 7."
@solve
curl -s -X PUT -d 'my first note' localhost:8701/first
printf '#!/bin/bash\nset -euo pipefail\nb=/var/backups/notes; mkdir -p "$b"\nt=$(mktemp "$b/.tmp.XXXXXX"); trap '"'"'rm -f "$t"'"'"' EXIT\ntar -czf "$t" -C /var/lib notes\nmv "$t" "$b/notes-$(date +%%F).tar.gz"\nls -1 "$b"/notes-*.tar.gz | sort -r | tail -n +8 | xargs -r rm --\n' | sudo tee /usr/local/bin/notes-save >/dev/null; sudo chmod 755 /usr/local/bin/notes-save
printf '[Unit]\nDescription=Save the notes\n[Service]\nType=oneshot\nExecStart=/usr/local/bin/notes-save\n' | sudo tee /etc/systemd/system/notes-save.service >/dev/null
printf '[Unit]\nDescription=Save the notes each night\n[Timer]\nOnCalendar=*-*-* 03:40:00\nPersistent=true\n[Install]\nWantedBy=timers.target\n' | sudo tee /etc/systemd/system/notes-save.timer >/dev/null
sudo systemctl daemon-reload; sudo systemctl enable --now notes-save.timer 2>/dev/null; sudo systemctl start notes-save.service

@homework hw6 :: A tool for the whole team :: scripting :: 120
Write a script that others will use on servers you've never seen. It has to be clear, safe and boring. Then use it over SSH.
@setup
mk $W/hw6; id remote1 >/dev/null 2>&1 || useradd -m -s /bin/bash remote1; [ -e $U/.ssh/id_ed25519 ] || { install -d -m 700 -o student -g student $U/.ssh; su student -c 'ssh-keygen -q -t ed25519 -N "" -f ~/.ssh/id_ed25519'; }
@task healthcheck.sh
Write `~/work/hw6/healthcheck.sh [-d PERCENT] [-s SERVICE]...`. It prints one line per check: `OK disk`, `WARN disk` (if `/` is fuller than PERCENT, default 90), and for each `-s`: `OK service NAME` or `FAIL service NAME`. It ends with 0 if all is OK, 1 if there's any WARN or FAIL, and 2 for an unknown option (with a usage message to stream 2). shellcheck has nothing to say.

Two commands give you the facts. Try them first:
```
df --output=pcent /
systemctl is-active --quiet cron; echo $?
```
The first prints how full `/` is, under a heading. The second prints nothing: its exit code is 0 if the service `cron` is running.
@check
S=$W/hw6/healthcheck.sh; f $S; shellcheck $S >/dev/null 2>&1 || no "shellcheck finds something."; r(){ o="$(st "bash ~/work/hw6/healthcheck.sh $1 2>/dev/null")"; c=$?; }
r ""; [ "$o" = "OK disk" ] && [ $c = 0 ] || no "Without options I expect only OK disk, and code 0. I got: $o, code $c"
r "-d 0"; [ "$o" = "WARN disk" ] && [ $c = 1 ] || no "With -d 0 I expect WARN disk and code 1. I got: $o, code $c"
r "-s cron -s nothere"; [ "$o" = "$(printf 'OK disk\nOK service cron\nFAIL service nothere')" ] && [ $c = 1 ] || no "With -s cron -s nothere I got: $(tr '\n' ';' <<<"$o") code $c"
r "-x"; [ $c = 2 ] && [ -z "$o" ] || no "With -x I expect a usage message on stream 2 and code 2. Code was $c."
@solve
cat > ~/work/hw6/healthcheck.sh <<'X'
#!/bin/bash
# healthcheck.sh [-d PERCENT] [-s SERVICE]...
limit=90 services=() code=0
while getopts ":d:s:" opt; do
  case "$opt" in
    d) limit="$OPTARG" ;;
    s) services+=("$OPTARG") ;;
    *) echo "usage: healthcheck.sh [-d PERCENT] [-s SERVICE]..." >&2; exit 2 ;;
  esac
done
used=$(df --output=pcent / | tail -1 | tr -dc '0-9')
if (( used > limit )); then echo "WARN disk"; code=1; else echo "OK disk"; fi
for s in "${services[@]}"; do
  if systemctl is-active --quiet "$s"; then echo "OK service $s"; else echo "FAIL service $s"; code=1; fi
done
exit "$code"
X
@task Without copying it
This is how one script checks twenty servers: it stays on your machine, and ssh runs it on the others. Here the other server is the user `remote1` on this machine. The key isn't the point, so copy these two lines. They let your key in at `remote1`:
```
sudo install -d -m 700 -o remote1 -g remote1 /home/remote1/.ssh
sudo install -m 600 -o remote1 -g remote1 ~/.ssh/id_ed25519.pub /home/remote1/.ssh/authorized_keys
```
Then run your script **there**, without saving it on the other side: `ssh remote1@localhost bash -s -- -s ssh < healthcheck.sh`. Save the output in `~/work/hw6/remote.txt`.
@check
st 'ssh -o BatchMode=yes -o StrictHostKeyChecking=accept-new remote1@localhost true' >/dev/null 2>&1 || no "The login as remote1 with your key doesn't work."; is $W/hw6/remote.txt "OK disk OK service ssh"; [ -z "$(find /home/remote1 -name '*healthcheck*')" ] || no "There's a copy of the script at remote1's."
@solve
sudo install -d -m 700 -o remote1 -g remote1 /home/remote1/.ssh; sudo install -m 600 -o remote1 -g remote1 ~/.ssh/id_ed25519.pub /home/remote1/.ssh/authorized_keys; ssh -o StrictHostKeyChecking=accept-new remote1@localhost bash -s -- -s ssh < ~/work/hw6/healthcheck.sh > ~/work/hw6/remote.txt

@report r1 :: What happened last night? :: text :: 250
Use the logs from homework 2 as your evidence. You're writing for the head of the company, who's smart and doesn't know Linux. They want to know: were we attacked, did it work, and what broke on the website? Decide what matters, and leave the rest out.
@sections
Summary :: Three sentences: what happened, how bad it is, what should be done. Someone who only reads this must be well informed.
What I looked at :: Which logs, which time span, and which commands. Someone else must be able to repeat it.
What I found :: The facts, with numbers. Failed logins and where they came from. Which pages failed, and how often.
What it means :: Your judgement. Did anybody get in? How sure are you? What don't you know?
What I suggest :: At most three things, the most important first, each with a reason.
@rubric
4 :: The summary stands alone, and says what should be done.
4 :: Another person could repeat it: logs, time span and commands are named.
4 :: Every claim has a number or a log line behind it.
4 :: Facts and guesses are kept apart. It says what isn't known.
4 :: Plain words. The head of the company would understand all of it.
@sample
**Summary.** Last night, four addresses tried to guess passwords on our server, about 500 times in all. None of them got in. The ordering page was broken for about two hours in the early afternoon, and that hurt us more than the attack: the web team should look at it today.

**What I looked at.** Two logs of the server web01 for 14 October 2026: `auth.log` (logins) and `access.log` (visits to the website). I counted failed logins per address with `grep 'Failed password' auth.log | grep -o 'from [0-9.]*' | sort | uniq -c | sort -rn`, successful ones the same way with `Accepted`, and error pages with `awk '$9 >= 500 {n[$7]++} END {for (p in n) print n[p], p}' access.log`.

**What I found.** The address 192.0.2.66 made 300 of the failed attempts, 198.51.100.8 made 103, 203.0.113.77 made 66 and 192.0.2.10 made 34. All 185 successful logins came from two other addresses, 203.0.113.4 and 203.0.113.9, and all of them used a key and not a password. On the website, `/api/orders` had 64 server errors, about twice as many as any other page. Most of them happened between roughly 12:40 and 14:35.

**What it means.** The guessing looks automatic. Every server on the internet sees this all day. None of the attacking addresses had a successful login, so I'm fairly sure that nobody got in this way. I'm assuming that the two good addresses belong to our own people, and that should be confirmed. Customers who wanted to order in those two hours often couldn't. These logs don't say why the page failed. The application's own log should.

**What I suggest.** First, the web team reads the application's log from 12:35 on, to find out what broke the ordering page. Second, we get a warning when a page fails this often, so that we don't hear of it a day later. Third, we allow logins only with keys. Our own people already use them, and then guessing passwords can't work at all.

@report r2 :: Watching a program at work :: processes :: 300
An experiment, written like one. Choose any small command, such as `ls`, `cat` or `cp`. Ask a question about how it works that you can answer with `strace`, `time` or `/proc`. Examples: Does `cp` read a file in one piece or in many? How many files does `ls -l` look at, compared with `ls`? What does `cat` do when the file is empty? Guess first. Then measure.
@sections
Question and guess :: What do you want to know, and what do you expect? Write this before you measure.
Method :: The exact commands, the machine, and how often you repeated it.
Results :: What you measured. A small table is good. No opinions here.
Explanation :: What does it tell you about how the program and the kernel work together? Was your guess right?
Limits :: What could have disturbed the measurement? What would you measure next?
@rubric
4 :: The question is clear, and can be answered by measuring.
4 :: The method can be repeated exactly.
4 :: The results are complete, and kept apart from opinions.
4 :: The explanation uses what the course taught: system calls, processes, the cache.
4 :: It's honest about limits, and about a wrong guess.
@sample
**Question and guess.** Does `cp` read a file in one go or in pieces, and does that change with the size of the file? I expected pieces of 4 KB, because that's the size of a page in memory.

**Method.** On my campus server I made files with `head -c 10K`, `1M` and `100M` from /dev/urandom. For each, I ran `strace -c cp file copy` three times, and `strace -e trace=read,write,copy_file_range cp file copy 2>&1 | tail` once, to see single calls.

**Results.** For all three files, `cp` first tried the call `copy_file_range`. The number of calls stayed very small, even for 100 MB: the kernel was asked to copy, and `cp` itself never saw the data. When I forced the old way with `cat file > copy`, I saw reads and writes of 131072 bytes, and their number grew with the file: 1 for 10 KB, 8 for 1 MB, 800 for 100 MB. The counts were the same in all three runs.

**Explanation.** My guess was wrong twice. First, `cat` uses pieces of 128 KB and not 4 KB. That makes sense, because each system call costs a switch into the kernel and back, so fewer and larger calls are cheaper. Second, modern `cp` doesn't move the data through its own memory at all. It asks the kernel to copy from file to file. This saves two trips across the border between user mode and kernel mode for each piece.

**Limits.** strace slows a program down, so I counted calls and didn't compare times. My server's disk is an overlay, and another filesystem might refuse `copy_file_range`, and then `cp` would fall back to reads and writes. Next, I'd repeat this on the ext4 disk of my Pi, and measure the time without strace.

@report r3 :: A runbook for your server :: network :: 350
A runbook is what a tired colleague reads at 3 a.m. when your service is down. Write one for the note server from homework 5, or for something that really runs in your homelab. It isn't an essay. It's a set of instructions that must work for someone who has never seen the machine.
@sections
What it is :: One paragraph: what the service does, who uses it, where it runs, where its data is.
Is it healthy? :: The commands to run first, and what good output looks like.
Usual problems :: At least three: the symptom, how to confirm it, how to repair it.
Restore :: How to bring the data back from the backup, step by step. You must have tried this once.
Who and where :: Whom to call, where the logs are, what must never be done.
@rubric
4 :: A stranger could check the service's health within two minutes.
4 :: Each problem has a symptom, a way to confirm it, and a repair.
4 :: The restore was really tried, and it says when.
4 :: Commands can be copied as they are, and show what good output looks like.
4 :: It warns of what could make things worse.
@sample
**What it is.** `notes` is a small web service that saves short notes for the team. It runs on the server campus as the user `notes`, and listens only on 127.0.0.1:8701. The notes are plain files in `/var/lib/notes`. If it's down, nobody can save notes, but nothing else depends on it.

**Is it healthy?** Run `curl -s localhost:8701/health`. Good: `ok`. Then `systemctl status notes`. Good: *active (running)*, and a start time that isn't a few seconds ago. If it started very recently, it may be crashing again and again: `systemctl show notes -p NRestarts`.

**Usual problems.**
*It doesn't answer, and the status says failed.* Look at `sudo journalctl -u notes -n 30`. "Address already in use": `sudo ss -tlnp | grep 8701` shows who has the port. Stop that, then `sudo systemctl restart notes`.
*It keeps restarting, and the result is oom-kill.* It has reached its limit of 120 MB. Restart it, note the time, and tell its owner. Don't simply raise the limit.
*Saving fails, reading works.* The disk may be full: `df -h /var`. Free some space with `sudo journalctl --vacuum-size=200M`. If the disk is fine, check that `/var/lib/notes` belongs to `notes`.

**Restore.** Tried on 29 December 2026, and it took two minutes. 1. `sudo systemctl stop notes`. 2. `sudo mv /var/lib/notes /var/lib/notes.broken`. 3. `sudo tar -xzf /var/backups/notes/notes-DATE.tar.gz -C /var/lib`. 4. `ls -l /var/lib/notes`: the files belong to `notes`. 5. `sudo systemctl start notes`, and check the health. You lose what was written since 03:40.

**Who and where.** The owner is in the team list. Logs: `journalctl -u notes`. Backups: `/var/backups/notes`, the last seven days. **Never** delete `/var/lib/notes.broken` before the owner has looked at it, and never run the service as root to "fix" a permission problem.

@examination midterm :: Midterm exam :: shell :: 90 :: 24 :: 70 :: what files inside text edit shell
Modules 1 to 6. 24 questions, and 6 goals on your campus server with new values each time. You may use the terminal, man pages and your own notes, as you would at work. No hints. The goals tell you whether they're met, and not what's wrong.
@setup
rm -rf $W/midterm; mk $W/midterm; cd $W/midterm; S=${SEED:-1}
python3 - $S <<'X'
import os, random, sys, gzip
r = random.Random(int(sys.argv[1])); w = "amber basil cedar delta ember flint grove hazel iris juniper".split(); r.shuffle(w)
shop, lost, code = w[0], w[1], r.randint(1000, 9999)
for i in range(40):
    d = f"tree/{r.choice(w)}/{r.choice(w)} {r.randint(1,4)}"; os.makedirs(d, exist_ok=True)
    open(f"{d}/file {i}.{r.choice(['txt','log','conf'])}", "w").write(f"{r.choice(w)} {i}\n")
d = f"tree/{w[3]}/deep place"; os.makedirs(d, exist_ok=True); open(f"{d}/.{lost}.conf", "w").write(f"token={code}\n")
users = [f"{a}{b}" for a in ("lin","tom","eva","raj","zoe","kim") for b in ("", "2")]
with open("sales.log", "w") as f:
    for i in range(600):
        f.write(f"2026-11-{r.randint(1,30):02d} {r.choice(w[:5])} {r.choice(users)} {r.choice(['paid','paid','paid','failed'])} {r.randint(1,400)}.{r.randint(0,99):02d}\n")
cat = [shop, lost]; print(f"SET SHOP={shop}\nSET LOST={lost}\nSET CODE={code}\nSET PORT={r.randint(3000,9000)}\nSET N={r.randint(3,6)}")
os.makedirs("rel/v1"); os.makedirs("rel/v2"); open("rel/v1/id","w").write("1"); open("rel/v2/id","w").write("2")
open("app.conf","w").write("# app\n#port = 80\nname = app\nmode = test\n")
X
ln -s rel/v1 live; own $W/midterm
@task Find the lost token
Somewhere under `~/work/midterm/tree` there's a hidden file `.{LOST}.conf`. Save the number after `token=` in `~/work/midterm/token.txt`.
@check is $W/midterm/token.txt "$CODE"
@solve cd ~/work/midterm; find tree -name ".$LOST.conf" -exec cat {} + | cut -d= -f2 > token.txt
@task Failed payments
In `~/work/midterm/sales.log` (date, shop, user, state, amount): how many lines of the shop `{SHOP}` have the state `failed`? Save the number in `~/work/midterm/failed.txt`.
@check is $W/midterm/failed.txt "$(awk -v s="$SHOP" '$2==s && $4=="failed"' $W/midterm/sales.log | wc -l)"
@solve cd ~/work/midterm; awk -v s="$SHOP" '$2==s && $4=="failed"' sales.log | wc -l > failed.txt
@task The best customers
From the same file: add up the amounts of all `paid` lines per user. Save the names of the {N} users with the largest sums in `~/work/midterm/best.txt`, the largest first, one per line.
@check is $W/midterm/best.txt "$(awk '$4=="paid"{s[$3]+=$5} END{for(u in s) printf "%.2f %s\n",s[u],u}' $W/midterm/sales.log | sort -rn | head -$N | awk '{print $2}')"
@solve cd ~/work/midterm; awk '$4=="paid"{s[$3]+=$5} END{for(u in s) printf "%.2f %s\n",s[u],u}' sales.log | sort -rn | head -$N | awk '{print $2}' > best.txt
@task Switch and set
In `~/work/midterm`: point the symlink `live` to `rel/v2` (relative). In `app.conf`, make the port line active with the value {PORT}, and set `mode` to `live`. The file keeps its 4 lines.
@check cd $W/midterm; [ -L live ] && [ "$(readlink live | sed 's:/$::')" = rel/v2 ] && [ ! -e rel/v1/v2 ] || no x; grep -qx "port = $PORT" app.conf && grep -qx 'mode = live' app.conf && [ "$(wc -l < app.conf)" = 4 ] || no x
@solve cd ~/work/midterm; ln -sfn rel/v2 live; sed -i -E "s/^#?port.*/port = $PORT/; s/^mode.*/mode = live/" app.conf
@task Pack only the logs
Make `~/work/midterm/logs.tar.gz` with all `.log` files from `~/work/midterm/tree`, with paths that start with `tree/`, and nothing else in it. Some folders have spaces in their names.
@check cd $W/midterm; diff -q <(find tree -type f -name '*.log' | sort) <(tar -tzf logs.tar.gz 2>/dev/null | grep -v '/$' | sort) >/dev/null || no x; tar -tzf logs.tar.gz | grep -q . || no x
@solve cd ~/work/midterm; find tree -type f -name '*.log' -print0 | tar -czf logs.tar.gz --null -T -
@task A command with a memory
Write the executable script `~/work/midterm/note`. `note some words` adds a line with today's date (as 2026-12-29), a space and the words to `~/work/midterm/notes.txt`. Without any words it prints a message to stream 2, adds nothing, and ends with 1.
@check
cd $W/midterm; [ -x note ] || no x; rm -f notes.txt; st 'cd / && ~/work/midterm/note "two  spaces" and more' >/dev/null 2>&1 || no x; st 'cd /tmp && ~/work/midterm/note second' >/dev/null 2>&1
o="$(st '~/work/midterm/note 2>/dev/null')"; [ $? = 1 ] && [ -z "$o" ] || no x; d=$(date +%F); [ "$(cat notes.txt)" = "$(printf '%s two  spaces and more\n%s second' $d $d)" ] || no x
@solve
cat > ~/work/midterm/note <<'X'
#!/bin/bash
[ $# -gt 0 ] || { echo "usage: note WORDS" >&2; exit 1; }
echo "$(date +%F) $*" >> ~/work/midterm/notes.txt
X
chmod +x ~/work/midterm/note

@examination final :: Final exam :: network :: 150 :: 40 :: 75 :: what files inside text edit shell users processes resources services scripting network
The whole course. 40 questions, and 8 goals on your campus server. Some goals ask you to build something. Others give you a broken server and one sentence from an unhappy user. It's long on purpose: plan your time, and begin with what you know. You may use the terminal, man pages and your own notes.
@setup
S=${SEED:-1}; rm -rf $W/final; mk $W/final
names=(otter heron lynx raven bison crane); N1=${names[$((S % 6))]}; N2=${names[$(( (S / 6 + 1 + S % 6) % 6 ))]}; [ $N1 = $N2 ] && N2=osprey
PORT=$(( 8800 + S % 90 )); WEB=$(( 9100 + S % 80 )); H=$(( S % 5 + 1 )); M=$(( S % 50 + 10 ))
for u in $(getent passwd | awk -F: '$5=="exam"{print $1}'); do pkill -9 -u $u; userdel -r $u 2>/dev/null; done; for g in crew-otter crew-heron crew-lynx crew-raven crew-bison crew-crane; do groupdel $g 2>/dev/null; done
for s in exam-web exam-api exam-job; do systemctl disable --now $s.service $s.timer >/dev/null 2>&1; rm -rf /etc/systemd/system/$s.*; done; pkill -9 -f exam-squatter; pkill -9 -f exam-hog; rm -rf /srv/exam /opt/exam /var/lib/exam /etc/exam /usr/local/bin/exam-*; systemctl daemon-reload; systemctl reset-failed 2>/dev/null
useradd -r -c exam -s /usr/sbin/nologin examweb; useradd -m -c exam -s /bin/bash guest-$N2
mkdir -p /srv/exam/docs/plans /opt/exam /var/lib/exam/page /etc/exam; echo "plan $S" > /srv/exam/docs/plans/plan.txt; chmod 755 /srv/exam /srv/exam/docs/plans; chmod 700 /srv/exam/docs
cat > /opt/exam/web.py <<'X'
import http.server, sys
c = dict(l.strip().split("=", 1) for l in open("/etc/exam/web.conf") if "=" in l and not l.startswith("#"))
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        try: b = open(c["page"], "rb").read()
        except OSError as e: print("page:", e, file=sys.stderr, flush=True); self.send_response(500); self.end_headers(); return
        self.send_response(200); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass
http.server.HTTPServer(("127.0.0.1", int(c["port"])), H).serve_forever()
X
echo "the page of $N1" > /var/lib/exam/page/index.html
printf '[Unit]\nDescription=Exam web\n[Service]\nUser=examweb\nExecStart=/usr/bin/python3 /opt/exam/web.py\n[Install]\nWantedBy=multi-user.target\n' > /etc/systemd/system/exam-web.service
printf 'port=%s\npage=/var/lib/exam/page/index.html\n' $WEB > /etc/exam/web.conf
case $(( S % 3 )) in 0) chmod 700 /var/lib/exam/page ;; 1) sed -i 's/index.html/index.htm/' /etc/exam/web.conf ;; 2) sed -i 's#/opt/exam/web.py#/opt/exam/wep.py#' /etc/systemd/system/exam-web.service ;; esac
case $(( S / 3 % 2 )) in 0) printf 'import socket,time\ns=socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(("127.0.0.1",%s)); s.listen()\nwhile True: time.sleep(60)\n' $WEB > /usr/local/bin/exam-squatter; setsid python3 /usr/local/bin/exam-squatter >/dev/null 2>&1 </dev/null & ;; 1) sed -i 's/examweb/exam-web/' /etc/systemd/system/exam-web.service ;; esac
cat > /usr/local/bin/exam-hog <<'X'
#!/bin/bash
exec 5>>/var/lib/exam/hog.data
rm -f /var/lib/exam/hog.data
trap 'exit 0' TERM
while :; do for i in {1..2000}; do :; done; sleep 0.03; done
X
chmod 755 /usr/local/bin/exam-hog; setsid /usr/local/bin/exam-hog >/dev/null 2>&1 </dev/null &
python3 - $S > $W/final/requests.log <<'X'
import random, sys
r = random.Random(int(sys.argv[1]))
for i in range(900): print(f"2026-12-{r.randint(1,28):02d}T{r.randint(0,23):02d}:{r.randint(0,59):02d} host={r.choice(['a','b','c'])} path=/{r.choice(['cart','login','home','pay','search'])} code={r.choice([200]*8+[404,500,503])} ms={int(r.expovariate(1/300))}")
X
own $W/final; systemctl daemon-reload; systemctl enable exam-web >/dev/null 2>&1; systemctl start exam-web 2>/dev/null; sleep 0.7
echo "SET N1=$N1"; echo "SET N2=$N2"; echo "SET PORT=$PORT"; echo "SET WEB=$WEB"; echo "SET H=$H"; echo "SET M=$M"
@task Numbers from a log
In `~/work/final/requests.log`, count the lines per `path` with a code of 500 or higher. Save `NUMBER PATH` (such as `12 /cart`), largest first, in `~/work/final/errors.txt`.
@check f $W/final/errors.txt; w="$(grep -E 'code=5[0-9]{2} ' $W/final/requests.log | grep -o 'path=[^ ]*' | cut -d= -f2 | sort | uniq -c | awk '{print $1,$2}' | sort)"; [ "$(awk '{print $1,$2}' $W/final/errors.txt | sort)" = "$w" ] || no x; awk '{print $1}' $W/final/errors.txt | sort -rnc 2>/dev/null || no x
@solve cd ~/work/final; grep -E 'code=5[0-9]{2} ' requests.log | grep -o 'path=[^ ]*' | cut -d= -f2 | sort | uniq -c | sort -rn | awk '{print $1,$2}' > errors.txt
@task A crew and their folder
Make the group `crew-{N1}` and the user `{N1}` (home folder, bash) in it. Make `/srv/exam/crew`, where only members of that group can read, add and change files, and new files get the group by themselves. New files there must be writable for the group, whatever the umask of the person is.
@check
id $N1 >/dev/null 2>&1 && [ -d /home/$N1 ] && id -nG $N1 | grep -qw crew-$N1 || no x; D=/srv/exam/crew; r(){ su -s /bin/bash "$1" -c "$2" >/dev/null 2>&1; }
r $N1 "umask 022; echo a > $D/.t" || no x; g="$(stat -c %G $D/.t)"; a="$(getfacl -cp $D/.t 2>/dev/null | grep -E "^(group::|group:crew-$N1:)" | grep -c 'rw')"; e="$(getfacl -cp $D/.t | grep '^mask' | grep -c 'rw')"; rm -f $D/.t
[ "$g" = crew-$N1 ] && [ "$a" -ge 1 ] && [ "$e" = 1 ] || no x; r guest-$N2 "ls $D" && no x; true
@solve sudo groupadd crew-$N1; sudo useradd -m -c exam -s /bin/bash -G crew-$N1 $N1; sudo mkdir -p /srv/exam/crew; sudo chgrp crew-$N1 /srv/exam/crew; sudo chmod 2770 /srv/exam/crew; sudo setfacl -d -m g::rwx,g:crew-$N1:rwx,m::rwx,o::--- /srv/exam/crew
@task "I can't open the plan"
The user `guest-{N2}` must be able to read `/srv/exam/docs/plans/plan.txt`, and can't. Nobody else gets more than they have now, and `guest-{N2}` can't change anything.
@check
r(){ su -s /bin/bash "$1" -c "$2" >/dev/null 2>&1; }; r guest-$N2 'cat /srv/exam/docs/plans/plan.txt' || no x; r examweb 'cat /srv/exam/docs/plans/plan.txt' && no x; r guest-$N2 'test -w /srv/exam/docs || test -w /srv/exam/docs/plans || test -w /srv/exam/docs/plans/plan.txt' && no x; true
@solve sudo setfacl -m u:guest-$N2:x /srv/exam/docs
@task "The page is down"
`exam-web` should show its page on `localhost:{WEB}`. It doesn't. Repair it. It runs as the user `examweb`, starts at boot, and `/opt/exam/web.py` stays as it is. Nothing gets `777`.
@timeout 40
@check curl -s -m 3 localhost:$WEB | grep -q "the page of $N1" || no x; p=$(systemctl show exam-web -p MainPID --value); [ "$p" != 0 ] && [ "$(ps -o user= -p $p)" = examweb ] && [ "$(systemctl is-enabled exam-web)" = enabled ] || no x; [ -z "$(find /var/lib/exam /opt/exam /etc/exam -perm -o+w ! -type l)" ] || no x
@solve
sudo pkill -f exam-squatter; sudo chmod 755 /var/lib/exam/page; sudo sed -i 's/index.htm$/index.html/' /etc/exam/web.conf; sudo sed -i 's/wep.py/web.py/; s/User=exam-web/User=examweb/' /etc/systemd/system/exam-web.service; sudo systemctl daemon-reload; sudo systemctl reset-failed exam-web 2>/dev/null; sudo systemctl restart exam-web; sleep 1.2
@task "Something eats the machine"
A program keeps a processor busy, and holds a file open that was already removed. Save its PID on the first line of `~/work/final/hog.txt`, and the full path that the file **had** on the second. Then stop the program cleanly (not with KILL).
@check
f $W/final/hog.txt; p=$(sed -n 1p $W/final/hog.txt | tr -dc 0-9); [ "$(sed -n 2p $W/final/hog.txt | xargs)" = /var/lib/exam/hog.data ] || no x; [ -n "$p" ] && [ ! -d /proc/$p ] && ! pgrep -f bin/exam-hog >/dev/null || no x
@solve p=$(pgrep -f bin/exam-hog | head -1); { echo $p; echo /var/lib/exam/hog.data; } > ~/work/final/hog.txt; sudo kill $p; sleep 0.5
@task A new service
Make `exam-api.service`: it runs `python3 -m http.server {PORT} --bind 127.0.0.1` in the folder `/srv/exam/api` (make it, with a file `ok.txt` that holds `ok`), as the user `examweb`, with at most 150 MB of memory. It comes back within 5 seconds after a crash, and starts at boot.
@timeout 40
@check
[ "$(curl -s -m 3 localhost:$PORT/ok.txt)" = ok ] || no x; s(){ systemctl show exam-api -p "$1" --value; }; p=$(s MainPID); [ "$p" != 0 ] && [ "$(ps -o user= -p $p)" = examweb ] && [ "$(s MemoryMax)" = 157286400 ] && [ "$(systemctl is-enabled exam-api)" = enabled ] || no x
kill -9 $p; for i in $(seq 13); do sleep 0.5; [ "$(curl -s -m 1 localhost:$PORT/ok.txt)" = ok ] && exit 0; done; no x
@solve
sudo mkdir -p /srv/exam/api; echo ok | sudo tee /srv/exam/api/ok.txt >/dev/null
printf "[Unit]\nDescription=Exam api\n[Service]\nUser=examweb\nWorkingDirectory=/srv/exam/api\nExecStart=/usr/bin/python3 -m http.server $PORT --bind 127.0.0.1\nRestart=always\nRestartSec=1\nMemoryMax=150M\n[Install]\nWantedBy=multi-user.target\n" | sudo tee /etc/systemd/system/exam-api.service >/dev/null; sudo systemctl daemon-reload; sudo systemctl enable --now exam-api 2>/dev/null; sleep 1.5
@task A script for the night
Write `/usr/local/bin/exam-pack SOURCE TARGET` (executable for all). It packs the folder SOURCE into `TARGET/pack.tar.gz`. If SOURCE is missing, it ends with a code other than 0, and an existing `pack.tar.gz` stays as it was. Paths may have spaces. `shellcheck` has nothing to say. Then make `exam-job.timer`, active and enabled, which each day at 0{H}:{M} packs `/srv/exam/docs` into `/var/lib/exam`.
@check
P=/usr/local/bin/exam-pack; [ -x $P ] && shellcheck $P >/dev/null 2>&1 || no x; T="/tmp/fi nal"; rm -rf "$T"; mk "$T/s r c" "$T/out"; echo 1 > "$T/s r c/a"; own "$T"; st "$P '$T/s r c' '$T/out'" >/dev/null 2>&1 || no x; tar -tzf "$T/out/pack.tar.gz" | grep -q '/a$' || no x
a=$(sha256sum < "$T/out/pack.tar.gz"); st "$P '$T/none' '$T/out'" >/dev/null 2>&1 && no x; [ "$a" = "$(sha256sum < "$T/out/pack.tar.gz")" ] || no x
[ "$(systemctl is-active exam-job.timer)/$(systemctl is-enabled exam-job.timer)" = active/enabled ] && systemctl show exam-job.timer -p TimersCalendar --value | grep -q "0$H:$M:00" || no x
rm -f /var/lib/exam/pack.tar.gz; systemctl start exam-job.service || no x; tar -tzf /var/lib/exam/pack.tar.gz | grep -q plan.txt || no x
@solve
sudo tee /usr/local/bin/exam-pack >/dev/null <<'X'
#!/bin/bash
set -euo pipefail
src="$1" dir="$2"
[[ -d "$src" ]] || { echo "exam-pack: no such folder: $src" >&2; exit 1; }
tmp=$(mktemp "$dir/.pack.XXXXXX")
trap 'rm -f "$tmp"' EXIT
tar -czf "$tmp" -C "$(dirname "$src")" "$(basename "$src")"
mv "$tmp" "$dir/pack.tar.gz"
X
sudo chmod 755 /usr/local/bin/exam-pack
printf '[Unit]\nDescription=Exam job\n[Service]\nType=oneshot\nExecStart=/usr/local/bin/exam-pack /srv/exam/docs /var/lib/exam\n' | sudo tee /etc/systemd/system/exam-job.service >/dev/null
printf "[Unit]\nDescription=Exam job\n[Timer]\nOnCalendar=*-*-* 0$H:$M:00\n[Install]\nWantedBy=timers.target\n" | sudo tee /etc/systemd/system/exam-job.timer >/dev/null; sudo systemctl daemon-reload; sudo systemctl enable --now exam-job.timer 2>/dev/null
@task A door for {N2}
Set up SSH so that you (`student`) can log in as `guest-{N2}` on `localhost` with your key, under the short name `{N2}`: `ssh {N2} whoami` works without a question. (Make a key pair without a passphrase if you have none.)
@check [ "$(st "ssh -o BatchMode=yes $N2 whoami 2>/dev/null" | tail -1)" = guest-$N2 ] || no x
@solve
mkdir -p -m 700 ~/.ssh; [ -e ~/.ssh/id_ed25519 ] || ssh-keygen -q -t ed25519 -N '' -f ~/.ssh/id_ed25519
sudo install -d -m 700 -o guest-$N2 -g guest-$N2 /home/guest-$N2/.ssh; sudo install -m 600 -o guest-$N2 -g guest-$N2 ~/.ssh/id_ed25519.pub /home/guest-$N2/.ssh/authorized_keys
printf "Host $N2\n    HostName localhost\n    User guest-$N2\n    StrictHostKeyChecking accept-new\n" >> ~/.ssh/config; chmod 600 ~/.ssh/config

@project A server you'd be proud of
Everything from this course, in one piece: take an empty server and turn it into a small, safe home for a web service. It runs by itself, repairs itself, backs itself up, and someone else could take it over from your notes.
@brief
A small bakery called **Morning Loaf** wants to show its opening hours and take orders by a simple web address. You're the only technical person. There's no checklist of commands here, only what the owner needs. How you do it is up to you, as long as every goal is met. The small web server from the lesson *Writing your own service* is all you need for the page.

Build it on your campus server first. Then, if you like, build it again on a real machine in your homelab, and note what was different. That second time is worth more than the first.

Plan before you type. Draw the parts: users, folders, services, timers. Keep a log of what you do. You'll need it for the write-up.
@writeup
Write `~/work/project/RUNBOOK.md` for the person after you: what runs where, how to check it, how to restore it, and three decisions you made with your reasons. At least 250 words. In an interview, this is the piece you'll talk about.
@setup
mk $W/project
@task People and power
There's a system user `loaf` for the service, and a person `baker` with a home folder. baker may change files in `/srv/loaf/site`, and may run **exactly** `/usr/bin/systemctl restart loaf` with sudo and no password, and nothing else as root.
@check
id loaf >/dev/null 2>&1 && [ "$(id -u loaf)" -lt 1000 ] && [[ "$(getent passwd loaf | cut -d: -f7)" =~ (nologin|false)$ ]] || no "loaf should be a system user without a login."
[ -d /home/baker ] || no "baker needs a home folder."; su baker -s /bin/bash -c 'touch /srv/loaf/site/.t && rm /srv/loaf/site/.t' 2>/dev/null || no "baker can't write to /srv/loaf/site."
visudo -c >/dev/null 2>&1 || no "sudoers has a mistake."; l="$(sudo -l -U baker 2>/dev/null | sed -n '/may run/,$p' | tail -n +2 | sed 's/^ *//')"; [ "$l" = "(root) NOPASSWD: /usr/bin/systemctl restart loaf" ] || no "baker may run: ${l:-nothing}"
@solve
sudo useradd -r -s /usr/sbin/nologin loaf; sudo useradd -m -s /bin/bash baker; sudo mkdir -p /srv/loaf/site; sudo chown baker:loaf /srv/loaf/site; sudo chmod 2750 /srv/loaf/site
echo 'baker ALL=(root) NOPASSWD: /usr/bin/systemctl restart loaf' > /tmp/bk; sudo install -m 440 /tmp/bk /etc/sudoers.d/baker
@task The service
`loaf.service` shows the files of `/srv/loaf/site` on port 8800, on this machine only. `index.html` has the words `Morning Loaf` and the opening hours. It runs as `loaf`, which can read the site and not change it. It starts at boot, comes back after a crash, uses at most 200 MB, and has `NoNewPrivileges` and `ProtectSystem=strict`.
@timeout 40
@check
curl -s -m 3 localhost:8800/ | grep -q 'Morning Loaf' || no "localhost:8800 doesn't show the page."; ss -tln | grep -q '127.0.0.1:8800' || no "It should listen on 127.0.0.1 only."
s(){ systemctl show loaf -p "$1" --value; }; p=$(s MainPID); [ "$(ps -o user= -p $p)" = loaf ] || no "It should run as loaf."; [ "$(systemctl is-enabled loaf)" = enabled ] || no "It isn't enabled."
[ "$(s MemoryMax)/$(s NoNewPrivileges)/$(s ProtectSystem)" = 209715200/yes/strict ] || no "Limits and protections: $(s MemoryMax), $(s NoNewPrivileges), $(s ProtectSystem)."
su -s /bin/bash loaf -c 'test -w /srv/loaf/site || test -w /srv/loaf/site/index.html' && no "loaf can change the site."
kill -9 $p; for i in $(seq 14); do sleep 0.5; curl -s -m 1 localhost:8800/ 2>/dev/null | grep -q Loaf && exit 0; done; no "It didn't come back after a crash."
@solve
echo '<h1>Morning Loaf</h1><p>Open 6:00 to 14:00, Tuesday to Sunday.</p>' | sudo tee /srv/loaf/site/index.html >/dev/null; sudo chown baker:loaf /srv/loaf/site/index.html; sudo chmod 640 /srv/loaf/site/index.html
printf '[Unit]\nDescription=Morning Loaf\nAfter=network.target\n[Service]\nUser=loaf\nWorkingDirectory=/srv/loaf/site\nExecStart=/usr/bin/python3 -m http.server 8800 --bind 127.0.0.1\nRestart=always\nRestartSec=1\nMemoryMax=200M\nNoNewPrivileges=yes\nProtectSystem=strict\nProtectHome=yes\n[Install]\nWantedBy=multi-user.target\n' | sudo tee /etc/systemd/system/loaf.service >/dev/null; sudo systemctl daemon-reload; sudo systemctl enable --now loaf 2>/dev/null; sleep 1.3
@task The backup, and proof
`/usr/local/bin/loaf-backup` packs `/srv/loaf` into `/var/backups/loaf/loaf-DATE.tar.gz`, and keeps the last 14. `loaf-backup.timer` runs it each night, and catches up. `/usr/local/bin/loaf-restore FILE FOLDER` unpacks a backup into an empty folder. It refuses a damaged file with a code other than 0, and leaves nothing behind.
@timeout 60
@check
[ "$(systemctl is-active loaf-backup.timer)/$(systemctl is-enabled loaf-backup.timer)/$(systemctl show loaf-backup.timer -p Persistent --value)" = active/enabled/yes ] || no "The timer isn't active, enabled and persistent."
B=/var/backups/loaf; mkdir -p $B; for i in $(seq 10 28); do touch -d "2020-01-$i" $B/loaf-2020-01-$i.tar.gz; done; systemctl start loaf-backup.service || no "The backup service fails."
F=$B/loaf-$(date +%F).tar.gz; n=$(ls $B/loaf-*.tar.gz | wc -l); rm -f $B/loaf-2020-*; f $F; [ $n = 14 ] || no "With 19 old files added, $n are kept."
R=/tmp/rs; rm -rf $R; mkdir $R $R/a $R/b; loaf-restore $F $R/a >/dev/null 2>&1 || no "loaf-restore fails with a good backup."; [ -n "$(find $R/a -name index.html)" ] || no "The restored folder has no index.html."
head -c 200 $F > $R/bad.tar.gz; loaf-restore $R/bad.tar.gz $R/b >/dev/null 2>&1 && no "loaf-restore says a damaged file is fine."; [ -z "$(ls -A $R/b)" ] || no "After a damaged file, something is left in the folder."
@solve
sudo tee /usr/local/bin/loaf-backup >/dev/null <<'X'
#!/bin/bash
set -euo pipefail
b=/var/backups/loaf
mkdir -p "$b"
t=$(mktemp "$b/.tmp.XXXXXX")
trap 'rm -f "$t"' EXIT
tar -czf "$t" -C /srv loaf
gzip -t "$t"
mv "$t" "$b/loaf-$(date +%F).tar.gz"
find "$b" -maxdepth 1 -name 'loaf-*.tar.gz' -printf '%f\n' | sort -r | tail -n +15 | while IFS= read -r f; do rm -- "$b/$f"; done
X
sudo tee /usr/local/bin/loaf-restore >/dev/null <<'X'
#!/bin/bash
set -euo pipefail
[[ $# -eq 2 && -d "$2" ]] || { echo "usage: loaf-restore FILE EMPTY-FOLDER" >&2; exit 2; }
tar -tzf "$1" >/dev/null || { echo "loaf-restore: damaged: $1" >&2; exit 1; }
tar -xzf "$1" -C "$2"
X
sudo chmod 755 /usr/local/bin/loaf-backup /usr/local/bin/loaf-restore
printf '[Unit]\nDescription=Back up Morning Loaf\n[Service]\nType=oneshot\nExecStart=/usr/local/bin/loaf-backup\n' | sudo tee /etc/systemd/system/loaf-backup.service >/dev/null
printf '[Unit]\nDescription=Back up Morning Loaf each night\n[Timer]\nOnCalendar=*-*-* 02:35:00\nPersistent=true\n[Install]\nWantedBy=timers.target\n' | sudo tee /etc/systemd/system/loaf-backup.timer >/dev/null
sudo systemctl daemon-reload; sudo systemctl enable --now loaf-backup.timer 2>/dev/null; sudo systemctl start loaf-backup.service
@task It watches itself
`/usr/local/bin/loaf-check` ends with 0 if the page shows `Morning Loaf` **and** the newest backup is younger than 26 hours. Otherwise it writes the reason to stream 2, and ends with 1. `loaf-check.timer` runs it every 5 minutes. A failure shows up in `systemctl --failed`.
@timeout 60
@check
[ -x /usr/local/bin/loaf-check ] || no "loaf-check isn't there, or isn't executable."; [ "$(systemctl is-active loaf-check.timer)/$(systemctl is-enabled loaf-check.timer)" = active/enabled ] || no "The timer isn't active and enabled."
loaf-check >/dev/null 2>&1 || no "Everything's fine, but loaf-check says it isn't."; systemctl stop loaf; m="$(loaf-check 2>&1 >/dev/null)"; c=$?; systemctl start loaf-check.service 2>/dev/null; x=$(systemctl is-failed loaf-check.service); systemctl start loaf; sleep 1.2
[ $c = 1 ] && [ -n "$m" ] || no "With the service stopped, I expect a reason on stream 2 and code 1."; [ "$x" = failed ] || no "The failure doesn't show up in systemctl --failed."
F=$(ls -t /var/backups/loaf/loaf-*.tar.gz | head -1); for z in /var/backups/loaf/loaf-*.tar.gz; do cp -p "$z" "$z.k"; touch -d '3 days ago' "$z"; done; loaf-check >/dev/null 2>&1; c=$?; for z in /var/backups/loaf/*.k; do mv "$z" "${z%.k}"; done; systemctl start loaf-check.service; [ $c = 1 ] || no "With an old backup, loaf-check still says all is well."
@solve
sudo tee /usr/local/bin/loaf-check >/dev/null <<'X'
#!/bin/bash
set -uo pipefail
code=0
curl -fs -m 5 localhost:8800/ | grep -q 'Morning Loaf' || { echo "loaf-check: the page doesn't answer" >&2; code=1; }
new=$(find /var/backups/loaf -maxdepth 1 -name 'loaf-*.tar.gz' -mmin -1560 | head -1)
[[ -n "$new" ]] || { echo "loaf-check: no backup from the last 26 hours" >&2; code=1; }
exit "$code"
X
sudo chmod 755 /usr/local/bin/loaf-check
printf '[Unit]\nDescription=Check Morning Loaf\n[Service]\nType=oneshot\nExecStart=/usr/local/bin/loaf-check\n' | sudo tee /etc/systemd/system/loaf-check.service >/dev/null
printf '[Unit]\nDescription=Check Morning Loaf every 5 minutes\n[Timer]\nOnCalendar=*:0/5\n[Install]\nWantedBy=timers.target\n' | sudo tee /etc/systemd/system/loaf-check.timer >/dev/null
sudo systemctl daemon-reload; sudo systemctl enable --now loaf-check.timer 2>/dev/null
@task Safe from outside
SSH takes keys only and no root, and `sshd -t` is satisfied. No file or folder under `/srv/loaf`, `/etc/systemd/system`, `/usr/local/bin` or `/var/backups/loaf` can be written by everyone.
@early
@check
c="$(sshd -T 2>/dev/null)" || no "sshd's settings have a mistake."; grep -qx 'passwordauthentication no' <<<"$c" && grep -qx 'permitrootlogin no' <<<"$c" || no "SSH still allows passwords, or root."
f /srv/loaf/site /var/backups/loaf; x="$(find /srv/loaf /etc/systemd/system /usr/local/bin /var/backups/loaf ! -type l -perm -o+w | head -3)"; [ -z "$x" ] || no "Everyone can write to: $x"
@solve printf 'PasswordAuthentication no\nPermitRootLogin no\n' | sudo tee /etc/ssh/sshd_config.d/10-local.conf >/dev/null; sudo sshd -t && sudo systemctl reload ssh
@task The runbook
`~/work/project/RUNBOOK.md` has at least 250 words, and the headings `## What runs`, `## Health`, `## Restore` and `## Decisions`.
@check f $W/project/RUNBOOK.md; for h in "What runs" Health Restore Decisions; do grep -q "^## $h" $W/project/RUNBOOK.md || no "The heading ## $h is missing."; done; [ "$(wc -w < $W/project/RUNBOOK.md)" -ge 250 ] || no "It has $(wc -w < $W/project/RUNBOOK.md) words."
@solve { for h in "What runs" Health Restore Decisions; do echo "## $h"; for i in $(seq 70); do printf 'word '; done; echo; done; } > ~/work/project/RUNBOOK.md
