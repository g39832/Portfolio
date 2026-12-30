@module network :: The network and remote work
How a Linux server sees the network, how you reach it safely, and how to find a fault with a method.
@goals
- Read addresses, routes, ports and names on a server
- Use SSH with keys, a config file and tunnels, and make it safe
- Copy and synchronise data, and work through a fault in a fixed order

@lesson netview :: A server's view of the network :: 50
@goals
- Read a server's addresses, its way out, and its open ports
- Explain what listens where, and for whom
- Follow a name to an address
@big Four questions describe a server's network: what's my address, where's the way out, who's listening, and how do I look up names?
@like A post office. Your own address, the road out of town, the counters that are open, and the phone book.
@words
IP address :: the number of a machine on a network, like 192.168.1.39
port :: a number from 1 to 65535 that says which program on the machine
gateway :: the machine that passes on everything for the outside
listen :: wait for connections on a port
DNS :: the system that turns names into addresses

@step My address
`-br` is the short form.
@run ip -br addr; ip route
ip -br addr :: the addresses of this machine, one line for each network card
ip route :: where its traffic goes
lo :: the machine itself, 127.0.0.1
eth0 :: the network card
default via :: the gateway: where everything goes that isn't local
@see
`lo` with 127.0.0.1 and `eth0` with an address like `172.17.0.2/16`. Then the way out.

@step Who's listening?
One line for each open door.
@run sudo ss -tlnp
ss :: list network connections
-t :: TCP, the kind of connection that web and SSH use
-l :: only those that listen
-n :: numbers, not names
-p :: which program
@see
`0.0.0.0:22` with `sshd`. That address matters: `0.0.0.0` means "for everyone", and `127.0.0.1` means "only from this machine".
@ask A database listens on 127.0.0.1:5432. Another server can't reach it. Is that a fault?
* No, it's set up to talk only to its own machine
- Yes, the firewall is broken
- Yes, the port is wrong
= It's often on purpose, and a good idea.

@step From a name to an address
Ask in two ways. The first also looks at `/etc/hosts`, the second only asks DNS.
@run getent hosts deb.debian.org; dig +short deb.debian.org; cat /etc/resolv.conf | grep nameserver
getent hosts :: ask the way programs do
dig +short :: ask the DNS server directly
nameserver :: the server that's asked
@see
One or more addresses. `getent` may show IPv6 addresses, which are long and have colons.

@step Knock on a door
Is a port open? And what does a web server say?
@run nc -zv -w2 127.0.0.1 22; nc -zv -w2 127.0.0.1 81; curl -sI -m 5 http://deb.debian.org | head -3
nc -zv :: only try to connect, and tell me
-w2 :: give up after two seconds
curl :: ask a web server, from the command line
-s :: quiet, without a progress bar
-I :: show only the headers: facts about the answer, not the page itself
-m 5 :: give up after 5 seconds
@flags fails
@see
Port 22 *open* or *succeeded*, port 81 *refused*, and `HTTP/1.1 200 OK` or a redirect.

@step Headers and page together
`-i` shows both. Look at your own little web server for a moment.
@run cd /srv/class/site; python3 -m http.server 8901 --bind 127.0.0.1 > /dev/null 2>&1 & sleep 1; curl -si localhost:8901 | tr -d '\r'; sudo ss -tlnp | grep 8901; kill $!
curl -i :: show the headers, an empty line, and then the page
tr -d '\r' :: headers end in \r, so take it away
@see
First lines such as `Server:` and `Content-type:`, each with a name and a value. Then the page. The last line shows the program on port 8901, with its PID.

@watch wHfIFZlDxtU :: The ip command :: Learn Linux TV :: 2:38-16:43
Addresses, links and routes with one tool.
- What's the old command that ip replaced?
@watch 8VYT9TcUmKs :: The Missing Semester: network debugging :: MIT :: 43:45-54:42 :: extra
What to do when the network is the suspect.
- What can you see with a packet capture that you can't see otherwise?

@read
## Addresses in short
An IPv4 address has four numbers. The `/16` or `/24` behind it says how many of its bits name the **network**. `192.168.1.39/24` means: everyone from 192.168.1.1 to 192.168.1.254 is my neighbour, and I can talk to them directly. Everything else goes to the gateway.

Addresses that start with `10.`, `172.16.` to `172.31.` and `192.168.` are private. They aren't reachable from the internet. Your router hides your home behind one public address.

*Networking 1* takes all of this apart, down to single packets. Here you only need to read it.

## Ports
A connection has two ends, each with an address and a port. Servers listen on known ports: 22 SSH, 53 DNS, 80 HTTP, 443 HTTPS, 5432 PostgreSQL. Your side gets a random high number.

Only root, or a program with the right capability, may listen below 1024.

| `ss -tlnp` shows | Reachable from |
| --- | --- |
| `127.0.0.1:8080` | this machine |
| `0.0.0.0:8080` | everywhere (IPv4) |
| `[::]:8080` | everywhere (IPv6, and usually IPv4 too) |
| `192.168.1.39:8080` | through this address |

A program in a container that listens on 127.0.0.1 is only reachable **inside** that container. This is the most common reason why "Docker shows the port, but nothing answers".

## Three answers to a knock
| What you see | Means | Look at |
| --- | --- | --- |
| *connected* | someone's listening | the program |
| *connection refused*, at once | the machine is there, nobody listens at that port | is the service running? on which address? |
| *timed out*, after a while | no answer at all | firewall, wrong address, machine off |

Learn this table by heart. It tells you within seconds on which side of the network the fault is.

## Names
A program that wants `shop.example` asks the system, which looks at `/etc/nsswitch.conf` for the order: usually first `/etc/hosts`, then DNS. That's why a line in `/etc/hosts` wins, and why `dig` and your program can disagree: dig skips `/etc/hosts`.

DNS answers are remembered for a while, the TTL. So after a change, some people see the old address for minutes or hours. It's nearly always DNS, engineers say, and they're only half joking.

@lab
@setup
mk $W/netview
id nweb >/dev/null 2>&1 || useradd -r nweb
[ -e /usr/local/bin/mystery-web ] || { cat > /usr/local/bin/mystery-web <<'X'
#!/usr/bin/python3
import http.server
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.send_header("X-Campus-Code", "heron-52"); self.end_headers(); self.wfile.write(b"nothing to see here\n")
    do_HEAD = do_GET
    def log_message(self, *a): pass
http.server.HTTPServer(("127.0.0.1", 8437), H).serve_forever()
X
chmod 755 /usr/local/bin/mystery-web; }
pgrep -f bin/mystery-web >/dev/null || { setsid su nweb -s /bin/bash -c 'exec python3 /usr/local/bin/mystery-web' >/dev/null 2>&1 </dev/null & sleep 0.7; }
@task The hidden web server
A web server of the user `nweb` is listening on this machine. Find its port, and save it in `~/work/netview/port.txt`. Then read the **header** `X-Campus-Code` of its answer, and save the value in `~/work/netview/code.txt`.
@hint sudo ss -tlnp shows ports with their programs. ps shows the user of a PID.
@hint curl -i localhost:PORT shows the headers too. You want the value behind X-Campus-Code.
@check is $W/netview/port.txt 8437; is $W/netview/code.txt heron-52
@solve sudo ss -tlnp | grep -o '127.0.0.1:8437' | cut -d: -f2 > ~/work/netview/port.txt; curl -si localhost:8437 | tr -d '\r' | awk '/X-Campus-Code/{print $2}' > ~/work/netview/code.txt
@task A name of your own
Make the name `shop.campus` lead to `127.0.0.1` on this server.
@hint The system reads /etc/hosts before it asks DNS. A line there has an address, a space, and a name.
@hint Add the line with sudoedit, or with echo and sudo tee -a.
@check [ "$(getent ahostsv4 shop.campus | awk 'NR==1{print $1}')" = 127.0.0.1 ] || no "shop.campus doesn't lead to 127.0.0.1 yet."
@solve echo '127.0.0.1 shop.campus' | sudo tee -a /etc/hosts >/dev/null
@task Refused, or silent?
Three addresses: `127.0.0.1:22`, `127.0.0.1:2`, `192.0.2.1:22`. Try each with `nc -zv -w3`. Write one word per line in `~/work/netview/answers.txt`: `open`, `refused` or `timeout`, in this order.
@hint 192.0.2.x is a range that nobody on the internet uses.
@check is $W/netview/answers.txt "open refused timeout"
@solve printf 'open\nrefused\ntimeout\n' > ~/work/netview/answers.txt

@quiz
@q "Connection refused" comes back at once. What do you know?
* The machine answers, but nobody listens on that port
- The machine is off
- The firewall drops everything
- The name is wrong
= Go and look at the service, not at the network.

@q Your app runs in a container and listens on 127.0.0.1:3000. Port 3000 is published, but nothing answers. Why?
* It only listens inside the container
- 3000 is too low
- Docker is broken
- The browser is wrong
= It must listen on 0.0.0.0 in there.

@q Type the command that shows all listening TCP ports as numbers, with their programs.
~ (sudo )?ss -(?=\w*t)(?=\w*l)(?=\w*n)(?=\w*p)[tlnpa]+
! sudo ss -tlnp
= Remember it as "tulpen", if you also want UDP: ss -tulpen.

@q `dig shop.lan` gives nothing, but your browser finds shop.lan. How?
* It's in /etc/hosts, which dig doesn't read
- The browser guesses
- dig is broken
- The TTL is too long
= Use getent hosts to ask the way programs do.

@q A server is 192.168.1.39/24. Which machine can it reach without the gateway?
* 192.168.1.200
- 192.168.2.39
- 10.0.0.1
- 8.8.8.8
= /24 means that the first three numbers name the network.

@remember
- `ip -br a`, `ip route`, `ss -tlnp`, `getent hosts`.
- `127.0.0.1` is only for this machine, `0.0.0.0` for everyone.
- Refused: look at the service. Timeout: look at the way there.

@lesson ssh :: SSH and keys :: 55
@goals
- Log in with a key, and explain why it's safer than a password
- Use a config file, a jump host and a tunnel
- Harden an SSH server without locking yourself out
@big SSH gives you a safe shell on another machine. With keys, you prove who you are without ever sending a secret.
@like A lock and a key. You may hand out copies of the lock to everyone. Only you have the key that opens it.
@words
public key :: the lock. You put it on servers
private key :: the key. It never leaves your computer
passphrase :: a password for the key file itself
known_hosts :: the list of servers you've met before
tunnel :: carry other traffic through an SSH connection

@step Make a pair
Ed25519 is the modern kind. On your own computer, give it a passphrase. Here we leave it empty, for practice.
@run mkdir -p ~/.ssh && chmod 700 ~/.ssh; [ -e ~/.ssh/id_ed25519 ] || ssh-keygen -q -t ed25519 -N '' -C 'campus practice' -f ~/.ssh/id_ed25519; ls -l ~/.ssh; cat ~/.ssh/id_ed25519.pub
-t ed25519 :: the kind of key
ssh-keygen :: make a pair of keys
-N '' :: no passphrase. Only for this exercise
-C 'campus practice' :: a comment, so you know later which key it is
-f FILE :: where to save it
-q :: quiet
[ -e FILE ] || :: only if there's no such file yet
.pub :: the public half
@see
Two files. The private one is `-rw-------`. The public one is a single short line that anyone may see.

@step Put the lock on the door
The server is this same machine, for practice, with the user maria.
@run id maria >/dev/null 2>&1 || sudo useradd -m -s /bin/bash maria; sudo install -d -m 700 -o maria -g maria /home/maria/.ssh; sudo install -m 600 -o maria -g maria ~/.ssh/id_ed25519.pub /home/maria/.ssh/authorized_keys; ssh -o StrictHostKeyChecking=accept-new maria@localhost 'whoami; hostname'
install -d -m 700 -o maria -g maria :: make a folder with this mode, owner and group
install -m 600 ... :: copy a file, with this mode, owner and group
authorized_keys :: the locks that are on this account
-o ... :: set an option of ssh for this one time
accept-new :: remember a server you've never met, but refuse one that changed
ssh USER@HOST 'command' :: run one command there and come back
@see
`maria` and `campus`. Without a password. Normally you'd use `ssh-copy-id maria@server`, which does all of that.
@ask Someone gets a copy of your public key. How bad is that?
* Not at all. It's meant to be shared
- They can log in as you
- You must change all servers
= The private key is the one to protect.

@step Give it a short name
A config file saves you all the typing.
@run
cat >> ~/.ssh/config <<'X'
Host campus-maria
    HostName localhost
    User maria
    IdentityFile ~/.ssh/id_ed25519
X
chmod 600 ~/.ssh/config && ssh campus-maria uptime
---
Host :: the short name you'll type
HostName, User, IdentityFile :: what it stands for
@see
The uptime. `scp`, `rsync` and `git` use the same short name.

@step When it fails
`-v` shows what's going on, step by step.
@run ssh -v campus-maria true 2>&1 | grep -e 'Connecting' -e 'Offering' -e 'accepts key' -e 'Authenticated'
-v :: tell me everything. -vvv tells even more
@see
Connecting, offering a key, server accepts, authenticated. If it fails, the last of these lines shows how far it got.

@step The server's own settings
The server program is called `sshd`. It can check its settings, and tell you which ones count.
@run sudo sshd -t && echo "no mistakes"; sudo sshd -T | grep -e '^passwordauth' -e '^permitroot'; ls /etc/ssh/sshd_config.d; sudo journalctl -u ssh -n 3 --no-pager
sshd -t :: test the settings. No output means that all is well
sshd -T :: print every setting that really counts now
/etc/ssh/sshd_config.d :: the folder for your own changes, as files that end in .conf
journalctl -u ssh :: the server's log. It says why a login was refused
@see
`no mistakes`, two settings, perhaps an empty folder, and the last lines of the log.

@watch YS5Zh7KExvE :: OpenSSH for absolute beginners :: Learn Linux TV :: 9:36-60:40
The complete guide: connecting, the config file, keys, and agents. Long and worth it. Split it over two evenings.
- Where does each file go, on the client and on the server?
@watch ORcvSkgdA58 :: Secure Shell (SSH) :: Computerphile
What happens on the wire.
- How do two machines agree on a secret while someone listens?
@watch ccBGsPedE9Q :: The Missing Semester, lecture 2: remote machines :: MIT :: 31:59-37:30 :: extra
Keys and config in five minutes.
- Why is a key per computer better than one key everywhere?

@read
## How a login works
1. **The connection is encrypted** first. Both sides work out a shared secret, and someone listening can't calculate it.
2. **The server proves who it is** with its own key. Your computer compares it with `~/.ssh/known_hosts`.
3. **You prove who you are.** The server has your public key. Your computer **signs** a piece of data with the private key, and the server checks the signature. The private key is never sent.

With a password, the server sees your secret. With a key, it doesn't. And nobody can guess a key, while passwords are guessed all day. Look at the auth log of any server on the internet: thousands of attempts.

## "REMOTE HOST IDENTIFICATION HAS CHANGED"
The server has another key than last time. Either it was reinstalled, or someone is standing in between. Find out which. If you know that it was reinstalled, remove the old entry with `ssh-keygen -R name`. Don't just click it away.

## Permissions
SSH silently ignores keys if others could change them. `~/.ssh` must be `700`, and `authorized_keys` and private keys `600`. The **home folder** must not be writable for others either. This is the most common reason for "it still asks for a password". The server's log names it.

## Passphrase and agent
A private key without a passphrase is a bare key under the doormat. Give it one, and let `ssh-agent` remember it for the session: `eval $(ssh-agent)` and `ssh-add`.

## More than a shell
| You want | Use |
| --- | --- |
| through a machine in between | `ssh -J jump@gate web@10.0.0.5` or `ProxyJump` in the config |
| a remote port on your computer | `ssh -L 8080:localhost:80 server`, then open localhost:8080 |
| your port on the server | `ssh -R 9000:localhost:3000 server` |

With `-L` you can look at a database or an admin page that only listens on 127.0.0.1 over there, without opening it to the world.

## Harden the server
In a drop-in, `/etc/ssh/sshd_config.d/10-local.conf`:

```
PasswordAuthentication no
PermitRootLogin no
AllowUsers student maria
```

The order for changing it, always:

1. Test that your **key** works.
2. Change the file, and run `sudo sshd -t`.
3. `sudo systemctl reload ssh`. Your open session stays.
4. Log in from a **second** window. Only when that works, close the first.

For drop-ins of sshd, the **first** value it finds counts, not the last. So a file `10-...` beats one called `50-cloud-init.conf`. `sudo sshd -T` shows what really counts.

@lab
@setup
mk $W/ssh; for u in maria courier; do id $u >/dev/null 2>&1 || useradd -m -s /bin/bash $u; done
[ -e $U/.ssh/id_ed25519 ] || { install -d -m 700 -o student -g student $U/.ssh; su student -c 'ssh-keygen -q -t ed25519 -N "" -f ~/.ssh/id_ed25519'; }
@task A new door
Set up a login with your key for the user `courier`. In your `~/.ssh/config`, make the short name `parcel` for it, so that `ssh parcel whoami` prints `courier` without asking anything.
@hint The steps are the same as for maria. Mind the owner and permissions of courier's .ssh.
@hint In the config, a line StrictHostKeyChecking accept-new under Host parcel stops the question at the first visit.
@check
o="$(st 'ssh -o BatchMode=yes parcel whoami 2>&1' | tail -1)"; [ "$o" = courier ] || no "ssh parcel whoami says: $o"
@solve
sudo install -d -m 700 -o courier -g courier /home/courier/.ssh; sudo install -m 600 -o courier -g courier ~/.ssh/id_ed25519.pub /home/courier/.ssh/authorized_keys
printf 'Host parcel\n    HostName localhost\n    User courier\n    StrictHostKeyChecking accept-new\n' >> ~/.ssh/config; chmod 600 ~/.ssh/config
@task Why does it ask for a password?
`ruth` has your key in her `authorized_keys`, but `ssh ruth@localhost` doesn't take it. Find the reason in the server's log or in the permissions, and repair it.
@setup
id ruth >/dev/null 2>&1 || { useradd -m -s /bin/bash ruth; install -d -m 700 -o ruth -g ruth /home/ruth/.ssh; install -m 600 -o ruth -g ruth $U/.ssh/id_ed25519.pub /home/ruth/.ssh/authorized_keys; chmod 777 /home/ruth; }
@hint sudo journalctl -u ssh -n 20, after you've tried it
@hint "bad ownership or modes for directory /home/ruth"
@check
o="$(st 'ssh -o BatchMode=yes -o StrictHostKeyChecking=accept-new ruth@localhost whoami 2>&1' | tail -1)"; [ "$o" = ruth ] || no "It still says: $o"
systemctl show ssh -p ActiveState --value | grep -q active && [ "$(sshd -T | awk '/^strictmodes/{print $2}')" = yes ] || no "Don't switch off StrictModes. Repair the permissions."
@solve sudo chmod 755 /home/ruth
@task Harden it
On this server, allow **no** passwords over SSH, and no login for root. Use a drop-in in `/etc/ssh/sshd_config.d/`, test it, and reload.
@hint The reading has both lines. Write them into a file such as 10-local.conf with sudo tee.
@hint sudo sshd -t, then sudo systemctl reload ssh. sudo sshd -T | grep -e passwordauth -e permitroot shows what counts.
@check
c="$(sshd -T 2>/dev/null)" || no "sshd's settings have a mistake: sudo sshd -t"
grep -qx 'passwordauthentication no' <<<"$c" || no "Passwords are still allowed."
grep -qx 'permitrootlogin no' <<<"$c" || no "root may still log in."
ls /etc/ssh/sshd_config.d/*.conf >/dev/null 2>&1 || no "Use a drop-in."
m="$(st 'ssh -o BatchMode=yes -o PubkeyAuthentication=no -o StrictHostKeyChecking=accept-new maria@localhost true 2>&1')"; [[ "$m" != *password* ]] || no "The settings are right, but the running server still offers passwords. Reload it."
@solve printf 'PasswordAuthentication no\nPermitRootLogin no\n' | sudo tee /etc/ssh/sshd_config.d/10-local.conf >/dev/null; sudo sshd -t && sudo systemctl reload ssh; sleep 0.5

@quiz
@q Which file do you copy to a server so that you can log in there with your key?
* The contents of id_ed25519.pub
- id_ed25519
- known_hosts
- config
= Only the public half. The private key stays at home.

@q "Host identification has changed" after you reinstalled the server. What do you do?
* ssh-keygen -R name, and connect again
- Make a new key for yourself
- Switch off the check for good
- Reinstall it again
= If you had NOT reinstalled it, you'd first find out why it changed.

@q You changed sshd_config on a server far away. What's the last step before you close your session?
* Log in from a second window
- Restart the server
- Delete your key
- Nothing
= The first session is your way back if something is wrong.

@q Type the ssh option (with its value) that makes port 5432 of the server reachable as port 5432 on your own computer.
~ -L ?(localhost:|127\.0\.0\.1:)?5432:(localhost|127\.0\.0\.1):5432
! -L 5432:localhost:5432
= The first number is yours. The rest is seen from the server.

@q Your key is on the server, but it still asks for a password. What do you check first?
* Permissions of the home folder, .ssh and authorized_keys
- The version of ssh
- The network cable
- The time zone
= The server's log says exactly which one it doesn't like.

@remember
- The public key goes on servers. The private one stays with you, with a passphrase.
- `~/.ssh` 700, keys 600, and a home folder that others can't write to.
- Change sshd: test, reload, second window, and only then close the first.

@lesson transfer :: Moving data :: 40
@goals
- Copy files with scp and synchronise with rsync
- Predict what `--delete` and a slash at the end do
- Prove that a copy is complete
@big `rsync` compares both sides and only sends what's different. It can stop and go on, and it can show you first what it would do.
@like Moving house with a list. You only carry what isn't there yet, and tick it off.
@words
synchronise :: make one side equal to the other
delta :: only the part that changed
mirror :: an exact copy, where things that vanished also vanish
bandwidth :: how much fits through the line per second

@step One file over SSH
scp works like cp, with a server in front of the path.
@run id maria >/dev/null 2>&1 || sudo useradd -m -s /bin/bash maria; [ -e ~/.ssh/id_ed25519 ] || { mkdir -p -m 700 ~/.ssh; ssh-keygen -q -t ed25519 -N '' -f ~/.ssh/id_ed25519; }; sudo install -d -m 700 -o maria -g maria /home/maria/.ssh; sudo install -m 600 -o maria -g maria ~/.ssh/id_ed25519.pub /home/maria/.ssh/authorized_keys; scp -q -o StrictHostKeyChecking=accept-new /srv/class/text/poem.txt maria@localhost:poem.txt && ssh maria@localhost ls -l poem.txt
the long first part :: makes a key if you have none, and puts it on maria's account, as in the last lesson
scp FILE USER@HOST:PATH :: copy it there. Without a leading / it's counted from their home
@see
The first part only makes sure your key works. Then the file is listed on the "other" server.

@step Synchronise a folder
Look first (`-n`), then do it.
@run rsync -avn /srv/class/reports/ maria@localhost:reports/ | tail -4; rsync -a /srv/class/reports/ maria@localhost:reports/; ssh maria@localhost 'ls reports'
-a :: archive: folders, times, permissions, links
-v :: say what you do
-n :: dry run: do nothing
@see
The dry run ends in *(DRY RUN)*. Then the three years are on the other side.

@step The slash
With a slash at the end, rsync takes the **contents**. Without it, the folder itself.
@run mkdir -p ~/work/transfer && cd ~/work/transfer && rm -rf a b && rsync -a /srv/class/text/ a/ && rsync -a /srv/class/text b/ && find a b
text/ :: the contents of text
text :: the folder text
@see
`a/poem.txt`, but `b/text/poem.txt`. Everybody gets this wrong once.
@ask You want /srv/site here to be exactly /srv/site there. Which source do you write?
* /srv/site/ to server:/srv/site/
- /srv/site to server:/srv/site/
- /srv/site/* to server:/srv
= The second would give you /srv/site/site. The third misses hidden files.

@step Mirror
`--delete` removes what's no longer in the source. Always look first.
@run cd ~/work/transfer && touch a/old.txt && rsync -avn --delete /srv/class/text/ a/ | grep delet && rsync -a --delete /srv/class/text/ a/ && ls a
--delete :: remove in the target what's missing in the source
@see
*deleting old.txt*, first only as a plan. After the real run, it's gone.

@step Leave something out
`--exclude` works as it does with tar.
@run cd ~/work/transfer && rm -rf c && rsync -a --exclude=css /srv/class/site/ c/ && find c
--exclude=css :: don't copy anything called css
@see
`c` and `c/index.html`, without the folder `css`.

@step Compare the contents
By default, rsync only looks at size and time. With `-c` it reads the files.
@run cd ~/work/transfer && rm -rf d && cp -a /srv/class/text d && sed -i 's/One/Two/' d/poem.txt && touch -r /srv/class/text/poem.txt d/poem.txt && touch -r /srv/class/text d; rsync -ani /srv/class/text/ d/; echo ---; rsync -anci /srv/class/text/ d/
touch -r A B :: give B the same time as A, so the change is hidden. Here for the file and for its folder
-i :: show one line for each difference
-c :: compare the contents, by checksum
@see
Nothing for the first one: same size, same time. Then a line with `poem.txt`. `diff -r` would find it as well.

@watch KG78O53u8rY :: File transfers made easy with rsync :: Learn Linux TV
Local, remote, dry runs and backups.
- What does he check before he uses --delete?
@watch QKCIi-NxJEo :: rsync :: Veronica Explains :: extra
A friendly second explanation.
- What does she use it for at home?

@read
## scp or rsync?
**scp** is fine for a single file. **rsync** is better for everything else: it only sends what's new, it can continue after a break (`--partial`), it keeps times and permissions, and it can do a dry run.

How does it know what changed? By default, it compares size and time. With `-c` it compares contents, which is slower and thorough. For large files that changed a little, it finds the changed **blocks** with a clever rolling checksum, and sends only those. That idea was the PhD work of Andrew Tridgell, in 1996.

| Option | Does |
| --- | --- |
| `-a` | everything a good copy needs |
| `-z` | compress on the way. Good for text and slow lines |
| `-P` | show progress, and keep partial files |
| `--delete` | make it a mirror |
| `--exclude='*.tmp'` | leave out |
| `--bwlimit=5m` | not more than 5 MB per second |
| `-H`, `-A`, `-X` | also hard links, ACLs, extra attributes |
| `--numeric-ids` | keep user numbers, for full system backups |

## Danger
`--delete` with the wrong source, or an empty one, removes everything in the target. Think of a disk that isn't mounted: the source folder is empty, and at 2 a.m. your job makes the backup empty too. So before a mirror, check that the source has what you expect, and use `--max-delete=100` as a brake.

**A mirror isn't a backup.** If you delete a file by mistake, the mirror deletes it too, that same night. A backup keeps **older versions**. `rsync --link-dest=../yesterday` makes a new folder each day, in which unchanged files are hard links. Tools such as restic and Borg do this better, with encryption.

The usual rule is **3-2-1**: three copies, on two kinds of storage, one of them somewhere else.

## Without rsync
A pipe through ssh also works, and is handy for a million small files:

```
tar -C /srv -czf - site | ssh server 'tar -C /srv -xzf -'
```

`-` stands for the pipe. Nothing is stored in between.

## Prove it
- `rsync -anc source/ target/` prints nothing if both are the same.
- `sha256sum` on both sides, for single files.
- For a database: restore it, and ask it something. A file copied from a **running** database is often useless, because it changed during the copy. Use its own dump tool.

## Run a script there, without copying it
You can send a script through ssh. The other side starts bash, and bash reads the script from the connection:

```
ssh maria@localhost bash -s < check.sh
ssh maria@localhost bash -s -- one two < check.sh
```

`-s` means: read the commands from the input. What comes after `--` are the arguments for the script. Nothing is saved on the other machine.

@lab
@setup
mk $W/transfer
[ -e $W/transfer/.ready ] || { cd $W/transfer; mk site/img site/cache; echo home > site/index.html; echo .x > site/.htaccess; echo p > "site/img/a b.png"; echo junk > site/cache/tmp1; mk live; echo old > live/index.html; echo gone > live/removed.html; touch .ready; own $W/transfer; }
@task Publish a site
Make `~/work/transfer/live` an exact mirror of `~/work/transfer/site`, **without** the folder `cache`. Hidden files count. What's no longer in `site` must go.
@hint rsync -a --delete --exclude=cache, and mind the slashes. Try it with -n first.
@check
cd $W/transfer; [ ! -e live/site ] || no "You copied the folder itself. Mind the slash."
[ ! -e live/cache ] || no "The cache is there."; [ ! -e live/removed.html ] || no "removed.html is still there."
[ -z "$(rsync -anci --exclude=cache site/ live/)" ] && f live/.htaccess "live/img/a b.png" || no "The two sides aren't the same yet."
@solve cd ~/work/transfer; rsync -a --delete --exclude=cache site/ live/
@task What's different?
The folders `~/work/transfer/left` and `~/work/transfer/right` should be the same, but one file has other contents, with the same size and time. Save its path inside the folder in `~/work/transfer/differs.txt`.
@setup
[ -e $W/transfer/left ] || { mk $W/transfer/left/x/y; cd $W/transfer; for i in 1 2 3 4 5 6; do echo "file $i" > left/x/f$i; done; echo "file 7" > left/x/y/f7; cp -a left right; echo "file 9" > right/x/y/f7; touch -r left/x/y/f7 right/x/y/f7; own $W/transfer; }
@hint By default, rsync only looks at size and time. The last step of Start shows what helps.
@hint rsync -anci left/ right/
@check is $W/transfer/differs.txt x/y/f7
@solve cd ~/work/transfer; rsync -anc --out-format='%n' left/ right/ | grep -v '/$' > differs.txt

@quiz
@q What's the difference between `rsync -a site host:/srv/` and `rsync -a site/ host:/srv/`?
* The first makes /srv/site, the second puts the contents right into /srv
- None
- The second is faster
- The first needs sudo
= The slash means "the contents of".

@q Why isn't a nightly mirror with --delete a backup?
* A file removed or damaged by mistake is removed or damaged there too
- rsync isn't exact
- It's on the same network
- It is one
= A backup keeps older versions.

@q Type the option that makes rsync only show what it would do.
~ -n
~ --dry-run
! -n
= Use it each time before --delete.

@q A backup job with --delete runs while the source disk isn't mounted. What happens?
* The backup is emptied
- rsync mounts the disk
- Nothing
- rsync makes a second copy
= Check that the source is there, and use --max-delete as a brake.

@q You copied the files of a running database with rsync. What's the problem?
* They may not fit together, because they changed during the copy
- Databases can't be copied
- They're too big
- There's none
= Use the database's own dump, or a snapshot.

@remember
- `rsync -avn` first, then without `-n`.
- A slash at the end means "the contents of".
- A mirror isn't a backup. 3 copies, 2 kinds, 1 elsewhere.

@lesson troubleshoot :: Finding a fault, step by step :: 55
@goals
- Work from symptom to cause in a fixed order
- Decide quickly which layer a problem is in
- Write down what you did, so others can learn from it
@big Don't guess. Ask what works and what doesn't, cut the space in half, test one thing, and write it down.
@like A doctor. They ask, measure, and rule things out, starting with what's dangerous and common. They don't start with surgery.
@words
symptom :: what people notice
cause :: what made it happen
mitigate :: stop the pain first, before you know the cause
baseline :: how it looks when everything's fine
postmortem :: a written account of a fault, without blame

@step The first minute
A small set of commands that you always run first, in the same order.
@run uptime; free -h | sed -n 2p; df -h / | tail -1; systemctl --failed --no-pager | head -3; sudo journalctl -p err --since "15 min ago" --no-pager | tail -3
uptime :: busy? restarted lately?
sed -n 2p :: only line 2, so without the heading
free, df :: memory, disk
--failed :: services that are down
-p err --since :: new errors
@see
Five answers in five seconds. Most days one of them already points the way.

@step Climb the layers
For a website that doesn't answer, go from the bottom to the top.
@run h=deb.debian.org; getent hosts $h | head -1; ip route | head -1; nc -zv -w3 $h 80 2>&1 | tail -1; curl -s -o /dev/null -m 5 -w 'status %{http_code}, %{time_total}s\n' http://$h/
getent :: does the name work?
ip route :: is there a way out?
nc -zv :: does the port answer?
-o /dev/null :: throw the page itself away
curl -w :: what does the program say, and how fast?
@see
A name, a route, an open port, a status. The first step that fails is where you look.

@step What has changed?
Most faults start with a change. Look for what's new.
@run sudo find /etc -type f -mmin -120 2>/dev/null | head; grep -h ' install \| upgrade ' /var/log/dpkg.log 2>/dev/null | tail -3; last -n 3 2>/dev/null; true
find /etc -mmin -120 :: settings changed in the last two hours
dpkg.log :: packages installed or upgraded
last :: who has logged in
@see
On your campus server, whatever you've done today. On a real one, often the answer.
@ask A site is down, and you know that going back to yesterday's version works. The cause is unknown. What do you do?
* Go back first, then look for the cause in peace
- Find the cause first
- Wait for a colleague
= Stop the pain first. But keep the logs of the broken version.

@step Check a settings file
Many programs keep their settings as **JSON**: names and values in quotes, inside braces. One comma too many, and the program won't start. Python can check it.
@run echo '{"port": 80, "name": "shop",}' > ~/work/try.json; python3 -m json.tool ~/work/try.json; echo '{"port": 80, "name": "shop"}' > ~/work/try.json; python3 -m json.tool ~/work/try.json
python3 -m json.tool FILE :: read this JSON file, print it nicely, or say where the mistake is
@flags fails
@see
First a complaint, with the line and the place of the mistake: there's a comma after the last item. Then the repaired one, neatly printed.

@watch KZ8oEh3dTfw :: Linux troubleshooting: network tools :: Red Hat Enterprise Linux :: 40:29-55:00
Two Red Hat engineers work through real tools. The full video is four hours of cases, for later.
- What do they check before they blame the network?
@watch FJW8nGV4jxY :: Linux performance tools: methods :: Brendan Gregg :: 0:00-15:00
Watch it again, now that you know the tools. You'll understand twice as much.
- Which "anti-method" have you used this month?

@read
## The method
1. **What exactly is wrong?** Who sees it, since when, where, how often? "The site is slow" isn't a problem yet. "Checkout takes 20 seconds since 14:10, for everybody" is.
2. **How bad is it?** Then decide: repair the cause, or stop the pain first.
3. **What still works?** That rules out more than anything else. If the start page works and checkout doesn't, it's not the network.
4. **What has changed?**
5. **Cut it in half.** Test in the middle. From the server itself, does `curl localhost` work? Then the fault is between here and the user. If not, it's here.
6. **One guess, one test.** Say beforehand what you expect to see.
7. **Repair, and check from the outside,** as the user would.
8. **Write it down.**

Google's engineers teach the same steps. They also name the traps: looking only at what you know, taking two things for cause and effect because they happened together, and repeating the cause of last time.

## Layers
| Layer | Test | Typical fault |
| --- | --- | --- |
| name | `getent hosts NAME` | DNS, a line in /etc/hosts |
| way | `ping`, `ip route get IP` | gateway, VPN |
| port | `nc -zv HOST PORT` | service down, wrong address, firewall |
| program | `curl -v URL` | settings, a crash |
| data | the program's log | database, disk full, permission |

Start at the port. It's in the middle. If it answers, everything below is fine.

## A bench of causes
When a service on Linux doesn't start or doesn't work, it's one of these surprisingly often:

- a typo in the settings
- the port is taken already
- a permission, or an owner
- a missing file or folder
- a full disk, or no inodes left
- out of memory
- a wrong user, or a missing variable
- a certificate or password that has expired
- another service it needs

Go through them in the order of your logs, not in the order of your fears.

## Keep a record while you work
Three columns: time, what I did, what I saw. It stops you from trying things twice, and it helps the person who takes over.

Afterwards, write a short **postmortem**: what happened, how it was noticed, the cause, what helped, and what you'll change so that it can't happen again. Write it **without blame**. "Someone typed the wrong command" isn't a cause. "The command could be run on production without a question" is one. People who fear punishment hide what they know, and then nobody learns.

## This lesson has no end
You've now seen all the tools of this course. Troubleshooting is using them in the right order, under pressure. You only get good at it by doing it. That's why the final exam has a broken server in it, and why every course from here on will break something for you.

@lab
@setup
mk $W/trouble
cat > $W/trouble/README <<'X'
The service "kiosk" should answer on http://localhost:8611 with the word "welcome".
X
[ -e $W/trouble/.ready ] || {
id kiosk >/dev/null 2>&1 || useradd -r -s /usr/sbin/nologin kiosk
mkdir -p /opt/kiosk /etc/kiosk; cat > /opt/kiosk/kiosk.py <<'X'
import http.server, json, sys
try: c = json.load(open("/etc/kiosk/kiosk.json"))
except Exception as e: print("kiosk: cannot read settings:", e, file=sys.stderr); sys.exit(1)
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        try: t = open(c["page"]).read()
        except Exception as e:
            print("kiosk: page:", e, file=sys.stderr, flush=True); self.send_response(500); self.end_headers(); self.wfile.write(b"something went wrong\n"); return
        self.send_response(200); self.end_headers(); self.wfile.write(t.encode())
    def log_message(self, *a): pass
http.server.HTTPServer(("127.0.0.1", c["port"]), H).serve_forever()
X
echo '{"port": 8611, "page": "/var/lib/kiosk/page.txt",}' > /etc/kiosk/kiosk.json
mkdir -p /var/lib/kiosk; echo welcome > /var/lib/kiosk/page.txt; chmod 700 /var/lib/kiosk
printf '[Unit]\nDescription=Kiosk\n[Service]\nUser=kiosk\nExecStart=/usr/bin/python3 /opt/kiosk/kiosk.py\n[Install]\nWantedBy=multi-user.target\n' > /etc/systemd/system/kiosk.service
printf 'import socket,time\ns=socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(("127.0.0.1",8611)); s.listen()\nwhile True: time.sleep(60)\n' > /opt/kiosk/old-test.py
setsid python3 /opt/kiosk/old-test.py >/dev/null 2>&1 </dev/null &
systemctl daemon-reload; systemctl enable kiosk 2>/dev/null; systemctl start kiosk 2>/dev/null; touch $W/trouble/.ready; own $W/trouble; }
@task Three faults in a row
Read `~/work/trouble/README`. The kiosk doesn't work, and behind each fault there's another. Repair them all. Don't change `/opt/kiosk/kiosk.py`, and don't run it as root.
@hint Start with systemctl status kiosk and sudo journalctl -u kiosk -n 10. The first fault is in the settings file.
@hint sudo python3 -m json.tool /etc/kiosk/kiosk.json. JSON doesn't allow a comma after the last item.
@hint Address already in use: who's sitting on port 8611? sudo ss -tlnp
@hint A 500 comes from the program itself. Its log says which file. Which user is it running as?
@check
o="$(curl -s -m 3 localhost:8611)"; [ "$o" = welcome ] || no "It says: ${o:-nothing}. sudo journalctl -u kiosk -n 10"
p=$(systemctl show kiosk -p MainPID --value); [ "$p" != 0 ] && [ "$(ps -o user= -p $p)" = kiosk ] || no "The service should run as the user kiosk."
[ "$(stat -c %a /var/lib/kiosk)" != 777 ] || no "It works, but 777 is too much."
@solve
echo '{"port": 8611, "page": "/var/lib/kiosk/page.txt"}' | sudo tee /etc/kiosk/kiosk.json >/dev/null
sudo pkill -f old-test.py; sudo chown -R kiosk: /var/lib/kiosk; sudo systemctl reset-failed kiosk 2>/dev/null; sudo systemctl restart kiosk; sleep 1
@task Write it down
Write `~/work/trouble/postmortem.txt` with five lines that start with `Symptom:`, `Impact:`, `Causes:`, `Fix:` and `Prevention:`. At least 60 words in all, in your own words, and without blaming anybody.
@hint For Prevention, think: which check would have caught each fault before it went live?
@check
f $W/trouble/postmortem.txt; for w in Symptom Impact Causes Fix Prevention; do grep -q "^$w:" $W/trouble/postmortem.txt || no "The line $w: is missing."; done
[ "$(wc -w < $W/trouble/postmortem.txt)" -ge 60 ] || no "That's $(wc -w < $W/trouble/postmortem.txt) words. Tell a bit more."
@solve
cat > ~/work/trouble/postmortem.txt <<'X'
Symptom: The kiosk page did not answer on port 8611, and after the first repair it answered with an error 500.
Impact: Nobody could use the kiosk from the last change until the repair.
Causes: The settings had a comma too many, an old test program still held the port, and the data folder could not be read by the service user.
Fix: The settings were corrected, the old program was stopped, and the folder now belongs to the user kiosk.
Prevention: Check the JSON before every restart, run tests as a service that ends, and test the page as the service user.
X

@quiz
@q The start page works, but checkout fails for everyone. What can you rule out?
* The network to the server
- The program
- The database
- The payment service
= The same server answers other pages, so the way there is fine.

@q `curl localhost:80` works on the server, and users get a timeout. Where's the fault?
* Between the server and the users: firewall, route or DNS
- In the program
- In the database
- In the disk
= Timeout, not refused, also points to something that swallows the packets.

@q Which is the best sentence for a postmortem?
* The deploy tool let a change go live without a test
- Tom made a mistake
- It was bad luck
- The server was angry
= Name the gap in the system. Then you can close it.

@q Two things happened at the same time: a deploy and a rise in errors. What do you do?
* Take it as a guess, and test it, for example by going back
- Conclude that the deploy is the cause
- Ignore it
- Restart everything
= Happening together isn't proof, but it's a very good first guess.

@q Type the command that shows which program is using port 8080 (as numbers, TCP, listening).
~ (sudo )?ss -[tlnpua]+( .*8080.*| ?\| ?grep :?8080)?
~ (sudo )?lsof -i ?:8080
! sudo ss -tlnp | grep 8080
= For "address already in use".

@remember
- What exactly, what still works, what has changed, cut in half.
- Stop the pain first, then find the cause.
- Write it down, without blame.

@solo The night shift
At night, `~/work/solo/sync.sh` should make `~/work/solo/mirror` an exact copy of the folder `outbox` in the home of the user `night` (over SSH, with your key, as `night@localhost`), without `*.part` files. But the login doesn't work yet, and the script has mistakes. Repair both, and run the script. If the login fails, the script must end with a code other than 0 and leave the mirror alone.
@setup
mk $W/solo; id night >/dev/null 2>&1 || useradd -m -s /bin/bash night
[ -e $U/.ssh/id_ed25519 ] || { install -d -m 700 -o student -g student $U/.ssh; su student -c 'ssh-keygen -q -t ed25519 -N "" -f ~/.ssh/id_ed25519'; }
rm -rf /home/night/outbox /home/night/.ssh $W/solo/mirror; mkdir -p /home/night/outbox/deep; echo "order ${SEED:-1}" > "/home/night/outbox/order one.txt"; echo d > /home/night/outbox/deep/d.txt; echo p > /home/night/outbox/x.part; echo h > /home/night/outbox/.hidden
install -d -m 755 -o root -g root /home/night/.ssh; install -m 644 -o root -g root $U/.ssh/id_ed25519.pub /home/night/.ssh/authorized_keys.txt; chown -R night: /home/night/outbox
mk $W/solo/mirror; echo old > $W/solo/mirror/stale.txt
cat > $W/solo/sync.sh <<'X'
#!/bin/bash
cd ~/work/solo
rm -rf mirror/*
rsync -a night@localhost:outbox mirror | tee sync.log
echo "sync done"
X
own $W/solo
@timeout 40
@check
st 'ssh -o BatchMode=yes -o StrictHostKeyChecking=accept-new night@localhost true' >/dev/null 2>&1 || no "The login as night with your key doesn't work yet."
echo later > /home/night/outbox/later.txt; chown night: /home/night/outbox/later.txt; st 'bash ~/work/solo/sync.sh' >/dev/null 2>&1 || no "The script ends with an error."
cd $W/solo/mirror; [ "$(find . -type f | sort | xargs -d '\n' | tr -s ' ')" = "$(cd /home/night/outbox; find . -type f ! -name '*.part' | sort | xargs -d '\n')" ] || no "The mirror isn't the same as outbox without .part files. It has: $(find . -type f | xargs)"
mv /home/night/.ssh /home/night/.sshx; st 'bash ~/work/solo/sync.sh' >/dev/null 2>&1; c=$?; mv /home/night/.sshx /home/night/.ssh
[ $c != 0 ] || no "When the login fails, the script still says success."
[ -e $W/solo/mirror/later.txt ] || no "When the login fails, the mirror is emptied."
@solve
sudo mv /home/night/.ssh/authorized_keys.txt /home/night/.ssh/authorized_keys; sudo chown -R night: /home/night/.ssh; sudo chmod 700 /home/night/.ssh; sudo chmod 600 /home/night/.ssh/authorized_keys
cat > ~/work/solo/sync.sh <<'X'
#!/bin/bash
set -euo pipefail
cd ~/work/solo
rsync -a --delete --exclude='*.part' -e 'ssh -o BatchMode=yes -o StrictHostKeyChecking=accept-new' night@localhost:outbox/ mirror/
echo "sync done"
X
bash ~/work/solo/sync.sh >/dev/null

@exam
@q A connection to port 443 of a server times out, while port 22 answers. What's the best first guess?
* A firewall drops traffic to 443
- The server is off
- DNS is broken
- The key is wrong
= The machine answers, so it's there. Refused would point to the service. Silence points to a filter.

@q Type the command that shows how the system (including /etc/hosts) resolves the name db.
~ getent (hosts|ahosts|ahostsv4) db
! getent hosts db
= dig would only ask DNS.

@q You must reach a server in a private network through a gateway machine. Which ssh option?
* -J
- -L
- -v
- -N
= J for jump. In the config it's ProxyJump.

@q In which order do you change sshd's settings on a remote server?
* key login works, change, sshd -t, reload, test in a second window
- change, restart, close
- reload, change, test
- change, reboot, log in
= So that you always have a way back.

@q A colleague's fix worked, and nobody knows why. What's still to do?
* Find the cause, or it will come back
- Nothing
- Delete the logs
- Repeat the fix each night
= A symptom that disappears without a reason returns without a warning.

@q `rsync -a --delete /mnt/usb/ /srv/backup/` runs, and the USB disk wasn't plugged in. What's in /srv/backup now?
* Nothing
- The old backup
- Two copies
- The contents of /mnt
= The source was an empty folder. Check the source before you mirror.
