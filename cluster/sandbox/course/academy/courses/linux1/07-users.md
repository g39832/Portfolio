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
Many people and programs use the same server. They shouldn't be able to read each other's private files, or break each other's work. So Linux has to know, for every file and every running program: **whose is it?**

That's what **users** are for. You are one.
@run whoami
whoami :: only your name
@see
`student`.
@then Your number
The names are only for people. Inside, Linux works with numbers. Each user has a number, the **UID** (user ID), and each group has one too, the **GID** (group ID).
@run id
id :: show your numbers and names
@see
`uid=1000(student)` is you: the number, and the name in brackets. `gid=` is your main group, which has the same name as you. `groups=` lists all the groups you're in.

@then Your groups
Users can be put into **groups**, such as "everybody who works on the website". Then you can allow something to the whole group at once.
@run groups
groups :: only the names of your groups
@see
The names of your groups, without the numbers.

One of them is `sudo`. On this server, whoever is in that group may use `sudo`. That's the only reason why it works for you.

@step The list of users
Where does Linux keep its users? In a plain text file, as so often: `/etc/passwd`. There's one line for each user, with seven parts and a colon between them. You took columns out of it in module 4. Now you'll learn what they are.

You'll look at three lines, one for each **kind** of user. `root` is the administrator, and may do everything. `www-data` isn't a person: it's the user under which a web server runs. And `student` is you.
@run grep -e '^root' -e '^student' -e '^www-data' /etc/passwd
grep -e '^root' -e '^student' -e '^www-data' :: the lines that start with one of these three names
/etc/passwd :: the list of all users
@see
Take your own line apart, from left to right: `student:x:1000:1000::/home/student:/bin/bash`

1. `student`: the name
2. `x`: the password isn't here. It's kept in another file, which only root may read
3. `1000`: the user's number
4. `1000`: the number of the main group
5. a comment, such as the full name. Here it's empty
6. `/home/student`: the home folder
7. `/bin/bash`: the program that starts when you log in, so your shell

For `www-data`, number 7 is `/usr/sbin/nologin`. That's a program that only says "no". So nobody can log in as the web server.
@ask Why would a web server have a user of its own?
* If someone breaks into it, they can only touch what that user can touch
- So it can log in at night
- Because every program needs a home folder
= This is the main safety net of a Linux server. A broken web server shouldn't mean a broken system.

@step Make a user and a group
Somebody new joins your team, and needs an account on the server. Let's call the person maria. You also want a group for everybody who works on the website, called `web`.

Only root may do this, so each command needs `sudo`. First the group.
@run sudo groupadd -f web
sudo groupadd -f web :: make the group web. With -f it doesn't complain if it's there already
@see
Nothing, so it worked.
@then Is there a maria already?
Before you make something, check whether it's there.
@run id maria
id maria :: show the user maria
@flags fails
@see
`no such user`. Good, the name is free. (If you do see numbers, maria is there already. Then the next command will say so, and that's fine.)
@then Make the user
By itself, `useradd` does very little. It doesn't even make a home folder. So you need two options.
@run sudo useradd -m -s /bin/bash maria
sudo useradd maria :: make the user maria
-m :: also make a home folder (/home/maria)
-s /bin/bash :: this is the shell they get
@flags fails
@see
Nothing, so it worked.
@then Put maria into the group
`usermod` changes an account that exists (*user modify*). `-aG` **a**dds the person to a **g**roup.
@run sudo usermod -aG web maria
usermod :: change a user
-aG web :: add this group to the ones they have
maria :: for this user
@see
Nothing again.

You can also do it in one go when you make the user, with `-G web`. For several groups, write commas without spaces: `-G web,adm`.
@then Look at the result
Ask for maria's numbers and groups.
@run id maria
id maria :: look at the result
@see
`uid=1001(maria)`, or a number close to it. People start at 1000, and each new one gets the next number. At the end there's `web`.

The account has no password yet, so nobody can log in with one. An administrator would set it with `sudo passwd maria`.

@step Change, and lock
People change teams. Here maria also gets into the group `adm`, whose members may read the system's logs.

Look closely at the options `-aG`. `-G` sets the list of extra groups, and the `a` means **add**. If you forget the `a`, the new list **replaces** the old one, and the person is thrown out of all the other groups. People have locked themselves out of `sudo` that way.

@run sudo usermod -aG adm maria
sudo usermod -aG adm maria :: add maria to the group adm, and keep the other groups
@see
Nothing, so it worked.
@then Check it
Are both groups there?
@run id maria
id maria :: check it
@see
`adm` and `web` are both in the list.
@then Lock the account
Sometimes an account has to be closed for a while. `passwd -l` **l**ocks the password, so that it no longer works.
@run sudo passwd -l maria
sudo passwd -l maria :: lock the password
@see
A line that says the password was changed. That's the lock.
@then Is it locked?
Ask for the state of the password.
@run sudo passwd -S maria
sudo passwd -S maria :: show the state of the password (status)
@see
The second word is `L`, for locked. (A `P` would mean that there's a password that works.)

To open it again, there's `sudo passwd -u maria`, for unlock. That only works if a password was set before.

@step A user for a program
Programs that run all the time, such as a web server or a database, should get a user of their own too. You saw why: if somebody breaks into the program, they only get what this one user has.

Such a user is called a **system user**. It's different from a person in three ways. It has a number below 1000. It needs no home folder. And nobody should ever log in with it, so instead of a shell it gets `nologin`.

@run id robot || sudo useradd -r -s /usr/sbin/nologin robot
id robot || :: if there's no robot yet, then:
sudo useradd -r :: make a system user, with a number below 1000
-s /usr/sbin/nologin :: in place of a shell, a program that only says no
@see
`no such user` from `id`, and nothing from `useradd`. So it was made just now. (The second time you run this, you see robot's numbers.)
@then Look at the numbers
What kind of user is it?
@run id robot
id robot :: look at the numbers
@see
A number below 1000, so a system user.
@then Look at its line
The list of users is the file `/etc/passwd`.
@run grep ^robot /etc/passwd
grep ^robot /etc/passwd :: look at its line in the list of users
@see
The line ends with `/usr/sbin/nologin`.

It does name a folder, `/home/robot`, but that was never made. You can check with `ls /home`.

@step Someone leaves
When somebody leaves the company, their account has to be closed on the same day. Locking the password isn't enough. There are other ways to log in, for example with a **key**, a file that takes the place of a password. (That's in module 12.)

So you also make the account **expire**: you give it a last day, and that day is in the past. Then no way of logging in works any more. Linux counts the days from 1 January 1970. So day 1 is long ago.

Why not simply delete the account? Because its files may still be needed, and then they'd belong to nobody.
@run sudo usermod -L -e 1 robot; sudo chage -l robot | head -4
sudo usermod robot :: change the account robot
-L :: lock the password, the same as passwd -l
-e 1 :: the account ends on day 1 (expire)
sudo chage -l robot :: list the dates of this account
| head -4 :: only the first four lines
@see
In the last line: `Account expires : Jan 02, 1970`. Nobody can use this account any more, but it's still there, and so are its files.

In the lab you'll do all three: a new colleague, a user for a program, and someone who leaves.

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

Linux doesn't even store your password. It stores a **hash**. That's a code that's worked out from the password, like the checksums from module 3. You can go from the password to the code, but not back. When you log in, it works out the code again, and compares the two. So even somebody who steals the file doesn't have your password.

When a password is locked, a `!` is put in front of that code. Then nothing fits any more.

## Kinds of accounts
- **root**, number 0. The name isn't special. The number is.
- **System users,** 1 to 999, for programs.
- **People,** from 1000.

For a file, Linux only remembers the **number** of its owner. The name is looked up in `/etc/passwd` when you list it. That has a strange effect. If you copy files to another server, the numbers travel with them, but not the names. Number 1001 may be maria here, and tom there. And if there's no user with that number, `ls -l` just shows the number.

## Locking isn't enough
`passwd -l` only blocks the password. If maria has an SSH key, she can still get in. To really close an account when someone leaves:

1. `sudo usermod -L -e 1 maria` locks the password and makes the account expired. That blocks keys too.
2. `sudo pkill -u maria` ends what's still running. Look first with `ps -u maria`.
3. Look for scheduled jobs and keys.
4. Keep the home folder for a while. Then `sudo userdel -r maria`.

Don't remove an account in a hurry. Its files stay behind with a number and no name, and the next new user may get that number, and the files with it.

## You must log in again
Your groups are read when you log in. If somebody puts you into a new group, nothing changes in the terminals that are open. Log out, and in again. This costs every beginner an hour, once: "I added the group, and it still says Permission denied!"

> Some groups are as strong as root. `sudo` is one of them, and so is `docker`, which you'll meet later. Think before you put someone in there.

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
You've seen `ls -l` many times, and at the start of each line there are ten characters such as `-rw-r--r--`. Now you'll learn to read them. They say who may do what with this file.

The first character is the kind: `-` is a file, `d` a folder, and `l` a link. Then come **nine switches**, in three groups of three:

- the first three are for the **owner** of the file
- the next three are for the **group** it belongs to
- the last three are for everybody else, the **others**

In each group the order is always the same: `r` for **r**ead, `w` for **w**rite (change), and `x` for e**x**ecute (run it as a program). A dash means: that one is off.
@run ls -l /etc/hostname /etc/shadow; stat -c '%a %A %n' /etc/hostname
ls -l /etc/hostname /etc/shadow :: two files, with their switches
stat -c '%a %A %n' /etc/hostname :: the same switches as a number, then as letters, and the name
@see
`/etc/hostname` has `-rw-r--r--`. The owner may read and write, the group may read, and others may read.

`/etc/shadow` holds the passwords in scrambled form: `-rw-r-----`. Others get three dashes, so nothing at all. That's why `cat /etc/shadow` tells you *Permission denied*.

After the switches and the number of names come the owner and the group. For `shadow` that's `root` and `shadow`.

The last line says `644`. That's another way to write the same switches. You'll learn it in a moment.

@step Change them with letters
First a folder and a file to practise on.
@run mkdir -p ~/work/perm && cd ~/work/perm
mkdir -p ~/work/perm && cd ~/work/perm :: make a folder for this lesson, and go there
@see
Your prompt ends in `~/work/perm$`.
@then A file
Any file will do.
@run echo data > f
echo data > f :: make a file called f
@see
Nothing. The file is made.
@then Look at its switches
You learned to read these in the last step.
@run ls -l f
ls -l f :: look at the switches
@see
`-rw-r--r--`, or something close to it.
@then Switch something off
`chmod` changes the switches (*change mode*. **Mode** is the name for all nine together). You say three things in one short word:

- **who:** `u` is the owner (*user*), `g` the group, `o` the others, and `a` all of them
- **what to do:** `+` switches on, `-` switches off, and `=` sets exactly this
- **which:** `r`, `w` or `x`

@run chmod go= f
chmod :: change the switches
go= :: for the group and the others, set: nothing
f :: of this file
@see
Nothing. Look again to see it.
@then Check
What's different?
@run ls -l f
ls -l f :: the switches now
@see
`-rw-------`. The last six are off. Only the owner can use the file.
@then Switch one on
Now let the group read it: `g+r`.
@run chmod g+r f
chmod g+r f :: then also let the group read
@see
Nothing. Look again with `ls -l f`: it's now `-rw-r-----`. Find the one character that changed. It's the fifth, the `r` of the group.
@then Two in one
With a comma you can say several things at once.
@run chmod u=rw,go= f
chmod u=rw,go= f :: the owner may read and write. Group and others get nothing
@see
Nothing. It's back to `-rw-------`.

You've used `chmod +x` for scripts. Without a letter in front it means "for everybody".

@step Change them with numbers
Most people write the switches as a number, such as `chmod 750`. It's quicker once you know how it works, and it sets all nine at once.

Each switch is worth something: **read is 4, write is 2, run is 1**. For each of the three groups, add up what's switched on:

- `rwx` is 4+2+1 = **7**
- `rw-` is 4+2 = **6**
- `r-x` is 4+1 = **5**
- `r--` is **4**
- `---` is **0**

So you get three digits: owner, group, others. `750` means: the owner may do everything, the group may read and run, and the others get nothing.

@run cd ~/work/perm && chmod 750 f
cd ~/work/perm :: go to your practice folder
chmod 750 f :: owner 7 (rwx), group 5 (r-x), others 0 (---)
@see
Nothing, so it worked.
@then Check your sums
Before you look: what should the nine letters be for 7, 5 and 0?
@run ls -l f
ls -l f :: check it
@see
`-rwxr-x---`.
@then The usual one for a file
Most ordinary files have `644`. Work it out first: 6, 4 and 4.
@run chmod 644 f
chmod 644 f :: owner 6 (rw-), group 4 (r--), others 4 (r--)
@see
Nothing. Look with `ls -l f`, and you see `-rw-r--r--`.

Why 4, 2 and 1? Because every sum is different. A 5 can only be 4+1. So from the number you can always tell which switches are on.
@ask Which number is rw-r-----?
* 640
- 620
- 750
= 4+2 is 6, 4 is 4, and nothing is 0.

@step Folders are different
A folder has the same nine switches, but they mean something else. Think of a folder as a room with a list of its contents at the door:

- `r` means: you may read the **list**
- `w` means: you may change the list, so add, rename and remove things
- `x` means: you may **go in**, and reach what's inside

Make a folder to try it with.
@run cd ~/work/perm && mkdir -p room
cd ~/work/perm :: go to your practice folder
mkdir -p room :: the folder
@see
Nothing, so it worked.
@then A note in it
Put a file in the room.
@run echo hi > room/note
echo hi > room/note :: a small file in the folder room
@see
Nothing again.
@then Take the x away
You can't "run" a folder, so the `x` has this other job: going in. Switch it off.
@run chmod 600 room
chmod 600 room :: 6 is rw-. So you may read the list, but not go in
@see
Nothing. But the door is closed now.
@then Read the note
The note is your own file. Can you still read it?
@run cat room/note
cat room/note :: try to read the note
@flags fails
@see
`Permission denied`. Without `x` on the folder, you can't get at anything in there, even if the file itself allows it.
@then Open the door again
Switch the `x` on.
@run chmod 700 room
chmod 700 room :: switch the x on again, and then try once more
@see
Nothing. The door is open.
@then Try once more
The same command as before.
@run cat room/note
cat room/note :: read the note
@see
`hi`.

So remember for folders: **without x, nothing in it can be reached.** That's why normal folders are `755`, and not `644`.

@step Every folder on the way
Here's a question that comes up at work all the time. "The file is `644`, everybody may read it. Why do I get *Permission denied*?"

The answer is usually not the file. To reach `/home/student/work/perm/room/note`, you have to go through `/`, then `home`, then `student`, and so on. You need the `x` on **every single one** of them. If only one of them is closed to you, you can't get through.

You could check each folder with `ls -ld`. `namei -l` does it for you, and shows the whole way at once.
@run namei -l ~/work/perm/room/note
namei -l :: show each part of this path, with its switches, its owner and its group
~/work/perm/room/note :: the file you want to reach
@see
One line for each part of the path, from `/` at the top down to `note`.

Read the last three switches of each line, the ones for others. Nearly all of them have an `x` there. But `room` is `drwx------`. So for anybody else, the way ends there.

To let others pass **through**, and nothing more, you'd use `chmod o+x room`. In the lab, somebody can't read a file, and you have to find the one folder that's in the way.

@step Folders and files, each their own
A website is a whole tree of folders and files. Folders need the `x`, and normal files shouldn't have it. So you can't use the same number for everything. Make a small tree to try it with.
@run cd ~/work/perm && mkdir -p tree/sub
cd ~/work/perm :: go to your practice folder
mkdir -p tree/sub :: a folder, and a folder in it
@see
Nothing, so it worked.
@then Two files in it
One in each folder.
@run touch tree/a tree/sub/b
touch tree/a tree/sub/b :: two empty files
@see
Nothing again.
@then First all the folders
There's an option for a whole tree, `chmod -R`. But it sets the same number on folders **and** files. It's better to let `find` pick them out. You know `-exec ... {} +` from module 5: run this command on everything that was found.
@run find tree -type d -exec chmod 750 {} +
find tree -type d -exec chmod 750 {} + :: all folders get 750
@see
Nothing, so it worked.
@then Then all the files
The same line, with `f` for files, and another number.
@run find tree -type f -exec chmod 640 {} +
find tree -type f -exec chmod 640 {} + :: all files get 640
@see
Nothing again.
@then Look at the whole tree
Did each kind get its own number?
@run ls -lR tree
ls -lR tree :: list the folder, and everything below it (recursive)
@see
`sub` is a folder and has `drwxr-x---`. The files `a` and `b` have `-rw-r-----`, without an `x`.

Many people are in a hurry and write `chmod -R 777`, so that "everything works". It means that anybody on the server may change everything. In the lab you'll clean up after somebody who did that.

@watch 4e669hSjaX8 :: File and directory permissions :: Learn Linux TV :: 0:00-30:38
Letters, numbers and folders, one after the other.
- What does x mean on a folder?
@watch Z56Jmr9Z34Q :: The Missing Semester, lecture 1 (2020): permissions :: MIT :: 19:48-22:14
Two minutes that explain why the execute bit on a folder matters.
- To read a file, what do you need on all the folders above it?

@read
## How the kernel decides
When you open a file, the kernel checks the switches. It asks these questions, in this order, and **stops at the first yes**:

1. Are you root? Then nearly everything is allowed.
2. Are you the owner? Then the **owner's** switches count, and nothing else.
3. Are you in the group? Then the group's switches count.
4. Otherwise, the switches for others.

Look at number 2 again: if you're the owner, **only** the owner's switches count. Suppose a file has the mode `070`. The group may do everything, and the owner nothing. Then the owner can't read it, even as a member of that group. It's a strange case, but it shows how the rule works.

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

## When everything looks right, and it still says no
Some systems have a second guard on top of the switches. On Ubuntu and Debian it's called **AppArmor**, and on Red Hat it's **SELinux**. It has rules for each program: "the web server may only read these folders". Even root's programs must obey it. So if the switches look perfect and access is still denied, ask whether one of these is running. For now it's enough to know that they exist.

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

@q `./deploy.sh` says "Permission denied", and `ls -l` shows `-rw-r--r--`. What's missing?
* x, the right to run it
- w, the right to change it
- r, the right to read it
- A different name
= A script needs x before you can start it by its name. `chmod +x deploy.sh` adds it.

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
Every file has an owner and a group. When you make a file, it belongs to you. But sometimes it should belong to somebody else. For example, you copy a picture to a website, and the web server, which runs as `www-data`, should be allowed to change it.

First a folder for this lesson.
@run mkdir -p ~/work/own && cd ~/work/own
mkdir -p ~/work/own && cd ~/work/own :: make a folder for this lesson, and go there
@see
Your prompt ends in `~/work/own$`.
@then Make a file
Whose is it? Yours, of course.
@run touch a
touch a :: make an empty file. It belongs to you
@see
Nothing. The file is made.
@then Is the group there?
You'll give it to the group `web`. Make sure that there is one.
@run sudo groupadd -f web
sudo groupadd -f web :: make sure that there's a group called web
@see
Nothing, so it's there.
@then Give it away
`chown` changes the owner (*change owner*). You write the new owner, a colon, and the new group.

Only root may do that, so you need `sudo`. Why can't you give your own file away? Because then you could make a bad file and say that it was somebody else's.

@run sudo chown www-data:web a
sudo chown www-data:web a :: now it belongs to the user www-data and the group web
@see
Nothing, so it worked.
@then Whose is it now?
Look at the middle of the line.
@run ls -l a
ls -l a :: look at the owner and the group
@see
`www-data web` in the middle of the line, where your own name used to be.

Now look at the switches: `-rw-r--r--`. You aren't the owner any more, and not in the group. So for you, only the last three count. You may read this file, but not write to it.

@step Who decides the switches of a new file?
You make a file, and it has `-rw-r--r--`. Who chose that? You didn't say anything.

A program asks for as much as makes sense: `666` for a file, and `777` for a folder. But then your shell's **umask** takes some of it away. Think of it as a mask that covers some of the switches. What's covered stays off.

@run cd ~/work/own && umask
cd ~/work/own :: go to your practice folder
umask :: show the mask as it is now
@see
`0022`. (The first 0 is for the special bits. You'll meet them in lesson 5.)

The usual umask is `022`. The first digit is for the owner: 0, nothing is covered. The second and the third cover the 2, so writing, for the group and others. 666 without those is `644`.

@then Make a file with it
An ordinary new file.
@run touch n1
touch n1 :: make a file with the normal mask
@see
Nothing. The file is made.
@then Now with another mask
If you set the mask to `077`, everything for the group and others is covered. You write that in round brackets, `( )`. What's in there happens in a second shell, and your own isn't changed.
@run (umask 077; touch n2)
(umask 077; touch n2) :: only within these brackets: cover everything for the group and others, and make a file
@see
Nothing. The second file is made.
@then Compare
Two files, made with the same command.
@run ls -l n1 n2
ls -l n1 n2 :: compare the two
@see
`n1` has `-rw-r--r--`, and `n2` has `-rw-------`. Nobody had to use `chmod`.
@ask With umask 027, what mode does a new folder get?
* 750
- 640
- 027
= 777 without the bits of 027. A new file would get 640.

@step A folder for a team
Three people work on one project, and want to share a folder. It sounds simple, but usually it goes wrong like this: ada makes a file, it belongs to **ada's own** group, and the others can't change it. Then somebody gets annoyed and types `chmod 777`.

Here's how to do it properly. First, a group for the team.
@run sudo groupadd -f web
sudo groupadd -f web :: the group for the team
@see
Nothing, so it's there.
@then A folder
The shared folder goes into `/srv`.
@run sudo mkdir -p /srv/team
sudo mkdir -p /srv/team :: the folder. /srv is the place for shared things
@see
Nothing, so it worked.
@then Give it to the group
Now the folder should belong to the team's group.
@run sudo chgrp web /srv/team
sudo chgrp web /srv/team :: give it to the group (change group)
@see
Nothing again.
@then The group may write, and one special switch
New files in the folder should get the **team's** group by themselves. For that there's a special switch on the folder, called **setgid**. You set it with an extra digit in front of the other three: a **2**. So `775` becomes `2775`.
@run sudo chmod 2775 /srv/team
sudo chmod 2775 /srv/team :: 775 as usual, and the 2 in front is setgid
@see
Nothing. Look at it next.
@then Look at the folder
Where's that special switch?
@run ls -ld /srv/team
ls -ld /srv/team :: look at the folder itself. Without the d, you'd see what's in it
@see
`drwxrwsr-x`. There's an `s` where you'd expect the group's `x`. That's setgid.

@then Try it
Make a file in it. root does it here, and root isn't in the group `web`.
@run sudo touch /srv/team/test
sudo touch /srv/team/test :: make a file in it, as root
@see
Nothing. The file is made.
@then Which group did it get?
This is what it was all for.
@run ls -l /srv/team/test
ls -l /srv/team/test :: which group did it get?
@see
The owner is `root`, but the group is `web`. Without the `s`, its group would be `root` too.

With `2770`, everybody who isn't in the group would be shut out completely. That's a task in the lab.

@step Private from the start
Programs often need a secret, such as a password or a key. Where does a good one come from? Not from your head. `/dev/urandom` gives you random bytes. They aren't readable, so `xxd -p` writes each one as two characters.
@run head -c 4 /dev/urandom | xxd -p
head -c 4 /dev/urandom :: take 4 random bytes (-c counts bytes, and not lines)
xxd -p :: write them as readable characters
@see
8 characters, such as `0d567b98`. Yours are different, and they change each time.
@then Make room for it
The secret goes into a file called `secret`. Remove an old one first.
@run cd ~/work/own && rm -f secret
cd ~/work/own :: go to your practice folder
rm -f secret :: remove an old one. A file that exists would keep its old switches
@see
Nothing, so it worked.
@then Private from the first moment
You could make the file, and use `chmod 600` afterwards. But between these two commands there's a moment in which everybody can read it. So set the umask **first**.
@run (umask 077; head -c 4 /dev/urandom | xxd -p > secret)
(umask 077; ...) :: only within these brackets: new files are private
xxd -p > secret :: write them as readable characters into the file
@see
Nothing. The secret went into the file.
@then Who may read it?
Look at the switches.
@run ls -l secret
ls -l secret :: the switches of the new file
@see
`-rw-------`, without any `chmod`.

4 bytes gave 8 characters. So how many bytes do you need for 32 characters? You'll need that in the lab.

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

Be careful with `-R`, which goes through everything below. If you run `chown -R ada /` by mistake, the whole system belongs to ada, and it's broken within seconds. `sudo` for example refuses to work if its files don't belong to root. So you can't even use it to repair things.

## umask
The program asks for a mode, and the kernel switches off the bits in the umask.

| umask | New files | New folders | Good for |
| --- | --- | --- | --- |
| `022` | 644 | 755 | the usual |
| `002` | 664 | 775 | teams that share |
| `027` | 640 | 750 | servers with several people |
| `077` | 600 | 700 | secrets |

It looks like a subtraction, and for the masks in this table you can work with it like that. What really happens is that switches are turned off. A switch that wasn't on can't be turned off twice.

Each program has its own umask, and it passes it on to the programs it starts, just like the environment from module 6.

## Sharing a folder properly
The usual way goes wrong like this: ada makes a file in the shared folder, it belongs to ada's own group, and tom can't change it. Someone gets annoyed and runs `chmod 777`.

The right way:

1. A group for the team, with everybody in it.
2. The folder belongs to that group, with `rwx` for the group.
3. **setgid** on the folder, so that new files and folders get the team's group.
4. New files must be writable for the group. With the usual umask `022` they aren't. So the members use `umask 002`. Or you set up the folder with an ACL, which you'll learn in lesson 5.

## Files of a service
A **service** is a program that runs all the time, such as a web server. On a clean server they all follow one pattern. The program's own files belong to **root**, and the service can only read them. It may write only where it has to, for example in `/var/lib/shop`. Then a person who breaks into the service can't change the program itself.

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
**root** is the administrator of a Linux system. For root, the switches from the last lessons don't count. root may read every file, change everything, and delete the whole system. That's why you don't work as root all day. One wrong key would be enough.

Each command runs as somebody. Ask who.
@run whoami
whoami :: who is this command running as?
@see
`student`.
@then As root
You work as a normal user, and borrow root's power for one single command. That's what `sudo` does.
@run sudo whoami
sudo whoami :: the same command, as root
@see
`root`. Only for this one command.

On most systems, `sudo` asks for **your** password, not for root's. Here it doesn't ask, because this is a server for practice.

@then As somebody else
With `-u` you can choose any other user. That's very handy for a question such as: "can the web server read this file?"
@run sudo -u www-data whoami
sudo -u www-data whoami :: and now as the user www-data
@see
`www-data`. It was the same command three times, and each time somebody else ran it.

@step What may I do?
Not everybody may use `sudo`, and not everybody may use it for everything. On a real server, somebody decides: this person may restart the web server, and nothing else.

You can ask what you yourself are allowed to do, with `-l` for *list*. It's the first thing to do on a server that's new to you.
@run sudo -l
sudo -l :: list what I may run with sudo
@see
The interesting part is at the end: `(ALL) NOPASSWD: ALL`. Read it like this:

- `(ALL)`: you may run commands as any user
- `NOPASSWD`: you aren't asked for a password
- `ALL`: any command

So you may do everything, as anybody, without being asked. That's fine for a server you practise on. On a real one, hardly anybody should have a line like that.

@step Give one right
maria looks after one program, and has to restart it now and then. Should maria get all of root's power for that? No. You allow exactly this one command.

The rules for `sudo` are in files. Your own rules go into the folder `/etc/sudoers.d`, one file for each purpose. A rule reads like this:

`maria ALL=(root) NOPASSWD: /usr/bin/systemctl restart cron`

That's: **who**, on which computers (`ALL`), as whom (`root`), without a password, and the exact command. (`systemctl restart` restarts a program. You'll learn it in module 10.)

This rule is about maria. Make sure that there is one.
@run id maria || sudo useradd -m maria
id maria || :: if there's no maria yet, then:
sudo useradd -m maria :: make the user, with a home folder
@see
maria's numbers, if the user was there. If not, an error, and then they're made.
@then Write the rule somewhere safe
If there's a mistake in such a file, `sudo` refuses to work at all, for everybody. So first write the rule into `/tmp`, where it has no effect.
@run echo 'maria ALL=(root) NOPASSWD: /usr/bin/systemctl restart cron' > /tmp/maria
echo '...' > /tmp/maria :: write the rule into a file in /tmp
/usr/bin/systemctl restart cron :: the command that's allowed, with its full path and exactly these words
@see
Nothing. The rule is only a note so far.
@then Let it be checked
`visudo -c` **checks** a file, and `-f` says which one.
@run sudo visudo -cf /tmp/maria
sudo visudo -cf /tmp/maria :: check this file, and change nothing
@see
`/tmp/maria: parsed OK`. The rule is written correctly. Never go on without that OK.
@then Put it in place
Now copy it into the folder with the rules.
@run sudo install -m 440 /tmp/maria /etc/sudoers.d/maria
sudo install -m 440 /tmp/maria /etc/sudoers.d/maria :: copy it into place, with the mode 440, in one go
@see
Nothing, so it worked.
@then What may maria do now?
Ask `sudo` itself.
@run sudo -l -U maria | tail -2
sudo -l -U maria | tail -2 :: list what maria may do now
@see
The one command that maria may run as root, and nothing else.
@ask Why check with `visudo` first?
* A mistake in sudoers can lock everyone out of sudo
- It makes sudo faster
- To choose an editor
= A broken file makes sudo refuse to work at all. And then you can't use sudo to fix it.

@step It's written down
There's another reason to use `sudo`, and not to share root's password in the team. It writes down every use: who, when, and which command. If something breaks at night, you can see in the morning what was done.

Linux keeps its messages in a big log, called the **journal**. `journalctl` shows it. There's a whole lesson about it in module 10. Here you only ask for the lines that came from `sudo`.
@run sudo journalctl -t sudo --no-pager | tail -4
sudo journalctl :: show the system's log
-t sudo :: only the lines that come from sudo
--no-pager :: just print them, and don't open them in less
| tail -4 :: the last four
@see
Look for a line with `COMMAND=`. It has everything in it: `student` is who it was, `PWD=` is the folder they were in, `USER=root` is whom they ran it as, and then comes the full command.

If everybody logged in as root, it would only say "root did it". And nobody would know who that was.

@step Read the rules that are there
When you take over a server, one of the first questions is: **who has power here?** You need to know all the rules that somebody made before you.

They're in the folder from before. Normal users can't look into it, so you need `sudo` for both commands.
@run sudo ls /etc/sudoers.d; sudo cat /etc/sudoers.d/student
sudo ls /etc/sudoers.d :: which files with rules are there?
sudo cat /etc/sudoers.d/student :: read the one that's about you
@see
A few names. `README` is only an explanation. Then the rule that gives you your power here: `student ALL=(ALL) NOPASSWD: ALL`. Now you know where the answer of `sudo -l` came from.

Some rules begin with a percent sign, such as `%support`. That's not a user, but a **group**: the rule counts for everybody who's in it. In the lab you'll read such rules, and one of them is dangerous.

@step How a small right becomes a big one
"Let them use `find` as root. It only searches for files. What could happen?"

Everything could happen. You know `-exec` from module 5: `find` can start **other** programs. And if `find` runs as root, then the programs it starts also run as root. So whoever may run `find` as root may run **anything** as root.

See for yourself. You let `find` start `whoami`. At the end there's `\;` this time. It marks the end of the command, like the `+` that you know. The difference is that the command is run once for each file.
@run sudo find /etc/hostname -exec whoami \;
sudo find /etc/hostname :: run find as root, and let it find one file
-exec whoami :: for that file, start this command
\; :: here the command ends
@see
`root`. In place of `whoami`, it could have been a command that reads all passwords, or opens a shell.

`less` and `vim` can also start programs, and so can many others. So before you allow a command with `sudo`, ask yourself: **can it start another program, or change any file?** If so, you're giving away the whole server.

@watch 07JOqKOBRnU :: The sudo command and visudo :: Learn Linux TV :: 2:44-22:32
From the basics to single commands in the sudoers file.
- What does `%sudo` mean in the file?
- Why must you use visudo?
@watch 2hV93Xg-4eA :: sudo for beginners :: Veronica Explains :: extra
A second view on the same topic.
- What's the difference between su and sudo?

@read
## What root is
For the kernel, root is simply the user with the number 0. The checks that stop everybody else mostly don't apply. root can read every file, stop every program, and wipe the disk.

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

`%` means a group. Put your own rules in `/etc/sudoers.d/`, one file for each purpose, with mode 440. And here's a trap: files with a dot in their name are ignored. So a rule in `maria.conf` does nothing at all, and nobody tells you.

## Rules that give away everything
It's easy to give more than you meant:

- `/usr/bin/vim`: vim can open a shell. That's full root.
- `/usr/bin/less`, `find`, `awk`, `tar`: they can all start other programs.
- `/usr/bin/systemctl restart *`: the star matches anything, also extra options.
- `/home/deploy/run.sh`: if the user can **write** to that script, they can put anything in it.

Before you allow a program, ask: can it open a shell, write a file, or be changed by that user? The usual ones to refuse: `find` (with `-exec`), `less`, `more` and `man` (type `!sh` inside), `vim` and `nano` (they can start commands and write any file), `awk`, `python3`, `perl`, `tar`, `env`, and of course every shell. `cp`, `tee` and `chmod` don't start a shell, but they can change `/etc/sudoers`, which is just as good.

## Smaller pieces of root
root's power can also be divided into pieces, called **capabilities**. There are about 40 of them. One allows a program to change the clock, another to restart the machine, and so on. So a program can get the one piece it needs, and nothing else. You don't have to learn them now. But it explains something you may notice: on this practice server, even `sudo` can't do everything. Your root here only has some of the pieces.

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
special bits :: three extra switches in front of the usual nine: setuid (4), setgid (2) and sticky (1)

@step A program that borrows root
Here's a riddle. The passwords are in `/etc/shadow`, and only root may write to it. But you can change your own password with `passwd`, without `sudo`. How's that possible?

Normally a program runs as the person who starts it. But there's an extra switch, called **setuid**. A program with this switch runs as the **owner of the file**, whoever starts it. `passwd` belongs to root, and has the switch. So for a moment it runs as root, and can write to that file. And it's made in such a way that it only changes your own password.

In the listing you see an `s` where the owner's `x` would be.

A second special switch is on the folder `/tmp`. It's called the **sticky bit**, and you see it as a `t` at the end.
@run ls -l /usr/bin/passwd /etc/shadow; ls -ld /tmp
ls -l /usr/bin/passwd :: the program for changing a password
/etc/shadow :: the file with the scrambled passwords
ls -ld /tmp :: the folder itself. Without the d, you'd see what's in it
@see
`/usr/bin/passwd` has `-rwsr-xr-x`, with an `s`, and it belongs to `root`.

`/tmp` has `drwxrwxrwt`. Everybody may write there: that's the three times `rwx`. But normally, whoever may write to a folder may also **remove** everything in it. The `t` forbids that. In a folder with a sticky bit, you can only remove your own files.

@step Find them all
Every program with setuid is a door to root. If there's a mistake in such a program, anybody on the server may be able to use it to become root. So there should only be a few, and you should know which ones.

`find` can look for the switches, with `-perm`. Setuid is an extra digit in front of the other three, like the 2 that you used for a team's folder. This one is a **4**. So `-perm -4000` means: "the 4 in front is set, and I don't care about the rest".
@run sudo find / -xdev -perm -4000 -type f 2>/dev/null
sudo find / :: search the whole system, as root, so that no folder is closed
-xdev :: stay on this disk, and leave out /proc and the like
-perm -4000 :: only files with the setuid switch
-type f :: only files
2>/dev/null :: throw away error messages
@see
About ten programs, such as `passwd`, `su`, `sudo` and `mount`. All of them need root's power for a good reason.

Notice **where** they are: in `/usr/bin` and `/usr/lib`, where the system puts its programs. On a real server, people save this list and compare it now and then. If there's suddenly a new one in an odd place, that's an alarm. In the lab, there is one.
@ask Why is a setuid copy of bash so dangerous?
* Everyone who starts it gets a root shell
- It uses a lot of memory
- It can't be removed
= It's a classic way for attackers to keep the door open. (bash protects itself a little, but an attacker knows the option that gets around it.)

@step One extra person
Owner, group, others: that's enough for most things. But here's a case where it isn't. A file belongs to root. Others mustn't read it. maria should be able to read it, and only maria. For one person you don't want to make a whole group.

Build that case. First a folder.
@run sudo mkdir -p /srv/acl
sudo mkdir -p /srv/acl :: a folder for the example
@see
Nothing, so it worked.
@then A file that belongs to root
`sudo echo ... > file` doesn't work, because the arrow belongs to your own shell. So hand the text to `sudo tee`, which writes the file as root.
@run echo numbers | sudo tee /srv/acl/budget
echo numbers :: the text
| sudo tee /srv/acl/budget :: root writes it into this file, and shows it too
@see
`numbers`. It's also in the file.
@then Shut the others out
Owner may read and write, the group may read, and others get nothing.
@run sudo chmod 640 /srv/acl/budget
sudo chmod 640 /srv/acl/budget :: others get nothing
@see
Nothing, so it worked.
@then Add one person
For this there's an **ACL**, an *access control list*. It's a list of extra names for one file. `setfacl` changes it. (You need the user maria from lesson 1. If there's none: `sudo useradd -m maria`.)

`-m u:maria:r` is: **m**odify the list, for the **u**ser maria, allow **r**ead.

@run sudo setfacl -m u:maria:r /srv/acl/budget
sudo setfacl -m u:maria:r /srv/acl/budget :: but the user maria may read
@see
Nothing again.
@then From the outside
How does the file look in the list now?
@run ls -l /srv/acl/budget
ls -l /srv/acl/budget :: how does it look from the outside?
@see
In the listing there's now a **`+`** at the end of the switches. It says: "there's more here than you see". When access works, or doesn't work, and you can't explain it, look for that plus.

@then The whole list
`getfacl` shows the rest.
@run getfacl -p /srv/acl/budget
getfacl -p /srv/acl/budget :: show the whole list
@see
Between the usual lines there's one more: `user:maria:r--`.
@then Prove it
Read the file as maria.
@run sudo -u maria cat /srv/acl/budget
sudo -u maria cat /srv/acl/budget :: read it as maria
@see
`numbers`. So maria can read it.

@step A folder everyone may write to
You want a folder where everybody can put files, like a box for letters. With `777` everybody may write. But then everybody can also take out and throw away the letters of others.

@run mkdir -p ~/work/special/box && cd ~/work/special
mkdir -p ~/work/special/box && cd ~/work/special :: make a folder called box, and go to the one above it
@see
Your prompt ends in `~/work/special$`.
@then Open it for everybody
First with `777`.
@run chmod 777 box
chmod 777 box :: everybody may do everything
@see
Nothing. Everybody may do everything in there now, also throw away the files of others.
@then The sticky bit
`/tmp` has the answer: the sticky bit. It's again an extra digit in front, this time a **1**. So now you know all three: **4** is setuid, **2** is setgid, and **1** is sticky.

@run chmod 1777 box
chmod 1777 box :: the same, and with the 1 in front also the sticky bit
@see
Nothing, so it worked.
@then Find it
Where does the sticky bit show?
@run ls -ld box
ls -ld box :: look at the folder itself
@see
`drwxrwxrwt`. The last letter is a `t` in place of an `x`, as it is for `/tmp`.

From now on, everybody can still add files to the box. But only the owner of a file (or root) can remove it. In the lab you'll repair a shared folder in this way.

@step Take a setuid bit away
You've found a program with setuid that shouldn't be there. What now? You don't delete it right away, because somebody may have to look into it. You take away its power.

First a harmless program to practise with. It's a copy of `true`, which does nothing.
@run cd ~/work/special && cp /usr/bin/true mine
cd ~/work/special :: go to your practice folder
cp /usr/bin/true mine :: a harmless copy, called mine
@see
Nothing. The copy is made.
@then Switch setuid on
With letters that's easy: `u+s` switches it on.
@run chmod u+s mine
chmod u+s mine :: switch setuid on
@see
Nothing. Look at it next.
@then Recognise it
Look for an `s`.
@run ls -l mine
ls -l mine :: look for the s
@see
`-rwsr-xr-x`, with an `s` where the owner's `x` should be.
@then Take its power away
And `u-s` switches it off.
@run chmod u-s mine
chmod u-s mine :: switch it off again
@see
Nothing. With `ls -l mine` you now see `-rwxr-xr-x`, with a normal `x`.
@then Where did it come from?
Nearly everything on a system was installed as a **package**. That's a bundle with a program and all its files. `dpkg -S` tells you which package a file belongs to.
@run dpkg -S ~/work/special/mine
dpkg -S ~/work/special/mine :: which package is this file from?
@flags fails
@see
`dpkg-query: no path found`. So this file isn't from any package. Of course not, you've just made it. But if a setuid program on a server isn't from any package, then **somebody put it there by hand**. That's suspicious. Compare it with `dpkg -S /usr/bin/passwd`, which does name one.

@step One person, a whole folder
Now give maria a whole folder to read, with everything in it.
@run mkdir -p ~/work/special/shared && cd ~/work/special
mkdir -p ~/work/special/shared && cd ~/work/special :: a folder to share
@see
Your prompt ends in `~/work/special$`.
@then A file that's already there
Something for maria to read.
@run echo 1 > shared/one
echo 1 > shared/one :: a file that's already there
@see
Nothing. The file is made.
@then Allow what's there now
**Folders need `x`, files don't.** So you can't use the same letters for both. But there's a capital **`X`**. It means: "give `x` to folders only, and to files that already have it". So `rX` is right for both.
@run setfacl -R -m u:maria:rX shared
setfacl -R -m u:maria:rX shared :: for the folder and everything in it: maria may read, and go into folders
@see
Nothing, so it worked.
@then Allow what comes later
Files that are made tomorrow wouldn't have maria in their list. So you set a second list, the **default**, with `-d`. It's only on folders, and each new file in there gets a copy of it.
@run setfacl -d -m u:maria:rX shared
setfacl -d -m u:maria:rX shared :: and the same as the default, for everything that's made later
@see
Nothing again.
@then A new file
Is the default really used? Make a file, and don't mention maria at all.
@run echo 2 > shared/two
echo 2 > shared/two :: now make a new file
@see
Nothing. The file is made.
@then Look at both lists
First the folder, and then the new file.
@run getfacl shared shared/two
getfacl shared shared/two :: look at the lists of the folder and of the new file
@see
For the folder there's `user:maria:r-x`. Below it are lines that start with `default:`, and that's what new files will get.

Then the file `two`. You never mentioned it in any `setfacl`, and still there's a line for maria. So the default works.

You may see `#effective:r--` behind a line. It means: the list says one thing, but this is what's really allowed. Here it's right, because a text file doesn't need an `x`.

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
Think about what setuid means: **anybody** can start the program, and it runs as root. Every mistake in it can be used by the person who starts it. So there should be few such programs, and they should be small and well checked.

On **scripts**, Linux ignores the switch altogether. They'd be too easy to trick.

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

In the output of `getfacl` there's also a line with `mask`. It's the **most** that any extra person can get. And here's a trap: on a file with an ACL, `chmod` changes this mask. So `chmod g=r` can take away maria's right to write, although her line still says `rw`. `getfacl` then shows `#effective:r--` behind it. If somebody in the list "suddenly" can't write any more, look there.

Don't use ACLs for everything. They're easy to overlook. If five people need access, make a group.

## "Permission denied", step by step
This is one of the most common problems you'll ever have to solve. Go through it in this order, and don't guess:

1. **Which user** is it really? Not you, but the user that the program runs as. You'll learn in the next module how to see that.
2. **Which file** is it? The program's log usually gives the full path.
3. **The whole way:** `namei -l /full/path`. Is there an `x` for this user on every folder?
4. **Is there an ACL?** Look for the `+` in the listing, and then use `getfacl`.
5. **Is the whole disk read-only?** Then nobody can write to it. `findmnt -T file` shows `ro` in that case.
6. **Is the file frozen?** `lsattr file` shows an `i` (for *immutable*) if even root can't change it. `chattr -i` takes that away.
7. **Is there a second guard?** That's AppArmor or SELinux. Look for the word *DENIED* in the journal.

Numbers 1 to 3 solve nearly every case.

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
