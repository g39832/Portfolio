@module files :: Files and folders
How Linux arranges everything in one tree, and how to move around, look, make, copy and remove without accidents.
@goals
- Move anywhere in the tree with absolute and relative paths
- Say what belongs in /etc, /var, /usr, /home, /tmp and /proc
- Handle many files at once with wildcards, safely

@lesson tree :: One tree for everything :: 45
@goals
- Name the main folders and say what belongs in each
- Guess where a program keeps its settings, its logs and its data
- Explain why Linux has no drive letters
@big Linux has one tree of folders that starts at `/`. Every disk, every file and every device hangs somewhere on that tree.
@like A city map. There's one map, with districts that each have a purpose. You don't look for a hospital in the harbour.
@words
root folder :: the top of the tree, written as /
directory :: another word for folder. Linux people say directory
path :: the way to a file, like /etc/hostname
standard :: an agreement on what goes where, so every Linux looks alike

@step Stand at the top
List the top of the tree.
@run ls /
/ :: the root folder, the start of every path
@see
About twenty short names. They're old: `usr`, `etc` and `bin` have meant the same since the 1970s.

@step Settings live in /etc
Nearly every program on the server keeps its settings in `/etc`, as plain text you can read.
@run ls /etc | head -20 && cat /etc/hostname
/etc :: settings for this machine
/etc/hostname :: a settings file with one word in it
@see
A list of settings files, then `campus`. The computer's own name is just text in a file.
@ask You install a web server and want to change its settings. Where do you look first?
* /etc
- /tmp
- /home
= Settings for the whole machine belong in /etc, usually in a folder named after the program.

@step Things that grow live in /var
Logs, databases and mail change all day. They live in `/var`, from *variable*.
@run du -sh /var/log /var/cache /usr 2>/dev/null
du -sh :: how much space does this take, in total, for humans
2>/dev/null :: throw error messages away (you'll learn how in module 4)
@see
`/usr` is the biggest: it holds the installed programs. It hardly changes. `/var` is the part that can fill a disk.

@step A folder that isn't on any disk
`/proc` looks like a folder with files. In fact the kernel makes up its contents at the moment you look.
@run cat /proc/uptime && ls -ld /proc/1
/proc/uptime :: how many seconds the machine has been on
ls -ld :: `-l` shows the details, and `-d` shows the folder itself and not what's in it
/proc/1 :: a folder about the process with number 1. A process is a running program
@see
A number of seconds, and a folder. Run it again, and the number has grown. No disk was involved.

@step Who put this file here?
Nearly every file outside your home folder came with a package. `dpkg` knows which one.
@run dpkg -S /usr/bin/nano; dpkg -L nano | head -5
dpkg -S FILE :: which package does this file belong to? S is for search
dpkg -L PACKAGE :: the other way round: which files came with this package? L is for list
@see
`nano: /usr/bin/nano`. The package's name is in front of the colon. Then the first files and folders of that package.

@step Write several lines at once
Some labs want a file with several lines. `printf` starts a new line wherever you write `\n`.
@run printf 'red\ngreen\nblue\n' > ~/colors.txt; cat ~/colors.txt
printf '...' :: print this text. Put it in single quotes
\n :: here a new line begins
@see
Three lines. You can also use `echo` once per line, with `>` for the first and `>>` for the others.

@watch HbgzrKJvDRw :: Linux file system structure explained :: DorianDotSlash
A tour of every folder at the top, with what each one is for. Five million people learned it here.
- Which folders would you back up on a server?
- What's the difference between /bin and /sbin?
@watch p9lCbFq8IPo :: Learning the Linux file system :: Joe Collins (EzeeLinux) :: 2:47-17:55 :: extra
A calm classroom explanation, by a longtime Linux teacher.
- How does a USB stick get its place in the tree?

@read
## No drive letters
On Windows each disk has a letter. On Linux there's one tree, and a disk is attached to a folder in it. That's called **mounting**. A second disk might appear at `/srv/data`, and to every program it's just a folder.

This means a path doesn't tell you which disk a file is on. `df /srv/data` does. You'll do more with this in module 9.

## The map
The layout is written down in the **Filesystem Hierarchy Standard**. You don't need to know it by heart, but these are worth learning now:

| Folder | What belongs there |
| --- | --- |
| `/etc` | Settings for this machine, as text |
| `/home` | One folder for each person |
| `/root` | The home folder of the administrator |
| `/usr` | Installed programs and their files. Managed by packages |
| `/usr/local` | Programs you installed yourself, outside the package system |
| `/var` | Data that grows: logs, databases, queues |
| `/tmp` | Short-lived files. May be emptied at a restart |
| `/srv` | Data this server offers to others, like a website |
| `/opt` | Large add-on programs that keep to themselves |
| `/boot` | The kernel and what's needed to start |
| `/dev` | Devices, shown as files |
| `/proc`, `/sys` | Windows into the kernel, not real files |
| `/run` | Facts about the system since it started. Gone after a restart |

`/bin` and `/sbin` used to be separate folders for commands. On modern systems they're only links to `/usr/bin` and `/usr/sbin`.

## Why it's split like this
The split follows three questions:

- **Does it change?** `/usr` changes only when you update. `/var` changes all the time.
- **Is it special to this machine?** `/etc` is. `/usr` is the same on every server with the same packages.
- **Does it need to survive a restart?** `/run` and `/tmp` don't.

This is useful at work. To rebuild a server you need its package list, its `/etc`, and its data in `/var`, `/srv` and `/home`. Everything in `/usr` can be downloaded again. A good backup plan starts from exactly that thought.

## Guess first, then look
Take the web server nginx. Without looking anything up you can now guess: settings in `/etc/nginx`, logs in `/var/log/nginx`, the program in `/usr/sbin/nginx`. All three guesses are right.

To be sure, ask the package system. `dpkg -L name` lists every file a package installed, and `dpkg -S /path/to/file` tells you which package a file belongs to.

@lab
@setup mk $W/tree
@task Where does it belong?
You get five things. For each, write the folder where it belongs by the standard, in `~/work/tree/places.txt`. One folder per line, in this order:

1. the settings of an installed program
2. a log file
3. a program that came with a package
4. a file you need for ten minutes
5. the pages of a website this server offers
@hint Use the table in the reading. The answers are top-level folders like /home, except you may go one level deeper for number 3.
@hint Number 5 is /srv.
@hint Write them with printf '/etc\n...\n' > ~/work/tree/places.txt, with the other folders in place of the dots.
@check
f $W/tree/places.txt
mapfile -t a < <(sed 's:/*[[:space:]]*$::' $W/tree/places.txt)
[ "${a[0]}" = /etc ] || no "Line 1 isn't right yet."
[[ "${a[1]}" =~ ^/var(/log)?$ ]] || no "Line 2 isn't right yet."
[[ "${a[2]}" =~ ^/usr(/bin)?$ ]] || no "Line 3 isn't right yet."
[ "${a[3]}" = /tmp ] || no "Line 4 isn't right yet."
[ "${a[4]}" = /srv ] || no "Line 5 isn't right yet."
@solve printf '/etc\n/var/log\n/usr\n/tmp\n/srv\n' > ~/work/tree/places.txt
@task Ask the package system
Which package does the file `/usr/bin/top` belong to? Save the package's name in `~/work/tree/package.txt`.
@hint You did this in Start, with nano.
@hint dpkg -S /usr/bin/top. The name is the part before the colon.
@check is $W/tree/package.txt procps
@solve dpkg -S /usr/bin/top; echo procps > ~/work/tree/package.txt

@quiz
@q A server's disk is full. Which folder is the most likely cause?
* /var
- /etc
- /boot
- /proc
= Logs, databases and caches grow in /var. /proc takes no disk space at all.

@q Why do files in /proc have a size of 0 but still have contents?
* The kernel makes up the contents when you read them
- They're empty until a restart
- They're compressed
- They belong to another user
= There's no file on a disk. Reading it asks the kernel a question.

@q You're rebuilding a broken server. Which folder do you NOT need from the backup?
* /usr
- /etc
- /home
- /srv
= /usr comes back when you install the same packages. The others hold things that exist only here.

@q Type the folder where a program that you compiled and installed yourself should go.
~ /usr/local/?(bin/?)?
~ /opt/?
! /usr/local
= /usr/local is kept free for you. The package system never touches it.

@q A second disk is mounted at /srv/data. What does a program that writes to /srv/data/a.txt notice?
* Nothing. It's just a folder
- It must first choose the disk
- It needs the disk's letter
- It must run as root
= Mounting hides the disk behind a folder. That's the point of one tree.

@remember
- One tree, starting at `/`. Disks hang on folders.
- Settings in `/etc`, growing data in `/var`, programs in `/usr`, people in `/home`.
- `dpkg -L` lists a package's files, `dpkg -S` finds a file's package.

@lesson paths :: Paths and moving around :: 40
@goals
- Use absolute and relative paths, and choose the right one
- Read and write paths with `.`, `..` and `~`
@big A path that starts with `/` always means the same place. Any other path starts from the folder you're standing in.
@like Directions. "10 Main Street" works from anywhere. "Second door on the left" only works from where you are now.
@words
absolute path :: starts with /, and works from anywhere
relative path :: doesn't start with /, and counts from where you are
working directory :: the folder you're in now
parent :: the folder one level up, written as ..

@step Go somewhere
Go to the class folder, and check where you are.
@run cd /srv/class && pwd
cd :: change directory: go to a folder
pwd :: print where you are
@see
`/srv/class`. Your prompt changed too.

@step Go down with a relative path
No `/` at the start now, so it counts from where you are.
@run cd /srv/class && cd reports/2025 && pwd
reports/2025 :: the folder reports in here, then 2025 inside it
@see
`/srv/class/reports/2025`.

@step Go up and sideways
`..` means one level up. You can use it in the middle of a path.
@run cd /srv/class/reports/2025 && cd ../2026 && pwd && ls ../../text
../2026 :: up one level, then down into 2026
../../text :: up two levels, then into text
@see
`/srv/class/reports/2026`, then the two files in the text folder.
@ask You're in /srv/class/logs. Which path leads to /srv/class/data?
* ../data
- ./data
- /data
- data
= Up one level to /srv/class, then into data.

@step Two shortcuts
`cd` alone takes you home. `cd -` takes you back to the folder you were in before.
@run cd /etc && cd && pwd && cd -
cd :: with nothing after it: go to your home folder
cd - :: go back to the previous folder
@see
`/home/student`, then `/etc`, because the last command took you back there.

@step Let the server clean up a path
`realpath` works out where a path really leads, and prints the full, clean version.
@run cd /srv/class/logs && realpath ../text/./poem.txt && tail -1 ../text/poem.txt
realpath :: turn any path into a clean absolute one
. :: this folder. It changes nothing, so `text/./poem.txt` is the same as `text/poem.txt`
tail -1 :: only the last line of the file
@see
`/srv/class/text/poem.txt`, without dots. Then the poem's last line.

@watch Z56Jmr9Z34Q :: The Missing Semester, lecture 1 (2020): navigation :: MIT :: 10:16-17:04
The lecturer moves around the tree live, and shows how the shell finds programs.
- What are `.` and `..` really?
- Which is safer in a script, an absolute or a relative path?
@watch BNL3qBN9pP0 :: Navigating the Linux filesystem :: Learn Linux TV :: extra
The same ground, slower, with many examples. Good if you want to see it twice.
- Watch the prompt while the folder changes.

@read
## Two kinds of path
An **absolute** path starts with `/`. It gives the full way from the top, so it means the same thing from anywhere, for anyone.

A **relative** path starts with anything else. The shell and every other program join it to the current folder. If you're in `/srv/class`, then `text/poem.txt` means `/srv/class/text/poem.txt`.

Neither is better. Relative paths are short, and handy when you type. Absolute paths are safe in scripts and scheduled jobs, because you can't be sure which folder those start in. Many "works for me, fails at night" problems come from a relative path in a scheduled job.

## The special names
| Name | Means |
| --- | --- |
| `.` | this folder |
| `..` | the folder above |
| `~` | your home folder |
| `~maria` | the home folder of the user maria |
| `-` | only with `cd`: the folder you were in before |

`.` and `..` are real entries in every folder. `ls -a` shows them. `~` is different: the shell replaces it with your home folder before the command starts. That's why `"~/notes"` in quotes doesn't work. The quotes stop the shell from replacing it.

The top is its own parent. `cd /..` leaves you at `/`.

## Why `./script`?
When you type a bare word such as `ls`, the shell looks in a fixed list of folders. The folder you're in isn't on that list, on purpose. Otherwise someone could leave a program called `ls` in a shared folder and wait for you to run it.

So to run a program in the current folder, you say where it is: `./script`. That's a relative path with `.` as its first part.

## Every process has a working directory
The current folder isn't a thing of the shell only. The kernel keeps one for **every** running program, and a program gets it from whatever started it. That's how `ls` knows what to list.

It also explains something you'll run into: you can't unmount a disk while some program is "standing" in a folder on it. The error is *target is busy*, and the cause is often your own second terminal.

## Useful tools
- `realpath file` prints the absolute path of something.
- `basename /srv/class/logs/app.log` gives `app.log`, and `dirname` gives the folder part.
- `tree -L 2 /srv/class` draws a folder, two levels deep.

@lab
@setup mk $W/paths/deep/down/here $W/paths/other; own $W/paths
@task Write it relative
Imagine you're in `~/work/paths/deep/down/here`. What's the **relative** path to `~/work/paths/other`? Save that path (one line) in `~/work/paths/relative.txt`.
@hint Go there and try it with ls before you write it down.
@hint You need to go up three times.
@hint echo ../../../other > ~/work/paths/relative.txt
@check
f $W/paths/relative.txt; p="$(tr -d '[:space:]' < $W/paths/relative.txt)"
case "$p" in /*|~*) no "That's an absolute path. A relative path doesn't start with / or ~." ;; esac
[ "$(cd $W/paths/deep/down/here && realpath "$p" 2>/dev/null)" = "$W/paths/other" ] || no "From deep/down/here that path doesn't lead to other."
@solve echo ../../../other > ~/work/paths/relative.txt
@task Untangle a path
Someone wrote `/srv/class/logs/../reports/./2025/../2024/q3.txt`. Save the clean absolute path in `~/work/paths/clean.txt`. Then save the file's second line (its total) in `~/work/paths/total.txt`.
@hint realpath does the first part for you.
@hint tail -1 prints the last line of a file.
@check
is $W/paths/clean.txt /srv/class/reports/2024/q3.txt; is $W/paths/total.txt "$(sed -n 2p /srv/class/reports/2024/q3.txt)"
@solve realpath /srv/class/logs/../reports/./2025/../2024/q3.txt > ~/work/paths/clean.txt; tail -1 /srv/class/reports/2024/q3.txt > ~/work/paths/total.txt

@quiz
@q You're in /home/student/work. What does the path notes/today.txt mean?
* /home/student/work/notes/today.txt
- /notes/today.txt
- /home/student/notes/today.txt
- It isn't a valid path
= It doesn't start with /, so it counts from the current folder.

@q A nightly job runs `cp data.csv backup/` and fails, but the same line works when you type it. What's the best first guess?
* The job starts in a different folder, so the relative paths lead somewhere else
- cp doesn't work at night
- The file is too big
- Jobs can't use cp
= Use absolute paths in anything that runs without you.

@q Type the shortest command that takes you to your home folder.
~ cd
! cd
= With no argument, cd goes home. `cd ~` works as well, but it's longer.

@q Why doesn't the shell run a program in the current folder when you type only its name?
* For safety: someone could plant a program named ls in a shared folder
- Because it's slow
- Because scripts need sudo
- It does, on every Linux
= You have to say where it is, with ./name.

@q You're in /var/log/nginx. Which command takes you to /var/lib?
* cd ../../lib
- cd ../lib
- cd lib
- cd ./../lib
= Two levels up is /var. One level up is only /var/log.

@remember
- Starts with `/`: absolute. Anything else: from where you are.
- `..` is up, `~` is home, `cd -` is back.
- In scripts and scheduled jobs, use absolute paths.

@lesson look :: Looking at files :: 45
@goals
- Read every column of `ls -l`
- Choose between cat, less, head and tail
- Find out what a file really is, whatever its name says
@big Before you change a file, look at it: how big, how old, whose, what kind, and what's inside.
@like Reading the label before you open the jar.
@words
metadata :: facts about a file, such as its size and owner. Not its contents
hidden file :: a file whose name starts with a dot. ls leaves it out
timestamp :: a stored date and time
binary file :: a file that isn't text, such as a program or a photo

@step The long list
Every column has a meaning. The parts below go from left to right.
@run ls -l /srv/class/text
-rw-r--r-- :: the kind of file and who may do what (module 7)
1 :: how many names this file has (module 3)
root root :: the owner, and the group
a number :: the size in bytes
a date :: when the contents last changed
@see
Two files, `poem.txt` and `unix.txt`. The first character is `-` for a normal file. A folder has a `d` there.

@step Hidden files
A name that starts with a dot is left out of the normal list. Settings files in your home folder use this to stay out of the way.
@run ls -a ~
-a :: all: show names that start with a dot too
@see
Extra names such as `.bashrc` and `.profile`, and also `.` and `..`.

@step Read a long file
`cat` is fine for short files. For long ones use `less`: it opens at once, even if the file is huge. Space goes on, `/word` searches, `G` jumps to the end, `q` leaves.
@run less /srv/class/logs/app.log
less :: read a file one screen at a time
@see
The first screen of a log. Search it with `/ERROR` and press `n` a few times. Then `q`.
@ask Someone sends you a 4 GB log. Which tool do you open it with?
* less
- cat
- nano
= less only reads the part you look at. cat would pour 4 GB over your screen.

@step Only the start or the end
New lines are added at the **end** of a log, so that's where the news is.
@run head -n 2 /srv/class/logs/app.log; echo ...; tail -n 3 /srv/class/logs/app.log
head -n 2 :: the first 2 lines
tail -n 3 :: the last 3 lines
@see
The oldest two lines and the newest three. `tail -f file` keeps watching and prints new lines as they arrive. Ctrl+C stops it.

@step What is it really?
On Linux the end of a name (`.txt`, `.jpg`) is only a habit. `file` looks inside.
@run file /bin/ls /etc/hostname /srv/class/photos/IMG_0001.jpg
file :: say what kind of file this is, by looking at its contents
@see
A program (ELF), a text file, and a "photo" that is really just text. The name said .jpg, and the contents say otherwise.

@step Lines from the middle
`head` gives the start and `tail` the end. Join them with `|`, and you get a piece from the middle.
@run head -n 12 /srv/class/logs/app.log | tail -n 3
head -n 12 :: the first 12 lines
| tail -n 3 :: of those 12, only the last 3: lines 10, 11 and 12
@see
Three lines, from the middle of the file's beginning.

@step Read a compressed file
Manual pages are stored compressed, to save space. `cat` would show garbage. `zcat` unpacks while it reads.
@run file /usr/share/man/man1/ls.1.gz; zcat < /usr/share/man/man1/ls.1.gz | head -5
zcat :: like cat, for files that were compressed with gzip
< :: the opposite of >. It gives the file's contents to the command
@see
`gzip compressed data`, then the first lines of the page behind `man ls`. Without the `<`, zcat insists on a name that ends in `.gz`. With it, it only gets the contents and doesn't see the name.

@watch Z56Jmr9Z34Q :: The Missing Semester, lecture 1 (2020): flags and permissions of files :: MIT :: 17:04-22:14
Reading the long list from left to right, with the reasons behind it.
- What do the first ten characters of a line stand for?
@watch ISJ44S5sZu8 :: Linux file system structure explained, from / to /usr :: WhiteboardDoodles :: extra
A drawn explanation that repeats the last lessons in pictures.
- Pause at each folder and say what kind of files you'd expect.

@read
## A file is contents plus facts
Linux keeps two things about a file apart: the contents, and the facts about it. `cat` shows the first, and `ls -l` and `stat` show the second.

`stat file` shows everything the system knows: size, owner, permissions, and three or four times.

## Three clocks
| Time | Changes when | See it with |
| --- | --- | --- |
| mtime (modify) | the contents change | `ls -l` |
| ctime (change) | the contents **or the facts** change, such as the owner | `ls -lc` |
| atime (access) | the file is read | `ls -lu` |

People often read ctime as "creation time". It isn't. It's the time of the last change to the file's facts.

Two practical notes. Atime isn't exact on most servers: writing down every read would be slow, so Linux only updates it now and then. And mtime can be set to anything with `touch -d`, so it proves nothing about who did what. Ctime can't be set that easily, which is why investigators look at it.

## Choosing a tool
| You want | Use |
| --- | --- |
| a short file, or to join files | `cat` |
| to read around in a long file | `less` |
| the start | `head` |
| the end | `tail` |
| to watch a log live | `tail -f`, or `less` and then press F |
| the facts | `ls -l`, `stat` |
| to know what kind of file it is | `file` |
| to count lines | `wc -l` |

`tail -F` (capital) is the better choice for real logs. Servers rename a log now and then and start a new one. With `-f` you keep watching the old file, in silence. With `-F` you follow the name.

## Names don't decide
Windows opens a file by the end of its name. Linux mostly doesn't care. A script called `backup` is as good as `backup.sh`. The kernel looks at the first bytes to decide how to run a program, and `file` uses the same trick.

This matters for safety. An uploaded "photo.jpg" can be a script. Check with `file`, not with your eyes.

## Careful with binary files
If you `cat` a program, the terminal gets bytes that aren't text, and some of them are instructions to the terminal. The screen fills with odd signs. Nothing is broken. Type `reset` and press Enter, even if you can't see what you type.

@lab
@setup
mk $W/look
[ -e $W/look/mystery ] || { gzip -c /srv/class/text/poem.txt > $W/look/mystery; }
[ -e $W/look/.secret-note ] || echo "the hidden word is: lighthouse" > $W/look/.secret-note
own $W/look
@task The hidden note
There's a hidden file in `~/work/look`. Find it, read it, and save the hidden word in `~/work/look/word.txt`.
@hint ls -a ~/work/look shows names that start with a dot. Then read it with cat, with the dot in the name.
@check is $W/look/word.txt lighthouse
@solve echo lighthouse > ~/work/look/word.txt
@task The mystery file
What is `~/work/look/mystery` really? Save the **first two words** that `file` says about it in `~/work/look/kind.txt`. Then find a way to read its text, and save the poem in `~/work/look/poem.txt`.
@hint file ~/work/look/mystery
@hint It's compressed, like the manual page in Start.
@hint zcat < ~/work/look/mystery > ~/work/look/poem.txt
@check
is $W/look/kind.txt "gzip compressed"; is $W/look/poem.txt "$(cat /srv/class/text/poem.txt)"
@solve cd ~/work/look; echo "gzip compressed" > kind.txt; zcat < mystery > poem.txt
@task The middle of a file
Save lines 100 to 105 of `/srv/class/logs/app.log` (6 lines) in `~/work/look/middle.txt`. Use only `head` and `tail`, joined with `|`.
@hint First take the first 105 lines. Then take the last 6 of those.
@hint head -n 105 FILE | tail -n 6
@check is $W/look/middle.txt "$(sed -n 100,105p /srv/class/logs/app.log)"
@solve head -n 105 /srv/class/logs/app.log | tail -n 6 > ~/work/look/middle.txt

@quiz
@q In `ls -l`, a line starts with `d`. What is it?
* A folder
- A deleted file
- A document
- A device
= The first character is the kind: - is a normal file, d a directory, l a link.

@q You change only the owner of a file. Which time changes?
* ctime
- mtime
- atime
- none
= The contents stayed the same, so mtime doesn't move. The facts changed, and that's ctime.

@q Type the command that prints the last 20 lines of app.log.
~ tail (-n ?20|-20|--lines=20) (\./)?app\.log
! tail -n 20 app.log
= tail shows the end, and -n says how many lines.

@q You're watching a log with `tail -f`. At midnight the log is renamed and a new one starts. What do you see after that?
* Nothing new, because you're still watching the old file. tail -F would follow the name
- The new log, automatically
- An error, and tail stops
- Both logs
= -f holds on to the open file. -F checks the name again and again.

@q A file is called report.pdf, but `file` says "ASCII text". What do you believe?
* The contents: it's text, whatever the name says
- The name: it's a PDF
- Neither
- It depends on the user
= The name is only a label. file looks at the bytes.

@remember
- `ls -la` for the list, `stat` for all facts, `file` for what it really is.
- `less` for long files, `tail -F` for live logs.
- ctime is the change of the facts, not the creation time.

@lesson make :: Making, copying, moving and removing :: 45
@goals
- Make, copy, move and remove files and whole folders
- Explain why there is no undo, and work in a way that doesn't need one
@big Five short commands do nearly all the work with files. None of them asks "are you sure?", so you look first.
@like A sharp kitchen knife. Quick and simple, and you watch your fingers.
@words
recursive :: do it for the folder and everything inside it
overwrite :: replace what was there, without keeping it
source and target :: what you copy, and where to
dry run :: look at what a command would do, without doing it

@step Make a place to work
`-p` makes the folders in between as well, and doesn't complain if they're there already.
@run mkdir -p ~/work/kitchen/drawer && cd ~/work/kitchen && touch fork spoon && ls -l
mkdir -p :: make a folder, with its parents if needed
touch :: make an empty file (or update the time of one that's there)
@see
A folder `drawer` and two files with size 0.

@step Copy
The last word is the target. If the target is a folder, the copy goes inside it.
@run cd ~/work/kitchen && cp fork drawer/ && cp fork fork-2 && ls . drawer
cp fork drawer/ :: copy into a folder. The / at the end makes your meaning clear
cp fork fork-2 :: copy to a new name
@see
`fork` now exists in both places, and there's a `fork-2`.

@step Move is also rename
There's no rename command. Moving a file to another name in the same folder is the same thing.
@run cd ~/work/kitchen && mv fork-2 big-fork && mv spoon drawer/ && ls . drawer
mv A B :: move A to B, or give A the name B
@see
`fork-2` is gone and `big-fork` is there. The spoon is in the drawer now.
@ask What happens with `mv notes.txt old.txt` if old.txt already exists?
* old.txt is replaced, without a question
- mv stops with an error
- You get old.txt and old-1.txt
= mv and cp overwrite silently. -i makes them ask, and -n makes them refuse.

@step Remove, after a look
There's no bin to get things back from. So first run the same pattern with `ls`, read the list, and only then use `rm`.
@run cd ~/work/kitchen && ls -d drawer && rm -r drawer && ls
ls -d drawer :: show the folder itself: is this the right one?
rm -r :: remove a folder and everything in it
@see
Only `big-fork` and `fork` are left.

@step Several files, one folder
Give `mv` as many names as you like. The last word is the folder they go into.
@run cd ~/work/kitchen && mkdir -p table && touch plate-1 plate-2 cup && mv plate-1 plate-2 cup table/ && ls table
mv A B C table/ :: move A, B and C into the folder table
@see
`cup`, `plate-1` and `plate-2`, all in `table`.

@step Copy a whole folder
A folder needs `-r`, or `cp` refuses. The copies get today's date. With `-a`, they keep the original dates and permissions.
@run cd ~/work/kitchen && cp -r /srv/class/text new-dates && cp -a /srv/class/text old-dates && ls -l new-dates old-dates
cp -r :: copy a folder with everything in it
cp -a :: the same, and keep all facts: dates, permissions, links (archive)
@see
The same two files twice. In `new-dates` the time is now. In `old-dates` it's the time of the originals.

@watch Z56Jmr9Z34Q :: The Missing Semester, lecture 1 (2020): working with files :: MIT :: 22:14-26:58
mv, cp, rm and mkdir in five minutes, with the common mistakes.
- What does rm do to a folder if you leave out -r?
@watch sWbUDq4S6Y8 :: Introduction to Linux: file operations :: freeCodeCamp :: 247:51-271:11 :: extra
A chapter from a six-hour course that goes over the same ground. Use it as a second teacher.
- Which way of explaining works better for you?

@read
## The five commands
| Command | Does | Options worth knowing |
| --- | --- | --- |
| `touch` | makes an empty file, or updates its time | `-d` sets a date |
| `mkdir` | makes a folder | `-p` parents too |
| `cp` | copies | `-r` folders, `-a` folders with all facts kept, `-i` ask |
| `mv` | moves or renames | `-i` ask, `-n` never overwrite |
| `rm` | removes | `-r` folders, `-i` ask, `-f` never ask |

For copying folders, prefer `cp -a`. Plain `-r` makes files that belong to you, with today's date. `-a` (archive) keeps owner, permissions, times and links.

## The trailing slash
`cp report.txt archive` does two different things. If a folder `archive` exists, the copy goes inside. If it doesn't, you get a **file** called archive. Write `archive/` and you can't be surprised: when the folder is missing, you get an error in place of a mystery.

## Why mv is instant
Moving a 50 GB file within one disk takes no time. Only its entry in the folder changes. The contents stay where they are.

Moving it to **another** disk is really a copy followed by a remove, so it takes as long as a copy. If it's interrupted, you can end up with half a file on the other side. For big moves between disks, engineers use `rsync` (module 12), check the result, and then remove the original.

## Removing safely
`rm` doesn't erase the contents. It removes the name. When no name is left, the space is marked as free, and sooner or later something else is written there. In practice: gone.

Habits that prevent accidents:

- **Look with `ls` first,** using exactly the same pattern.
- **Use full paths** for anything important, or run `pwd` first.
- **Move instead of remove.** Rename `data` to `data.old`, wait a week, then delete it.
- **Never type a space by accident.** `rm -r project /` with a space means two things: `project`, and the whole system. (Modern `rm` refuses `/`, but it won't refuse `/home`.)
- **Watch out for empty variables in scripts.** `rm -r "$DIR/"*` with an empty `DIR` starts at `/`. You'll learn the guard for that in module 11.

> `rm -rf` is a habit to avoid. `-f` hides the errors that would have warned you. Use `-r`, read what it says, and add `-f` only if you know why.

@lab
@setup
mk $W/make
[ -e $W/make/.ready ] || { mk $W/make/desk; for x in letter-jan letter-feb bill-jan bill-feb photo1 photo2; do echo "$x" > $W/make/desk/$x.txt; done; touch $W/make/.ready; own $W/make; }
@task Tidy the desk
`~/work/make/desk` is a mess. Make the folders `letters`, `bills` and `photos` inside `desk`, and move each file to its place.
@hint cd to the desk first. Then you can use short names.
@hint mv letter-jan.txt letter-feb.txt letters/
@check
cd $W/make/desk || no "The desk folder is gone. Press Set up again."
[ "$(ls letters 2>/dev/null | xargs)" = "letter-feb.txt letter-jan.txt" ] || no "letters should hold the two letters."
[ "$(ls bills 2>/dev/null | xargs)" = "bill-feb.txt bill-jan.txt" ] || no "bills should hold the two bills."
[ "$(ls photos 2>/dev/null | xargs)" = "photo1.txt photo2.txt" ] || no "photos should hold the two photos."
[ -z "$(find . -maxdepth 1 -type f)" ] || no "There are still loose files on the desk."
@solve cd ~/work/make/desk; mkdir -p letters bills photos; mv letter-* letters/; mv bill-* bills/; mv photo?.txt photos/
@task An exact copy
Copy the folder `/srv/class/reports` to `~/work/make/reports`, so that the files keep their **original dates**.
@hint Plain -r gives the copies today's time. You saw the other option in Start.
@hint cp -a /srv/class/reports ~/work/make/
@check
f $W/make/reports/2025/q2.txt
[ "$(find /srv/class/reports -type f | wc -l)" = "$(find $W/make/reports -type f | wc -l)" ] || no "Some files are missing, or there are extra ones."
[ "$(stat -c %Y /srv/class/reports/2025/q2.txt)" = "$(stat -c %Y $W/make/reports/2025/q2.txt)" ] || no "The files are there, but their dates changed."
@solve cp -a /srv/class/reports ~/work/make/reports

@quiz
@q There's no folder called backup. What does `cp notes.txt backup` do?
* It makes a file called backup
- It makes a folder and puts the copy inside
- It fails
- It asks you
= Write backup/ with a slash and you get an error in that case, which is what you'd want.

@q Why is moving a huge file within one disk instant?
* Only its name in the folder changes
- Linux compresses it first
- It happens later in the background
- The file is kept in memory
= The contents don't move. To another disk, they must be copied.

@q Type the command that copies the folder site to site-old and keeps owners, permissions and dates.
~ cp (-a|-pr|-rp|-p -r|-r -p|--archive|-Rp|-pR) (\./)?site/? (\./)?site-old/?
! cp -a site site-old
= -a stands for archive.

@q Which habit protects you best before `rm`?
* Run ls with exactly the same pattern and read the list
- Add -f so it doesn't stop halfway
- Use sudo
- Run it twice
= You see what would be removed. That's a free dry run.

@q `mv old.log new.log` when new.log already exists:
* replaces new.log without asking
- asks first
- fails
- adds old.log to the end of new.log
= Use -i to be asked, or -n to never overwrite.

@remember
- `cp -a` keeps the facts. `mv` also renames. `rm -r` removes a folder for good.
- Overwriting and removing never ask. Look first with `ls`.
- When unsure, rename it to `.old` and remove it next week.

@lesson globs :: Many files at once :: 45
@goals
- Choose files with `*`, `?` and `[...]`
- Make lists of names with `{...}`
- Explain why the shell, and not the command, expands a pattern
@big A pattern like `*.log` stands for every name that fits. The shell writes out the full list before the command starts.
@like A roll call. You say "everyone in the red team, please" and the names are filled in for you.
@words
wildcard :: a sign that stands for other characters
glob :: a pattern with wildcards, like *.txt
expand :: replace a pattern by the names that fit
brace expansion :: write one word with a list in it, and get many words

@step The star
`*` fits any number of characters, even none.
@run ls /srv/class/reports/2025/*.txt
*.txt :: every name that ends in .txt
@see
Four names. The `.bak` files are left out.

@step See what the shell does
Put `echo` in front of any command, and you see the line after the shell has filled in the names. It's the best dry run there is.
@run cd /srv/class/reports && echo rm */q1.*
echo :: print the words it gets, and do nothing else
*/q1.* :: in every folder here, names that start with q1.
@see
`rm 2024/q1.bak 2024/q1.txt 2025/q1.bak ...`. Nothing was removed. You saw exactly what `rm` would have been given.
@ask Who turns `*.txt` into file names?
* The shell, before the command starts
- The command, such as ls
- The kernel
= The command only ever sees the finished list.

@step One character, or a choice
`?` fits exactly one character. `[...]` fits one character from a set.
@run cd /srv/class/photos && ls IMG_000?.jpg && ls IMG_00[01][12].jpg
? :: exactly one character
[01] :: a 0 or a 1
[12] :: a 1 or a 2
@see
First 0001 to 0009. Then only 0001, 0002, 0011 and 0012.

@step Make a list of words
Braces aren't a pattern. They write words out, whether or not the files exist. That makes them good for **making** things.
@run mkdir -p ~/work/globs && cd ~/work/globs && mkdir -p site/{css,js,img} && touch site/page-{1..5}.html && ls site
{css,js,img} :: three words, one for each
{1..5} :: 1 2 3 4 5
@see
Three folders and five pages, from two short commands.

@watch kgII-YWo3Zw :: The Missing Semester, lecture 2: globbing :: MIT :: 17:12-22:19
Globs and braces together, with the kind of commands you'll really type.
- What's the difference between `{a,b}` and `[ab]`?
- How do they convert a picture without typing its name twice?
@watch gsucx2W-9sg :: Bash wildcards go way beyond the asterisk :: You Suck at Programming :: extra
Two minutes on the less known ones.
- Which of these have you not seen before?

@read
## The patterns
| Pattern | Fits |
| --- | --- |
| `*` | any characters, or none |
| `?` | exactly one character |
| `[abc]` | one of a, b or c |
| `[a-z]`, `[0-9]` | one from a range |
| `[!abc]` | one character that is **not** a, b or c |
| `{one,two}` | not a pattern: writes both words |
| `**` | folders at any depth, after `shopt -s globstar` |

A star doesn't cross a `/`. `/srv/*/logs` looks one level deep. And a star doesn't fit names that start with a dot, so `rm *` leaves `.git` and other hidden files alone.

## The shell does it, and why that matters
When you type `ls *.txt`, the program `ls` never sees a star. The shell looks in the folder, finds `a.txt` and `b.txt`, and starts `ls a.txt b.txt`.

Four things follow from that:

- **It works with every command,** even ones that know nothing about patterns.
- **No match leaves the pattern as it is.** `ls *.xyz` with no such file gives `cannot access '*.xyz'`. The star itself was passed on.
- **Quotes switch it off.** `ls "*.txt"` looks for a file whose name is really `*.txt`. Sometimes you want that: `find . -name "*.txt"` needs the quotes, so that find gets the pattern and not the shell's list.
- **Names can bite.** A file called `-rf` in a folder will be filled in by `rm *` and read as an option. `rm ./*` is safer, because every name then starts with `./`.

## Too many files
There's a limit to how long a command line may be, about 2 MB. In a folder with a million files, `rm *` fails with *Argument list too long*. The limit is in the kernel, not in `rm`. The fix is a tool that works through names bit by bit, such as `find` with `-delete` (module 5).

## Globs are not regular expressions
In module 4 you'll meet regular expressions, for searching **text**. They use some of the same signs with other meanings. In a glob `*` alone means "anything". In a regular expression, `*` means "the thing before me, any number of times". Keep them apart: globs are for file names, regular expressions are for text.

@lab
@setup
mk $W/globs/inbox
[ -e $W/globs/.ready ] || { cd $W/globs/inbox; touch app-{01..12}.log web-{01..06}.log notes.txt todo.TXT data-{a..e}.csv; touch $W/globs/.ready; own $W/globs; }
@task Pick with a pattern
In `~/work/globs/inbox`, make a folder `first`, and move `app-01.log` to `app-09.log` into it with **one** `mv`. Leave app-10, 11 and 12 where they are.
@hint What do 01 to 09 have in common that 10 to 12 don't?
@hint mv app-0?.log first/
@check
cd $W/globs/inbox
[ "$(ls first 2>/dev/null | wc -l)" = 9 ] && [ -e first/app-09.log ] || no "first should hold app-01 to app-09."
[ "$(ls app-*.log 2>/dev/null | xargs)" = "app-10.log app-11.log app-12.log" ] || no "app-10, 11 and 12 should still be in inbox."
@solve cd ~/work/globs/inbox; mkdir -p first; mv app-0?.log first/
@task Build with braces
Make this under `~/work/globs/shop`: the folders `dev`, `test` and `prod`, and in each of them the folders `config`, `data` and `logs`. Use one `mkdir`.
@hint Two pairs of braces in one word give every combination: {a,b}/{1,2} makes a/1, a/2, b/1 and b/2.
@hint mkdir -p ~/work/globs/shop/{dev,test,prod}/{config,data,logs}
@check
[ "$(cd $W/globs/shop 2>/dev/null && find . -mindepth 2 -type d | wc -l)" = 9 ] || no "I expect 9 folders at the second level."
for a in dev test prod; do for b in config data logs; do [ -d $W/globs/shop/$a/$b ] || no "$a/$b is missing."; done; done
@solve mkdir -p ~/work/globs/shop/{dev,test,prod}/{config,data,logs}

@quiz
@q Which names fit `log-?.txt`?
* log-7.txt
- log-10.txt
- log-.txt
- log-1.txt.bak
= ? stands for exactly one character, no more and no less.

@q You run `rm *` in a project folder. Which file survives?
* .env
- env.txt
- README
- a file with a space in its name
= A star doesn't fit names that start with a dot.

@q What does `echo {a,b}{1,2}` print?
~ a1 a2 b1 b2
! a1 a2 b1 b2
= Every combination, in order. The files don't need to exist.

@q `find . -name *.log` acts strangely, but `find . -name "*.log"` is fine. Why?
* Without quotes the shell fills in the names from this folder before find starts
- find can't read stars
- Quotes make it faster
- .log is a special word
= find needs to get the pattern itself.

@q How do you see what `rm data-[a-c]*` would remove, without removing anything?
* Put echo or ls in place of rm
- Add -f
- Run it with sudo first
- There's no way
= echo prints the list the shell made.

@remember
- `*` anything, `?` one character, `[...]` one from a set, `{...}` writes words out.
- The shell fills in names before the command runs. `echo` shows you the result.
- Quote a pattern when the command, not the shell, should get it.

@solo Sort the delivery
`~/work/solo/delivery` holds files from three machines. Make a folder for each machine (`web`, `db`, `cache`) inside `delivery`, and move each machine's `.log` files into it. Everything that isn't a `.log` file must be gone at the end, except the three folders. Hidden files count too.
@setup
rm -rf $W/solo/delivery; mk $W/solo/delivery; cd $W/solo/delivery
touch web-{1..4}.log db-{1..3}.log cache-{1..2}.log web-1.tmp db-9.bak "old notes.txt" .leftover; own $W/solo
@check
cd $W/solo/delivery || no "delivery is gone"
[ "$(ls web | wc -l)/$(ls db | wc -l)/$(ls cache | wc -l)" = 4/3/2 ] || no "The logs aren't all in their folders."
[ "$(ls -A | sort | xargs)" = "cache db web" ] || no "Something is still lying around."
@solve cd ~/work/solo/delivery; mkdir web db cache; mv web-*.log web/; mv db-*.log db/; mv cache-*.log cache/; rm *.tmp *.bak "old notes.txt" .leftover

@exam
@q A program writes temporary files that must be gone after a restart, and facts such as its process number. Which folder is made for that?
* /run
- /var
- /etc
- /usr
= /run is kept in memory and starts empty at each boot.

@q You're in /srv/app/current. `cd ../releases/42` works. What's the absolute path of where you are now?
~ /srv/app/releases/42/?
! /srv/app/releases/42
= .. from /srv/app/current is /srv/app.

@q `cp -r project backup` ran twice. The first time there was no folder backup. What do you have now?
* backup holds a copy, and also a folder backup/project with a second copy
- backup, replaced by the new copy
- An error the second time
- Two folders, backup and backup-1
= The second time backup existed, so the copy went inside it. This surprises people every week.

@q A log's mtime says it was last changed in 2019, but its ctime is ten minutes ago. What fits?
* Someone changed its facts, or set the mtime by hand, ten minutes ago
- The clock is broken
- The file was read ten minutes ago
- It was created ten minutes ago, for certain
= ctime moves when owner, permissions, name count or times are changed. Reading only touches atime.

@q In a folder with a million files `rm *` says "Argument list too long". What's true?
* The shell's finished list is longer than the kernel accepts for one command
- rm can only remove 1000 files
- The disk is full
- You need sudo
= Use a tool that handles names one after another, such as find -delete.
