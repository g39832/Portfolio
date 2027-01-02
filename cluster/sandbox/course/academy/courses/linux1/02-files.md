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
log :: a file in which a program writes down what it does, line by line
package :: a program packed up with its settings and manual, ready to install

@step Stand at the top
On your own computer you probably click through folders with a mouse. On a server there's no mouse and no window with folders, only text. So you need a map in your head, and this lesson draws it.

Everything on a Linux system sits inside **one** folder. That folder contains folders, and those contain more folders, like the branches of a tree. The outermost folder has the shortest name there is: a single `/`. People call it the **root folder**, because the tree grows from there.

You know `ls` from the last module: it lists what's in a folder. Give it `/` as its argument, and it lists the top of the tree.
@run ls /
ls :: list what's in a folder
/ :: the folder to list. This one contains all the others
@see
About twenty short names, such as `etc`, `home`, `usr` and `var`. They look strange because they were chosen around 1970, when people typed on slow machines and every letter counted.

You don't have to know them all. The next steps show the three that matter most at work.

**Try it yourself:** list what's inside `home`, one level down. (It's `ls /home`, and you'll see `student`. That's you.)

@step Settings live in /etc
Every program needs to be told how to behave. A web server, for example, needs to know which pages to show. On Windows you click through a settings window. On a server, settings are **plain text files**. You read and change them like any other text, and they're nearly all in one folder: `/etc`.

That's good news. If you ever wonder "where do I change this?", you already know where to start looking.

The command below has two halves. The first lists the folder, but only the first 20 names, because there are many. The second prints one of the files.
@run ls /etc | head -20 && cat /etc/hostname
ls /etc :: list the settings folder
| head -20 :: hand the list on, and keep only the first 20 lines
&& :: if that worked, do the next command too
cat /etc/hostname :: print the file hostname, which is in the folder etc
@see
Twenty names, and then `campus`.

Look at that last line again. The name of this computer isn't hidden in some deep place. It's one word in a text file. Nearly all of Linux is like that: open a file, and there's the setting.
@ask You install a web server and want to change its settings. Where do you look first?
* /etc
- /tmp
- /home
= Settings for the whole machine belong in /etc, usually in a folder named after the program.

@step Things that grow live in /var
Some files hardly ever change. Others grow all day long. The best example is a **log**: a file in which a program writes down what it's doing, one line at a time, like a diary. A busy program can write thousands of lines an hour.

Files like these live in `/var`. The name comes from *variable*, which means "it changes".

Why keep them apart? Because a disk can fill up, and then programs stop working. When that happens, you look in `/var` first. To find out how much space a folder takes, use `du`, short for *disk usage*.
@run du -sh /var/log /var/cache /usr 2>/dev/null
du :: how much disk space do these folders take?
-s :: one total for each folder, not a line for every folder inside it
-h :: sizes that are easy to read: K for thousands of bytes, M for millions, G for billions
/var/log :: where the logs are
/var/cache :: copies that programs keep so they don't have to fetch something again
/usr :: where the installed programs are
2>/dev/null :: don't show error messages. Some folders are private, and du would complain about each one. Module 4 explains how this works
@flags fails
@see
Three lines, each with a size and a folder. Something like `8.3M` for the logs and `592M` for `/usr`.

`/usr` is the biggest here, because it holds all the programs. But its size stays the same for weeks. On a real server it's `/var` that grows, and it can go from a few megabytes to a full disk in one bad night.

@step A folder that isn't on any disk
Here's something odd. The folder `/proc` looks like any other, but none of its files are stored anywhere.

Remember the **kernel**, the core of the system. It knows everything that's going on: how long the machine has been on, how much memory is free, which programs are running. Linux needed a way to let you ask for that. The answer was to make it look like files. When you read a file in `/proc`, the kernel writes the answer at that very moment.

So you don't need a special program to ask the kernel something. `cat` is enough.
@run cat /proc/uptime && ls -ld /proc/1
cat /proc/uptime :: print how many seconds the machine has been on. That's the first number. You can ignore the second
ls -ld :: -l shows details. -d means: show the folder itself, and not what's in it
/proc/1 :: a folder about process number 1. A process is a program that's running, and each one has a number
@see
Two numbers, then one line about a folder. In that line the size is `0`, because nothing is stored.

**Try it yourself:** press the Up arrow and Enter to run it again. The first number is a little higher. No file was changed. The kernel just gave you a fresh answer.

@step Who put this file here?
You'll often find a file on a server and wonder: what is this, and may I change it? Most files came with a program when it was installed. On this system programs are installed as **packages**: one bundle with the program, its settings and its manual.

The system remembers which file came with which package, and `dpkg` is the tool that lets you ask. You can ask in both directions: from a file to its package, or from a package to its files.

Try it with `nano`, a small program for editing text.
@run dpkg -S /usr/bin/nano; dpkg -L nano | head -5
dpkg :: the tool that keeps the list of installed packages
-S /usr/bin/nano :: search: which package does this file belong to?
; :: the end of the first command. Then the second one starts
-L nano :: list: which files came with the package nano?
| head -5 :: only the first 5 lines
@see
First `nano: /usr/bin/nano`. Read it as "package: file". The package's name is in front of the colon.

Then the first files and folders of that package. One of them is `/etc/nanorc`, its settings file, exactly where you'd expect it by now.

If `dpkg -S` says *no path found*, no package brought that file. Then a person or a program made it, and nobody will bring it back if you remove it.

@step Write several lines at once
In the lab you'll write a file with several lines. You know `echo`, which prints one line. For several lines there's `printf`.

You can't press Enter in the middle of a command, because Enter starts it. So you need a sign that means "start a new line here". That sign is `\n`: a backslash and the letter n, from *new line*.

The text goes between single quotes `'...'`. They keep it together as one piece, and make sure that the shell leaves the backslashes alone.
@run printf 'red\ngreen\nblue\n' > ~/colors.txt; cat ~/colors.txt
printf '...' :: print the text between the quotes
\n :: a new line starts here
> ~/colors.txt :: don't show it, but put it into the file colors.txt in your home folder
cat ~/colors.txt :: print the file, to check what's in it
@see
Three lines: `red`, `green` and `blue`. The `\n` itself is gone, because it has become a line break.

If you see `rednngreen` or everything on one line, a backslash or a quote is missing. Look at the command closely and try again.

**Try it yourself:** make a file with four lines of your own. You can also do it with `echo`, one line at a time, with `>` for the first line and `>>` for the others.

@watch HbgzrKJvDRw :: Linux file system structure explained :: DorianDotSlash
A tour of every folder at the top, with what each one is for. Five million people learned it here.
- Which folders would you back up on a server?
- What's the difference between /bin and /sbin?
@watch p9lCbFq8IPo :: Learning the Linux file system :: Joe Collins (EzeeLinux) :: 2:47-17:55 :: extra
A calm classroom explanation, by a longtime Linux teacher.
- How does a USB stick get its place in the tree?

@read
## No drive letters
If you've used Windows, you know `C:` and `D:`. Each disk has a letter, and each has its own folders. So you always have to know which disk something is on.

Linux does it differently. There's only one tree. When you add a second disk, you choose a folder, and from then on the contents of the disk appear **in that folder**. That's called **mounting**. Say you mount a disk at `/srv/data`. When you save a file in `/srv/data`, it goes to the second disk. Everywhere else, it goes to the first.

Think of a house with one front door. When you build an extra room, it doesn't get a front door of its own. You reach it through a door in the hallway.

The good part is that programs don't have to know anything about disks. They only see folders. The other side of it is that a path doesn't tell you which disk a file is on. If you need to know, `df /srv/data` tells you (*disk free*: how much space is left on the disk behind this folder).

## The map
Who decided that settings go in `/etc`? People who make Linux systems agreed on it, and wrote it down. The agreement is called the **Filesystem Hierarchy Standard**. Thanks to that, what you learn here works on nearly every Linux server in the world.

Don't try to learn the table by heart. Read it once, and come back when you need it. The first column you'll remember by using it.

| Folder | What belongs there |
| --- | --- |
| `/etc` | Settings for this machine, as text |
| `/home` | One folder for each person |
| `/root` | The home folder of the administrator |
| `/usr` | Installed programs and their files. Managed by packages |
| `/usr/local` | Programs you installed yourself, outside the package system |
| `/var` | Data that grows: logs, and the data of databases (programs that store and look up information) |
| `/tmp` | Short-lived files. May be emptied at a restart |
| `/srv` | Data this server offers to others, like a website |
| `/opt` | Large add-on programs that keep to themselves |
| `/boot` | The kernel, and what the computer needs to start |
| `/dev` | Devices such as disks and keyboards, shown as if they were files |
| `/proc`, `/sys` | Windows into the kernel, not real files |
| `/run` | Facts about the system since it started. Gone after a restart |

You also saw `/bin` and `/sbin`. Long ago they were separate folders for commands. Today they're only **links**: signs that point to another folder, here `/usr/bin` and `/usr/sbin`. So `/bin/ls` and `/usr/bin/ls` are the same program.

## Why it's split like this
It can look random, but there's a reason for each place. Ask three questions about a file:

- **Does it change?** `/usr` changes only when you update. `/var` changes all the time.
- **Is it special to this machine?** `/etc` is. `/usr` is the same on every server with the same packages.
- **Does it need to survive a restart?** `/run` and `/tmp` don't.

Here's why that's worth knowing. Imagine that a server breaks for good, and you have to build it again on a new machine. What do you need from the old one?

- Not `/usr`. Those are programs, and you can install them again.
- The list of what was installed, so you know which programs.
- `/etc`, because nobody else has your settings.
- `/var`, `/srv` and `/home`, because that's the work people did.

So you've just made a backup plan, only by knowing the map.

## Guess first, then look
Let's test the map on a program you've never used. **nginx** (say "engine x") is a popular web server: a program that sends web pages to people's browsers. Where are its files?

Try to answer before you read on. Settings go in `/etc`, so: `/etc/nginx`. Logs go in `/var/log`: `/var/log/nginx`. And the program itself is in `/usr`: `/usr/sbin/nginx`. All three are right, and you didn't have to look anything up.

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

@q You have to change a setting of a service on this server. In which folder do you look first?
* /etc
- /usr
- /var
- /tmp
= Settings for the whole system are in /etc, mostly as plain text.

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
home folder :: the folder that belongs to you. Short: ~

@step Go somewhere
When you work in a terminal, you're always **in** some folder, like you're always in some room of a house. Commands work on that folder unless you say something else. That's called your **working directory**. (*Directory* is the older word for folder. You'll see both.)

To walk to another folder, use `cd`, short for *change directory*. It says nothing when it works. So ask `pwd`, *print working directory*, where you are now.
@run cd /srv/class && pwd
cd /srv/class :: go to the folder class, which is in the folder srv, which is at the top of the tree
&& :: if that worked, do the next command
pwd :: print the folder you're in
@see
`/srv/class`.

Look at your prompt too, the text in front of your cursor. It said `~` before, and now it says `/srv/class`. So a glance at the prompt always tells you where you are. That's a good habit before you change or remove anything.

@step Go down with a relative path
A **path** is the way to a file or folder, with a `/` between the parts. There are two kinds, and the first character tells them apart.

`/srv/class` starts with a `/`, so it counts from the top of the tree. That's an **absolute** path. It means the same place, wherever you are.

@run cd /srv/class
cd /srv/class :: an absolute path: start at the top
@see
Your prompt ends in `/srv/class$`. This command works the same from anywhere.
@then From here, go on
`reports/2025` doesn't start with a `/`. So it counts from the folder you're in. That's a **relative** path. It's shorter to type, but it only works if you're in the right place.

@run cd reports/2025
cd reports/2025 :: a relative path: from here, go into reports, and then into 2025
@see
Your prompt ends in `/srv/class/reports/2025$`. The shell joined the two: where you were, and then what you typed.

**A common mistake:** writing `cd /reports/2025` here, with a `/` in front. That means "from the top of the tree", and there's no `reports` at the top. One character makes the difference.

@step Go up and sideways
You can go down into a folder by its name. To go **up**, to the folder that contains the one you're in, you write two dots: `..`. The folder above is called the **parent**.

It helps to think of the tree:

```
/srv/class
   reports
      2025    you start here
      2026
   text
```

Start in `2025`.
@run cd /srv/class/reports/2025
cd /srv/class/reports/2025 :: go to this folder, from the top of the tree
@see
Your prompt ends in `reports/2025$`.
@then One level up
Now go to the parent, which is `reports`.
@run cd ..
cd .. :: go to the folder above this one
@see
Your prompt ends in `reports$`. The `2025` is gone from it.
@then Down into the one next door
From here, `2026` is right below you.
@run cd 2026
cd 2026 :: go down into 2026
@see
Your prompt ends in `reports/2026$`. So you went up, and down again on the other side.
@then Both in one go
You can write those two moves as one path. Read `../2025` from left to right: up, then into `2025`.
@run cd ../2025
cd ../2025 :: up to reports, then down into 2025
@see
Your prompt ends in `reports/2025$` again.
@then Look without going
A path works with any command, and not only with `cd`. Read `../../text`: up, up again, then into `text`.
@run ls ../../text
ls ../../text :: list the folder text, without going there
@see
`poem.txt` and `unix.txt`.

You're still in `2025`. `ls` only looked at the other folder. Only `cd` moves you.
@ask You're in /srv/class/logs. Which path leads to /srv/class/data?
* ../data
- ./data
- /data
- data
= Up one level to /srv/class, then into data.

@step Two shortcuts
Two trips are so common that they have a shortcut. First go somewhere else, so there's a way back.
@run cd /etc
cd /etc :: go to the settings folder
@see
Your prompt ends in `/etc$`.
@then Go home
Each person on a Linux system has a folder of their own, the **home folder**. Yours is `/home/student`. Type `cd` with nothing after it, and you're there.
@run cd
cd :: nothing after it, so: go home
@see
Your prompt shows `~`. That's the short way to write your home folder. You can use it in paths too, as in `~/work`.
@then Go back
`cd -` takes you to the folder you were in before. It's like the back button in a browser, but it only remembers one step.
@run cd -
cd - :: go back to where I was before
@see
`/etc`. It prints where it takes you, so that you're not surprised.

**Try it yourself:** type `cd -` a few times in a row. You jump back and forth between the same two folders. That's handy when you compare settings in one place with logs in another.

@step When the path is wrong
You'll get paths wrong. Everybody does, every day. So it's worth learning what that looks like while nothing is at stake.

First go home.
@run cd
cd :: go to your home folder
@see
Your prompt shows `~`.
@then Ask for something that isn't here
The folder `reports` is in `/srv/class`, and not in your home folder. Ask for it anyway.
@run ls reports
ls reports :: a relative path, so: look for reports in this folder. It isn't here
@flags fails
@see
`ls: cannot access 'reports': No such file or directory`.

Read an error in three parts. **Who** complains: `ls`. About **what**: `'reports'`. And **why**: there's no such file or directory. Nothing is broken, and nothing was changed.

@then Now with the whole way
Write the path from the top of the tree. Then it doesn't matter where you are.
@run ls /srv/class/reports
ls /srv/class/reports :: an absolute path. It works from anywhere
@see
`2024`, `2025` and `2026`.

With this error, check three things: am I in the folder I think I'm in (`pwd`)? Is there a typing mistake? Did I use capitals correctly? Linux sees `Reports` and `reports` as two different names.

@step Let the server clean up a path
Paths with many dots get hard to read. You'll find them in settings files that other people wrote. `realpath` walks the path for you, and tells you where it ends up.
@run cd /srv/class/logs && realpath ../text/poem.txt
cd /srv/class/logs :: start in the folder logs
realpath :: work out where this path leads, and print it from the top
../text/poem.txt :: up to class, into text, then the file poem.txt
@see
`/srv/class/text/poem.txt`, without any dots.

Check it by hand once. You were in `/srv/class/logs`. `..` takes you to `/srv/class`. Then `text`, and then the file. When you can do that in your head, you've understood paths.

@then A single dot
A single dot means **this folder**. In the middle of a path it does nothing. Try the same path with a dot in it.
@run realpath ../text/./poem.txt
../text/./poem.txt :: up to class, into text, stay there (that's the dot), then the file poem.txt
@see
The same answer. The dot is useful when a command wants a folder from you, and you mean the one you're in.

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

A **relative** path starts with anything else. It's joined to the folder you're in. If you're in `/srv/class`, then `text/poem.txt` means `/srv/class/text/poem.txt`. If you're in `/etc`, the same words mean `/etc/text/poem.txt`, and there's no such file.

Which one should you use? When you type, the relative one is shorter. But think of commands that run **without you**. You'll learn to write a **script**, a file with commands that run one after another. And you'll learn to let a script start by itself every night. That's called a **scheduled job**.

Such a job doesn't start in the folder you happen to be in. It starts somewhere else, often in the home folder. So a relative path that worked when you tried it leads to the wrong place at night. "It works for me, but it fails at night" is a classic, and this is often the reason. In anything that runs without you, write absolute paths.

## The special names
| Name | Means |
| --- | --- |
| `.` | this folder |
| `..` | the folder above |
| `~` | your home folder |
| `~maria` | the home folder of the user maria |
| `-` | only with `cd`: the folder you were in before |

`.` and `..` are really there, in every folder. `ls -a` shows them.

`~` is different. It doesn't exist on the disk. When you type `cat ~/notes.txt`, the shell first replaces `~` with your home folder, and then it starts `cat /home/student/notes.txt`. If you put the path in quotes, as in `"~/notes.txt"`, the shell leaves it alone. Then `cat` looks for a folder whose name is really `~`, and fails. So: no quotes around the `~`.

And what's above the top? Nothing, so the top is its own parent. `cd /..` leaves you at `/`.

## Why `./script`?
Soon you'll see commands that start with `./`, such as `./backup.sh`. Here's what that means.

When you type `ls`, the shell has to find a program with that name. It looks in a fixed list of folders, such as `/usr/bin`. The folder you're in **isn't** on that list, and that's on purpose. Suppose someone puts a harmful program in a folder that everybody uses, and calls it `ls`. You go there and type `ls` to look around. If the shell looked in your current folder first, you'd have started it.

So if you do want to run a program from the folder you're in, you have to say so. `./backup.sh` means: in **this** folder (`.`), the file `backup.sh`. It's an ordinary relative path.

## Every process has a working directory
You have a working directory, but so does every running program. (A running program is called a **process**.) A program gets it from whatever started it. You're in `/srv/class` and type `ls`. The shell starts `ls` and passes on "you're in /srv/class". That's how `ls` knows what to list, although you didn't tell it.

It also explains an error you'll see one day. You want to take a disk out of the tree again (*unmount* it), and Linux says *target is busy*. That means some program still has its working directory there. Very often it's you, in another terminal window.

## Useful tools
- `realpath poem.txt` prints the absolute path of a file.
- `basename /srv/class/logs/app.log` gives only the last part, `app.log`.
- `dirname /srv/class/logs/app.log` gives the rest, `/srv/class/logs`.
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
byte :: the unit for the size of a file. A plain letter takes one byte
compress :: store something in less space. It has to be unpacked before you can read it

@step The long list
`ls` only shows names. Often you need more: how big is this file, when was it last changed, whose is it? The option `-l` (for *long*) gives each file a line of its own, with the facts in columns.

It looks like a wall of signs at first. But it's always the same columns in the same order, so you only have to learn it once. The parts below go from left to right.
@run ls -l /srv/class/text
-rw-r--r-- :: the first character is the kind: - is a file, d is a folder. The other nine say who may read and change it. Module 7 is about those
1 :: how many names this file has. Nearly always 1. Module 3 explains it
root root :: who owns it, and which group of people it belongs to
141 :: the size in bytes. In a simple text one letter takes one byte
Dec 30 16:39 :: when the contents were last changed. Your date may be another one
poem.txt :: the name
@see
`total 8`, which is the space they take on the disk, and then a line for each of two files.

Pick the line of `unix.txt` and read it out loud: "a file, owned by root, 589 bytes, last changed on that day". If you can do that, you can read any long list.

**Try it yourself:** run `ls -l /srv/class`. The lines start with a `d` there, because those are folders.

@step Hidden files
Programs keep small settings files in your home folder. If you saw them all the time, they'd be in the way. So there's an old agreement: a file whose name starts with a **dot** is left out of the list. It isn't secret or protected. It's only out of sight.

This matters at work. "The folder is empty" is often wrong, and the file that causes the trouble is a hidden one. The option `-a`, for *all*, shows everything.
@run ls -a ~
ls -a :: list all names, also those that start with a dot
~ :: your home folder
@see
Names such as `.bashrc` and `.profile`, next to your own files. `.bashrc` holds the settings of your shell.

The first two are special: `.` is this folder and `..` is the one above it. You know them from the last lesson. They're in every folder.

You can put options together. `ls -la` is the long list with the hidden files, and it's probably the command you'll type most.

@step Read a long file
`cat` prints a whole file at once. For ten lines that's fine. For a log with thousands of lines, everything rushes past, and you only see the end.

`less` shows one screen at a time and waits for you. It takes over the whole window until you leave it with **q**. You know it already: the manual pages open in it. These keys work:

- **Space** goes one screen on, and **b** goes one back
- **G** (a capital) jumps to the end, and **g** to the start
- **/** and a word and Enter searches, and **n** goes to the next place where it's found
- **q** leaves
@run less /srv/class/logs/app.log
less :: read a file one screen at a time
/srv/class/logs/app.log :: the log of a made-up shop
@see
The first screen of a log. Each line has the same form: the date, the time, how serious it is, which part of the shop wrote it, and what happened.

**Try it yourself:** type `/ERROR` and press Enter. You jump to the first error. Press `n` a few times to see the next ones. Then `G` for the end, and `q` to leave.

If your keys seem to do nothing, you may have opened something by accident. Press `q`.
@ask Someone sends you a 4 GB log. Which tool do you open it with?
* less
- cat
- nano
= less only reads the part you look at. cat would pour 4 GB over your screen.

@step Only the start or the end
A program adds new lines at the **end** of its log. So if something broke a minute ago, the reason is in the last lines, and the first ones are old news.

`head` prints the start of a file. Without an option it prints 10 lines. With `-n` and a number you choose how many.
@run head -n 2 /srv/class/logs/app.log
head :: print the start of a file
-n 2 :: only 2 lines. n stands for number
/srv/class/logs/app.log :: the log you just read
@see
Two lines from just after midnight. That's where this log starts.
@then The end
`tail` is its twin. It prints the **end** of a file, and it has the same option.
@run tail -n 3 /srv/class/logs/app.log
tail :: print the end of a file
-n 3 :: only 3 lines
@see
Three lines from about ten in the morning. So with two short commands you know which period this log covers.

There's one more option that you'll use all the time: `tail -f` prints the end and then **keeps watching**. Each new line appears as soon as it's written. You start it, try the thing that's broken, and watch what the program says. Ctrl+C stops it.

@step What is it really?
On Windows the end of a name decides what a file is: `.jpg` is a photo. On Linux that's only a habit, to help people. You can call any file anything.

So a name can be wrong, by mistake or on purpose. `file` doesn't trust the name. It opens the file, looks at the first bytes, and recognises the kind from those. Ask it about three files at once.
@run file /bin/ls /etc/hostname /srv/class/photos/IMG_0001.jpg
file :: say what kind of file this really is
/bin/ls :: the program ls itself. Programs are files too
/etc/hostname :: the text file with the computer's name
/srv/class/photos/IMG_0001.jpg :: something that claims to be a photo
@see
Three lines, each with a file and its kind. You can ignore most of the first line.

- `ELF ... executable` is a program. ELF is the name of the format for programs on Linux.
- `ASCII text` is plain text, with ordinary letters.
- The "photo" is `ASCII text` too. So it isn't a photo at all.

That last one is why this matters. If a website lets people upload photos, somebody will upload something that only has the name of a photo.

@step Lines from the middle
How do you get lines 10 to 12 of a file? `head` only gives you the start, and `tail` only the end. But you can join them.

You've used the sign `|` before. It's called a **pipe**. It takes what the command on the left prints, and gives it to the command on the right, as if it came from a file.

So do it in two moves: take the first 12 lines, and of **those** keep only the last 3.
@run head -n 12 /srv/class/logs/app.log | tail -n 3
head -n 12 :: the first 12 lines of the log
| :: don't show them, but hand them on
tail -n 3 :: of the 12 lines it gets, keep the last 3: numbers 10, 11 and 12
@see
Three lines, from about nine to twelve minutes past midnight.

How many do you keep? Count: from 10 up to and including 12 is three lines, and not two. It's last minus first, plus one. People get this wrong all the time.

**Try it yourself:** print lines 20 to 25. (It's `head -n 25 /srv/class/logs/app.log | tail -n 6`.)

@step Read a compressed file
A text can be stored in less space by writing repeated parts only once. That's called **compressing**, and on Linux the usual tool for it is `gzip`. Old logs and manual pages are kept that way.

First ask what kind of file this is.
@run file /usr/share/man/man1/ls.1.gz
file :: what kind of file is this?
/usr/share/man/man1/ls.1.gz :: the manual page of ls, as it's stored on the disk
@see
`gzip compressed data`. So you can't read it directly. `cat` would show a mess of odd signs.
@then Unpack it while you read
`zcat` unpacks a file while it prints, and leaves the file as it is.

There's also a new sign here. You know `>`, which puts output **into** a file. `<` is the other direction: it takes a file and feeds its contents **to** a command.
@run zcat < /usr/share/man/man1/ls.1.gz | head -5
zcat :: unpack something that gzip compressed, and print it
< :: give the contents of this file to the command
| head -5 :: only the first 5 lines
@see
Five readable lines, such as `.SH NAME` and `ls \- list directory contents`. This is the text that `man ls` shows you. The signs with a dot in front tell it how to lay out the page.

Why the `<`? When you give `zcat` a file's name, it insists that the name ends in `.gz`. With `<` it only gets the contents and never sees the name. So it works for any file. You'll need that in the lab.

@step All the facts at once
`ls -l` shows a selection. If you want everything the system knows about one file, use `stat`. You'll need it when you have to find out what happened to a file: when did it last change, and whose is it?

A file has more than one time. **Modify** is when the contents changed. **Change** is when the contents or the facts changed, for example the owner. **Access** is when somebody last read it. Two of these names sound the same, and nearly everybody mixes them up at first.
@run stat /srv/class/text/poem.txt
stat :: show everything the system knows about this file, except its contents
@see
Several lines. `Size` is the one you know from `ls -l`. The word `Access` comes twice, and that's confusing. The first one, with `Uid` and `Gid` on the same line, says who may use the file, and who its owner and group are. The second one, with a date, is a time: when it was last read. `Modify` and `Change` are below it. `Birth` is when the file was made here.

Don't learn the rest now. Just remember that `stat` exists, and that it shows more than one time.

@watch Z56Jmr9Z34Q :: The Missing Semester, lecture 1 (2020): flags and permissions of files :: MIT :: 17:04-22:14
Reading the long list from left to right, with the reasons behind it.
- What do the first ten characters of a line stand for?
@watch ISJ44S5sZu8 :: Linux file system structure explained, from / to /usr :: WhiteboardDoodles :: extra
A drawn explanation that repeats the last lessons in pictures.
- Pause at each folder and say what kind of files you'd expect.

@read
## A file is contents plus facts
Think of a letter in an envelope. What's written in the letter is one thing. What's on the envelope is another: who it's from, and when it was sent.

Linux keeps those apart too. The **contents** are what's in the file, and `cat` shows them. The facts about the file are its **metadata**: its size, its owner, who may read it, and when it changed. `ls -l` shows some of them, and `stat` shows them all.

So you can change one without the other. Give a file a new owner, and not a letter of its contents changes.

## Which date?
The date in `ls -l` is when the **contents** last changed. That's the one you need nearly every time: "was this settings file touched today?"

`stat` shows two more. *Access* is when it was last read, and isn't exact. *Change* also moves when only the facts change, such as the owner. It is **not** when the file was made.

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

## Watching a log that gets replaced
A log can't grow forever, or the disk would fill up. So servers clean up, often once a night: `app.log` is renamed to something like `app.log.1`, and a new, empty `app.log` is started.

What happens if you were watching with `tail -f`? It holds on to the **file** it opened, and that's now called `app.log.1`. Nothing is written there any more. Your screen stays still, and you think all is quiet, while the new file fills with errors.

`tail -F`, with a capital, follows the **name**. When a new `app.log` appears, it switches over. For real logs, always use the capital.

## Names don't decide
On Windows, `.exe` makes something a program. On Linux the end of the name has no such power. A script called `backup` works as well as one called `backup.sh`. People still write the ending, so that others see what it is.

How does Linux know, then? Most kinds of files start with a few typical bytes, like a signature. A gzip file always starts with the same two, and so does a real photo. The kernel looks at the first bytes to see how to run a program, and `file` does the same to tell you what something is.

This matters for safety. Suppose your website lets people upload a photo. Someone uploads a harmful script, and calls it `photo.jpg`. The name looks fine. `file` tells you the truth.

## Careful with binary files
A **binary file** isn't made for people to read: a program, a photo, a compressed file. What happens if you `cat` one anyway?

The terminal tries to show every byte as a letter. You get rows of odd signs and maybe some beeps. Worse, a few of those bytes mean something to the terminal, such as "change the letters". Afterwards even your prompt may look wrong.

Don't worry, nothing is broken. Type `reset` and press Enter, even if you can't see what you're typing. The terminal starts fresh.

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

@q `ls` shows nothing in a folder, but a program reads its settings from there. What do you run?
* ls -a, because a name that starts with a dot is left out
- ls -l, because it shows more columns
- cat, because it lists every file
- file, because the folder is broken
= Settings files often start with a dot. `ls -la` shows them with all the facts.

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
- `ls -l` shows when the contents last changed.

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
Until now you've looked at files. Now you'll change things, so first make a place where nothing matters: a folder called `kitchen`.

`mkdir` makes a folder (*make directory*). The `-p` means that it's also fine if the folder is there already.
@run mkdir -p ~/work/kitchen
mkdir -p :: make this folder, and the ones above it if they're missing
~/work/kitchen :: the new folder, in your folder work
@see
Nothing. On Linux, silence means that it worked. You only hear something when it didn't.
@then Go into it
You've made the folder, but you're not in it yet. Go there, so that you can use short names from now on.
@run cd ~/work/kitchen
cd ~/work/kitchen :: go into the folder kitchen
@see
Your prompt now ends in `~/work/kitchen$`.
@then Make a folder in the folder
You're in `kitchen` now. So a short name is enough, and the new folder lands right here.
@run mkdir -p drawer
mkdir -p drawer :: make the folder drawer, inside the folder you're in
@see
Nothing, so it worked.
@then Make two empty files
`touch` makes an empty file. You won't need empty files often, but they're perfect for practice. One command can take several names.
@run touch fork spoon
touch :: make an empty file
fork spoon :: two names, so you get two files
@see
Nothing again.
@then Look at the result
Three silent commands. Now see what they did.
@run ls -l
ls -l :: the long list of the folder you're in
@see
Three lines. `drawer` starts with a `d`, so it's a folder. `fork` and `spoon` start with a `-`, and their size is `0`, because nothing is in them.

@step Copy
`cp` copies a file. It always needs two words: **what** to copy, and then **where to**. The target is always last.

Start with the simplest kind: a copy right next to the original, with a new name.
@run cd ~/work/kitchen && cp fork fork-2
cd ~/work/kitchen :: make sure you're in the kitchen
cp fork fork-2 :: copy the file fork. The copy is called fork-2
@see
Nothing, so it worked.
@then Copy into a folder
Now the target is a folder. Then the copy goes **inside** it, and keeps its name.

Write a `/` after the name of a folder. It isn't always needed, but it says clearly "I mean the folder", to the computer and to anybody who reads your command.
@run cp fork drawer/
cp fork :: copy the file fork
drawer/ :: into the folder drawer
@see
Nothing again.
@then Look in both places
How many forks are there now? `ls` can list two folders at once. Remember that a dot means "this folder".
@run ls . drawer
ls :: list
. :: this folder
drawer :: and the folder drawer
@see
Two lists, each with the folder's name above it. Under `.:` you see `drawer`, `fork`, `fork-2` and `spoon`. Under `drawer:` there's another `fork`.

So there are three forks. They're separate files. If you change one, the others stay as they are.

@step Move is also rename
Moving a file works like copying, but the original is gone afterwards: `mv`, then what, then where to.

Move the spoon into the drawer.
@run cd ~/work/kitchen && mv spoon drawer/
cd ~/work/kitchen :: make sure you're in the kitchen
mv spoon drawer/ :: drawer is a folder, so the spoon moves into it
@see
Nothing, so it worked.
@then Rename a file
You may look for a command to rename a file. There isn't a simple one, because you don't need it. Giving a file a new name is the same as moving it to another name in the same folder. So `mv` does both.

@run mv fork-2 big-fork
mv fork-2 big-fork :: there's no folder called big-fork, so the file gets that as its new name
@see
Nothing again.
@then Look in both places
See what the two moves did.
@run ls . drawer
ls . drawer :: list this folder, and the drawer
@see
`fork-2` is gone from the first list, and `big-fork` is there. The `spoon` is now under `drawer:`.

If you run this a second time, you get `cannot stat 'fork-2': No such file or directory`. That's right: there's no `fork-2` any more. The words *cannot stat* only mean "I can't find it".
@ask What happens with `mv notes.txt old.txt` if old.txt already exists?
* old.txt is replaced, without a question
- mv stops with an error
- You get old.txt and old-1.txt
= mv and cp overwrite silently. -i makes them ask, and -n makes them refuse.

@step See how something gets lost
The answer to that last question is so important that you should see it happen once, with files that don't matter.

First a file with something valuable in it.
@run cd ~/work/kitchen && echo "my only copy" > plan.txt
cd ~/work/kitchen :: make sure you're in the kitchen
echo "my only copy" > plan.txt :: make the file plan.txt with this text in it
@see
Nothing. The file is made.
@then A second file
Now another file, with other text.
@run echo "shopping" > list.txt
echo "shopping" > list.txt :: make the file list.txt
@see
Nothing. You now have two files.
@then Move one onto the other
Give the second file the name of the first. That name is taken. Think for a moment before you press Run: will it ask you? Will you have two files afterwards, or one?
@run mv list.txt plan.txt
mv list.txt plan.txt :: rename list.txt to plan.txt, a name that already exists
@see
Nothing. No question and no warning.
@then What's left?
Look into `plan.txt`. It used to say *my only copy*.
@run cat plan.txt
cat plan.txt :: what's in it now?
@see
`shopping`. The text *my only copy* is gone, and there's no undo.

Two options protect you. With `-i` (*interactive*) the command asks first: type `y` for yes or `n` for no. With `-n` (*no clobber*) it never replaces anything. Both work with `cp` and with `mv`.

**Try it yourself:** run `echo new > other.txt`, and then `mv -i other.txt plan.txt`. Answer with `n`, and check that both files are still there.

@step Remove, after a look
`rm` removes a file (*remove*). There's no recycle bin on a server. What you remove is gone, and only a backup brings it back.

So build one habit now: **look first, then remove.** Run `ls` with exactly the names you want to remove.
@run cd ~/work/kitchen && ls -d drawer
cd ~/work/kitchen :: make sure you're in the kitchen
ls -d drawer :: the look. -d shows the folder itself, and not what's in it
@see
`drawer`. That's the one, and only that one.
@then Now remove it
To remove a folder you need `-r`, for *recursive*: the folder, everything in it, and everything in the folders inside it.
@run rm -r drawer
rm :: remove
-r :: a folder, with everything in it
drawer :: this one
@see
Nothing. There's no "are you sure?" either.
@then Check
Is it gone, and is the rest still there?
@run ls
ls :: list what's left
@see
The list, without `drawer`.

You'll see people write `rm -rf` on the internet. The `f` means *force*: never ask, and don't show errors. Leave it off. The messages it hides are the ones that would have warned you.

@step Several files, one folder
You don't need one command for each file. To try that, first make a folder to put things in.
@run cd ~/work/kitchen && mkdir -p table
cd ~/work/kitchen :: make sure you're in the kitchen
mkdir -p table :: make the folder table
@see
Nothing, so it worked.
@then Three files
Make three empty files with one command.
@run touch plate-1 plate-2 cup
touch plate-1 plate-2 cup :: three names, so three files
@see
Nothing again.
@then Move them all at once
Give `mv` or `cp` as many names as you like. The **last** word is the target, and it must be a folder, because several files can't all get one name.
@run mv plate-1 plate-2 cup table/
mv :: move
plate-1 plate-2 cup :: these three files
table/ :: into the last one, the folder
@see
Nothing. They moved.
@then Look on the table
Did all three arrive?
@run ls table
ls table :: list what's in the folder table
@see
`cup`, `plate-1` and `plate-2`. `ls` puts them in the order of the alphabet.

If you forget the folder at the end, as in `mv plate-1 plate-2 cup`, you get `target 'cup': Not a directory`. That tells you `mv` took the last name as the target.

@step Copy a whole folder
`cp` refuses to copy a folder, unless you add `-r` (*recursive*), which takes along everything inside.

@run cd ~/work/kitchen && cp -r /srv/class/text new-dates
cd ~/work/kitchen :: make sure you're in the kitchen
cp -r :: copy a folder with everything in it
/srv/class/text :: the source: a folder with two files
new-dates :: the target. It doesn't exist yet, so the copy gets this name
@see
Nothing, so it worked.
@then Copy it, and keep the dates
Files carry facts with them: the date of the last change, and who may read them. With `-r` the copies get today's date, as if they were new.

With `-a`, for *archive*, the copies keep those facts. Make a second copy that way.
@run cp -a /srv/class/text old-dates
cp -a :: copy the folder too, and keep the dates and permissions as they were
old-dates :: the name of this copy
@see
Nothing again.
@then Compare the dates
Now put the two copies next to each other, and look at the column with the date.
@run ls -l new-dates old-dates
ls -l :: the long list
new-dates old-dates :: of both folders
@see
The same two files, twice. Under `new-dates:` the date is the present moment. Under `old-dates:` it's the date of the originals.

So use `-a` when you copy a folder to keep it safe. You'll need it in the lab.

**Careful:** if you run this command twice, you get `new-dates/text`. The second time the target exists, so the copy goes **inside** it.

@step When they refuse
Sometimes these commands say no. Beginners often read that as "I broke something". It's the opposite: the command noticed a problem and stopped **before** doing anything.

Make a folder to try it with.
@run cd ~/work/kitchen && mkdir -p box
cd ~/work/kitchen :: make sure you're in the kitchen
mkdir -p box :: make the folder box
@see
Nothing, so it worked.
@then Try to remove it like a file
Use `rm` without `-r`, as if `box` were a file. This goes wrong on purpose.
@run rm box
rm box :: remove box. But it's a folder
@flags fails
@see
`rm: cannot remove 'box': Is a directory`. `rm` alone only removes files. This protects you. If you mean it, use `rm -r`.
@then Try to copy it like a file
The same mistake, with `cp`.
@run cp box box-2
cp box box-2 :: copy box. But it's a folder
@flags fails
@see
`cp: -r not specified; omitting directory 'box'`. *Omitting* means "I'm leaving it out". Nothing was copied.
@then Was anything broken?
Two errors. Look whether the folder is still there.
@run ls -d box
ls -d box :: show the folder itself
@see
`box`. It's still there, unharmed.

A third message you'll see soon is `Permission denied`. It means that the file belongs to somebody else. Don't fight it. Module 7 explains who may do what.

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

For copying folders, prefer `cp -a`. With plain `-r` the copies have today's date. With `-a` (archive) they keep their dates and permissions. They can only keep their **owner** if the administrator makes the copy, because you can't make files in somebody else's name.

## The slash at the end
This is a small thing that causes big surprises.

`cp report.txt archive` does two different things. If a folder `archive` exists, the copy goes inside. If it doesn't, you get a **file** called archive. 

Imagine the second case. You think your reports are safe in a folder. You copy the next report the same way, and it **replaces** the first one, because `archive` is only a file.

Write `archive/`, with the slash, and that can't happen. It says "this must be a folder". If there's no such folder, `cp` stops with an error, and you know at once.

## Why mv is instant
Moving a huge file within one disk takes no time at all. That's strange, if you think of carrying something heavy.

But a folder doesn't really **contain** its files. It's more like the index of a book: a list of names, and where on the disk each file is. When you move a file, its name is crossed out in one list and written in another. The contents stay exactly where they are.

Moving it to **another** disk is really a copy followed by a remove, so it takes as long as a copy. And if it's interrupted, you can end up with half a file on the other side. So for something big and important: copy it first, check that the copy is complete, and only then remove the original.

## Removing safely
Now you can also guess what `rm` does. It crosses the name out of the list. The contents are still on the disk for a while, but the space is marked as free, and sooner or later something else is written over it. In practice, treat it as gone.

Habits that prevent accidents:

- **Look with `ls` first,** using exactly the same pattern.
- **Use full paths** for anything important, or run `pwd` first.
- **Move instead of remove.** Rename `data` to `data.old`, wait a week, then delete it.
- **Never type a space by accident.** `rm -r project /` with a space means two things: remove `project`, and also remove `/`, which is the whole system. (Today `rm` refuses to remove `/`. But it doesn't refuse `project /home`.)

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
Imagine a folder with 300 log files, and you want to copy them all. You won't type 300 names. You describe them: "everything that ends in .log".

For that there are **wildcards**, signs that stand for other characters. The most important one is the star, `*`. It stands for any characters, and any number of them, even none. So `*.txt` means: anything at all, and then `.txt`.
@run ls /srv/class/reports/2025/*.txt
/srv/class/reports/2025/ :: look in this folder
*.txt :: every name that ends in .txt
@see
Four files, `q1.txt` to `q4.txt`.

There are more files in that folder. **Try it yourself:** run `ls /srv/class/reports/2025` without the star. You'll see names that end in `.bak` too. They didn't fit the pattern, so they were left out.

The star can stand anywhere: `q1*` is everything that starts with q1, and `*data*` is everything with data somewhere in it.

@step See what the shell does
Here's the idea that makes this whole lesson clear. Who turns `*.txt` into a list of names? You might think that `ls` does. In fact the **shell** does it, before `ls` even starts. It looks in the folder, finds the names that fit, and writes them into your command. `ls` only gets the finished list and never sees a star.

You can watch it. `echo` prints the words it's given. So put `echo` in front of a command, and you see what the shell made of it, while nothing happens.
@run cd /srv/class/reports && echo rm */q1.*
echo :: only print the words that come after it. So rm isn't run here. It's just a word
*/q1.* :: in every folder here (that's the first star), every name that starts with q1. (and then the second star)
@see
`rm 2024/q1.bak 2024/q1.txt 2025/q1.bak 2025/q1.txt 2026/q1.bak 2026/q1.txt`

Nothing was removed. But this is exactly what `rm` would have been given: six files. Did you mean to remove the `.txt` files too? If not, you've just saved them.

Looking at what a command would do, without doing it, is called a **dry run**. Do one before every `rm` with a star.
@ask Who turns `*.txt` into file names?
* The shell, before the command starts
- The command, such as ls
- The kernel
= The command only ever sees the finished list.

@step One character, or a choice
Sometimes the star is too generous. If you want `IMG_0001` to `IMG_0009` but not `IMG_0010`, you need something more exact.

The sign `?` stands for **exactly one** character, whatever it is.
@run cd /srv/class/photos && ls IMG_000?.jpg
cd /srv/class/photos :: go to the folder with the photos
IMG_000?.jpg :: IMG_000, then one character, then .jpg
@see
`IMG_0001.jpg` to `IMG_0009.jpg`. `IMG_0010.jpg` isn't there, because it starts with IMG_00**1** and not IMG_000.
@then A choice
Square brackets also stand for one character, but it must be one of those between them. `[12]` means "a 1 or a 2".
@run ls IMG_000[12].jpg
IMG_000[12].jpg :: IMG_000, then a 1 or a 2, then .jpg
@see
Two names: `IMG_0001.jpg` and `IMG_0002.jpg`.
@then Two choices
You can use the brackets twice. Before you press Run, say which names you expect.
@run ls IMG_00[01][12].jpg
IMG_00[01][12].jpg :: IMG_00, then a 0 or a 1, then a 1 or a 2, then .jpg
@see
Four names: 0001, 0002, 0011 and 0012. Two choices times two choices makes four.

You can also give a range: `[0-9]` is any digit, and `[a-z]` is any small letter.

@step When nothing fits
What does the shell do if no name fits your pattern? First see one that does fit.
@run cd /srv/class/text && ls *.txt
cd /srv/class/text :: go to this folder
*.txt :: every name that ends in .txt
@see
`poem.txt` and `unix.txt`.
@then Now one that fits nothing
There are no `.pdf` files here. So the shell can't fill anything in. It leaves the pattern as you typed it, star and all, and passes that on.
@run ls *.pdf
*.pdf :: no file here ends in .pdf
@flags fails
@see
`ls: cannot access '*.pdf': No such file or directory`.

Read the error again. `ls` is looking for a file whose name is really `*.pdf`, with a star in it. When you see a star in an error message, the meaning is always the same: **nothing fitted**. Check that you're in the right folder, and that the ending is right.

@step Quotes switch it off
Sometimes the shell should keep its hands off your star. First see again what it normally does.
@run cd /srv/class/text && echo *.txt
cd /srv/class/text :: go to this folder
echo *.txt :: no quotes. The shell fills in the names
@see
`poem.txt unix.txt`. The star is gone. `echo` only got the names.
@then The same, in quotes
Put the word in quotes, and the shell passes it on exactly as it is.
@run echo "*.txt"
echo "*.txt" :: in quotes. The shell leaves it alone
@see
`*.txt`, with the star.

You used quotes before, for a name with a space in it. It's the same rule: quotes tell the shell "this is one word, leave it as it is".

When do you need that? When the star is meant for the **command**, and not for the shell. Some programs, such as `find` in module 5, do their own searching and want to get the pattern itself.

@step Make a list of words
The signs until now **find** names that exist. Braces `{...}` are different. They **write out** words, and it doesn't matter whether such files exist. So they're made for creating things.

First a folder to work in.
@run mkdir -p ~/work/globs && cd ~/work/globs
mkdir -p ~/work/globs :: make the folder
cd ~/work/globs :: and go into it
@see
Your prompt ends in `~/work/globs$`.
@then See what braces do
Give a list with commas and no spaces, and you get one word for each. Look at it with `echo` first, so nothing is made yet.
@run echo site/{css,js,img}
echo :: only print what the shell makes of this
site/{css,js,img} :: site/ with each of the three words behind it
@see
`site/css site/js site/img`. One word became three.
@then Make the folders
Now put `mkdir -p` in front of the same list.
@run mkdir -p site/{css,js,img}
mkdir -p site/{css,js,img} :: gets three names, so it makes three folders
@see
Nothing, so it worked.
@then A series of numbers
With two dots you get a series: `{1..5}` is 1, 2, 3, 4, 5.
@run touch site/page-{1..5}.html
touch :: make empty files
site/page-{1..5}.html :: page-1.html, page-2.html, and so on up to 5
@see
Nothing again.
@then Look at all of it
You typed two short commands. Count what came out.
@run ls site
ls site :: list the folder site
@see
Three folders and five pages.

**Try it yourself:** two lists in one word give every combination. Run `echo {a,b}-{1,2}` and you get `a-1 a-2 b-1 b-2`. You'll use that in the lab.

**Careful:** no space inside the braces. `{css, js}` with a space isn't a list, and you'd get folders with odd names.

@step Clean up with a pattern
Programs often leave files behind that nobody needs, and cleaning them up is a normal job. It's also how people lose work: one pattern that fits a little more than they thought.

So do it the way you'd do it at work. First some files to throw away, and one to keep.
@run cd ~/work/globs && touch note-{1..4}.tmp keep.txt
cd ~/work/globs :: go to your practice folder
touch note-{1..4}.tmp keep.txt :: four files to throw away, and one to keep
@see
Nothing, so it worked.
@then Look what the pattern fits
Before you remove anything, run the pattern with `ls`. These are the files that would go.
@run ls *.tmp
ls *.tmp :: every name that ends in .tmp
@see
The four `.tmp` files, and not `keep.txt`. So the pattern is right.
@then Remove them
Press the Up arrow, and only change `ls` into `rm`. That way the pattern stays **the same**.
@run rm *.tmp
rm *.tmp :: remove the files you just looked at
@see
Nothing. They're gone.
@then Check
Is the one you wanted to keep still there?
@run ls
ls :: what's left?
@see
A list without the `.tmp` files, and with `keep.txt` still in it.

**Careful:** `rm *.tmp` removes files that end in .tmp. `rm * .tmp`, with a space after the star, means "remove everything here, and also a file called .tmp". One space, and the folder is empty.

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

You won't need the last one often. By default Linux doesn't understand it, and `shopt -s globstar` switches it on. (`shopt` stands for *shell options*, settings of your shell.)

Two limits of the star are worth remembering:

- **It stays in one folder.** `/srv/*/logs` fits `/srv/class/logs`. It doesn't fit `/srv/class/old/logs`, because a star never stands for a `/`.
- **It skips hidden files.** `rm *` leaves every name that starts with a dot. So a folder that you "emptied" may not be empty. Look with `ls -a`.

## The shell does it, and why that matters
You type `ls *.txt` and press Enter. This is what happens, in order:

1. The shell reads your line and sees a star.
2. It looks in the folder and finds `a.txt` and `b.txt`.
3. It writes those names in place of the pattern. Your line is now `ls a.txt b.txt`.
4. Only now does it start `ls`.

So `ls` never sees a star.

Four things follow from that:

- **It works with every command,** even ones that know nothing about patterns.
- **No match leaves the pattern as it is.** `ls *.xyz` with no such file gives `cannot access '*.xyz'`. The star itself was passed on.
- **Quotes switch it off.** `ls "*.txt"` looks for a file whose name is really `*.txt`. Sometimes you want that: `find . -name "*.txt"` needs the quotes, so that find gets the pattern and not the shell's list.
- **Names can bite.** Imagine a file with the odd name `-rf`. With `rm *` the shell fills in that name too, and `rm` can't tell it from the option `-rf`. Write `rm ./*`, and every name starts with `./`, so none of them can look like an option.

## Too many files
The shell writes all the names into your command, and a command can't be endlessly long. In a folder with a million files, `rm *` fails with *Argument list too long*. Nothing is wrong with the files or with `rm`. The line was simply too long for the kernel. You then need a tool that takes the names one by one, and doesn't need them all on one line. That's `find`, and you'll learn it in module 5.

## Globs are not regular expressions
A pattern for file names, like `*.txt`, is called a **glob**. In module 4 you'll meet another kind of pattern, the **regular expression**, for finding things **in a text**. They look alike and use the same star, but it means something else there. You don't need to know more now. Only remember, when you get there, that they're two different things: globs for file names, regular expressions for text.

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

@q The shop has been failing for two minutes, and its log has two million lines. What do you type first?
* tail -n 50 app.log
- cat app.log
- head -n 50 app.log
- file app.log
= New lines are added at the end, so that's where the reason is.

@q In a folder with a million files `rm *` says "Argument list too long". What's true?
* The shell's finished list is longer than the kernel accepts for one command
- rm can only remove 1000 files
- The disk is full
- You need sudo
= Use a tool that handles names one after another, such as find -delete.
