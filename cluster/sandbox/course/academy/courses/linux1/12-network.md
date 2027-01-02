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

@step What's my address?
A server is there for others, so it has to be reachable. On a network, each machine has a number, its **IP address**. It looks like `192.168.1.39`: four numbers with dots between them. It's like the address of a house. Without it, nobody can send you anything.

Your machine is connected to the network by a **network card**, and it can have more than one. `ip addr` shows each card with its address.

And what if you want to send something to the outside, to the internet? Your machine can't do that directly. It hands it to another machine that knows the way, the **gateway**. At home that's your router. `ip route` shows who that is.
@run ip -br addr; ip route
ip -br addr :: the addresses of this machine. -br is brief: one line for each network card
ip route :: which way does the traffic go?
@see
In the first part there are two lines. `lo` isn't a real card. It's the machine talking to itself, and it always has the address `127.0.0.1`. That address has a name too: `localhost`. The other one, `eth0`, is the real card, with an address such as `172.17.0.7`.

In the second part, look for `default via`. The address behind it is the gateway. "Default" means: everything that isn't for a neighbour goes there.

@step Who's listening?
Many programs on one server wait for somebody to talk to them. So the address alone isn't enough. You also have to say **which program** you mean. That's what the **port** is for, a number from 1 to 65535. The address is the house, and the port is the door.

Some doors are the same everywhere: 22 is for remote logins (SSH), 80 and 443 are for websites.

A program that waits at a door is **listening**. `ss` shows you who listens where. That's one of the first questions on any server: which doors are open here?
@run sudo ss -tlnp
sudo ss -tlnp :: as root, show who's listening. Piece by piece:
ss :: show network connections
-t :: only TCP, the kind of connection that websites and logins use
-l :: only those who listen
-n :: show numbers, and not names
-p :: show which program it is. For that you need sudo
@see
Look at the column `Local Address:Port`. `0.0.0.0:22` is the address and the port, with a colon between them. At the end of the line is the program, `sshd`.

The address in front matters a lot:

- `0.0.0.0` means "anybody may knock", from everywhere
- `127.0.0.1` means "only programs on this same machine"

`[::]` is the same as `0.0.0.0`, for the newer kind of addresses (IPv6).
@ask A database listens on 127.0.0.1:5432. Another server can't reach it. Is that a fault?
* No, it's set up to talk only to its own machine
- Yes, the firewall is broken
- Yes, the port is wrong
= It's often on purpose, and a good idea.

@step From a name to an address
People use names, such as `debian.org`. Machines need numbers. So before anything else happens, the name has to be turned into an address. The system that does it is called **DNS**. It's like a phone book for the whole internet.

But before your machine asks DNS, it looks into a small file of its own: `/etc/hosts`. What's in there wins.

Ask as a program would: first the file, and then DNS.
@run getent hosts deb.debian.org
getent hosts deb.debian.org :: ask in the same way as programs do
@see
One or more addresses. Big websites have several, so that they can share the work. Some may be long, with letters and colons. Those are the newer IPv6 addresses.

If a name can't be found, `getent` prints nothing at all. Then nothing else can work either, and so that's the first thing to check when a website doesn't answer.

@then Ask only DNS
`dig` doesn't look into the file. If the two give different answers, you know where to look.
@run dig +short deb.debian.org
dig +short deb.debian.org :: ask only the DNS server, and keep the answer short
@see
One or more addresses, often after a second name.
@then Whom does it ask?
The address of the DNS server is in the file `/etc/resolv.conf`.
@run grep nameserver /etc/resolv.conf
grep nameserver /etc/resolv.conf :: which server is asked?
@see
A line with the address of the server that was asked.

@step Knock on a door
"Can't connect." Is the program down? Is the whole machine down? Is something in between? You can find out in a few seconds, by knocking on the door yourself.

`nc` tries to connect to an address and a port. With `-z` it only knocks, and goes away again. There are three possible answers, and they mean very different things:

- **succeeded:** somebody's listening there
- **refused,** at once: the machine is there, but nobody is at this door
- **nothing at all,** until the time is up: no machine there, or something in between swallows it

Port 22 is where SSH listens. Knock there.
@run nc -zv -w2 127.0.0.1 22
nc -zv 127.0.0.1 22 :: knock at port 22 on this machine, and tell me what happens (-v)
-w2 :: give up after two seconds
@see
`succeeded!` Somebody's there.
@then A closed door
Now a door where nobody is.
@run nc -zv -w2 127.0.0.1 81
nc -zv 127.0.0.1 81 :: and now at port 81, where nobody is
@flags fails
@see
`Connection refused`, and at once. So the machine is there, but no program listens at this port.
@then Talk to a web server
`curl` does what a browser does, but in the terminal. With `-I` it only asks for the **headers**: facts about the page, and not the page itself.
@run curl -sI -m 5 http://deb.debian.org | head -3
curl -I http://deb.debian.org :: ask this web server for its headers
-s :: silently, without showing the progress
-m 5 :: give up after 5 seconds
head -3 :: only the first three lines
@see
`HTTP/1.1 200 OK`. The number is the web server's answer, and you'll see these all the time:

- `200`: here you are
- `301` or `302`: it has moved, look over there
- `404`: there's no such page
- `500` and higher: something is broken on the server's side

@step Headers and page together
An answer from a web server always has two parts. First come the **headers**, each with a name, a colon and a value. Then an empty line, and then the page itself. A browser only shows you the page. But for finding faults, the headers are often more interesting.

To try it, start a small web server of your own. Python has one built in, which shows the files of a folder. First go to the folder with the page.
@run cd /srv/class/site
cd /srv/class/site :: the folder with the page
@see
Your prompt ends in `/srv/class/site$`.
@then Start the web server
It runs in the background, because of the `&`.
@run python3 -m http.server 8901 --bind 127.0.0.1 > /dev/null 2>&1 &
python3 -m http.server 8901 :: start Python's small web server, at port 8901
--bind 127.0.0.1 :: only this machine may reach it
> /dev/null 2>&1 & :: throw away its messages, and run it in the background
@see
A line with its number.
@then Ask for the page
Like a browser: only the page.
@run sleep 1; curl -s localhost:8901
sleep 1 :: give it a second to start
curl -s localhost:8901 :: ask for the page, silently
@see
The page, with its `<html>` marks.
@then With the headers
With `-i` you see both parts.
@run curl -si localhost:8901
-i :: show the headers too
@see
Headers such as `Content-type: text/html`, then an empty line, and then the page. (Each header ends with an invisible `\r`. If you work on with them, take it away with `tr -d '\r'`.)
@then Who's at this door?
While it's running, you can also see it in the list of open doors.
@run sudo ss -tlnp | grep 8901
sudo ss -tlnp | grep 8901 :: who's at this door?
@see
A line with `127.0.0.1:8901`, and `python3` with its process number. So from a port you can find the program, and from there its user, with `ps`. In the lab you go hunting for a hidden web server in this way.
@then Stop it
You're done with it.
@run kill $!
kill $! :: stop the small web server again
@see
Nothing, or `Terminated` at your next Enter.

@watch wHfIFZlDxtU :: The ip command :: Learn Linux TV :: 2:38-16:43
Addresses, links and routes with one tool.
- What's the old command that ip replaced?
@watch 8VYT9TcUmKs :: The Missing Semester: network debugging :: MIT :: 43:45-54:42 :: extra
What to do when the network is the suspect.
- What can you see with a packet capture that you can't see otherwise?

@read
## Addresses in short
The normal kind of address, IPv4, has four numbers, each from 0 to 255. Behind it there's often a slash and a number, such as `/24`. It says which part of the address is the **network**, like the name of a street. `192.168.1.39/24` means: everybody from 192.168.1.1 to 192.168.1.254 lives in my street, and I can talk to them directly. Everything else goes to the gateway.

Addresses that start with `10.`, `172.16.` to `172.31.` and `192.168.` are **private**. They're for use at home and inside companies, and nobody on the internet can reach them directly. Your router at home has one public address, and all your devices share it.

There'll be a whole stage about networks later. Here you only need to be able to read an address.

## Ports
A connection has two ends, each with an address and a port. Servers listen on known ports: 22 SSH, 53 DNS, 80 HTTP, 443 HTTPS, 5432 PostgreSQL. Your side gets a random high number.

Ports below 1024 are special. Normally only root may open a door there.

| `ss -tlnp` shows | Reachable from |
| --- | --- |
| `127.0.0.1:8080` | this machine |
| `0.0.0.0:8080` | everywhere (IPv4) |
| `[::]:8080` | everywhere (IPv6, and usually IPv4 too) |
| `192.168.1.39:8080` | through this address |

If a service runs, and others still can't reach it, look at this table first. Very often it only listens on `127.0.0.1`.

## Three answers to a knock
| What you see | Means | Look at |
| --- | --- | --- |
| *connected* | someone's listening | the program |
| *connection refused*, at once | the machine is there, nobody listens at that port | is the service running? on which address? |
| *timed out*, after a while | no answer at all | firewall, wrong address, machine off |

Learn this table by heart. It tells you within seconds on which side of the network the fault is.

## Names
A line in `/etc/hosts` has an address, a space, and a name. It wins over DNS, but only on this one machine. That's handy for testing. It's also a trap: years later, an old line in there sends you to the wrong server, and nobody remembers it.

DNS answers are remembered for a while, so that nobody has to ask again each time. So if an address is changed, some people still get the old one for minutes or hours. "It's always DNS", engineers say, and they're only half joking.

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

@step Make a pair of keys
Your servers aren't under your desk. They're in some building far away, and you work on them through the network. The tool for that is **SSH** (*secure shell*). You get a shell on the other machine, and everything that travels between you is scrambled, so that nobody can read it on the way.

But how does the server know that it's really you? You could use a password. But passwords can be guessed, and on the internet somebody tries that all day long. There's something better: a pair of **keys**.

First the folder for your keys. Only you may go in.
@run mkdir -p ~/.ssh && chmod 700 ~/.ssh
mkdir -p ~/.ssh && chmod 700 ~/.ssh :: the folder for your keys. Only you may go in
@see
Nothing, so it worked.
@then Do you have a key already?
Never make a new key over an old one that you still need. So look first.
@run ls ~/.ssh
ls ~/.ssh :: what's in the folder?
@see
Nothing yet, or some files. If you see `id_ed25519`, you have a key. Then skip the next part.
@then Make a pair
Think of a lock and its key. The **public key** is the lock. You may give it to everybody, and put it on as many servers as you like. The **private key** is the key that opens it. It stays with you, and nobody else ever gets it.

`ssh-keygen` makes both at once.
@run [ -e ~/.ssh/id_ed25519 ] || ssh-keygen -q -t ed25519 -N '' -C 'campus practice' -f ~/.ssh/id_ed25519
[ -e ~/.ssh/id_ed25519 ] || :: if there's no key yet, then:
ssh-keygen -q :: make a pair of keys, without much talk
-t ed25519 :: the kind of key. This one is modern and short
-N '' :: no password on the key. That's only for practice here
-C 'campus practice' :: a comment, so that you know later which key it is
-f ~/.ssh/id_ed25519 :: where to save it
@see
Nothing, because of the `-q`.
@then Two files
See what you got.
@run ls -l ~/.ssh
ls -l ~/.ssh :: the files, with their switches
@see
Two files. `id_ed25519` is the private key. Its switches are `-rw-------`, so only you can read it. `id_ed25519.pub` is the public one (`pub` for public), and everybody may see that.

@then Look at the public one
Only ever show this half.
@run cat ~/.ssh/id_ed25519.pub
cat ~/.ssh/id_ed25519.pub :: look at the public half
@see
One line of text: the kind, a long row of characters, and your comment. You can put it into an e-mail without any worry.

The other file must never leave your computer.

@step Put the lock on the door
Now you need a server to log in to. For practice it's this same machine, with another user: maria. For SSH that makes no difference. It goes out through the network and comes back in.
@run id maria || sudo useradd -m -s /bin/bash maria
id maria || :: if there's no maria yet, then:
sudo useradd -m -s /bin/bash maria :: make the user, with a home folder and a shell
@see
maria's numbers, if the user was there already.
@then A folder for the locks
Each user has a list of locks that fit their door. It's the file `~/.ssh/authorized_keys`. Whoever has a key that fits one of them can come in as that user. So you put **your public key** into **maria's** list.

First the folder. SSH is strict about it. It must belong to maria, and nobody else may write to it. `install` makes a folder, and sets the owner and the switches at the same time.
@run sudo install -d -m 700 -o maria -g maria /home/maria/.ssh
sudo install -d -m 700 -o maria -g maria /home/maria/.ssh :: make a folder (-d) with the mode 700, which belongs to maria
@see
Nothing, so it worked.
@then Put the lock on the door
`install` can also copy a file. Here it's your **public** key.
@run sudo install -m 600 -o maria -g maria ~/.ssh/id_ed25519.pub /home/maria/.ssh/authorized_keys
-m 600 -o maria -g maria :: with these switches, for this owner and this group
~/.ssh/id_ed25519.pub :: what to copy: your public key
/home/maria/.ssh/authorized_keys :: where to, and under which name
@see
Nothing again.
@then Log in
When you connect to a server for the first time, SSH asks whether you really know it. The option `-o StrictHostKeyChecking=accept-new` says yes to new ones.
@run ssh -o StrictHostKeyChecking=accept-new maria@localhost whoami
ssh maria@localhost :: log in as maria on this machine. It's always USER@MACHINE
-o StrictHostKeyChecking=accept-new :: say yes to a server that I've never met
whoami :: don't open a shell. Only run this command there, and come back
@see
`maria`. So the command really ran as maria. And nobody asked for a password.

On a real server there's a command that does all of this for you: `ssh-copy-id maria@server`. But now you know what it does. In the lab you'll do it for another user.
@ask Someone gets a copy of your public key. How bad is that?
* Not at all. It's meant to be shared
- They can log in as you
- You must change all servers
= The private key is the one to protect.

@step Give it a short name
Soon you'll have ten servers, each with another address, another user, and perhaps another key. Nobody wants to type `ssh -i ~/.ssh/id_ed25519 maria@server-12.example.com` all day.

So you write it down once, in the file `~/.ssh/config`. For each server there's a block. It begins with `Host` and a short name of your choice. Below it is what the name stands for.

@run
cat > ~/.ssh/config <<'X'
Host campus-maria
    HostName localhost
    User maria
    IdentityFile ~/.ssh/id_ed25519
X
---
cat > ~/.ssh/config <<'X' :: write the lines up to the X into this file. (To add another server later, use >>)
Host campus-maria :: the short name. You can choose any word
HostName localhost :: the real address of the machine
User maria :: log in as this user
IdentityFile ~/.ssh/id_ed25519 :: use this private key
@see
Nothing. The file is written.
@then Keep it to yourself
SSH wants this file to be private.
@run chmod 600 ~/.ssh/config
chmod 600 ~/.ssh/config :: only you may read and change it
@see
Nothing, so it worked.
@then Use the short name
Now `ssh` and the short name are enough.
@run ssh campus-maria uptime
ssh campus-maria uptime :: log in with the short name, and run one command
@see
The output of `uptime`, from "the other" server.

Without a command behind it, `ssh campus-maria` gives you a real shell there. Try it, and look at the prompt. You leave it with `exit`.

Other tools use the same names. For example, `scp file campus-maria:` copies a file there, and so does `rsync`, a cleverer tool for copying.

@step When it fails
"Permission denied (publickey)." Everybody gets this message sooner or later. SSH doesn't say why, and that's on purpose: a stranger shouldn't learn anything from it.

But on your own side you can watch it at work. `-v` is for *verbose*, which means talkative. Then it tells you every single thing it does. That's a lot, so here you only keep the four lines that matter.

Those messages come through the way out for errors. So you need `2>&1` before `grep` can see them.
@run ssh -v campus-maria true 2>&1 | grep -e 'Connecting' -e 'Offering' -e 'accepts key' -e 'Authenticated'
ssh -v campus-maria :: log in, and tell me everything you do
true :: the command to run there. It does nothing
2>&1 :: send the messages through the pipe too
grep -e '...' -e '...' :: only lines with one of these words
@see
Four steps, in this order:

1. `Connecting to`: it has found the machine, and knocks on port 22
2. `Offering public key`: "I've got this key. Do you know it?"
3. `Server accepts key`: "yes, that one's on my list"
4. `Authenticated`: you're in

If it doesn't work, see how far it got. Stuck after number 1? Then it's the network. Number 2, but no number 3? Then your key isn't on that user's list, or the switches there are wrong.

@step The server's own settings
Until now you've looked at your side. On the other side there's a program that waits at port 22 and lets people in. It's called `sshd`. (Many services have a `d` at the end. It stands for *daemon*, an old word for a program that works in the background.)

Its settings are in `/etc/ssh/sshd_config`. For your own changes there's a folder next to it, `sshd_config.d`, just like the drop-ins from module 10.

First: are there any changes in that folder?
@run ls /etc/ssh/sshd_config.d
ls /etc/ssh/sshd_config.d :: are there any changes in the folder for that?
@see
The names of some files, or nothing.
@then Test the settings
If you make a mistake in these settings, you can lock **yourself** out of a server that's far away. That's why `sshd` can check its settings before you use them.
@run sudo sshd -t && echo "no mistakes"
sudo sshd -t && echo "no mistakes" :: test the settings. If that works, say so
@see
`no mistakes`.
@then What really counts?
There are many settings in several files. `-T` prints the result of all of them together.
@run sudo sshd -T | grep -e '^passwordauth' -e '^permitroot'
sudo sshd -T | grep ... :: print all the settings that really count now, and keep two of them
@see
Two settings:

- `permitrootlogin`: may root log in directly?
- `passwordauthentication`: may people use passwords?

On a good server both of them say `no`. In the last lab task you'll do that.

@then Why was somebody refused?
The server writes the reason in its log. So if a login doesn't work, and you can get at the server in some other way, look here first.
@run sudo journalctl -u ssh -n 3 --no-pager
sudo journalctl -u ssh -n 3 :: the last three lines of the server's log
@see
Three lines. You may see your own login as maria from a moment ago.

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
1. **The connection is scrambled** first (*encrypted*). Both sides agree on a secret, in such a way that somebody who's listening can't work it out.
2. **The server proves who it is** with its own key. Your computer compares it with `~/.ssh/known_hosts`.
3. **You prove who you are.** The server has your public key. Your computer **signs** a piece of data with the private key, and the server checks the signature. The private key is never sent.

With a password, the server sees your secret. With a key, it doesn't. And nobody can guess a key, while passwords are guessed all day. You counted those attempts yourself in module 4, in `auth.log`.

## "REMOTE HOST IDENTIFICATION HAS CHANGED"
Servers have a key too. When you connect for the first time, your computer writes it down in `~/.ssh/known_hosts`. Each time after that, it compares. If you get this big warning, the server has **another** key than last time.

Either the server was installed again, and so it has a new key. Or somebody is standing in between, and only pretends to be your server. Find out which one it is. If you know that it was installed again, remove the old entry with `ssh-keygen -R name`. Don't do that without thinking.

## Permissions
SSH silently ignores keys if others could change them. `~/.ssh` must be `700`, and `authorized_keys` and private keys `600`. The **home folder** must not be writable for others either. This is the most common reason for "it still asks for a password". The server's log names it.

## Passphrase and agent
What if somebody steals your laptop? Then they have your private key. That's why you can put a password on the key itself. It's called a **passphrase**. On your own computer, always use one.

So that you don't have to type it each time, there's a helper that remembers it until you log out, the **ssh-agent**. On most computers it's already running, and you give it your key with `ssh-add`.

## More than a shell
| You want | Use |
| --- | --- |
| through a machine in between | `ssh -J jump@gate web@10.0.0.5` or `ProxyJump` in the config |
| a remote port on your computer | `ssh -L 8080:localhost:80 server`, then open localhost:8080 |
| your port on the server | `ssh -R 9000:localhost:3000 server` |

You don't need these now, but it's good to know that they exist. The second is the most useful. Suppose that there's a web page on the server that only listens on `127.0.0.1`. From outside you can't reach it, and that's a good thing. With `-L`, SSH makes a **tunnel**: you open `localhost:8080` on your own computer, and you see the page from over there.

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
`scp` copies a file to another server. It works like `cp`, with a server in front of the path. You need the key on maria's account, from the last lesson. Check that it works.
@run ssh -o StrictHostKeyChecking=accept-new maria@localhost whoami
ssh ... maria@localhost whoami :: log in as maria, and run one command
-o StrictHostKeyChecking=accept-new :: say yes to a server that I've never met
@see
`maria`. (If you get *Permission denied*, do step 2 of the lesson about SSH again.)
@then Copy a file there
First what, and then where to.
@run scp /srv/class/text/poem.txt maria@localhost:poem.txt
scp FILE USER@HOST:PATH :: copy it there. Without a leading / it's counted from their home
@see
The name of the file, and `100%`.
@then Did it arrive?
Look on the "other" server.
@run ssh maria@localhost ls -l poem.txt
ssh maria@localhost :: on that server:
ls -l poem.txt :: show this file
@see
The file, and it belongs to `maria`.

@step Synchronise a folder
`rsync` copies a whole folder, and next time only what's new. Look first. With `-n` it only says what it would do.
@run rsync -avn /srv/class/reports/ maria@localhost:reports/ | tail -4
-a :: archive: folders, times, permissions, links
-v :: say what you do
-n :: dry run: do nothing
tail -4 :: only the end of the list
@see
The last line ends in *(DRY RUN)*. So nothing was copied.
@then Now do it
The same command without the `n`.
@run rsync -a /srv/class/reports/ maria@localhost:reports/
rsync -a :: copy the folder with everything in it
@see
Nothing, so it worked.
@then Look on the other side
Did it arrive?
@run ssh maria@localhost ls reports
ls reports :: list the folder there
@see
The three years.

@step The slash
One sign decides what rsync copies: the slash at the end of the source. Try both. First a folder to practise in.
@run mkdir -p ~/work/transfer && cd ~/work/transfer
mkdir -p ~/work/transfer :: make the folder
cd ~/work/transfer :: and go into it
@see
Your prompt ends in `~/work/transfer$`.
@then With a slash
This takes the **contents** of the folder.
@run rsync -a /srv/class/text/ a/
text/ :: the contents of text
a/ :: into the folder a
@see
Nothing, so it worked.
@then Without a slash
This takes the folder **itself**.
@run rsync -a /srv/class/text b/
text :: the folder text
b/ :: into the folder b
@see
Nothing again.
@then See the difference
`find` shows everything in both.
@run find a b
find a b :: list all that's in these two folders
@see
`a/poem.txt`, but `b/text/poem.txt`. Everybody gets this wrong once.
@ask You want /srv/site here to be exactly /srv/site there. Which source do you write?
* /srv/site/ to server:/srv/site/
- /srv/site to server:/srv/site/
- /srv/site/* to server:/srv
= The second would give you /srv/site/site. The third misses hidden files.

@step Mirror
What if a file was removed in the source? By default, rsync leaves it in the target. Put an extra file there, to play such a leftover.
@run cd ~/work/transfer && touch a/old.txt
cd ~/work/transfer :: go to your practice folder
touch a/old.txt :: a file that's not in the source
@see
Nothing. The file is made.
@then Look first
`--delete` removes what's no longer in the source. That's dangerous, so always look first, with `-n`.
@run rsync -avn --delete /srv/class/text/ a/ | grep delet
--delete :: remove in the target what's missing in the source
-n :: only say what you would do
grep delet :: only the lines about deleting
@see
*deleting old.txt*. It's only a plan so far.
@then Then do it
The plan is right, so leave out the `n`.
@run rsync -a --delete /srv/class/text/ a/
rsync -a --delete :: make the target exactly like the source
@see
Nothing, so it worked.
@then Check
Is it gone?
@run ls a
ls a :: what's in the copy now?
@see
The two texts, without `old.txt`.

@step Leave something out
Often you don't want everything. `--exclude` leaves something out, as it does with `tar`.
@run cd ~/work/transfer && rsync -a --exclude=css /srv/class/site/ c/
cd ~/work/transfer :: go to your practice folder
--exclude=css :: don't copy anything called css
@see
Nothing, so it worked.
@then Check
What did you get?
@run find c
find c :: everything in the folder c
@see
`c` and `c/index.html`, without the folder `css`.

@step Compare the contents
How does rsync know what has changed? By default it only looks at size and time. So a change can hide from it. Build such a case. First a copy.
@run cd ~/work/transfer && rsync -a --delete /srv/class/text/ d/
cd ~/work/transfer :: go to your practice folder
rsync -a --delete :: make d exactly like the source
@see
Nothing. The two folders are the same.
@then Change one word
The new word has just as many letters, so the size stays the same.
@run sed -i 's/One/Two/' d/poem.txt
sed -i 's/One/Two/' :: change One into Two in the file
@see
Nothing. The copy is different now.
@then Hide the time too
The time of the change would give it away. So set it back.
@run touch -r /srv/class/text/poem.txt d/poem.txt
touch -r A B :: give B the same time as A, so the change is hidden. Here for the file and for its folder
@see
Nothing. Now size and time are the same again.
@then Does rsync notice?
Ask what it would copy. `-i` shows one line for each difference.
@run rsync -ani /srv/class/text/ d/
-i :: show one line for each difference
-n :: only look
@see
Nothing about `poem.txt`. It doesn't notice. (There may be a line for the folder itself.)
@then Read the contents
With `-c` it reads the files, and compares what's in them.
@run rsync -anci /srv/class/text/ d/
-c :: compare the contents, by checksum
@see
Now there's a line with `poem.txt`. `diff -r` would find it as well.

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
This is the last lesson of Linux, and it puts everything together. Somebody calls: "The server doesn't work!" What do you do?

Beginners start to guess. They restart things, change a setting, and hope. Experienced people do something else: they **look** first, and always in the same order. It takes one minute, and it shows you where to go on.

First: how busy is it?
@run uptime
uptime :: how busy is it? And was it restarted a short time ago?
@see
Compare the load with the number of cores (module 9).
@then Is there memory left?
The last number in the line is what counts: `available`.
@run free -h
free -h :: the memory, in sizes that are easy to read
@see
Two or three lines. Look at the end of the line that starts with `Mem:`.
@then Is the disk full?
A full disk breaks nearly everything.
@run df -h /
df -h / :: how full is the disk?
@see
Look at the percentage.
@then Has a service failed?
systemd keeps a list.
@run systemctl --failed --no-pager
systemctl --failed :: which services have failed?
@see
`0 loaded units listed` means none. You may see a service that you broke in an exercise.
@then Any new errors?
The last question goes to the journal.
@run sudo journalctl -p err --since "15 min ago" --no-pager | tail -3
sudo journalctl -p err --since "15 min ago" :: the errors of the last 15 minutes
tail -3 :: only the last three
@see
The last errors, or `No entries`.

Most days, one of these five already points the way. Write them down in this order: **load, memory, disk, services, errors**. Many engineers have them in a script of their own. You could write that one now.

@step Climb the layers
"The website doesn't answer." Between you and a page there are several things that all have to work, one on top of the other, like the floors of a house:

1. the **name** has to lead to an address
2. there has to be a **way** out to the network
3. somebody has to be listening at the **port**
4. the **program** there has to give a sensible answer

If a lower floor is missing, the ones above it can't work either. So you climb from the bottom to the top, and the **first** one that fails is where you look.

The name of the server goes into a variable, so that you only have to change it in one place.
@run h=deb.debian.org
h=deb.debian.org :: the server to check
@see
Nothing. The shell remembers it.
@then Floor 1: the name
Does the name lead to an address?
@run getent hosts $h
getent hosts $h :: ask for the address of this name
@see
One or more addresses. If there's nothing, stop here. That's the problem.
@then Floor 2: the way out
Is there a way out to the network?
@run ip route | head -1
ip route | head -1 :: floor 2: is there a way out?
@see
A line with `default via`. That's the way out.
@then Floor 3: the door
Is anybody at port 80?
@run nc -zv -w3 $h 80
nc -zv -w3 $h 80 :: knock there, and wait no longer than 3 seconds
@see
`succeeded!`
@then Floor 4: the answer
Does the program give a sensible answer? You only want the number and the time, and not the whole page.
@run curl -s -o /dev/null -m 5 -w 'status %{http_code}, %{time_total}s\n' http://$h/
curl -s -m 5 http://$h/ :: floor 4: ask for the page, and wait no longer than 5 seconds
-o /dev/null :: throw the page itself away
-w 'status %{http_code}, %{time_total}s\n' :: print the number of the answer in its place, and how long it took
@see
Something like `status 200, 0.19s`. All four floors are fine.

**Try it yourself:** set `h=no-such-name.example`, and climb again. Now even the first floor gives you nothing. So you wouldn't waste any time on the web server.

@step What has changed?
It worked yesterday, and today it doesn't. Things rarely break by themselves. **Somebody, or something, has changed them.** So the best question of all is: what's new?

Changes leave a trace in three places. The first is the **settings**: which files in `/etc` were changed in the last two hours?
@run sudo find /etc -type f -mmin -120 | head
sudo find /etc -type f -mmin -120 :: settings files that were changed in the last 120 minutes
| head :: only the first ten
@see
Here you see your own work: the files that you've changed today in your exercises. On a real server, the answer is often right there in this list.

@then Programs
What was installed or upgraded? `dpkg` writes that into a log of its own.
@run grep -e ' install ' -e ' upgrade ' /var/log/dpkg.log | tail -3
grep -e ' install ' -e ' upgrade ' :: lines about something that was installed or upgraded
/var/log/dpkg.log :: the log
tail -3 :: the last three of those
@flags fails
@see
The last three, with date and time. If nothing was installed lately, there's nothing.
@then People
Who has logged in?
@run last -n 3
last -n 3 :: the last three logins
@flags fails
@see
The last logins, each with a name and a time. (On your practice server this may be empty, or the command may be missing. On a real server it's there.)

Look at the **time** too. Did the trouble begin at 14:10, and was a file changed at 14:08? Then you probably don't have to search any further.

And don't forget to simply ask: "did anybody change something?" That's often the quickest way. Ask in a friendly way, because the person may be worried already.
@ask A site is down, and you know that going back to yesterday's version works. The cause is unknown. What do you do?
* Go back first, then look for the cause in peace
- Find the cause first
- Wait for a colleague
= Stop the pain first. But keep the logs of the broken version.

@step Check a settings file
Surprisingly often, the cause is one wrong character in a settings file. So it's good to have a tool that finds it for you.

Many programs keep their settings in a format called **JSON**. You'll see it everywhere. It looks like this: `{"port": 80, "name": "shop"}`. There are curly braces around it, and inside are names and values. A colon is between a name and its value, and a comma between two pairs. Names and texts are in double quotes.

It's very strict. After the **last** pair there must be **no** comma. People always get that wrong.

Make a file with just that mistake.
@run echo '{"port": 80, "name": "shop",}' > ~/work/try.json
echo '{...,}' > ~/work/try.json :: a file with a mistake in it: there's a comma before the last brace
@see
Nothing. The file is written. Nobody has checked it.
@then Let it be checked
Python can read JSON, and it tells you where the mistake is.
@run python3 -m json.tool ~/work/try.json
python3 -m json.tool ~/work/try.json :: read this JSON file. Print it nicely, or say what's wrong
@flags fails
@see
A complaint: `Illegal trailing comma before end of object: line 1 column 28`. It even tells you the line, and the place in the line.
@then Repair it
The same file, without that comma.
@run echo '{"port": 80, "name": "shop"}' > ~/work/try.json
echo '{...}' > ~/work/try.json :: the same file, without that comma
@see
Nothing.
@then Check again
Always check after you've repaired something.
@run python3 -m json.tool ~/work/try.json
python3 -m json.tool ~/work/try.json :: read the file again
@see
The file, neatly printed, with one setting on each line.

Now you have everything for the last lab. There's a service with three faults, one behind the other. When you've repaired the first, the next one shows up. That's just how it is in real life. Don't be discouraged: each new error message means that you got one step further.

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
| way | `ip route` | no gateway, or the wrong one |
| port | `nc -zv HOST PORT` | service down, wrong address, firewall |
| program | `curl -v URL` | settings, a crash |
| data | the program's log | database, disk full, permission |

If you're in a hurry, start with the port. It's in the middle. If somebody answers there, then the name and the way are fine too, and you can go straight to the program.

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
