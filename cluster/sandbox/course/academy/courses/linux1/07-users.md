@module users :: Users and permissions
Who you are, what you may touch, and how a system with many people and programs stays safe.
@goals
- Manage users and groups
- Read, set and reason about permissions, ownership and special bits
- Give someone exactly the power they need, and not more

@lesson accounts :: Users and groups :: 45
@goals
- Read /etc/passwd, /etc/shadow and /etc/group
- Create, change and lock accounts
- Explain why programs have users of their own
@big Linux doesn't know names, only numbers. Every file and every process belongs to a user number, and that decides what's allowed.
@like A hotel. The reception has names, but the doors only know the number on your key card.
@words
UID :: the number of a user. 0 is root, people start at 1000
GID :: the number of a group
primary group :: the group your new files belong to
system user :: an account for a program, not for a person

@step Who are you?
`id` shows your numbers and names.
@run id; whoami; groups
uid :: your user number
gid :: your primary group
groups= :: all groups you're in
@see
`uid=1000(student)`, and a list of groups. `sudo` is one of them, and that's why you may use sudo.

@step The list of users
One line per account, with seven fields.
@run grep -e '^root' -e '^student' -e '^www-data' /etc/passwd
name:x :: the name. The x says the password is kept elsewhere
1000:1000 :: user number, primary group number
home and shell :: where they land, and what runs when they log in
@see
Three lines. `www-data` has `/usr/sbin/nologin` as its shell: nobody can log in with it.
@ask Why would a web server have a user of its own?
* If someone breaks into it, they can only touch what that user can touch
- So it can log in at night
- Because every program needs a home folder
= This is the main safety net of a Linux server. A broken web server shouldn't mean a broken system.

@step Make a user and a group
Add a group, and a user who is in it.
@run sudo groupadd -f web; id maria 2>/dev/null || sudo useradd -m -s /bin/bash -G web maria; id maria
groupadd -f :: add a group. No complaint if it exists
useradd -m :: add a user, and make a home folder
-s /bin/bash :: the shell they get
-G web :: extra groups. Several with commas and no spaces: -G web,adm
id maria 2>/dev/null || :: only if there's no maria yet
@see
`uid=1001(maria)` or so, with the group `web`.

@step Change, and lock
Add her to one more group, then lock the password.
@run sudo usermod -aG adm maria && id maria && sudo passwd -l maria && sudo passwd -S maria
usermod -aG :: **a**dd to a group. Without the a, she'd lose all others
passwd -l :: lock the password
passwd -S :: show the state. L means locked
@see
`adm` in her list, and a line with an `L`.

@step A user for a program
A service gets a user of its own too. It has no home folder, and nobody can log in with it.
@run id robot 2>/dev/null || sudo useradd -r -s /usr/sbin/nologin robot; id robot; grep ^robot /etc/passwd
useradd -r :: a system user, with a number below 1000
-s /usr/sbin/nologin :: in place of a shell: a program that only says no
@see
A `uid` below 1000, and a line that ends in `/usr/sbin/nologin`.

@step Someone leaves
Locking the password isn't enough, because there are other ways to log in. Set a date in the past on which the account ended.
@run sudo usermod -L -e 1 robot; sudo chage -l robot | head -4
usermod -L :: lock the password, like passwd -l
-e 1 :: the account ends on day 1, counted from 1 January 1970
chage -l :: list the dates of an account
@see
*Account expires: Jan 02, 1970*. The account and its files are still there, but nobody can use it.

@watch 19WOD84JFxA :: Managing users :: Learn Linux TV :: 1:58-31:10
Making, changing and removing users, and what's in the two files.
- What does /etc/shadow hold that /etc/passwd doesn't?
@watch GnlgAD8-GhE :: Managing groups :: Learn Linux TV :: 0:00-21:40
Primary and extra groups, and the mistake with -G.
- What happens if you forget the -a?

@read
## Three files
| File | Holds | Who may read it |
| --- | --- | --- |
| `/etc/passwd` | name, numbers, home, shell | everyone |
| `/etc/shadow` | the scrambled passwords, and when they expire | root |
| `/etc/group` | groups and their members | everyone |

Passwords used to be in `passwd`, scrambled but readable for all. Computers got fast enough to guess them, so they moved to `shadow`.

Linux doesn't store your password. It stores a **hash**: the result of a one-way calculation. When you log in, it does the calculation again and compares. A **salt**, some random text mixed in, makes sure that two people with the same password don't have the same hash.

In `shadow`, a `!` in front of the hash means locked. `*` means no password can ever fit.

## Kinds of accounts
- **root**, number 0. The name isn't special. The number is.
- **System users,** 1 to 999, for programs.
- **People,** from 1000.

Two accounts with the same number are the same user, to the kernel. And when you copy files to another machine, the **numbers** travel, not the names. User 1001 may be maria here and tom there. In containers this causes a lot of confusion: files made by a container belong to a number that has no name on your server.

## Locking isn't enough
`passwd -l` only blocks the password. If maria has an SSH key, she can still get in. To really close an account when someone leaves:

1. `sudo usermod -L -e 1 maria` locks the password and makes the account expired. That blocks keys too.
2. `sudo pkill -u maria` ends what's still running. Look first with `ps -u maria`.
3. Look for scheduled jobs and keys.
4. Keep the home folder for a while. Then `sudo userdel -r maria`.

Don't remove an account in a hurry. Its files stay behind with a number and no name, and the next new user may get that number, and the files with it.

## You must log in again
Groups are read at login. After `usermod -aG docker you`, nothing changes in the shells that are open. Log out and in, or use `newgrp docker` for one shell. This costs every beginner an hour, once.

> Some groups are as strong as root: `sudo`, `docker` (they can start a container that sees the whole disk) and `disk`. Think before you add someone.

@lab
@setup mk $W/users; groupadd -f web
@task A new colleague
Make the user `tom` with a home folder, `/bin/bash` as shell, and the extra groups `web` and `adm`.
@hint It's one command, as for maria. The groups go behind -G, with a comma between them.
@check
id tom >/dev/null 2>&1 || no "There's no user tom."
[ -d /home/tom ] || no "tom has no home folder."
[ "$(getent passwd tom | cut -d: -f7)" = /bin/bash ] || no "tom's shell isn't /bin/bash."
for g in web adm; do id -nG tom | grep -qw $g || no "tom isn't in the group $g."; done
@solve sudo useradd -m -s /bin/bash -G web,adm tom
@task A user for a program
Make a system user `shopd` for a program: with a number below 1000, no home folder, and no way to log in.
@hint useradd has -r for system users.
@hint sudo useradd -r -s /usr/sbin/nologin shopd
@check
id shopd >/dev/null 2>&1 || no "There's no user shopd."
[ "$(id -u shopd)" -lt 1000 ] || no "Its number should be below 1000. Remove it with userdel and try again."
[[ "$(getent passwd shopd | cut -d: -f7)" =~ (nologin|false)$ ]] || no "It still has a login shell."
[ ! -d /home/shopd ] || no "It shouldn't have a home folder."
@solve sudo useradd -r -s /usr/sbin/nologin shopd
@task Someone leaves
`nick` no longer works here. Lock the password **and** make the account expired, but keep the account and its files.
@setup id nick >/dev/null 2>&1 || { useradd -m -s /bin/bash nick; echo 'nick:lantern-42' | chpasswd; }
@hint You did both with one command in the last step of Start.
@check
id nick >/dev/null 2>&1 && [ -d /home/nick ] || no "Keep the account and the home folder."
[ "$(passwd -S nick | cut -d' ' -f2)" = L ] || no "nick's password isn't locked."
e="$(getent shadow nick | cut -d: -f8)"; [ -n "$e" ] && [ "$e" -lt "$(( $(date +%s) / 86400 ))" ] || no "The account hasn't expired yet."
@solve sudo usermod -L -e 1 nick

@quiz
@q You ran `usermod -G docker ada`. Ada can't use sudo any more. Why?
* Without -a, the new list replaced all her extra groups
- docker and sudo can't go together
- She must restart the server
- sudo was removed
= Always -aG.

@q You added yourself to a group, but `id` doesn't show it. What now?
* Log out and in again
- Restart the server
- Run it again with -f
- Edit /etc/shadow
= Groups are read when you log in.

@q Why does `passwd -l maria` not fully keep Maria out?
* She may still log in with an SSH key
- It only lasts a day
- She can unlock it herself
- It only works for root
= Make the account expired too: usermod -e 1.

@q Files on a mounted disk belong to `1005`, with no name. What does that mean?
* This system has no user with the number 1005
- The files are damaged
- The files belong to root
- The disk is read-only
= Only numbers are stored. The names come from this machine's /etc/passwd.

@q Type the command that adds the existing user ada to the group web and keeps her other groups.
~ (sudo )?usermod (-aG|-a -G|-G web -a) ?web ada
~ (sudo )?(gpasswd -a|adduser) ada web
! sudo usermod -aG web ada
= -a adds, -G names the group.

@remember
- The kernel only knows numbers. 0 is root.
- `usermod -aG`, never without the `a`. Then log in again.
- Programs get their own user, without a login.

@lesson permissions :: Reading and setting permissions :: 50
@goals
- Read `rwxr-x---` and turn it into 750 and back
- Say what r, w and x mean on a file and on a folder
- Give exactly the access that's needed with chmod
@big Every file has three sets of three switches: read, write and run, for the owner, for the group, and for everyone else.
@like A house with three kinds of keys: one for the family, one for friends, one for strangers. Each kind opens certain things.
@words
mode :: the nine switches together
owner, group, others :: the three kinds of people
octal :: counting with the digits 0 to 7. One digit for each set of three
execute on a folder :: the right to pass through it

@step Read the switches
Three files, three modes.
@run ls -l /etc/shadow /etc/hostname /usr/bin/passwd; stat -c '%a %A %n' /etc/hostname
rw- :: first three: the owner
r-- :: next three: the group
r-- :: last three: everyone else
%a :: the same as a number
@see
`/etc/shadow` gives nothing to others. `/etc/hostname` is `644`. (`passwd` has an `s` in it. That's for lesson 5.)

@step Letters
Say who (`u`, `g`, `o`, `a`), then `+`, `-` or `=`, then what.
@run mkdir -p ~/work/perm && cd ~/work/perm && echo data > f && chmod u=rw,go= f && ls -l f && chmod g+r f && ls -l f
u=rw,go= :: owner reads and writes. Group and others get nothing
g+r :: also let the group read
@see
`-rw-------`, then `-rw-r-----`.

@step Numbers
Read is 4, write is 2, run is 1. Add them up for each set.
@run cd ~/work/perm && chmod 750 f && ls -l f && chmod 644 f && ls -l f
7 :: 4+2+1, everything
5 :: 4+1, read and run
4 :: read only
0 :: nothing
@see
`-rwxr-x---`, then `-rw-r--r--`.
@ask Which number is rw-r-----?
* 640
- 620
- 750
= 4+2 is 6, 4 is 4, and nothing is 0.

@step Folders are different
On a folder, `x` means "may pass through", and `r` means "may see the list". Take the `x` away.
@run cd ~/work/perm && mkdir -p room && echo hi > room/note && chmod 600 room && cat room/note; ls room; chmod 700 room && cat room/note
600 on a folder :: you may read the list, but not go in
@flags fails
@see
*Permission denied* for the note. You may still see its name, but nothing about it. With `700` it works again.

@step Every folder on the way
To reach a file, you need `x` on **each** folder above it. `namei -l` lists them all.
@run namei -l ~/work/perm/room/note
namei -l PATH :: show every part of this path, with its permissions and owner
@see
One line for each part, from `/` down to `note`. `room` is `drwx------`: only you can pass. To let others pass through, and nothing more, you'd use `chmod o+x room`.

@step Folders and files, each their own
In a whole tree, folders need `x` and most files don't. Let `find` pick the kind.
@run cd ~/work/perm && mkdir -p tree/sub && touch tree/a tree/sub/b && find tree -type d -exec chmod 750 {} + && find tree -type f -exec chmod 640 {} + && ls -lR tree
-type d -exec chmod 750 {} + :: all folders get 750
-type f -exec chmod 640 {} + :: all normal files get 640
ls -lR :: list this folder and all folders in it
@see
`sub` is `drwxr-x---`, and both files are `-rw-r-----`.

@watch 4e669hSjaX8 :: File and directory permissions :: Learn Linux TV :: 0:00-30:38
Letters, numbers and folders, one after the other.
- What does x mean on a folder?
@watch Z56Jmr9Z34Q :: The Missing Semester, lecture 1 (2020): permissions :: MIT :: 19:48-22:14
Two minutes that explain why the execute bit on a folder matters.
- To read a file, what do you need on all the folders above it?

@read
## How the kernel decides
It asks, in this order, and **stops at the first yes**:

1. Are you root? Then nearly everything is allowed.
2. Are you the owner? Then the **owner's** switches count, and nothing else.
3. Are you in the group? Then the group's switches count.
4. Otherwise, the switches for others.

Note what that means. If the owner has fewer rights than the group, the owner really has fewer. A file with mode `070` can't be read by its owner, even if they're in the group.

## What the letters mean
| | On a file | On a folder |
| --- | --- | --- |
| `r` | read the contents | see the list of names |
| `w` | change the contents | add, rename and remove names in it |
| `x` | run it as a program | go in, and reach what's inside |

Two surprises follow from the right column:

- **You can remove a file that you can't read,** if you may write to its folder.
- **To reach a file, you need `x` on every folder above it.** A file with mode 644 in someone's 700 home folder is out of reach. When a web server says *Permission denied* for a file that looks fine, check the folders. `namei -l /path/to/file` shows the whole chain at once.

## The usual modes
| Mode | For |
| --- | --- |
| `644` | normal files |
| `600` | private: keys and passwords |
| `755` | folders and programs |
| `750` | folders for a team |
| `700` | your own folder, `~/.ssh` |

**777 is never the answer.** It means that any program or person on the server may change the file. When something fails with *Permission denied*, find out **which user** the program runs as, and what that user needs. Then give exactly that.

## A whole tree
`chmod -R 755 site` also makes every text file executable. A capital `X` is what you want: it only gives `x` to folders, and to files that already have it.

```
chmod -R u=rwX,go=rX site
```

## A way to think
In computer science this is called **discretionary access control**: the owner decides. The other kind is **mandatory** access control, where the system has rules that even an owner can't change. AppArmor and SELinux add that to Linux. If the permissions look perfect and access is still denied, one of those is often the reason. You'll meet them in the security courses.

@lab
@setup
mk $W/perm
[ -e $W/perm/.ready ] || { cd $W/perm; mk site/css site/tools; echo page > site/index.html; echo css > site/css/main.css; printf '#!/bin/bash\necho built\n' > site/tools/build.sh; chmod -R 777 site; echo "secret" > key.pem; chmod 644 key.pem; printf '#!/bin/bash\necho hello\n' > hello.sh; chmod 644 hello.sh; touch .ready; own $W/perm; }
@task Three small ones
In `~/work/perm`: make `key.pem` readable and writable for you only. Make `hello.sh` a program that everybody may read and run, but only you may change.
@hint Add them up: read 4, write 2, run 1. The first is 600, the second 755.
@check
[ "$(stat -c %a $W/perm/key.pem)" = 600 ] || no "key.pem should be 600."
[ "$(stat -c %a $W/perm/hello.sh)" = 755 ] || no "hello.sh should be 755."
@solve cd ~/work/perm; chmod 600 key.pem; chmod 755 hello.sh
@task Repair a 777 tree
Someone ran `chmod -R 777` on `~/work/perm/site`. Bring it back: folders `755`, normal files `644`, and `tools/build.sh` stays executable with `755`.
@hint It's the last step of Start, with other numbers.
@hint find site -type d -exec chmod 755 {} + and the same with -type f and 644. Then the script.
@check
cd $W/perm/site
[ -z "$(find . -type d ! -perm 755)" ] || no "Not every folder is 755."
[ "$(stat -c %a tools/build.sh)" = 755 ] || no "tools/build.sh should be 755."
[ -z "$(find . -type f ! -name build.sh ! -perm 644)" ] || no "Not every normal file is 644."
@solve cd ~/work/perm; find site -type d -exec chmod 755 {} +; find site -type f -exec chmod 644 {} +; chmod 755 site/tools/build.sh
@task Why can't maria read it?
`maria` should be able to read `/srv/projects/plans/2027/plan.txt`, but gets *Permission denied*. Exactly one folder on the way is wrong. Repair that one with the smallest change, so that others may pass through.
@setup
id maria >/dev/null 2>&1 || useradd -m -s /bin/bash maria
[ -e /srv/projects ] || { mkdir -p /srv/projects/plans/2027; echo "the plan" > /srv/projects/plans/2027/plan.txt; chmod 755 /srv/projects /srv/projects/plans/2027; chmod 644 /srv/projects/plans/2027/plan.txt; chmod 744 /srv/projects/plans; }
@hint namei -l /srv/projects/plans/2027/plan.txt
@hint One folder has r for others, but no x.
@check
su maria -c 'cat /srv/projects/plans/2027/plan.txt' >/dev/null 2>&1 || no "maria still can't read the plan."
[ -z "$(find /srv/projects -perm /022)" ] || no "It works, but now others may write somewhere. That's too much."
@solve sudo chmod o+x /srv/projects/plans

@quiz
@q Type the number for rwxr-x---.
~ 0?750
! 750
= 7 is 4+2+1, 5 is 4+1, and 0 is nothing.

@q A file is mode 644, but the web server gets "Permission denied". What's the most likely reason?
* A folder above it has no x for the web server's user
- The file needs 777
- The file is too big
- 644 can't be read by others
= Check the whole path with namei -l.

@q You may write to a folder, but not to a file in it that belongs to someone else. What can you do?
* Remove or rename the file
- Change its contents
- Nothing at all
- Read it, always
= Names belong to the folder. (Unless the folder has the sticky bit.)

@q You own a file with mode 040, and you're in its group. Can you read it?
* No, for the owner only the owner's switches count
- Yes, through the group
- Yes, owners can always read
- Only with x
= The kernel stops at the first set that fits you. You can chmod it, though, since it's yours.

@q Why is `chmod -R 755` on a website not ideal?
* It makes every text and picture file executable
- It blocks the web server
- It removes the owner
- It's too slow
= Use u=rwX,go=rX with a capital X, or find with -type.

@remember
- r=4, w=2, x=1, for owner, group, others.
- On a folder, `x` lets you pass through, and `w` lets you add and remove names.
- Never 777. Find out who needs what. `namei -l` shows the path.

@lesson ownership :: Ownership, umask and sharing a folder :: 45
@goals
- Change owner and group
- Predict the mode of a new file from the umask
- Set up a folder that a team can share
@big New files belong to whoever makes them, with a mode the umask decides. For sharing, you change the group and set one extra bit.
@like A shared kitchen. If everybody labels their food with their own name only, nobody can cook together. So you agree on a team label.
@words
chown :: change the owner, and also the group
chgrp :: change only the group
umask :: the switches that are turned **off** for new files
setgid :: a bit on a folder: new files in it get the folder's group

@step Give a file away
Only root may change an owner. Otherwise you could make files in someone else's name.
@run mkdir -p ~/work/own && cd ~/work/own && touch a && sudo chown www-data:web a && ls -l a
chown USER:GROUP :: change both at once
@see
The file belongs to `www-data` and the group `web` now.

@step What the umask takes away
Programs ask for 666 for files and 777 for folders. The umask switches off some of it.
@run cd ~/work/own && umask && rm -f n1 n2 && touch n1 && (umask 077; touch n2) && ls -l n1 n2
umask :: show the bits that are turned off
umask 077 :: turn off everything for group and others
( ... ) :: only in here, not in your shell
@see
`0022`, then `-rw-r--r--` for the first and `-rw-------` for the second.
@ask With umask 027, what mode does a new folder get?
* 750
- 640
- 027
= 777 without the bits of 027. A new file would get 640.

@step A folder for a team
Three things make sharing work: the group, write for the group, and the setgid bit.
@run sudo groupadd -f web; sudo mkdir -p /srv/team && sudo chgrp web /srv/team && sudo chmod 2775 /srv/team && ls -ld /srv/team && sudo touch /srv/team/test && ls -l /srv/team/test
chgrp web :: change only the group
2775 :: 775, with a 2 in front for setgid. 2770 would shut out everyone else
@see
`drwxrwsr-x`, with an `s` where the group's x was. The new file has the group `web`, although root made it.

@step Private from the start
If you make a file first and use `chmod` after, it's open for a moment. Set the umask first, and it never is.
@run cd ~/work/own && rm -f secret && (umask 077; head -c 4 /dev/urandom | xxd -p > secret); ls -l secret; cat secret
rm -f :: remove it, and don't complain if it isn't there
head -c 4 /dev/urandom :: 4 random bytes
xxd -p :: write each byte as two readable characters
@see
`-rw-------` right away, and 8 random characters.

@watch 4e669hSjaX8 :: File and directory permissions: changing ownership :: Learn Linux TV :: 27:17-35:48
chown on a file and on a whole tree.
- What does the colon in `ada:web` separate?
@watch 0m4lTBJJe4k :: umask and special permissions :: Caleb Curry
How the default mode comes about, with the binary numbers on screen, and the setgid bit on a folder.
- Why is a new file never executable?

@read
## chown
| Command | Changes |
| --- | --- |
| `chown ada file` | the owner |
| `chown ada:web file` | owner and group |
| `chown :web file` | only the group (as `chgrp web file`) |
| `chown -R ada:web dir` | the whole tree |
| `chown --reference=a b` | make b like a |

You may change the **group** of your own file yourself, if you're a member of the new group. Everything else needs root.

Be careful with `-R`. `chown -R ada /` or `chown -R ada .*` (which includes `..`) breaks a system in seconds: programs such as sudo refuse to work if their files don't belong to root.

## umask
The program asks for a mode, and the kernel switches off the bits in the umask.

| umask | New files | New folders | Good for |
| --- | --- | --- | --- |
| `022` | 644 | 755 | the usual |
| `002` | 664 | 775 | teams that share |
| `027` | 640 | 750 | servers with several people |
| `077` | 600 | 700 | secrets |

It isn't really a subtraction, although it looks like one. Bits are switched off. With umask 033, a file asked for as 666 becomes 644, because there was no x to switch off.

It belongs to each process and is passed on to its children. For a service, you set it in the unit file. When you make a secret in a script, set `umask 077` **before** you create the file. If you create it first and run `chmod` afterwards, there's a moment in which others can open it.

## Sharing a folder properly
The usual way goes wrong like this: ada makes a file in the shared folder, it belongs to ada's own group, and tom can't change it. Someone gets annoyed and runs `chmod 777`.

The right way:

1. A group for the team, with everybody in it.
2. The folder belongs to that group, with `rwx` for the group.
3. **setgid** on the folder, so that new files and folders get the team's group.
4. `umask 002` for the members, or an ACL (lesson 5), so new files are writable for the group.

## Files of a service
A clean server follows one pattern: the program's files belong to **root**, and the service can only read them. It may write only where it must, such as `/var/lib/shop`. Then a person who breaks into the web server can't change the program itself.

@lab
@setup
mk $W/own; groupadd -f web; groupadd -f editors
id maria >/dev/null 2>&1 || useradd -m -s /bin/bash maria; id tom >/dev/null 2>&1 || useradd -m -s /bin/bash tom
usermod -aG editors maria; usermod -aG editors tom
@task A folder for the editors
Make `/srv/magazine` for the group `editors` (maria and tom are in it). Members may read, write and make files. New files get the group `editors` by themselves. Everyone else gets **nothing**.
@hint Group, then a mode with four digits.
@hint 2770
@check
[ "$(stat -c '%G %a' /srv/magazine 2>/dev/null)" = "editors 2770" ] || no "I expect the group editors and the mode 2770. It is: $(stat -c '%G %a' /srv/magazine 2>&1)"
su maria -c 'touch /srv/magazine/.t' 2>/dev/null || no "maria can't make a file there."
g=$(stat -c %G /srv/magazine/.t); rm -f /srv/magazine/.t; [ "$g" = editors ] || no "New files don't get the group editors."
@solve sudo mkdir -p /srv/magazine; sudo chgrp editors /srv/magazine; sudo chmod 2770 /srv/magazine
@task A secret, private from the start
Write a script `~/work/own/makekey.sh` that creates `~/work/own/token` with 32 random characters in it, so that the file is `600` **from the first moment**. Don't use chmod in it.
@hint A script starts with #!/bin/bash. Then come the two commands from the last step of Start.
@hint umask 077; head -c 16 /dev/urandom | xxd -p > ~/work/own/token
@check
f $W/own/makekey.sh; ! grep -q chmod $W/own/makekey.sh || no "Do it without chmod."
rm -f $W/own/token; st 'umask 022; bash ~/work/own/makekey.sh' >/dev/null 2>&1
f $W/own/token; [ "$(stat -c %a $W/own/token)" = 600 ] || no "The token isn't 600."
[ "$(tr -d '\n' < $W/own/token | wc -c)" = 32 ] || no "The token should have 32 characters."
@solve
cat > ~/work/own/makekey.sh <<'X'
#!/bin/bash
umask 077
head -c 16 /dev/urandom | xxd -p > ~/work/own/token
X

@quiz
@q umask is 027. What mode does a new normal file get? Type it.
~ 0?640
! 640
= 666 with the bits of 027 switched off.

@q Tom can't change files that Ada makes in the shared folder. The folder is 2775 with the right group. What's missing?
* Ada's umask is 022, so the group gets no write on new files
- Tom needs sudo
- The folder needs 777
- setgid is wrong here
= Use umask 002, or a default ACL.

@q Why may only root change a file's owner?
* Otherwise you could put files, or their disk use, on someone else's name
- Because it's slow
- Because owners are stored in /etc
- Anyone may
= It would also let people get around limits and blame.

@q A script runs `echo $SECRET > key; chmod 600 key`. What's the weak point?
* For a moment, others can open the file
- chmod might be slow
- 600 is too open
- Nothing
= Set umask 077 before the file is made.

@q What does setgid do on a folder?
* New files in it get the folder's group
- Only root can write there
- Files in it run as root
- It hides the folder
= The mode shows an s where the group's x is.

@remember
- `chown user:group`. Careful with `-R`.
- umask switches bits off: 022 gives 644 and 755.
- Team folder: a group, `2775`, and umask 002.

@lesson sudo :: root and sudo :: 45
@goals
- Explain what root can do, and why you don't work as root
- Give one person one right in sudoers, safely
- Find out who did what
@big root may do everything, mistakes included. `sudo` lends you that power for one command, and writes it down.
@like A master key in a locked box. You sign for it, use it for one door, and put it back.
@words
root :: the user with the number 0, for whom permissions don't count
sudo :: run one command as another user, usually root
sudoers :: the file that says who may do what
least privilege :: give exactly the power that's needed, and no more

@step Who does it run as?
See the difference one word makes.
@run whoami; sudo whoami; sudo -u www-data whoami
sudo :: as root
sudo -u www-data :: as this user
@see
`student`, `root`, `www-data`. The last form is handy to test what a service may do.

@step What may I do?
Ask sudo itself.
@run sudo -l
-l :: list what I may run
@see
Near the end: `(ALL) NOPASSWD: ALL`. You may run everything, as anyone, without a password. Fine for a practice server. Not for a real one.

@step Give one right
A file in `/etc/sudoers.d` gives maria exactly one command. `visudo -c` checks the grammar before it counts.
@run id maria >/dev/null 2>&1 || sudo useradd -m maria; echo 'maria ALL=(root) NOPASSWD: /usr/bin/systemctl restart cron' > /tmp/maria && sudo visudo -cf /tmp/maria && sudo install -m 440 /tmp/maria /etc/sudoers.d/maria && sudo -l -U maria | tail -2
maria ALL= :: this person, on every machine
(root) :: may act as root
/usr/bin/systemctl restart cron :: only this, with exactly these words
visudo -cf :: check this file, change nothing
install -m 440 A B :: copy A to B, with the mode 440, in one step
sudo -l -U maria :: list what maria may do
@see
`parsed OK`, then the one command that maria may use.
@ask Why check with `visudo` first?
* A mistake in sudoers can lock everyone out of sudo
- It makes sudo faster
- To choose an editor
= A broken file makes sudo refuse to work at all. And then you can't use sudo to fix it.

@step It's written down
sudo keeps a record of each use.
@run sudo journalctl -t sudo --no-pager | tail -4
journalctl :: show the system's log
-t sudo :: only lines from sudo
--no-pager :: print them, and don't open them in less
@see
Who, from which folder, as whom, and which command. When you share one root password, you lose this.

@step Read the rules that are there
Each file in this folder holds rules. Normal users can't read them.
@run sudo ls /etc/sudoers.d; sudo cat /etc/sudoers.d/student
/etc/sudoers.d :: the folder with extra rules, one file for each purpose
@see
The names of the files, and the rule that gives you all your rights on this server. A name with a `%` in front, such as `%support`, stands for a group.

@step How a small right becomes a big one
Some programs can start **other** programs. Whoever may run one of those as root, may run anything.
@run sudo find /etc/hostname -exec whoami \;
-exec whoami \; :: for each file found, run this command. \; marks its end
@see
`root`. If a rule allowed only `find`, you could still run every command as root this way. `less` and `vim` can do it as well. Such a rule gives away the whole server.

@watch 07JOqKOBRnU :: The sudo command and visudo :: Learn Linux TV :: 2:44-22:32
From the basics to single commands in the sudoers file.
- What does `%sudo` mean in the file?
- Why must you use visudo?
@watch 2hV93Xg-4eA :: sudo for beginners :: Veronica Explains :: extra
A second view on the same topic.
- What's the difference between su and sudo?

@read
## What root is
For the kernel, root is user number 0, and permission checks mostly don't apply. root can read every file, stop every process, load code into the kernel and wipe the disk.

That's why you don't work as root all day:

- A typo costs you a file as a normal user, and the server as root.
- A program you start has all your rights. Do you trust everything you run that much?
- If three people share the root account, nobody can say who did what.

The idea behind this is called **least privilege**: every person and every program gets what it needs, and nothing more. You'll meet it in every security discussion of your career.

## su, sudo, sudo -i
| Command | Gives you |
| --- | --- |
| `su -` | a root shell, with **root's** password |
| `sudo cmd` | one command as root, with **your** password, written down |
| `sudo -i` | a root shell through sudo |
| `sudo -u ada cmd` | one command as ada |

On most cloud servers root has no password at all, and `sudo` is the only way.

## The sudoers file
`who  where=(as whom)  what`

```
%ops      ALL=(ALL:ALL)      ALL
deploy    ALL=(root)         NOPASSWD: /usr/bin/systemctl restart shop
```

`%` means a group. Put your own rules in `/etc/sudoers.d/`, one file for each purpose, with mode 440. Names with a dot in them are ignored, so `maria.conf` does nothing!

## Rules that give away everything
It's easy to give more than you meant:

- `/usr/bin/vim`: vim can open a shell. That's full root.
- `/usr/bin/less`, `find`, `awk`, `tar`: they can all start other programs.
- `/usr/bin/systemctl restart *`: the star matches anything, also extra options.
- `/home/deploy/run.sh`: if the user can **write** to that script, they can put anything in it.

Before you allow a program, ask: can it open a shell, write a file, or be changed by that user? The usual ones to refuse: `find` (with `-exec`), `less`, `more` and `man` (type `!sh` inside), `vim` and `nano` (they can start commands and write any file), `awk`, `python3`, `perl`, `tar`, `env`, and of course every shell. `cp`, `tee` and `chmod` don't start a shell, but they can change `/etc/sudoers`, which is just as good.

## Smaller pieces of root
Since 1999 root's power is also divided into about 40 **capabilities**. A web server only needs `CAP_NET_BIND_SERVICE` to use port 80, so it can have that one, and run as a normal user for everything else. `getcap /usr/bin/ping` shows an example. Containers use the same idea: root in a container has only some of them. That's why you can't mount disks on this campus server, even with sudo.

@lab
@setup mk $W/sudo; id tom >/dev/null 2>&1 || useradd -m -s /bin/bash tom
@task One right for tom
Allow `tom` to run exactly `/usr/bin/systemctl reload ssh` as root, without a password, and nothing else. Use the file `/etc/sudoers.d/tom`.
@hint Write it to /tmp first, check it with visudo -cf, then install it with mode 440.
@check
visudo -c >/dev/null 2>&1 || no "sudoers has a mistake now. Check with: sudo visudo -c"
f /etc/sudoers.d/tom
l="$(sudo -l -U tom | sed -n '/may run/,$p' | tail -n +2 | sed 's/^ *//')"
[ "$l" = "(root) NOPASSWD: /usr/bin/systemctl reload ssh" ] || no "tom may run: $l"
@solve echo 'tom ALL=(root) NOPASSWD: /usr/bin/systemctl reload ssh' > /tmp/tomrule; sudo visudo -cf /tmp/tomrule >/dev/null && sudo install -m 440 /tmp/tomrule /etc/sudoers.d/tom
@task Close a dangerous rule
In `/etc/sudoers.d` there's a rule for the group `support` that looks harmless, but really gives full root. Find out which file it is, and remove that file.
@setup
groupadd -f support
[ -e $W/sudo/.ready ] || { echo '%support ALL=(root) NOPASSWD: /usr/bin/systemctl status cron' > /etc/sudoers.d/support-status; echo '%support ALL=(root) NOPASSWD: /usr/bin/find /var/log -name *' > /etc/sudoers.d/support-logs; chmod 440 /etc/sudoers.d/support-*; touch $W/sudo/.ready; }
@hint List the files with sudo ls /etc/sudoers.d, and read each with sudo cat. Which rule allows a program that can start other programs?
@hint find has -exec, and the star at the end lets people add anything.
@check
[ ! -e /etc/sudoers.d/support-logs ] || no "The dangerous rule is still there."
[ -e /etc/sudoers.d/support-status ] || no "That one was fine. Press Set up again... or write it back."
visudo -c >/dev/null 2>&1 || no "sudoers has a mistake now."
@solve sudo rm /etc/sudoers.d/support-logs

@quiz
@q Why not share one root password with the whole team?
* Nobody can tell who did what, and you must change it when anyone leaves
- Passwords wear out
- root can only log in once
- sudo is faster
= With sudo, everybody uses their own account, and each use is recorded.

@q A rule lets a user run `sudo less /var/log/syslog`. Why is that full root?
* less can start a shell with !, and that shell is root
- The log has passwords in it
- less can edit files
- It isn't
= Many programs can start others. Ask what a program can start and write before you allow it.

@q You put a rule in /etc/sudoers.d/deploy.conf and it does nothing. Why?
* Files with a dot in their name are skipped
- It needs a restart
- It must be in capitals
- sudoers.d is only for groups
= Name it deploy.

@q Type the command that runs `id` as the user www-data.
~ sudo (-u ?|--user[= ])www-data( --)? id
! sudo -u www-data id
= A quick way to test what a service may see: sudo -u www-data cat /some/file.

@q A web server only needs root to open port 80. What's the modern answer?
* Give it only the capability CAP_NET_BIND_SERVICE
- Run it as root
- Set 777 on port 80
- Give it a sudo rule for everything
= Capabilities divide root's power into small pieces.

@remember
- Work as yourself. Borrow root for one command.
- Check rules with `visudo -c`. Files go in `/etc/sudoers.d/`, without a dot.
- A program that can start others gives away everything.

@lesson special :: Special bits and ACLs :: 45
@goals
- Explain setuid, setgid and sticky, and find them on a system
- Give one extra person access with an ACL
- Work through "Permission denied" step by step
@big Three extra bits and a list of exceptions cover the cases that owner, group and others can't.
@like A house with three kinds of keys, plus a guest list by the door for special cases.
@words
setuid :: a program that runs with the rights of its **owner**, whoever starts it
sticky bit :: in this folder, you may only remove your own files
ACL :: access control list: extra permissions for named people and groups
default ACL :: the ACL that new files in a folder get

@step A program that borrows root
You can change your password, although only root may write to `/etc/shadow`. How?
@run ls -l /usr/bin/passwd /etc/shadow; ls -ld /tmp
rws :: an s in place of the owner's x: setuid
rwt :: a t at the end: the sticky bit
@see
`passwd` belongs to root and has the `s`, so it runs as root, for you. `/tmp` ends in `t`: everyone may write there, but nobody can remove the files of others.

@step Find them all
Each setuid program is a door to root. You should know which ones you have.
@run sudo find / -xdev -perm -4000 -type f 2>/dev/null
-perm -4000 :: the setuid bit is on
-xdev :: stay on this filesystem
@see
A short list, such as `su`, `sudo`, `passwd` and `mount`. If something unknown shows up here on a real server, that's an alarm.
@ask Why is a setuid copy of bash so dangerous?
* Everyone who starts it gets a root shell
- It uses a lot of memory
- It can't be removed
= It's a classic way for attackers to keep the door open. (bash drops the rights unless you add -p, but the attacker knows that.)

@step One extra person
maria should read this one file. She isn't the owner or in the group, and others must not read it.
@run id maria >/dev/null 2>&1 || sudo useradd -m maria; sudo mkdir -p /srv/acl && echo numbers | sudo tee /srv/acl/budget >/dev/null; sudo chmod 640 /srv/acl/budget && sudo setfacl -m u:maria:r /srv/acl/budget && ls -l /srv/acl/budget && getfacl -p /srv/acl/budget && sudo -u maria cat /srv/acl/budget
setfacl -m u:maria:r :: modify the ACL: user maria may read
getfacl :: show all permissions, also the extra ones
@see
A `+` at the end of the mode says "there's more". The list shows `user:maria:r--`. And she can read it.

@step A folder everyone may write to
The sticky bit is a `1` in front of the mode. Everyone may add files, but only remove their own.
@run mkdir -p ~/work/special/box && cd ~/work/special && chmod 777 box && ls -ld box && chmod 1777 box && ls -ld box
1777 :: 777, with a 1 in front for the sticky bit
@see
`drwxrwxrwx`, then `drwxrwxrwt`, with a `t` at the end, like `/tmp`.

@step Take a setuid bit away
Make a harmless program with the bit, and remove it again.
@run cd ~/work/special && cp /usr/bin/true mine && chmod u+s mine && ls -l mine && chmod u-s mine && ls -l mine; dpkg -S ~/work/special/mine
u+s and u-s :: switch the setuid bit on and off
dpkg -S FILE :: which package is this file from?
@flags fails
@see
An `s` in the first line, an `x` in the second. Then *no path found*: your program isn't from any package. For a setuid program, that's suspicious.

@step One person, a whole folder
Let maria read a folder with everything in it, and also what's added later.
@run mkdir -p ~/work/special/shared && cd ~/work/special && echo 1 > shared/one && setfacl -R -m u:maria:rX shared && setfacl -d -m u:maria:rX shared && echo 2 > shared/two && getfacl shared shared/two
-R :: this folder and everything below it
rX :: read, and a capital X: pass through folders, but don't make files executable
-d :: the default, for everything that's made here later
@see
For the folder: `user:maria:r-x`, and the same again as `default:user:maria:r-x`. The file `two`, made afterwards, has a line for maria as well.

@watch uF1V8dNr06w :: SUID, SGID and the sticky bit :: Deep Developer
What each one is for, and how they're abused.
- Why does Linux ignore setuid on scripts?
@watch aIIgtFmWfzo :: Access control lists: getfacl and setfacl :: DexTutor
A plain walk through both commands.
- What does the + in the listing tell you?
@watch DF1-XRUo6OE :: SUID and SGID, a short discussion :: Jason Wertz :: extra
A quieter second explanation, with finding them at the end.
- What does a capital S mean?

@read
## The fourth digit
| Number | Name | On a file | On a folder |
| --- | --- | --- | --- |
| 4 | setuid | runs as the file's owner | nothing |
| 2 | setgid | runs with the file's group | new files get the folder's group |
| 1 | sticky | nothing today | only owners may remove their files |

`chmod 4755` sets setuid, `2775` setgid, `1777` sticky. In the listing they take the place of an `x`. A capital `S` or `T` means that the bit is set but the `x` below it isn't. That's nearly always a mistake.

## Why setuid is feared
A setuid program is started by a stranger and runs as root. Every mistake in it can be used by that stranger. So there should be few of them, small and well checked. Linux ignores the bit on **scripts** altogether, because they're too easy to trick. Many systems are now replacing setuid with capabilities.

Disks for users' files are often mounted with `nosuid`, so nobody can bring their own.

## ACLs
Owner, group and others are enough for most things. When they aren't, use an ACL:

| Command | Does |
| --- | --- |
| `getfacl f` | show |
| `setfacl -m u:maria:rw f` | give maria read and write |
| `setfacl -m g:ops:rx d` | give a group read and pass |
| `setfacl -d -m g:web:rwX d` | **default**: for new files in this folder |
| `setfacl -x u:maria f` | take it away again |
| `setfacl -b f` | remove all of it |

There's also a **mask**, the most that any named person or group can get. `chmod g=r` changes the mask, so it can silently cut off someone who has `rw` in the list. `getfacl` marks it with `#effective:`.

Don't use ACLs for everything. They're easy to overlook. If five people need access, make a group.

## "Permission denied", step by step
1. **Which user** is it really? `ps -o user= -p PID` for a service.
2. **Which file?** The log or `strace` (module 8) gives the full path.
3. **The whole path:** `namei -l /full/path`.
4. **ACLs?** A `+` in the listing. `getfacl`.
5. **The mount:** `findmnt -T file` shows `ro`, `noexec` or `nosuid`.
6. **Special flags:** `lsattr file`. An `i` means immutable: even root can't change it, until `chattr -i`.
7. **AppArmor or SELinux:** look in the journal for *DENIED*.

Try it as that user: `sudo -u www-data cat /full/path`. Change one thing at a time. And if you tried `777` to test, take it back.

@lab
@setup
mk $W/special; for u in maria tom; do id $u >/dev/null 2>&1 || useradd -m -s /bin/bash $u; done
[ -e $W/special/.ready ] || { mkdir -p /srv/dropbox /srv/finance; chmod 777 /srv/dropbox; echo 100 > /srv/finance/2026.txt; chown -R root:root /srv/finance; chmod 750 /srv/finance; chmod 640 /srv/finance/2026.txt; cp /usr/bin/id /usr/local/bin/sysinfo-helper; chmod 4755 /usr/local/bin/sysinfo-helper; touch $W/special/.ready; }
@task A fair drop box
Everyone may put files in `/srv/dropbox`, but people keep removing each other's files. Change the folder's mode, so that everyone can still write but only remove their own files.
@hint It works like /tmp, and like the box in Start. You need sudo here.
@check [ "$(stat -c %a /srv/dropbox)" = 1777 ] || no "The mode is $(stat -c %a /srv/dropbox)."
@solve sudo chmod 1777 /srv/dropbox
@task The strange program
One setuid program on this server doesn't belong to any package. Find it, save its full path in `~/work/special/strange.txt`, and take away its setuid bit (don't delete it).
@hint List all setuid files as in Start (sudo find / -xdev -perm -4000 -type f). One of them is in a folder that packages don't use. Check it with dpkg -S.
@check
is $W/special/strange.txt /usr/local/bin/sysinfo-helper; [ -e /usr/local/bin/sysinfo-helper ] || no "Don't delete it. We want to examine it."
[ ! -u /usr/local/bin/sysinfo-helper ] || no "It still has the setuid bit."
@solve echo /usr/local/bin/sysinfo-helper > ~/work/special/strange.txt; sudo chmod u-s /usr/local/bin/sysinfo-helper
@task Only maria
Let `maria` read everything in `/srv/finance`, with ACLs, also files that are made there later. tom and others still get nothing. Owner, group and the normal modes stay as they are.
@hint She needs r and x on the folder, r on the files, and a default for new files.
@hint setfacl -R -m u:maria:rX /srv/finance, and the same with -d.
@check
su maria -c 'cat /srv/finance/2026.txt' >/dev/null 2>&1 || no "maria can't read 2026.txt."
su tom -c 'cat /srv/finance/2026.txt' >/dev/null 2>&1 && no "tom can read it too."
( umask 027; echo 1 > /srv/finance/.new ); su maria -c 'cat /srv/finance/.new' >/dev/null 2>&1; r=$?; rm -f /srv/finance/.new; [ $r = 0 ] || no "maria can't read files that are made later."
su maria -c 'touch /srv/finance/x' 2>/dev/null && { rm -f /srv/finance/x; no "maria can also write. That's more than she needs."; }
[ "$(stat -c %U:%G /srv/finance)" = root:root ] || no "The owner or group changed."
@solve sudo setfacl -R -m u:maria:rX /srv/finance; sudo setfacl -R -d -m u:maria:rX /srv/finance

@quiz
@q What does the t in drwxrwxrwt mean?
* Everyone may write here, but only remove their own files
- The folder is temporary
- Files here are deleted at night
- Only root may write
= That's the sticky bit, as on /tmp.

@q `ls -l` shows -rw-r-----+ on a file. What does the + tell you?
* There are extra permissions in an ACL
- The file is larger than shown
- It's a link
- It has the setuid bit
= getfacl shows them.

@q Even with sudo you can't change a file: "Operation not permitted". ls shows nothing special. What do you check?
* lsattr, for the immutable flag
- The file's size
- Your PATH
- The umask
= chattr -i takes the flag away. Find out who set it, and why, first.

@q Type a find command that lists all setuid files on the system.
~ (sudo )?find / (.*)?-perm [-/](4000|u=?\+?s)( .*)?
! sudo find / -perm -4000
= Compare the list from time to time. New ones need an explanation.

@q Eight people need access to a folder. What's cleanest?
* A group with those eight people
- Eight ACL entries
- chmod 777
- One shared account
= ACLs are for exceptions. Groups are for teams.

@remember
- 4 setuid, 2 setgid, 1 sticky.
- `+` in the listing means an ACL. `getfacl` shows it.
- "Permission denied": which user, which file, the whole path, ACL, mount, flags.

@solo The shop's folders
A shop runs as the user `shoprun`. Set up `/srv/shop` so that: `app` belongs to root, and shoprun can read it but not change it; `uploads` can be written by shoprun; the group `shopteam` can add and change files in `app`, and new files there get that group by themselves; everyone else gets nothing anywhere under `/srv/shop`.
@setup
id shoprun >/dev/null 2>&1 || useradd -r -s /usr/sbin/nologin shoprun; groupadd -f shopteam; id lena >/dev/null 2>&1 || useradd -m -s /bin/bash -G shopteam lena; id guest1 >/dev/null 2>&1 || useradd -m guest1
rm -rf /srv/shop; mkdir -p /srv/shop/app /srv/shop/uploads; echo code > /srv/shop/app/main.py; chmod -R 777 /srv/shop
@check
r(){ su -s /bin/bash "$1" -c "$2" >/dev/null 2>&1; }
[ "$(stat -c %U /srv/shop/app)" = root ] || no "app should belong to root."
r shoprun 'cat /srv/shop/app/main.py' || no "shoprun can't read app/main.py."
r shoprun 'touch /srv/shop/app/.x' && { rm -f /srv/shop/app/.x; no "shoprun can write to app."; }
r shoprun 'echo x >> /srv/shop/app/main.py' && no "shoprun can change main.py."
r shoprun 'touch /srv/shop/uploads/.x' || no "shoprun can't write to uploads."
r lena 'touch /srv/shop/app/.l' || no "lena (shopteam) can't add files to app."
g=$(stat -c %G /srv/shop/app/.l); rm -f /srv/shop/app/.l /srv/shop/uploads/.x; [ "$g" = shopteam ] || no "New files in app get the group $g."
r lena 'test -w /srv/shop/app/main.py' || no "lena can't change main.py."
r guest1 'ls /srv/shop/app' && no "A stranger can look into app."
r guest1 'ls /srv/shop/uploads' && no "A stranger can look into uploads."; true
@solve
sudo chown -R root:shopteam /srv/shop; sudo chmod 2770 /srv/shop /srv/shop/app; sudo chmod 660 /srv/shop/app/main.py
sudo setfacl -m u:shoprun:x /srv/shop; sudo setfacl -R -m u:shoprun:rX /srv/shop/app; sudo setfacl -d -m u:shoprun:rX /srv/shop/app
sudo chown shoprun: /srv/shop/uploads; sudo chmod 700 /srv/shop/uploads

@exam
@q A file is -rwxr-x--- root:web. The user ada is in the group web. What can ada do?
* Read it and run it
- Only run it
- Read, change and run it
- Nothing
= The group's switches are r-x.

@q Type the chmod command, with numbers, that gives owner read and write, group read, and others nothing, for app.conf.
~ (sudo )?chmod 0?640 (\./)?app\.conf
! chmod 640 app.conf
= 6 is 4+2, 4 is read, 0 is nothing.

@q A folder is drwx--x--x. What can a stranger do there?
* Open files inside, if they know the exact names and the files allow it
- List the names
- Make new files
- Nothing at all
= x lets you pass through. Without r you can't see the list.

@q Which sudoers rule is the safest for restarting one service?
* deploy ALL=(root) NOPASSWD: /usr/bin/systemctl restart shop
- deploy ALL=(ALL) ALL
- deploy ALL=(root) NOPASSWD: /usr/bin/systemctl *
- deploy ALL=(root) NOPASSWD: /home/deploy/restart.sh
= One exact command. The last one is a script that deploy may be able to change.

@q New files in a team folder get each person's own group. What did the admin forget?
* The setgid bit on the folder
- The sticky bit
- setuid on the files
- umask 077
= chmod g+s folder.

@q In /etc/shadow, a user's password field starts with `!`. What does it mean?
* The password is locked
- The user is an admin
- The password is wrong
- The account was deleted
= SSH keys may still work, though.
