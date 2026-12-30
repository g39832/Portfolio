@module inside :: Under the hood of files
What a file really is, why it can have two names, why even a disk is a file, and how to pack files up.
@goals
- Explain inodes, hard links and symbolic links, and predict what happens when a name is removed
- Use the special files in /dev and /proc
- Pack, compress and verify archives

@lesson inodes :: What a file really is :: 50
@goals
- Explain the difference between a name, an inode and the data
- Predict what happens to an open file that's removed
@big A name in a folder is only a label. It points to an inode, and the inode knows everything about the file, except its name.
@like A coat check. The ticket (the name) has a number. The number leads to the hook (the inode), and there hangs the coat (the data).
@words
inode :: the record the system keeps for each file: owner, size, times, and where the data is
inode number :: the number of that record
block :: a small piece of disk, usually 4 KB. Files are stored in blocks
filesystem :: the way a disk is organised into files. A common one is ext4

@step See the number
Every file has an inode number. `-i` shows it.
@run ls -li /srv/class/text
-i :: show the inode number, in front of the line
@see
A long number in front of each file. The name on the right is a label for that number.

@step Ask for the whole record
`stat` prints what's in the inode.
@run stat /srv/class/text/poem.txt
Inode :: its number
Links :: how many names point to it
Blocks :: how much of the disk it uses
@see
Size, owner, permissions and times. The name you see is the one **you** typed. It isn't stored in the inode.

@step Small file, whole block
A file of 3 bytes still takes a full block on the disk. Compare its size with the space it uses.
@run mkdir -p ~/work/inodes && cd ~/work/inodes && echo hi > tiny && ls -l tiny && du -h tiny
ls -l :: the size of the contents: 3 bytes
du -h :: the space it takes on the disk
@see
3 bytes, but 4.0K of disk. A million tiny files waste a lot of space this way.
@ask A folder has 100,000 files of 100 bytes each. About how much disk do they take?
* About 400 MB, one 4 KB block each
- About 10 MB
- Nothing, they're too small
= 100,000 times 4 KB. That's why many tiny files are a bad idea.

@step Remove a file that's in use
Start a program that holds a file open, then remove the file. Is it gone?
@run cd ~/work/inodes; echo "still here" > held; sleep 20 < held & sleep 1; rm held; ls held; cat /proc/$!/fd/0
sleep 20 :: a program that does nothing for 20 seconds
< held :: it gets this file as its input, so it holds it open
& :: run it in the background, so you can go on typing
rm held :: remove the name
$! :: the number of the program you just put in the background. Each running program has one, its PID
/proc/$!/fd/0 :: what that program still has open
@flags fails
@see
A line such as `[1] 812`: the program's number. `ls` says there's no such file. But the text `still here` is printed anyway. The name is gone and the file isn't, because a program is still using it.

@step Find removed files that are still open
`lsof` lists open files. To see those of all programs, you need the administrator's rights: put `sudo` in front.
@run cd ~/work/inodes; echo x > gone; sleep 30 < gone & sleep 1; rm gone; sudo lsof +L1 | grep -e PID -e gone
sudo :: run this one command as root, the administrator
lsof +L1 :: open files with fewer than 1 name, so removed ones
grep -e A -e B :: lines with A or with B
@see
The heading, then a line for `sleep`: the program's name, its PID, and at the end the file with `(deleted)` behind it.

@step All names of one file
Which other names lead to the same inode? `find` walks through a folder and tests every file.
@run find /usr/bin -samefile /usr/bin/unzip
find /usr/bin :: go through this folder and everything below it
-samefile FILE :: only print names that have the same inode as FILE
@see
Two names: `unzip` and `zipinfo`. It's one program with two names, and it's stored only once.

@step A size without contents
`truncate` sets the size of a file. No data is written, so it takes no space.
@run cd ~/work/inodes && truncate -s 5M empty && ls -lh empty && du -h empty
truncate -s 5M :: make the file exactly 5 MB, whatever is in it
@see
`5.0M` for the size, and `0` for the space on the disk.

@watch ScDv02ff8oc :: What is an inode? :: You Suck at Programming :: 1:26-13:53
Two engineers build up the idea step by step, with drawings.
- What is a folder, really?
- Where is the file's name stored?
@watch ScDv02ff8oc :: The same talk: a diagram of names, inodes and data :: You Suck at Programming :: 13:53-24:56
Draw this diagram yourself while you watch. It's worth the paper.
- What changes in the diagram when a file is removed?
@watch a_h0AWNOqWU :: CS 162 lecture 20: filesystems :: UC Berkeley, John Kubiatowicz :: extra
A real operating systems lecture. It's hard, and that's fine. Try 20 minutes and see how much you can follow already.
- How does a small file find its blocks? How does a huge one?

@read
## Three layers
A file on disk has three parts, kept in three places:

1. **The name,** in a folder. A folder is a simple list: name, inode number.
2. **The inode,** a small record with all the facts: kind, owner, group, permissions, size, times, the number of names, and where the data is.
3. **The data,** in blocks spread over the disk.

When a program opens `/srv/class/text/poem.txt`, the kernel starts at the top. It looks up `srv` in the list of `/`, finds an inode, reads that folder's list, looks up `class`, and so on. For five levels it does five lookups. The kernel remembers recent answers, so it's fast the second time.

## What follows from this
Many things you've already seen now make sense:

- **Renaming is instant.** It changes a line in a list.
- **To remove or rename a file, you need write permission on the folder,** not on the file. You're changing the folder's list. This surprises nearly everyone.
- **A file can have two names.** Two lines in a list may hold the same inode number. That's a hard link, in the next lesson.

## Removing means unlinking
The system call behind `rm` is called `unlink`. It takes a name away and lowers the inode's count of names. The data is freed when **two** things are true: no names are left, and no program has the file open.

This causes a classic problem at work. The disk is full, so someone removes a 50 GB log. `df` still says full. Why? The web server still has the file open, and goes on writing to a file without a name. The space comes back when the program closes it, or restarts.

You find such files with `lsof +L1`, which lists open files with fewer than one name.

## Running out of inodes
A filesystem such as ext4 gets a fixed number of inodes when it's made. If something creates millions of tiny files, you can run out of inodes while there's plenty of space. The error is the same confusing sentence: *No space left on device*.

So when a disk is "full" and `df -h` says it isn't, check `df -i`.

## Sparse files
Size and used space can differ in the other direction as well. A file may have holes that were never written. `truncate -s 1G big` makes a file with a size of 1 GB that uses 0 blocks. Disks of virtual machines often work like this. `ls -l` shows the size, and `du` shows what's really used.

@lab
@setup mk $W/inodes
@task Same or not?
Find out whether `/usr/bin/perl` and any other file in `/usr/bin` share one inode. Save the other file's name (only the name, no folder) in `~/work/inodes/twin.txt`.
@hint ls -li /usr/bin/perl shows the number. The column after the permissions shows how many names it has.
@hint find /usr/bin -samefile /usr/bin/perl lists every name of that inode.
@check
f $W/inodes/twin.txt; n="$(tr -d '[:space:]' < $W/inodes/twin.txt)"
[ "$n" != perl ] && [ "/usr/bin/$n" -ef /usr/bin/perl ] && [ ! -L "/usr/bin/$n" ] || no "That file isn't another name for the same inode."
@solve find /usr/bin -samefile /usr/bin/perl ! -name perl -printf '%f\n' | head -1 > ~/work/inodes/twin.txt
@task A big file that uses nothing
Make a file `~/work/inodes/hole` with a size of exactly 100 MB (104857600 bytes) that uses almost no disk.
@hint You used the command in the last step of Start, with 5M.
@hint truncate -s 100M ~/work/inodes/hole
@check
f $W/inodes/hole
[ "$(stat -c %s $W/inodes/hole)" = 104857600 ] || no "The size isn't 104857600 bytes."
[ "$(stat -c %b $W/inodes/hole)" -lt 100 ] || no "It really uses the disk. It should be a file with a hole."
@solve truncate -s 100M ~/work/inodes/hole
@task Find the ghost
A program on this server holds a removed file open. Find it as in Start, and save the program's number (PID) in `~/work/inodes/ghost.txt`. Don't stop the program.
@setup
if ! pgrep -f ghost-writer >/dev/null; then
  cp /bin/sleep /usr/local/bin/ghost-writer; echo x > /var/tmp/ghost.log
  setsid bash -c 'exec 7>>/var/tmp/ghost.log; exec /usr/local/bin/ghost-writer 1000000' >/dev/null 2>&1 < /dev/null &
  sleep 0.5; rm -f /var/tmp/ghost.log
fi
@hint sudo lsof +L1. The columns are the command's name, then its PID. Look for the file ghost.log (deleted).
@check is $W/inodes/ghost.txt "$(pgrep -f ghost-writer | head -1)"
@solve sudo lsof +L1 | awk '/ghost.log/{print $2; exit}' > ~/work/inodes/ghost.txt

@quiz
@q Where is a file's name stored?
* In the folder that holds it
- In the inode
- At the start of the data
- In the kernel's memory only
= The inode has every fact except the name.

@q You removed a 40 GB log, but `df` shows no change. What's the most likely reason?
* A program still has the file open
- rm needs an hour to finish
- The file was only hidden
- df is out of date until a restart
= The data is freed when no names and no open handles are left. Restart or signal the program.

@q "No space left on device", but `df -h` shows 60% free. What do you check next? Type the command.
~ df -(i|ih|hi)( .*)?
! df -i
= The filesystem may be out of inodes, often because of millions of tiny files.

@q To remove a file from a folder, you need write permission on...
* the folder
- the file
- both
- the disk
= Removing a name changes the folder's list.

@q `ls -l` shows a size of 1 GB, and `du` shows 0. What is this?
* A sparse file, with holes that were never written
- A damaged file
- A hidden file
- A compressed file
= Size and used blocks are two different facts in the inode.

@remember
- Name in the folder, facts in the inode, contents in blocks.
- Data is freed when there are no names **and** no program has it open.
- "Disk full" can mean out of blocks (`df -h`) or out of inodes (`df -i`).

@lesson links :: Hard links and symbolic links :: 45
@goals
- Make both kinds of link and tell them apart in a listing
- Choose the right kind
- Switch between versions of something with a link
@big A hard link is a second name for the same file. A symbolic link is a small file that says "look over there".
@like A hard link is a person with two names. A symbolic link is a note on the door: "moved to number 12". If number 12 is torn down, the note leads nowhere.
@words
hard link :: another name for the same inode
symbolic link (symlink) :: a tiny file that holds a path to something else
target :: what a symlink points to
dangling link :: a symlink whose target doesn't exist

@step Make a hard link
Give a file a second name, and look at the inode numbers.
@run mkdir -p ~/work/links && cd ~/work/links && echo first > a.txt && ln -f a.txt b.txt && ls -li a.txt b.txt
ln A B :: make B a second name for the file A
-f :: replace B if it's there already
@see
The same inode number twice, and a `2` after the permissions: this file has two names now.

@step Two names, one file
Change it through one name, read it through the other. Then remove the first name.
@run cd ~/work/links && echo second >> a.txt && cat b.txt && rm a.txt && cat b.txt
>> :: add a line to the end
@see
Both lines, both times. Removing `a.txt` only took away a name.

@step Make a symbolic link
`-s` makes the other kind.
@run cd ~/work/links && ln -sfn /srv/class/logs logs && ls -l logs && ls logs/
ln -s TARGET NAME :: make NAME point to TARGET
-fn :: replace an older link with this name
@see
The line starts with `l` and ends with `logs -> /srv/class/logs`. You can use it like the folder itself.

@step Break it
A symlink only holds a path. Nobody checks whether it leads anywhere.
@run cd ~/work/links && ln -sfn /no/such/place lost && ls -l lost; cat lost
/no/such/place :: a target that doesn't exist
@flags fails
@see
The link is made without complaint. Reading it says *No such file or directory*, which confuses people: the link is there, the target isn't.
@ask `ls` shows config.yml, but `cat config.yml` says "No such file or directory". What's your first guess?
* config.yml is a symlink to something that's gone
- The file is empty
- You need sudo
= Check with ls -l, and see where the arrow points.

@step Follow links, and find broken ones
`readlink` says where a link leads. `find` can list all links that lead nowhere.
@run cd ~/work/links && readlink -f logs; find . -xtype l
readlink -f :: follow the link, and all links behind it, to the final place
find . :: go through this folder and everything below
-xtype l :: only links whose target is missing
@see
`/srv/class/logs`, then `./lost`, the link you broke on purpose.

@watch zfSa-PEU3h4 :: Symbolic links :: Learn Linux TV :: 3:37-19:23
Inodes, both kinds of link, and what each does when a file is removed.
- Why can't a hard link cross to another disk?
- What happens to a symlink when you move its target?
@watch ScDv02ff8oc :: Hard links and symlinks, in depth :: You Suck at Programming :: 24:56-42:01 :: extra
The same talk as last lesson, going on to links and loops.
- Why aren't hard links to folders allowed?

@read
## Side by side
| | Hard link | Symbolic link |
| --- | --- | --- |
| What it is | another name for the inode | a small file with a path in it |
| Made with | `ln file name` | `ln -s target name` |
| Works for folders | no | yes |
| Works across disks | no | yes |
| If the original name is removed | nothing changes | it dangles |
| In `ls -l` | a normal file, count above 1 | `l`, with an arrow |

Hard links can't cross disks, because an inode number only means something within one filesystem. They aren't allowed for folders, because that would make loops in the tree, and every program that walks the tree would run in circles.

In daily work, nearly every link you make will be symbolic. You can see where it points, and it works everywhere.

## The path inside is read from the link's place
A relative target is worked out from the folder where the **link** is, not from where you are. This is the most common mistake:

```
$ cd ~ && ln -s notes.txt /tmp/n
```

This makes `/tmp/n` point to `/tmp/notes.txt`, which doesn't exist. Use an absolute path when in doubt, or `ln -sr`, which works out the right relative path for you.

## What links are used for
**Switching versions.** Many companies deploy like this:

```
releases/41/
releases/42/
current -> releases/42
```

The web server always reads `current`. A new version is put beside the old one, and then the link is switched. Going back is switching it again. It takes one moment, and there's never a half-copied website.

To make the switch without any gap, make a new link under another name and move it over the old one: `ln -s releases/43 next && mv -T next current`. A move within one folder is **atomic**: every visitor sees the old one or the new one, never nothing.

**Choosing a default.** `/usr/bin/editor` leads to `/etc/alternatives/editor`, which leads to the editor you chose.

**Saving space.** Backup tools use hard links: a file that didn't change since yesterday gets one more name instead of a copy. Every day looks complete, and only changes take space.

## Tools and traps
- `readlink -f name` follows every link and prints where you end up.
- `find -L` follows links, and `find` without it doesn't.
- `rm link` removes the link. `rm -r link/` with a slash at the end goes for what's **inside the target**. Leave the slash off.
- `cp -r` copies the file a link points to in some cases. `cp -a` copies links as links.

@lab
@setup
mk $W/links
[ -e $W/links/.ready ] || { cd $W/links; mk app/releases/1 app/releases/2; echo "version 1" > app/releases/1/page; echo "version 2" > app/releases/2/page; ln -sfn releases/1 app/current; ln -sfn ../releases/9 app/broken; echo keep > solid.txt; touch .ready; own $W/links; }
@task Release version 2
In `~/work/links/app`, `current` points to version 1. Point it to version 2, with a relative path. The folder `releases` stays as it is.
@hint Look first: ls -l ~/work/links/app
@hint Without -n, ln would put the new link inside the folder that current points to.
@hint cd ~/work/links/app && ln -sfn releases/2 current
@check
cd $W/links/app
[ -L current ] || no "current should be a symbolic link."
[ "$(cat current/page 2>/dev/null)" = "version 2" ] || no "current doesn't lead to version 2 yet."
case "$(readlink current)" in /*) no "It works, but the path is absolute. Use a relative one." ;; esac
[ "$(ls releases | xargs)" = "1 2" ] && [ "$(ls releases/1 | xargs)" = page ] || no "Something extra ended up in releases. Look at releases/1."
@solve cd ~/work/links/app && ln -sfn releases/2 current
@task A second name
Give `~/work/links/solid.txt` a second name, `~/work/links/safe.txt`, so the contents survive if someone removes solid.txt. It must not be a copy or a symlink.
@hint Which kind of link shares the inode?
@check
f $W/links/safe.txt; [ ! -L $W/links/safe.txt ] || no "That's a symlink. It would dangle when solid.txt is removed."
[ $W/links/safe.txt -ef $W/links/solid.txt ] || no "That's a separate copy, not the same file."
@solve ln ~/work/links/solid.txt ~/work/links/safe.txt
@task Find the broken one
One link in `~/work/links/app` leads nowhere. Save its name (only the name) in `~/work/links/broken.txt`, and don't fix it.
@hint find ~/work/links/app with the test from the last step of Start.
@check is $W/links/broken.txt broken; [ -L $W/links/app/broken ] || no "The broken link should still be there."
@solve find ~/work/links/app -xtype l -printf '%f\n' > ~/work/links/broken.txt

@quiz
@q a.txt and b.txt are hard links to one file. You remove a.txt. What happens to b.txt?
* Nothing, it still has all the contents
- It's empty now
- It points to nothing
- It's removed too
= The file had two names, and now it has one.

@q Which can point to a folder on another disk?
* Only a symbolic link
- Only a hard link
- Both
- Neither
= A hard link needs the same filesystem, and folders can't have extra hard links.

@q You're in /home/student and run `ln -s data.csv /tmp/d`. Where does the link lead?
* /tmp/data.csv
- /home/student/data.csv
- /data.csv
- Nowhere, links need full paths
= A relative target counts from the link's own folder.

@q Type the command that prints the final place a chain of links called current leads to.
~ readlink -(f|e|m) (\./)?current
~ realpath (\./)?current
! readlink -f current
= Both readlink -f and realpath follow every step.

@q Why do many deployments switch a symlink instead of copying files over the old version?
* The change happens in one moment, and going back is just as quick
- Links make the website faster
- Copying needs root
- It saves memory
= Visitors see the old version or the new one, never half of each.

@remember
- Hard link: same inode, second name. Symlink: a note with a path.
- A relative target counts from where the **link** is.
- `ln -sfn new current` switches versions. `readlink -f` shows where it leads.

@lesson devices :: Everything is a file :: 45
@goals
- Recognise the seven kinds of file
- Use /dev/null, /dev/zero and /dev/urandom
- Read facts about the kernel from /proc and /sys
@big Linux shows devices, running programs and kernel settings as files. So the tools you know for text also work on them.
@like One power socket for everything. The lamp, the kettle and the phone charger all fit, because the socket is always the same.
@words
device file :: a file in /dev that stands for hardware, or for something that acts like it
/dev/null :: the bin. Everything written there disappears
file descriptor :: the number a program uses for something it has open
sysfs :: the tree under /sys, where the kernel shows devices and settings

@step The first letter
The first character of `ls -l` tells the kind. Look at one of each.
@run ls -ld /etc /etc/hostname /bin /dev/null /run/systemd/notify
d :: a directory (folder)
- :: a normal file
l :: a symbolic link
c :: a character device, read and written as a stream
s :: a socket, for programs that talk to each other
@see
Five lines with five different first letters. The two missing kinds are `b` (a disk) and `p` (a named pipe).

@step The bin, and endless nothing
Three devices exist only as software, and you'll use them all the time.
@run echo "nobody reads this" > /dev/null; head -c 8 /dev/zero | xxd; head -c 8 /dev/urandom | xxd
head -c 8 :: the first 8 bytes (without -c it would count lines)
/dev/null :: takes everything, keeps nothing
/dev/zero :: gives zero bytes, forever
/dev/urandom :: gives random bytes, forever
xxd :: show bytes as numbers
@see
Eight zeros, then eight random bytes. Run it again and the random ones change.

@step Ask a running program
Every process has a folder in `/proc`. This one is about your own shell.
@run ls -l /proc/$$/fd && tr '\0' ' ' < /proc/$$/cmdline; echo
$$ :: the number of your shell
fd :: everything it has open right now
cmdline :: how it was started
tr '\0' ' ' :: replace each null byte by a space, so you can read it
@see
Numbers 0, 1 and 2, all pointing to your terminal. Those three get their own lesson in the next module.
@ask A program's number 1 points to /var/log/app.log. What does that tell you?
* Its normal output goes into that log
- It's reading that log
- The log is damaged
= Number 1 is normal output. You just found a program's log without reading any documentation.

@step Read a kernel setting
Kernel settings are files as well. This one says how keen the kernel is to use swap.
@run cat /proc/sys/vm/swappiness; sysctl vm.swappiness
/proc/sys :: kernel settings, one per file
sysctl :: the same setting, with a tidier command
@see
The same number twice. The dots in the name are the slashes of the path.

@step Look into another program
To look at a program, you need its number. `pgrep -f` finds it by a word from its command line.
@run tail -f /srv/class/logs/app.log > /dev/null & sleep 1; pgrep -f logs/app.log; ls -l /proc/$!/fd; kill $!
tail -f ... & :: a program that keeps running in the background
pgrep -f WORD :: the numbers (PIDs) of programs whose command has this word in it
/proc/PID/fd :: what it has open. Here $! stands for the number
kill :: end the program
@see
A number, then the list of open files. One line ends in `-> /srv/class/logs/app.log`: that's the file it reads. For a program of another user, put `sudo` in front of `ls`.

@step An exact number of bytes
`head -c` also makes files of any size. `K` means 1024 bytes, and `M` means 1024 times 1024.
@run mkdir -p ~/work/devices && cd ~/work/devices && head -c 2K /dev/zero > zeros.bin && ls -l zeros.bin
head -c 2K :: exactly 2048 bytes
@see
A size of `2048`.

@watch dDwXnB6XeiA :: "Everything is a file" in Unix :: Stevie Jay
The idea and its history in eleven minutes.
- What can you do with a device, because it looks like a file?
@watch Z56Jmr9Z34Q :: The Missing Semester, lecture 1 (2020): talking to the kernel through files :: MIT :: 35:17-44:46
Changing a laptop's screen brightness by writing a number to a file, and a famous sudo mistake on the way.
- Why does `sudo echo 500 > file` fail?
@watch o9iZucYSkQA :: Understanding file descriptors :: You Suck at Programming :: extra
An hour on the numbers 0, 1, 2 and up.
- What happens to open files when a program starts another?

@read
## Seven kinds
| Letter | Kind | Example |
| --- | --- | --- |
| `-` | normal file | `/etc/hostname` |
| `d` | directory | `/etc` |
| `l` | symbolic link | `/bin` |
| `c` | character device: a stream of bytes | a terminal, `/dev/null` |
| `b` | block device: storage, read in blocks | a disk, `/dev/sda` |
| `s` | socket: two programs talk both ways | Docker's `/run/docker.sock` |
| `p` | named pipe: one way, from one program to another | made with `mkfifo` |

## Why this idea is so strong
Every program knows how to open, read, write and close files. If a disk, a sound card and a running process look like files too, every program can use them without new code.

So you can save a whole disk with `cp /dev/sda disk.img`. You can test a program with endless input from `/dev/zero`. And you can hide messages by sending them to `/dev/null`.

"Everything is a file" isn't fully true. Network cards have no file in `/dev`, for example. "Nearly everything is a file **descriptor**" is closer: once open, a file, a pipe and a network connection are all just numbers that a program reads and writes.

> The same power makes mistakes expensive. `dd of=/dev/sda` writes straight over a disk, with its files and all. Your campus server has no real disks in `/dev`, so you can't do this here. On your Pi, read such a line three times.

## /proc: questions to the kernel
| Read | To find out |
| --- | --- |
| `/proc/cpuinfo` | the processor |
| `/proc/meminfo` | memory, in detail |
| `/proc/loadavg` | how busy it is |
| `/proc/mounts` | what's mounted where |
| `/proc/PID/fd/` | what a process has open |
| `/proc/PID/environ` | its environment variables |
| `/proc/PID/cwd` | the folder it's in |
| `/proc/PID/exe` | the program file it runs |

Tools such as `ps`, `top` and `free` have no secret source. They read these files and make them pretty. On a tiny container without those tools, you can still find out everything with `cat`.

## Changing the kernel by writing
Files under `/proc/sys` can be written to, by root. `sysctl -w name=value` does that. The change is gone after a restart. To keep it, put the line in a file in `/etc/sysctl.d/`.

This shows a pattern you'll see everywhere on Linux: the setting that's active **now**, and the setting that's saved for the **next start**. They're two different things. If you change only the first, your fix disappears at the next restart, often months later, when nobody remembers it.

@lab
@setup
mk $W/devices
pgrep -f campus-chatter >/dev/null || { mkdir -p /var/tmp/chatter; cat > /usr/local/bin/campus-chatter <<'X'
#!/bin/bash
cd /var/tmp/chatter; export CHAT_MOOD=cheerful
exec -a campus-chatter bash -c 'exec 5>>/var/tmp/chatter/diary.txt; while :; do sleep 60; done' campus-chatter
X
chmod +x /usr/local/bin/campus-chatter; setsid /usr/local/bin/campus-chatter >/dev/null 2>&1 < /dev/null & sleep 0.5; }
@task Interview a process
A program called `campus-chatter` is running, and nobody wrote down where it keeps its file. Use `/proc` to find the file it has open as number 5. Save the full path in `~/work/devices/file.txt`.
@hint pgrep -f campus-chatter gives you its number (PID).
@hint It belongs to root, so use sudo ls -l /proc/PID/fd
@check is $W/devices/file.txt /var/tmp/chatter/diary.txt
@solve p=$(pgrep -f campus-chatter | head -1); sudo readlink /proc/$p/fd/5 > ~/work/devices/file.txt
@task Exactly 1 MB of random
Make a file `~/work/devices/random.bin` with exactly 1048576 random bytes.
@hint You made a file with 2K zeros in Start. Now it's 1M, from the device that gives random bytes.
@hint head -c 1M /dev/urandom > ~/work/devices/random.bin
@check
f $W/devices/random.bin
[ "$(stat -c %s $W/devices/random.bin)" = 1048576 ] || no "It isn't exactly 1048576 bytes."
[ "$(gzip -c $W/devices/random.bin | wc -c)" -gt 1000000 ] || no "The size is right, but the bytes aren't random."
@solve head -c 1M /dev/urandom > ~/work/devices/random.bin

@quiz
@q What does `command > /dev/null` do?
* Runs the command and throws its normal output away
- Stops the command
- Saves the output in a hidden file
- Prints nothing because the command doesn't run
= /dev/null takes everything and keeps nothing. Errors would still show, because they're a separate stream.

@q A tiny container has no ps, top or free. How do you find out what a process is running?
* Read /proc/PID/cmdline and /proc/PID/exe
- You can't
- Read /etc/processes
- Restart the container
= Those tools only read /proc themselves.

@q You run `sudo sysctl -w net.ipv4.ip_forward=1` and it works. After the next restart it's off again. Why?
* You changed the running kernel, not the saved setting in /etc/sysctl.d
- sysctl needs to be run twice
- The kernel refused it
- Restarting removes sudo rights
= Running state and saved settings are two different things.

@q In `ls -l /dev`, a line starts with `b`. What is it?
* Storage, such as a disk
- A backup
- A broken link
- A program
= b is a block device. c is a character device, such as a terminal.

@q Type the path of the file where the kernel shows the load average.
~ /proc/loadavg
! /proc/loadavg
= uptime and top read the same file.

@remember
- First letter: `-` file, `d` folder, `l` link, `c` and `b` devices, `s` socket, `p` pipe.
- `/proc/PID/` answers almost any question about a running program.
- What's active now and what's saved for the next start are two different things.

@lesson archives :: Packing, compressing and checking :: 45
@goals
- Make, list and unpack tar archives, compressed or not
- Choose a compression tool
- Prove that a file arrived unchanged
@big `tar` packs many files into one. `gzip` and friends make a file smaller. A checksum proves that a copy is exactly the same.
@like Moving house. tar is the box, compression is squeezing the air out, and the checksum is the seal that shows nobody opened it.
@words
archive :: one file that holds many files, with their folders and facts
compress :: write the same thing in fewer bytes
checksum :: a short code worked out from a file. One changed byte gives a different code
tarball :: a tar archive, usually compressed, like site.tar.gz

@step Pack
Read the letters as words: **c**reate, g**z**ip, **f**ile.
@run mkdir -p ~/work/archives && cd ~/work/archives && tar -czf reports.tar.gz -C /srv/class reports && ls -lh reports.tar.gz
-c :: create an archive
-z :: compress it with gzip
-f reports.tar.gz :: the archive's file name. f comes last, right before the name
-C /srv/class :: go to this folder first, so the paths inside start at reports/
@see
One small file with three years of reports in it.

@step Look inside first
Always list before you unpack. You see what's in it, and where it would put things.
@run cd ~/work/archives && tar -tzf reports.tar.gz | head -5
-t :: list (table of contents)
@see
`reports/`, then the files below it. All of them stay inside one folder, so it's safe to unpack here.
@ask You list an archive and see `../../etc/passwd` in it. What do you do?
* Don't unpack it. It tries to write outside your folder
- Unpack it with sudo
- Nothing, that's normal
= GNU tar removes the ../ by itself, but other tools don't. An archive like that isn't friendly.

@step Unpack
E**x**tract it into a folder of its own.
@run cd ~/work/archives && mkdir -p out && tar -xzf reports.tar.gz -C out && ls out/reports
-x :: extract (unpack)
-C out :: put it in the folder out
@see
2024, 2025 and 2026, with their files inside.

@step Seal it
Make a checksum, and check it.
@run cd ~/work/archives && sha256sum reports.tar.gz | tee reports.sha256 && sha256sum -c reports.sha256
sha256sum :: work out the checksum
tee :: show it, and also save it in a file
-c :: check the files named in this list
@see
64 characters and the file's name, then `reports.tar.gz: OK`.

@step Leave something out
`--exclude` skips a name. It goes in front of the folder you pack.
@run cd ~/work/archives && tar -czf site.tar.gz -C /srv/class --exclude=css site && tar -tzf site.tar.gz
--exclude=css :: leave out everything called css, with its contents
@see
`site/` and `site/index.html`. The folder `css` isn't in it.

@step Compare two folders
Did everything arrive? `diff -r` compares two folders file by file.
@run cd ~/work/archives && diff -r /srv/class/reports out/reports; echo "exit code: $?"
diff -r A B :: show every difference between A and B
@see
Nothing, and `exit code: 0`. No output means no difference.

@step What a damaged file looks like
Make a checksum, then change the file, then check it.
@run cd ~/work/archives; echo "pay 10" > bill; sha256sum bill > bill.sha256; echo "pay 90" > bill; sha256sum -c bill.sha256
sha256sum bill > bill.sha256 :: save the checksum of the good file
sha256sum -c :: work it out again and compare
@flags fails
@see
`bill: FAILED`, and a warning. One changed character is enough.

@watch 2iwumBcfd58 :: Archiving folders with tar and gzip :: Learn Linux TV :: 2:22-25:30
Makes, lists and unpacks archives, with every letter explained.
- What's the difference between a .tar and a .tar.gz?
- What does -v do, and when is it in the way?
@watch Vu6nAkdCBMc :: Creating and extracting compressed archives :: Bogdan Stashchuk :: extra
A shorter second explanation.
- Which order of the letters do they use?

@read
## Two jobs, two tools
On Windows a zip file does two jobs: it packs files together and makes them smaller. Unix keeps them apart. `tar` (from *tape archive*, 1979) only packs. `gzip`, `xz` and `zstd` only compress one file. Join them, and you have `.tar.gz`.

That split paid off. When better compression was invented, nobody had to change tar.

tar also keeps things that zip often loses: owners, permissions, times and symbolic links. That's why it's used for backups, for source code, and inside every Docker image, whose layers are tar archives.

## The letters
| You want | Command |
| --- | --- |
| pack a folder | `tar -czf site.tar.gz site/` |
| list what's inside | `tar -tzf site.tar.gz` |
| unpack | `tar -xzf site.tar.gz` |
| unpack somewhere else | `tar -xzf site.tar.gz -C /srv` |
| unpack one file | `tar -xzf site.tar.gz site/index.html` |
| leave something out | `tar -czf site.tar.gz --exclude=node_modules site/` |

When you unpack or list, you can leave out the `z`. tar sees for itself how it's compressed. `tar -xf` works on all of them.

`-f` needs its value right after it. `tar -cfz site.tar.gz site` makes an archive called `z`. Everybody does this once.

## Which compression?
| Tool | Ending | Speed | Size | Use it for |
| --- | --- | --- | --- | --- |
| gzip | `.gz` | fast | good | anything, it's everywhere |
| xz | `.xz` | slow to make | small | things made once, downloaded often |
| zstd | `.zst` | very fast | good | modern backups and logs |

Text and logs shrink to a tenth or less. Photos, videos and files that are already compressed hardly shrink at all, so don't waste time on them.

You don't have to unpack a log to read it. `zcat`, `zless` and `zgrep` work on `.gz` files directly.

## Proof
A **checksum** is a short code worked out from every byte of a file. Change one letter, and you get a completely different code. If two files have the same SHA-256, they're the same, for all practical purposes.

Download pages show a checksum so you can check the file. But think about who could change it: someone who can replace the file on a website can replace the checksum next to it too. A checksum protects you from **accidents**. Against attackers you need a **signature**, made with a private key. `apt` checks signatures for you every time.

Avoid MD5 and SHA-1 for anything to do with security. People have made two different files with the same code. For "did my copy arrive complete", they're still fine.

## A backup isn't done until you've restored it
An archive you've never unpacked is a hope, not a backup. The smallest honest test: unpack it in another folder and compare with `diff -r original copy`. No output means they're the same.

## A single file
`tar` packs a folder. For one single file, `gzip` is enough:

| Command | Does |
| --- | --- |
| `gzip notes.txt` | makes `notes.txt.gz`, and removes the original |
| `gzip -k notes.txt` | the same, but keeps the original |
| `gzip -d notes.txt.gz` | unpacks it again (`-dk` keeps the packed one too) |
| `gzip -t notes.txt.gz` | only tests whether it's intact. No output means it is |

If the archive isn't compressed (`.tar`), leave out the `z`: `tar -xf pack.tar`.

@lab
@setup
mk $W/archives
[ -e $W/archives/.ready ] || { cd $W/archives; mk box/keep box/cache; echo gold > box/keep/coin; head -c 200000 /dev/zero > box/cache/junk; for i in 1 2 3; do echo "part $i of the parcel" > parcel-$i; done; sha256sum parcel-* > parcel.sha256; echo "part 2 of the parcel." > parcel-2; touch .ready; own $W/archives; }
@task Pack, but leave out the junk
Pack the folder `~/work/archives/box` into `~/work/archives/box.tar.gz`. The paths inside must start with `box/`, and the folder `cache` must not be in it.
@hint --exclude goes before the folder's name.
@hint cd ~/work/archives && tar -czf box.tar.gz --exclude=cache box
@check
f $W/archives/box.tar.gz; l="$(tar -tzf $W/archives/box.tar.gz 2>/dev/null)" || no "That isn't a gzip-compressed tar archive."
grep -qx 'box/keep/coin' <<<"$l" || no "box/keep/coin should be inside, with exactly that path."
! grep -q cache <<<"$l" || no "The cache is still in it."
@solve cd ~/work/archives && tar -czf box.tar.gz --exclude=cache box
@task Which part is damaged?
Three parts of a parcel arrived: `parcel-1`, `parcel-2` and `parcel-3`, with the sender's list `parcel.sha256`. One part changed on the way. Save its name in `~/work/archives/damaged.txt`.
@hint cd ~/work/archives, then check the list with sha256sum -c.
@check is $W/archives/damaged.txt parcel-2
@solve cd ~/work/archives; sha256sum -c parcel.sha256 2>/dev/null | awk -F: '/FAILED/{print $1}' > damaged.txt
@task Test the restore
Unpack your `box.tar.gz` into a new folder `~/work/archives/restore`, and compare `restore/box/keep` with the original. Save the output of the comparison in `~/work/archives/diff.txt`. An empty file means they're the same.
@hint diff -r A B compares two folders.
@check
f $W/archives/restore/box/keep/coin $W/archives/diff.txt
[ ! -s $W/archives/diff.txt ] && diff -r $W/archives/box/keep $W/archives/restore/box/keep >/dev/null || no "The two folders differ, or diff.txt isn't empty."
@solve cd ~/work/archives; mkdir -p restore; tar -xzf box.tar.gz -C restore; diff -r box/keep restore/box/keep > diff.txt

@quiz
@q Type the command that lists the contents of site.tar.gz without unpacking it.
~ tar (-?t(z?v?|v?z?)f|-t -z -f|--list -f|-t -f|--list --file=?) ?site\.tar\.gz
! tar -tzf site.tar.gz
= t is for table of contents. The z is optional here.

@q What went wrong with `tar -cfz backup.tar.gz data`?
* -f took "z" as the file name
- data must come first
- tar can't use gzip
- Nothing
= The archive is now called z. Put f last: -czf.

@q Which file will hardly get smaller with gzip?
* A holiday video
- A server log
- A CSV with staff names
- An HTML page
= Video is compressed already.

@q A website shows a file and its SHA-256. An attacker took over the website. How much does the checksum help you?
* Not at all: they can change both
- It fully protects you
- It protects you if it's SHA-256 and not MD5
- It tells you who the attacker is
= A checksum finds accidents. A signature, made with a private key, finds attackers.

@q When is a backup finished?
* When you've restored it somewhere and compared it
- When the archive exists
- When it's compressed
- When it's on another disk
= Until then you only hope it works.

@remember
- `tar -czf` packs, `-tzf` lists, `-xzf` unpacks. `f` comes last.
- List before you unpack, and unpack into a folder of its own.
- Checksums find accidents, signatures find attackers.

@solo Release and rescue
In `~/work/solo/web` there's an archive `v3.tar.gz`. Unpack it so that you get the folder `releases/v3` (create what's needed), switch the symlink `current` to it with a relative path, and give the file `releases/v3/config` a second name `config.keep` in `web`, as a hard link.
@setup
rm -rf $W/solo/web; mk $W/solo/web/releases/v2; cd $W/solo/web; echo old > releases/v2/page; ln -s releases/v2 current
mkdir -p /tmp/s3/v3; echo new > /tmp/s3/v3/page; echo "port=80" > /tmp/s3/v3/config; tar -czf v3.tar.gz -C /tmp/s3 v3; rm -r /tmp/s3; own $W/solo
@check
cd $W/solo/web; f releases/v3/page; [ -L current ] && [ "$(cat current/page)" = new ] || no "current doesn't lead to v3."
[[ "$(readlink current)" =~ ^(\./)?releases/v3/?$ ]] || no "current should hold the relative path releases/v3."
[ config.keep -ef releases/v3/config ] && [ ! -L config.keep ] || no "config.keep should be a hard link to releases/v3/config."
[ -e releases/v2/page ] && [ ! -e releases/v2/v3 ] || no "v2 should be untouched."
@solve cd ~/work/solo/web; tar -xzf v3.tar.gz -C releases; ln -sfn releases/v3 current; ln releases/v3/config config.keep

@exam
@q Two names have the same inode number, but they're on two different disks. What do you conclude?
* They're two different files: numbers only mean something within one filesystem
- They're hard links
- One is a symlink
- The disk is damaged
= Compare the device number as well. stat shows both.

@q You can write to the folder /srv/shared, but not to the file report.txt in it, which belongs to root. Can you remove report.txt?
* Yes, because removing changes the folder, not the file
- No, never
- Only if the file is empty
- Only with the same group
= Unless the folder has the sticky bit, which you'll meet in module 7.

@q A deployment runs `rm current && ln -s releases/9 current` on a busy site. What's wrong with it?
* Between the two commands there's no current, so some visitors get an error
- ln can't link to a folder
- rm removes the release too
- Nothing
= Make the new link under another name and move it over the old one with mv -T.

@q Type the command that unpacks backup.tar.gz into the folder /restore.
~ (sudo )?tar -?x(z?v?|v?z?)f backup\.tar\.gz (-C|--directory) ?/restore/?
~ (sudo )?tar (-C|--directory) ?/restore/? -x(z?v?|v?z?)f backup\.tar\.gz
! tar -xzf backup.tar.gz -C /restore
= -C says where to go before unpacking.

@q Which command shows open files that were already removed?
* lsof +L1
- df -i
- find / -xtype l
- stat -L
= They have a link count below 1. find -xtype l finds broken symlinks.
