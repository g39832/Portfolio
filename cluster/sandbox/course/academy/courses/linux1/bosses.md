@boss handover :: The messy handover :: inside :: 40 :: Find your feet
The person who ran this server left yesterday. Everything they had is in `~/work/boss1`, and nobody else knows what's in it. By tonight it has to be sorted, restored and running again.

It's all things you've done before, in the modules *What Linux is*, *Files and folders* and *Under the hood of files*. This time nobody tells you which one to use.
@setup
B=$W/boss1; rm -rf $B; mk $B; cd $B
python3 - ${SEED:-1} <<'P'
import hashlib, io, gzip, os, random, sys, tarfile
r = random.Random(int(sys.argv[1])); w = "north south harbor market station".split(); r.shuffle(w)
os.makedirs("inbox")
for n in w[:3]:
    for k in range(1, 4): open(f"inbox/{n} {k}.log", "w").write(f"{n} {k}\n")
open(f"inbox/.{w[3]}.log", "w").write("hidden\n")
for n in ("contract.pdf", "team photo.jpg", "log of visitors.txt", ".keep"): open("inbox/" + n, "w").write(n + "\n")
os.makedirs("backups"); days = ["2026-12-26", "2026-12-27", "2026-12-28", "2026-12-29"]; bad = r.choice([1, 2]); sums = ""
def pack(d, text):
    with tarfile.open(f"backups/{d}.tar.gz", "w:gz") as t:
        i = tarfile.TarInfo("ledger/balance.txt"); i.size = len(text); t.addfile(i, io.BytesIO(text))
for k, d in enumerate(days):
    pack(d, f"day={d}\nbalance={r.randint(1000, 9999)}\n".encode())
    sums += hashlib.sha256(open(f"backups/{d}.tar.gz", "rb").read()).hexdigest() + f"  {d}.tar.gz\n"
    if k >= 4 - bad: pack(d, f"day={d}\nbalance=0\n".encode())
open("backups/SHA256SUMS", "w").write(sums)
rel = r.choice([6, 7, 8])
for v in (6, 7, 8):
    os.makedirs(f"releases/v{v}"); open(f"releases/v{v}/STATUS", "w").write("tested\n" if v == rel else "draft\n"); open(f"releases/v{v}/config", "w").write(f"version={v}\n")
os.symlink("releases/v9", "current"); os.makedirs("attic"); odd = r.choice("abcde")
for n in "abcde":
    if n == odd: gzip.open(f"attic/{n}.txt", "wb").write(b"the old price list\n" * 20)
    else: open(f"attic/{n}.txt", "w").write(f"note {n}\n")
print(f"SET GOOD={days[3 - bad]}\nSET REL=v{rel}\nSET ODD={odd}.txt")
P
own $B
@task Sort the inbox
`~/work/boss1/inbox` is a mix. Move **every** `.log` file from it into a new folder `~/work/boss1/logs`. Everything else stays where it is. There are 10 log files.
@check
cd $W/boss1; [ -d logs ] || no "There's no folder logs yet."; n=$(ls -A logs | grep -c '\.log$')
ls -A inbox | grep -q '\.log$' && no "There are still .log files in inbox. Not every file shows up in a plain ls."
[ "$n" = 10 ] || no "logs should hold 10 .log files. It has $n."; [ "$(ls -A logs | wc -l)" = 10 ] || no "There's something in logs that isn't a .log file."
[ "$(ls -A inbox | wc -l)" = 4 ] || no "The 4 other files belong in inbox, and one of them is missing."
@solve cd ~/work/boss1; mkdir logs; mv inbox/*.log inbox/.*.log logs/
@why A pattern like `*.log` leaves out names that begin with a dot. `ls -A` shows them, and `.*.log` picks them. Quotes aren't needed here, because the shell keeps each name whole when a pattern finds it.
@task Restore the last good backup
`~/work/boss1/backups` has one archive per day, and a list of their checksums in `SHA256SUMS`. Something went wrong with the newest. Find the **newest archive that's still exactly what was backed up**, and unpack it into `~/work/boss1/restore`.
@check
f $W/boss1/restore/ledger/balance.txt; grep -qx "day=$GOOD" $W/boss1/restore/ledger/balance.txt || no "That's the archive of another day. Check all of them against SHA256SUMS first, then take the newest that's OK."
@solve cd ~/work/boss1/backups; sha256sum -c SHA256SUMS; mkdir ../restore; tar -xzf $GOOD.tar.gz -C ../restore
@why Every archive unpacks without an error, also the changed ones. That's the trap: "it opens" doesn't mean "it's right". Only the checksum shows that a file is the same as on the day it was made.
@task Bring the site back
`~/work/boss1/current` points to a release that doesn't exist. Each folder in `releases` has a file `STATUS`. Point `current` to the release that was **tested**, with a relative path.
@check
cd $W/boss1; [ -L current ] || no "current has to be a symbolic link."; t="$(readlink current)"; case "$t" in /*) no "current uses a full path. Make it relative, so that the folder can be moved." ;; esac
[ -e current ] || no "current still points to something that doesn't exist."; [ "$(readlink -f current)" = "$(readlink -f releases/$REL)" ] || no "current points to a release that wasn't tested."; [ ! -L releases/$REL/$REL ] || no "There's a stray link inside the release. ln followed the old link."
@solve cd ~/work/boss1; ln -sfn releases/$REL current
@why A symbolic link only holds a path. Nobody checks whether the path exists, so it can break without a sound. `ln -sfn` replaces the link itself. Without `-n`, it can land inside the folder that the link points to.
@task Save the settings from a cleanup
Somebody will delete old releases next week. Give the file `config` of the tested release a second name: `~/work/boss1/config.safe`. It has to be the **same file**, not a copy, and it must survive when the release is deleted.
@check
cd $W/boss1; f config.safe; [ ! -L config.safe ] || no "config.safe is a symbolic link. It breaks when the release is deleted."
[ "$(stat -c %i config.safe)" = "$(stat -c %i releases/$REL/config)" ] || no "config.safe is a file of its own. It should be a second name for the same file."
@solve cd ~/work/boss1; ln releases/$REL/config config.safe
@why A hard link is a second name for the same inode. The data stays until the last name is gone. A symbolic link would be left pointing at nothing.
@task Unmask the odd one
All files in `~/work/boss1/attic` end in `.txt`, and one of them isn't text at all. Write its name, such as `a.txt`, in `~/work/boss1/odd.txt`.
@check is $W/boss1/odd.txt "$ODD"
@solve cd ~/work/boss1; file attic/*; echo $ODD > odd.txt
@why Linux doesn't look at the end of a name. `file` reads the first bytes of the contents, and those don't lie.

@boss night :: Errors in the night :: shell :: 50 :: Read the machine
Between midnight and six, something hammered on the website. In the morning there are four questions on your desk, and a log that's too long to read. Everything is in `~/work/boss2`.

You'll need the modules *Streams and text tools*, *Finding files and editing them* and *The shell as a workplace*.
@setup
[ -e $U/bin/topip ] && mv -f $U/bin/topip $U/bin/topip.before   # from an earlier try
B=$W/boss2; rm -rf $B /var/lib/boss2; mk $B; mkdir -m 700 -p /var/lib/boss2; cd $B
python3 - ${SEED:-1} <<'P'
import os, random, shutil, sys
r = random.Random(int(sys.argv[1])); ips = [f"203.0.113.{x}" for x in r.sample(range(10, 99), 9)]; bad = ips[0]
paths = ["/", "/login", "/cart", "/search", "/api/orders"]; rows = []
for i in range(1400):
    ip = r.choice(ips[1:]); rows.append((ip, r.choice(paths), r.choice([200] * 9 + [404, 500, 401]), r.randint(200, 9000)))
for i in range(260): rows.append((bad, "/login", 401, r.randint(200, 300)))
for i in range(420): rows.append((ips[1], "/", 200, r.randint(200, 900)))
r.shuffle(rows)
with open("access.log", "w") as f:
    for k, (ip, p, c, b) in enumerate(rows): f.write(f"2026-12-30T{k * 6 // len(rows):02d}:{r.randint(0, 59):02d}:{r.randint(0, 59):02d} {ip} GET {p} {c} {b}\n")
for d in ("etc/web", "etc/mail server", "etc/old/deep"):
    os.makedirs(d)
    for n in ("main.conf", "extra settings.conf", "main.conf.bak"):
        open(f"{d}/{n}", "w").write(f"# {n}\nname = {r.choice(['x', 'y'])}\ndebug = {r.choice(['on', 'on', 'off'])}\nlevel = {r.randint(1, 9)}\n# debug = on is for testing only\n")
open("etc/web/main.conf", "w").write("name = web\ndebug = on\nlevel = 3\n"); open("etc/web/main.conf.bak", "w").write("name = web\ndebug = on\nlevel = 2\n")
shutil.copytree("etc", "/var/lib/boss2/etc")
for d, _, fs in os.walk("/var/lib/boss2/etc"):
    for n in fs:
        if n.endswith(".conf"):
            p = os.path.join(d, n); t = open(p).read().split("\n"); open(p, "w").write("\n".join("debug = off" if l == "debug = on" else l for l in t))
open("/var/lib/boss2/try.log", "w").write("x 198.51.100.7 GET / 200 1\n" * 3 + "x 198.51.100.9 GET / 200 1\n" * 5 + "x 198.51.100.8 GET / 200 1\n")
P
own $B
@task Who was it?
Each line of `~/work/boss2/access.log` has a time, an address, a method, a path, a status code and a number of bytes. Status `401` means a failed login. Write the address with the **most failed logins** in `~/work/boss2/attacker.txt`.
@check
f $W/boss2/attacker.txt; w="$(awk '$5==401{n[$2]++} END{for(i in n) print n[i], i}' $W/boss2/access.log | sort -rn | head -1 | cut -d' ' -f2)"; a="$(awk '{n[$2]++} END{for(i in n) print n[i], i}' $W/boss2/access.log | sort -rn | head -1 | cut -d' ' -f2)"
g="$(tr -d '[:space:]' < $W/boss2/attacker.txt)"; [ "$g" = "$w" ] && exit 0; [ "$g" = "$a" ] && no "That's the address with the most requests of any kind. Count only the failed logins."; no "attacker.txt is there, but that isn't the address. Write only the address in it."
@solve cd ~/work/boss2; awk '$5 == 401 {print $2}' access.log | sort | uniq -c | sort -rn | head -1 | awk '{print $2}' > attacker.txt
@why The busiest visitor wasn't the attacker. Choose the lines first, then count. The order of the steps in a pipeline is part of the question you ask.
@task Where did the traffic go?
Add up the bytes of all requests with status `200`, per path. Write `TOTAL PATH`, such as `51200 /cart`, the largest first, in `~/work/boss2/traffic.txt`.
@check
f $W/boss2/traffic.txt; w="$(awk '$5==200{s[$4]+=$6} END{for(p in s) print s[p], p}' $W/boss2/access.log | sort -rn)"; g="$(awk '{print $1, $2}' $W/boss2/traffic.txt)"
[ "$g" = "$w" ] && exit 0; [ "$(echo "$g" | sort)" = "$(echo "$w" | sort)" ] && no "The numbers are right. The order isn't: largest first, as numbers."; no "The totals aren't right yet. Only status 200, and the sum of the last column."
@solve cd ~/work/boss2; awk '$5 == 200 {s[$4] += $6} END {for (p in s) print s[p], p}' access.log | sort -rn > traffic.txt
@why An awk array keeps one running total per path. `sort -n` matters at the end: without it, 900 comes after 51200, because 9 comes after 5.
@task Switch off debug mode
Somebody left debug mode on. In every file below `~/work/boss2/etc` whose name ends in `.conf`, change the line `debug = on` to `debug = off`. Change nothing else: no comments, and no `.bak` files.
@check
cd $W/boss2; d="$(diff -rq etc /var/lib/boss2/etc 2>&1)"; [ -z "$d" ] && exit 0
if grep -rlx --include='*.conf' 'debug = on' etc | grep -q .; then no "Some .conf files still have debug = on. Look in all folders, also those with a space in the name."; fi
echo "$d" | grep -q '\.bak' && no "A .bak file changed or is missing. Those had to stay as they were."; no "Debug is off, but something else changed too. Look at the comment lines."
@solve cd ~/work/boss2; find etc -name '*.conf' -exec sed -i 's/^debug = on$/debug = off/' {} +
@why `^` and `$` keep the comment safe, because it has more on its line. `-name '*.conf'` leaves the backups alone. With `-exec ... {} +`, find hands over the names itself, so a space can't break them.
@task Never do this by hand again
Make a command `topip` in `~/bin`. `topip FILE` prints only the address (second column) with the most lines in that file. When there's no argument, or the file doesn't exist, it prints a message to the error stream, nothing to the normal one, and ends with exit code 2.
@check
[ -x $U/bin/topip ] || no "There's no executable file ~/bin/topip yet."; cp /var/lib/boss2/try.log "/tmp/boss two.log"; chmod 644 "/tmp/boss two.log"
o="$(st 'cd / && ~/bin/topip "/tmp/boss two.log" 2>/dev/null')"; [ "$o" = 198.51.100.9 ] || no "With a test file (its name has a space), topip printed '${o:0:60}'. I expected only the address."
o="$(st '~/bin/topip 2>/dev/null')"; c=$?; [ $c = 2 ] && [ -z "$o" ] || no "Without an argument it should print nothing to the normal stream and end with 2. It ended with $c."
o="$(st '~/bin/topip /no/such/file 2>/dev/null')"; c=$?; [ $c = 2 ] && [ -z "$o" ] || no "With a file that doesn't exist it should end with 2. It ended with $c."
e="$(st '~/bin/topip 2>&1 >/dev/null')"; [ -n "$e" ] || no "Without an argument, it should say what's wrong on the error stream."
@solve
mkdir -p ~/bin; cat > ~/bin/topip <<'E'
#!/bin/bash
[ -f "$1" ] || { echo "usage: topip FILE" >&2; exit 2; }
awk '{print $2}' "$1" | sort | uniq -c | sort -rn | head -1 | awk '{print $2}'
E
chmod +x ~/bin/topip
@why One test covers both mistakes: with no argument, `"$1"` is empty, and an empty name isn't a file. The quotes keep a name with a space in one piece. Messages go to stream 2, so they never end up in someone's data.

@boss waiting :: Everybody's waiting :: resources :: 50 :: Keep order
It's Monday, nine o'clock. Two people can't work, the server is slow, and a disk is filling up. Nothing may be restarted that doesn't have to be. Start where you like.

You'll need the modules *Users and permissions*, *Processes* and *CPU, memory and disk*.
@setup
S=${SEED:-1}; names=(ada ben cleo dora emil); N1=${names[$((S % 5))]}; N2=${names[$(((S + 1 + S / 5 % 4) % 5))]}; B=$W/boss3; rm -rf $B; mk $B
pkill -9 -f /usr/local/bin/boss- ; for u in $(getent passwd | awk -F: '$5=="boss"{print $1}'); do pkill -9 -u $u; userdel -r $u 2>/dev/null; done; groupdel studio 2>/dev/null; rm -rf /srv/boss /var/lib/boss /usr/local/bin/boss-*
for u in $N1 $N2; do useradd -m -c boss -s /bin/bash $u; done
mkdir -p /srv/boss/reports/year /var/lib/boss; echo "a good year" > /srv/boss/reports/year/summary.txt; chmod 755 /srv/boss /srv/boss/reports/year; chmod 700 /srv/boss/reports; chmod 640 /srv/boss/reports/year/summary.txt
cat > /usr/local/bin/boss-report <<'E'
#!/bin/bash
touch /var/lib/boss/report.lock
trap 'rm -f /var/lib/boss/report.lock; exit 0' TERM INT
while :; do for i in {1..2500}; do :; done; sleep 0.03; done
E
cat > /usr/local/bin/boss-writer <<'E'
#!/usr/bin/python3
import time
f = open("/srv/boss/app.log", "a", buffering=1)
f.write(("an old line that nobody reads\n" * 1000) * 1100)
while True: f.write("still writing\n"); time.sleep(2)
E
chmod 755 /usr/local/bin/boss-*; setsid /usr/local/bin/boss-report >/dev/null 2>&1 </dev/null & setsid /usr/local/bin/boss-writer >/dev/null 2>&1 </dev/null &
sleep 1.5
echo "SET N1=$N1"; echo "SET N2=$N2"; echo "SET HOG=$(pgrep -of boss-report)"; echo "SET WRITER=$(pgrep -of boss-writer)"; echo "SET NODE=$(stat -c %i /srv/boss/app.log)"
@task "I can't open the summary"
`{N1}` has to read `/srv/boss/reports/year/summary.txt`, and can't. Make it possible. Nobody else may get more access than they have now, and `{N1}` may not change anything.
@check
r(){ su -s /bin/bash "$1" -c "$2" >/dev/null 2>&1; }; F=/srv/boss/reports/year/summary.txt
r $N2 "cat $F" && no "Now $N2 can read it too. That's more than was asked."; r student "cat $F" && no "Now everybody can read it. That's more than was asked."
if ! r $N1 "cat $F"; then r $N1 "stat $F" && no "$N1 gets as far as the file now, but may not read it yet."; no "$N1 doesn't even get to the file. Check every folder on the way."; fi
r $N1 "test -w $F || test -w /srv/boss/reports || test -w /srv/boss/reports/year" && no "$N1 can change something there. Reading was enough."; true
@solve sudo setfacl -m u:$N1:x /srv/boss/reports; sudo setfacl -m u:$N1:r /srv/boss/reports/year/summary.txt
@why There were two closed doors, and fixing one changed nothing you could see. To reach a file you need `x` on every folder on the way, and then `r` on the file. An ACL gives that to one person, without opening the door for a whole group.
@task A folder for two
`{N1}` and `{N2}` work on the same drafts. Make a group `studio` with both of them in it, and the folder `/srv/boss/drafts`, where the group can read, add and change files. New files must belong to the group `studio` by themselves. Everyone else gets nothing.
@check
D=/srv/boss/drafts; r(){ su -s /bin/bash "$1" -c "$2" >/dev/null 2>&1; }; getent group studio >/dev/null || no "There's no group studio yet."; for u in $N1 $N2; do id -nG $u | grep -qw studio || no "$u isn't in the group studio."; done
[ -d $D ] || no "There's no folder $D yet."; r $N1 "echo a > $D/.t" || no "$N1 can't make a file there."; g="$(stat -c %G $D/.t)"; rm -f $D/.t; r $N2 "touch $D/.u" || no "$N2 can't make a file there."; rm -f $D/.u
[ "$g" = studio ] || no "A new file got the group $g. It should get studio by itself."; r student "ls $D" && no "People outside the group can look inside."; true
@solve sudo groupadd studio; sudo usermod -aG studio $N1; sudo usermod -aG studio $N2; sudo mkdir /srv/boss/drafts; sudo chgrp studio /srv/boss/drafts; sudo chmod 2770 /srv/boss/drafts
@why The 2 in `2770` is setgid. On a folder it means that new files take over the folder's group, and not the group of the person who makes them. Without it, sharing works on the first day and stops on the second.
@task Something eats the processor
Find the process that keeps the processor busy. Write its PID in `~/work/boss3/pid.txt`. Then stop it, in a way that lets it tidy up after itself.
@check
if [ ! -f $W/boss3/pid.txt ]; then no "I can't find ~/work/boss3/pid.txt yet."; fi; [ "$(tr -d '[:space:]' < $W/boss3/pid.txt)" = "$HOG" ] || no "That's not the PID of the process that keeps the processor busy."
kill -0 $HOG 2>/dev/null && no "You found it. It's still running."; [ ! -e /var/lib/boss/report.lock ] || no "It's gone, but it couldn't tidy up: /var/lib/boss/report.lock is still there. Next time, ask before you use force. For now, remove that file yourself."
@solve p=$(pgrep -f boss-report | head -1); echo $p > ~/work/boss3/pid.txt; sudo kill $p; sleep 1
@why Plain `kill` sends TERM. That's a request, so the program can remove its lock file first. `kill -9` can't be caught, and it leaves everything lying around. Keep it for a program that doesn't listen.
@task The disk that fills up
`/srv/boss/app.log` has grown past 30 MB, and a program is still writing to it. Make the file (almost) empty. The program has to keep running, and has to keep writing to the **same** file.
@check
F=/srv/boss/app.log; kill -0 $WRITER 2>/dev/null || no "The program that writes the log has stopped. Get it back with a new try."; f $F; [ "$(stat -c %i $F)" = "$NODE" ] || no "This is a new file with the old name. The program still writes to the old one, so no space was won."
s=$(stat -c %s $F); [ "$s" -lt 1000000 ] || no "The file is still $((s / 1000000)) MB."
@solve sudo truncate -s 0 /srv/boss/app.log
@why Removing the file only removes its name. The program keeps the inode open, so the space isn't freed, and its new lines go to a file nobody can find. `truncate` empties the file itself and leaves everything else in place.

@boss paged :: Paged at three :: network :: 60 :: Run it for real
03:02. Your phone buzzes: `relay` is down. It passes on messages between two shops, and it has to work before they open. You have a server, its logs, and nobody to ask.

Everything from the course can come up, above all *Software, services and logs*, *Bash scripting* and *The network and remote work*. Read before you change anything.
@setup
S=${SEED:-1}; PORT=$((8300 + S % 90)); words=(copper willow falcon meadow); WORD=${words[$((S % 4))]}; B=$W/boss4; rm -rf $B; mk $B
systemctl disable --now relay >/dev/null 2>&1; pkill -9 -f boss-squatter; rm -rf /etc/systemd/system/relay.service* /opt/relay /etc/relay /usr/local/bin/boss-squatter; systemctl daemon-reload; systemctl reset-failed 2>/dev/null
crontab -u student -l 2>/dev/null | grep -v boss4 > /tmp/.ct; crontab -u student /tmp/.ct; rm -f /tmp/.ct
id relay >/dev/null 2>&1 || useradd -r -s /usr/sbin/nologin relay; mkdir -p /opt/relay /etc/relay
cat > /opt/relay/relay.py <<'E'
import http.server, sys
c = dict(l.strip().split("=", 1) for l in open("/etc/relay/relay.conf") if "=" in l and not l.startswith("#"))
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        b = f"relay {c['word']}\n".encode(); self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass
http.server.ThreadingHTTPServer.allow_reuse_address = True
http.server.ThreadingHTTPServer((c["bind"], int(c["port"])), H).serve_forever()
E
printf '# which addresses may connect: 127.0.0.1 is this server only, 0.0.0.0 is everybody\nbind=0.0.0.0\nport=%s\nword=%s\n' $PORT $WORD > /etc/relay/relay.conf
printf '[Unit]\nDescription=Passes on messages\n\n[Service]\nUser=relay\nExecStart=/usr/bin/python3 /opt/relay/relay.py\n\n[Install]\nWantedBy=multi-user.target\n' > /etc/systemd/system/relay.service
case $((S % 2)) in 0) sed -i 's/User=relay/User=relayd/' /etc/systemd/system/relay.service ;; 1) sed -i 's#/opt/relay/relay.py#/opt/relay/relais.py#' /etc/systemd/system/relay.service ;; esac
case $((S / 2 % 2)) in 0) chmod 600 /etc/relay/relay.conf ;; 1) printf 'import socket, time\ns = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(("0.0.0.0", %s)); s.listen()\nwhile True: time.sleep(60)\n' $PORT > /usr/local/bin/boss-squatter; setsid python3 /usr/local/bin/boss-squatter >/dev/null 2>&1 </dev/null & ;; esac
systemctl daemon-reload; systemctl start relay 2>/dev/null; sleep 1
echo "SET PORT=$PORT"; echo "SET WORD=$WORD"
@task Get it back up
Repair `relay`, so that `curl localhost:{PORT}` answers. There's more than one thing wrong. It must keep running as its own user `relay`, and its program `/opt/relay/relay.py` is fine as it is.
@timeout 40
@check
systemctl is-active -q relay || no "The service relay isn't running. systemctl status and its log tell you why, one fault at a time."; o="$(curl -s -m 4 localhost:$PORT)"; [ "$o" = "relay $WORD" ] || no "The service runs, but localhost:$PORT doesn't give its answer."
p=$(systemctl show relay -p MainPID --value); [ "$(ps -o user= -p $p | tr -d ' ')" = relay ] || no "It answers, but it doesn't run as the user relay."
@solve
sudo sed -i 's/User=relayd/User=relay/; s/relais.py/relay.py/' /etc/systemd/system/relay.service; sudo chgrp relay /etc/relay/relay.conf; sudo chmod 640 /etc/relay/relay.conf; sudo pkill -f boss-squatter; sudo systemctl daemon-reload; sudo systemctl restart relay; sleep 2
@why One fault was hiding behind the other. The second only showed up in the log after the first was gone. So after every repair: start it, read the newest lines, and don't assume it's the same error as before.
@task Let it look after itself
`relay` has to start by itself when the server starts. And when it crashes, it has to be back within ten seconds, without you.
@timeout 60
@check
systemctl is-enabled -q relay || no "It doesn't start by itself after a reboot yet."; systemctl is-active -q relay || no "The service isn't running, so I can't test a crash."
p=$(systemctl show relay -p MainPID --value); kill -9 $p; for i in $(seq 22); do sleep 0.5; [ "$(curl -s -m 1 localhost:$PORT)" = "relay $WORD" ] && exit 0; done; no "I made it crash, and after ten seconds it still wasn't back."
@solve sudo sed -i 's/^\[Service\]/[Service]\nRestart=on-failure\nRestartSec=2/' /etc/systemd/system/relay.service; sudo systemctl daemon-reload; sudo systemctl enable relay; sudo systemctl restart relay; sleep 2
@why "Running" and "enabled" are two different things: now, and after the next start. `Restart=on-failure` is the third: after a crash. A service that matters needs all three.
@task Close the open door
Right now the whole network can reach `relay`. It should only be reachable from the server itself. You don't need a firewall for that: look at its settings.
@timeout 30
@check
l="$(ss -Hltn "sport = :$PORT" | awk '{print $4}')"; [ -n "$l" ] || no "Nothing listens on port $PORT right now."; echo "$l" | grep -qvE '^(127\.|\[::1\])' && no "It still listens for everybody. ss -ltn shows the address. Did the service read its new settings?"
[ "$(curl -s -m 4 localhost:$PORT)" = "relay $WORD" ] || no "It's closed for others, but it doesn't answer on localhost any more."
@solve sudo sed -i 's/^bind=.*/bind=127.0.0.1/' /etc/relay/relay.conf; sudo systemctl restart relay; sleep 2
@why A program that only listens on 127.0.0.1 can't be reached from outside, whatever the firewall does. And a program reads its settings when it starts, so a changed file does nothing until you restart it.
@task A check that tells the truth
Write the script `~/work/boss4/relaycheck.sh URL`. When the URL answers, it prints `ok` and ends with 0. When it doesn't answer, or not within five seconds, it prints `down` and ends with 1. Without an argument it prints a usage message to the error stream and ends with 2.
@timeout 40
@check
R=$W/boss4/relaycheck.sh; [ -x $R ] || no "There's no executable script ~/work/boss4/relaycheck.sh yet."; systemctl is-active -q relay || no "relay isn't running, so I can't test your script."
o="$(st "$R http://localhost:$PORT 2>/dev/null")"; c=$?; [ "$o" = ok ] && [ $c = 0 ] || no "relay is up. Your script printed '${o:0:40}' and ended with $c. I expected ok and 0."
o="$(st "$R http://localhost:1 2>/dev/null")"; c=$?; [ "$o" = down ] && [ $c = 1 ] || no "For a port where nothing listens, it printed '${o:0:40}' and ended with $c. I expected down and 1."
o="$(st "$R 2>/dev/null")"; c=$?; [ -z "$o" ] && [ $c = 2 ] || no "Without an argument it should end with 2, and keep its message off the normal stream. It ended with $c."
@solve
cat > ~/work/boss4/relaycheck.sh <<'E'
#!/bin/bash
if [ $# -eq 0 ]; then echo "usage: relaycheck.sh URL" >&2; exit 2; fi
if curl -s -m 5 "$1" > /dev/null; then echo ok; else echo down; exit 1; fi
E
chmod +x ~/work/boss4/relaycheck.sh
@why Other programs don't read your text, they read your exit code. And `-m 5` matters as much as the rest: a check without a time limit can hang for minutes, just when something is wrong.
@task Sleep through the next one
Let cron run your script for `http://localhost:{PORT}` every five minutes, as `student`. Everything it prints is added to `~/work/boss4/relay.log`.
@timeout 40
@check
l="$(crontab -u student -l 2>/dev/null | grep -v '^#' | grep relaycheck.sh | tail -1)"; [ -n "$l" ] || no "There's no line with relaycheck.sh in the crontab of student."; echo "$l" | grep -qE '^(\*/5|0-59/5|0,5,10,15,20,25,30,35,40,45,50,55)( +\*){4} ' || no "The line is there, but its time isn't every five minutes."
c="$(echo "$l" | sed -E 's/^([^ ]+ +){5}//')"; L=$W/boss4/relay.log; b=$(cat $L 2>/dev/null | wc -l); runuser -u student -- env -i HOME=$U PATH=/usr/bin:/bin SHELL=/bin/sh sh -c "cd; $c" >/dev/null 2>&1; n=$(cat $L 2>/dev/null | wc -l)
[ "$n" -gt "$b" ] || no "I ran your line the way cron does, and nothing was added to relay.log. Cron has a very short PATH, so use full paths."; runuser -u student -- env -i HOME=$U PATH=/usr/bin:/bin sh -c "cd; $c" >/dev/null 2>&1; [ "$(wc -l < $L)" -gt "$n" ] || no "The second run replaced the first. Each run has to add to the log."
@solve (crontab -l 2>/dev/null; echo "*/5 * * * * $HOME/work/boss4/relaycheck.sh http://localhost:$PORT >> $HOME/work/boss4/relay.log 2>&1") | crontab -
@why Cron knows almost nothing about your shell: no aliases, a short PATH, and it starts in your home folder. Full paths and `2>&1` are what make a job work at night, and leave something to read when it doesn't.
