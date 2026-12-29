@module what :: What Linux is
Where Linux came from, what its parts are, and how to talk to it and ask it for help.
@goals
- Explain what a kernel, a distribution, a terminal and a shell each do
- Read any command and say which part is the program, the options and the arguments
- Find the answer to a question in the manual, without a search engine

@lesson story :: The story of Unix and Linux :: 45
@goals
- Say who made Unix and Linux, and why
- Explain the Unix idea of small tools that work together
- Explain what free and open source software means in practice
@big Linux is a free operating system that runs most of the world's servers. Its ideas come from Unix, made in 1969.
@like A family recipe. Unix wrote it, many people cooked from it, and Linux is the version anyone may copy, change and share.
@words
Unix :: the operating system from Bell Labs (1969) that Linux copies its ideas from
Linux :: a free system that behaves like Unix, started by Linus Torvalds in 1991
server :: a computer whose job is to answer other computers
source code :: the text a programmer writes, before it becomes a program
open source :: software whose source code anyone may read, change and share

@step Meet your server
This course has its own Linux server, called **campus**. It's yours. You can break it, and get a new one with one command.

Ask it what it's running.
@run cat /etc/os-release | head -4
cat :: print a file on the screen
/etc/os-release :: the file where a Linux system writes its own name
| head -4 :: only show the first 4 lines
@see
The name **Debian GNU/Linux** and a version number. Debian is one kind of Linux.

@step Where the name comes from
Now ask for the name of the system's core.
@run uname -s && uname -r
uname :: print the system's name
-s :: the name of the core
-r :: its version (release)
&& :: then do the next one, if the first worked
@see
`Linux`, then a version such as `7.0.0`. This number is the core's version, not Debian's.
@ask Debian has a version number and so does the core. Why two numbers?
* They are two different things: the core, and the whole system built around it
- One of them is out of date
- One is for phones
= The core (the kernel) is made by one project. Debian packs it together with thousands of other programs. The next lesson is about this.

@step Old ideas, still here
The class folder has a short text about the people who made Unix. Read it.
@run cat /srv/class/text/unix.txt
/srv/class :: a folder of files made for this course
@see
Three short paragraphs. Look for the line about garden hose. You'll use that idea every day.

@watch tc4ROCJYbm0 :: AT&T Archives: The UNIX Operating System (1982) :: Bell Labs, with Ken Thompson, Dennis Ritchie and Brian Kernighan :: 0:00-17:12
The people who made Unix explain it themselves. Everything they show still works on your server today.
- What problem were they trying to solve with small programs?
- Watch Kernighan join programs together. What does the output of one become?
@watch ECCr_KFl41E :: The early days of Unix at Bell Labs :: Brian Kernighan, Princeton University (linux.conf.au 2022) :: 8:35-25:51 :: extra
The longer history, from someone who was in the room.
- Why did Bell Labs leave the Multics project?
- What made it easy to move Unix to other computers?
@watch o8NPllzkFhE :: The mind behind Linux :: Linus Torvalds (TED) :: 0:00-7:26 :: extra
How a student's hobby project became the system most servers run.
- Why was the code shared with everyone?

@read
## Before Unix
In the 1960s a computer filled a room and cost more than a house. Many people shared one. Bell Labs, MIT and General Electric worked on a big shared system called **Multics**. It was very ambitious and very late, so Bell Labs left the project in 1969.

Two of the researchers there, **Ken Thompson** and **Dennis Ritchie**, missed having a good system to work on. Thompson found a little-used small computer and wrote a much simpler system for it. A colleague made a joke on the name Multics, and it became **Unix**.

At first Unix was written in assembly language, which only fits one kind of computer. In 1973 it was rewritten in a new language, **C**, that Ritchie had made. That changed everything: to move Unix to a new computer, you now mostly had to translate C for it, instead of starting over. An operating system that could move was a new idea.

## The Unix way of thinking
Unix had little memory to work with, so its programs had to be small. The team turned that limit into a style:

- Each program does one job well.
- Programs work together. The output of one can be the input of another.
- Text is the shared language, because every program can read and write it.

You'll see why this matters in module 4. With ten small tools you can answer thousands of questions nobody planned for. One big program can only answer what its author thought of.

## From Unix to Linux
Unix belonged to a company, AT&T. Universities could get the code cheaply, and Berkeley made a famous version of it. But through the 1980s companies sold their own versions, each a little different, and closed the code.

In 1983 **Richard Stallman** started the **GNU** project, to write a complete system like Unix that everyone may use, study, change and share. By 1991 GNU had nearly everything: a shell, a compiler, and commands such as `ls` and `cp`. The core was missing.

That year **Linus Torvalds**, a student in Finland, wrote a core for his own PC, called it a hobby, and put it on the internet. People joined in. The Linux core and the GNU tools fit together, and there was a complete free system. That's why your server calls itself *GNU/Linux*.

## Free, and who pays
"Free" here is about what you're allowed to do. The Linux core uses a licence called the **GPL**. It says: you may use, read, change and share this. If you share your changed version, you must share its source code too.

So who writes it? Mostly people paid by companies that need it to be good: chip makers, cloud companies, phone makers. Thousands of people change it every year. Sharing the work is cheaper than each company writing its own.

For you this means something practical. When something on a server behaves strangely, you can look inside. The manual, the code and the discussions are all open. Much of an engineer's skill is knowing how to use that.

| Year | What happened |
| --- | --- |
| 1969 | Unix starts at Bell Labs |
| 1973 | Unix is rewritten in C, and gets pipes |
| 1983 | The GNU project starts |
| 1991 | Linux is announced |
| Today | Most web servers, all of the biggest supercomputers, and Android phones run the Linux core |

@lab
Your first two answers go into files. Every lab works like this, and Check looks at the server to see what you did.
@setup mk $W/story
@task Save your server's name
Every Linux system has a name on the network, its hostname. Find yours and save it in the file `~/work/story/name.txt`.

`~` is short for your home folder. The sign `>` sends what a command prints into a file.
@hint The command is called hostname. Try it on its own first.
@hint hostname > ~/work/story/name.txt
@check is $W/story/name.txt "$(hostname)"
@solve hostname > ~/work/story/name.txt
@task Answer from the text
Read `/srv/class/text/unix.txt`. In which year were pipes added? Save only the year in `~/work/story/year.txt`.

`echo hello > file` puts the word hello in a file.
@hint Look for the line with garden hose. The year is on the next line.
@hint echo 1973 > ~/work/story/year.txt
@check is $W/story/year.txt 1973
@solve echo 1973 > ~/work/story/year.txt

@quiz
@q Why did rewriting Unix in C matter so much?
* It made it possible to move Unix to other kinds of computers
- It made Unix free
- It added a graphical desktop
- It removed the need for a compiler
= Assembly language only fits one kind of processor. C can be translated for many, so the system could move.

@q What was missing from the GNU project in 1991?
* A finished core (kernel)
- A shell
- A compiler
- A way to copy files
= GNU had the tools. Linux was the core that completed it.

@q Which of these fits the Unix way of thinking best?
* Small programs that each do one job and pass text to each other
- One large program that does everything
- Programs that hide their output so nobody misuses it
- Programs that only work with files from the same company
= Small tools joined by text is the main idea, and you'll use it in every later module.

@q You change a program that is under the GPL, and give your version to a customer. What must you do?
* Offer them the source code of your version
- Pay the original author
- Nothing at all
- Remove your changes first
= The GPL lets you change and share. In return, whoever gets your version must be able to get its source too.

@q Which command prints the version of the core that's running? Type the command with its option.
~ uname -r
~ uname --kernel-release
! uname -r
= `uname` prints system information, and `-r` picks the kernel release.

@remember
- Unix (1969) gave the ideas. GNU gave the tools. Linux (1991) gave the core.
- Small tools, one job each, joined by text.
- Open source means you may read, change and share the code.
@books
The Linux Command Line, Introduction :: https://linuxcommand.org/tlcl.php :: Required reading :: Free book by William Shotts. The textbook for this course.
LPI Linux Essentials, Topic 1 :: https://learning.lpi.org/en/learning-materials/010-160/ :: Recommended :: Free official lessons: Linux evolution and open source licences.

@lesson parts :: The kernel, the tools and the distributions :: 45
@goals
- Explain what the kernel does and what it leaves to other programs
- Explain the difference between kernel mode and user mode
- Choose a sensible distribution for a server and say why
@big The kernel is the core that controls the hardware. A distribution packs the kernel together with thousands of programs, so you get a complete system.
@like A car. The kernel is the engine. The distribution is the whole car, with seats, a dashboard and a service plan.
@words
kernel :: the core of the system. The only part that touches the hardware directly
distribution (distro) :: a complete Linux system: kernel, tools, and a way to install and update software
system call :: a program asking the kernel to do something for it
user space :: everything that runs outside the kernel: your shell, your web server, all your programs
package :: one program packed up so it can be installed, updated and removed cleanly

@step See the kernel's work
The kernel shares out the processor and the memory. Ask it how much of each there is.
@run nproc && free -h | head -2
nproc :: the number of processor cores
free -h :: memory, in sizes a human can read
@see
A number of cores, then a line starting with `Mem:`. The kernel hands this memory out to programs as they ask for it.

@step Count the programs around it
Everything else is a program. Debian installs them as packages. Count how many this server has.
@run dpkg -l | grep -c ^ii
dpkg -l :: list every installed package
grep -c ^ii :: count the lines that start with ii, which means installed
@see
A few hundred. That's a small server. A desktop has a few thousand.
@ask The kernel is one of those packages on a normal server. What are the others?
* Ordinary programs that run in user space
- More kernels
- Drivers for the screen
= Shells, editors, web servers and commands such as ls are all ordinary programs. They ask the kernel when they need hardware.

@step Watch a program ask the kernel
`strace` shows every request a program makes to the kernel. Watch a tiny program say hello, but only its writing requests.
@run strace -e trace=write echo hello
strace :: run a program and print its system calls
-e trace=write :: only show requests to write something
echo hello :: the program to watch
@see
`write(1, "hello\n", 6)`. The program can't touch the screen itself. It asks the kernel: write these 6 bytes to output number 1.

@watch 2beOYY4S0B8 :: How operating systems actually work (kernel mode and user mode) :: Ben Dicken :: 0:00-17:25
The clearest short explanation of why programs aren't allowed to touch hardware, and what they do instead.
- What stops a normal program from reading another program's memory?
- What happens, step by step, at a system call?
@watch ShcR4Zfc6Dw :: Why so many distros? The weird history of Linux :: Fireship
Eight minutes on where Debian, Red Hat and Arch come from.
- Which family does Debian belong to, and which popular distro is built on it?
@watch QatE61Ynwrw :: Getting to know the Linux kernel: a beginner's guide :: Kelsey Steele and Nischala Yelchuri (The Linux Foundation) :: extra
Kernel engineers show how the kernel is built and changed. Come back to this one if you get curious.
- How does a change get into the kernel?

@read
## What the kernel does
The kernel is one program that starts when the computer starts, and never stops. It has four main jobs:

- **Processes:** decide which program runs on which core, thousands of times a second.
- **Memory:** give each program its own memory, and keep programs out of each other's.
- **Files and devices:** turn blocks on a disk into files and folders, and talk to the hardware through drivers.
- **Network:** move data between programs and the network card.

Notice what's not on the list. There's no text editor, no desktop, not even a command to list files. Those are ordinary programs.

## Two modes
The processor itself knows two modes. In **kernel mode**, code can do anything: read all memory, talk to any device. In **user mode**, the processor refuses those actions.

Only the kernel runs in kernel mode. Your programs run in user mode. If a program needs something it can't do itself, such as opening a file, it makes a **system call**. The processor switches to kernel mode, the kernel checks whether this program is allowed to do that, does the work, and switches back.

This wall is the reason one crashing program doesn't take the whole server down. The worst a normal program can do is ask, and the kernel can say no. When you read "Permission denied" later, that's the kernel saying no.

> The switch isn't free. It takes a small amount of time, so fast programs try to ask for more at once and less often. You'll measure this in the processes module.

## What a distribution adds
The kernel alone would start, find nothing to run, and stop. A distribution adds the rest:

- the **GNU tools**, such as `ls`, `cp` and the shell
- an **init system** that starts everything else (module 10)
- a **package manager** and a big library of tested packages
- **security updates**, for a promised number of years
- choices: default settings, where things go, how fast new versions arrive

| Family | Members | Packages | Often used for |
| --- | --- | --- | --- |
| Debian | Debian, Ubuntu, Raspberry Pi OS | `.deb`, with `apt` | Servers, cloud, Raspberry Pi |
| Red Hat | RHEL, Fedora, Rocky, Alma | `.rpm`, with `dnf` | Company servers |
| Alpine | Alpine | `.apk` | Small containers |
| Arch | Arch, SteamOS | `pacman` | People who want the newest of everything |

## Choosing one for a server
Almost everything you learn in this course works the same on all of them, because the kernel and the tools are the same. What differs is mostly the package commands and some file locations.

For a server, boring is good. You want slow, careful changes and many years of security updates. That's why Debian Stable, Ubuntu LTS and Red Hat are common, and why "newest" isn't a reason to pick one.

A question worth asking at work: *until when does this version get security updates?* A server that runs well but gets no updates is a problem that's waiting.

@lab

@setup mk $W/parts
@task Two versions, one file
Make the file `~/work/parts/versions.txt` with two lines: the kernel's version on line 1, and the codename of this Debian (one word) on line 2.

The codename is inside `/etc/os-release`. `>` starts a new file, and `>>` adds a line to the end of one.
@hint You know the command for the kernel's version from the last lesson.
@hint The codename is on the line VERSION_CODENAME=
@hint uname -r > ~/work/parts/versions.txt; echo trixie >> ~/work/parts/versions.txt
@check is $W/parts/versions.txt "$(uname -r) $(. /etc/os-release; echo $VERSION_CODENAME)"
@solve uname -r > ~/work/parts/versions.txt; echo trixie >> ~/work/parts/versions.txt
@task Count the requests
`strace -c` runs a program and counts its system calls instead of printing them. Use it on `ls /`, and save the summary table in `~/work/parts/calls.txt`.

strace has an option to write its report to a file. Find it with `strace --help`.
@hint Look for the line in the help that mentions FILE and output.
@hint strace -c -o ~/work/parts/calls.txt ls /
@check
f $W/parts/calls.txt
grep -q 'total' $W/parts/calls.txt && grep -q 'syscall' $W/parts/calls.txt || no "The file should hold the summary table that strace -c makes."
@solve strace -c -o ~/work/parts/calls.txt ls /

@quiz
@q Which of these is a job of the kernel?
* Deciding which program runs on a processor core right now
- Colouring the output of ls
- Checking the spelling in a text file
- Showing the shell's prompt
= Sharing out the processor is scheduling, a core job. The other three are done by ordinary programs.

@q A program in user mode wants to read a file. What happens?
* It makes a system call, and the kernel checks and does the reading
- It reads the disk directly
- It switches itself to kernel mode and stays there
- It asks the shell to read it
= Programs ask, the kernel decides and does the work.

@q One program on a server crashes because it touched memory that wasn't its own. Why do the others keep running?
* Each program's memory is kept separate by the kernel and the processor
- The others notice and move away
- Linux restarts the whole server quickly
- Crashes only happen on desktops
= The wall between programs means the kernel can stop one without harming the rest.

@q You need a server that should run for five years with few surprises. Which is the best first question about a distribution?
* How long does this version get security updates?
- Does it have the newest kernel?
- Which has the nicest desktop?
- Which one is the smallest?
= Long, steady support is what a server needs. New features matter less than safe updates.

@q What do Ubuntu and Raspberry Pi OS have in common?
* Both are built on Debian and use apt
- Both use rpm packages
- Neither uses the Linux kernel
- Both are made by Red Hat
= They're in the Debian family, so what you learn on this server works on your Pi.

@remember
- The kernel controls the hardware. Everything else is a program that asks it.
- A system call is a program asking the kernel.
- A distribution is a kernel, tools, packages and updates. On servers, boring is good.
@books
Operating Systems: Three Easy Pieces, chapter 2 (Introduction) :: https://pages.cs.wisc.edu/~remzi/OSTEP/intro.pdf :: Required reading :: The free textbook many universities use. Sections 2.1 to 2.4.
The Debian Administrator's Handbook :: https://www.debian.org/doc/manuals/debian-handbook/ :: Recommended :: Chapter 1 explains how Debian is made and supported.

@lesson shell :: The terminal, the shell and the anatomy of a command :: 45
@goals
- Tell the terminal and the shell apart
- Split any command into program, options and arguments
- Use the keyboard shortcuts that make the shell quick
@big The shell reads the line you type, finds the program you named, runs it, and waits for the next line.
@like A waiter. You say what you want, they bring the order to the kitchen, and come back with the result.
@words
terminal :: the window that shows text and sends your key presses
shell :: the program inside the window that reads your commands. Yours is called bash
prompt :: the text the shell prints when it's ready for you
option :: changes how a command works. Usually starts with a dash, like -l
argument :: what the command should work on, like a file name

@step Read the prompt
Look at the text before your cursor: `student@campus:~$`. It tells you four things: who you are, which machine this is, which folder you're in, and that you're a normal user (`$`).

Ask the same things with commands.
@run whoami; hostname; pwd
whoami :: your user name
hostname :: the machine's name
pwd :: the folder you're in (print working directory)
; :: end of one command, start of the next
@see
`student`, `campus` and `/home/student`. The prompt writes `/home/student` as `~`.
@ask One day your prompt ends in
* You are root, the user who may do anything. Be careful
- The server is busy
- Your command had a mistake
= Many people check that sign before every risky command.

@step Take a command apart
A command is words with spaces between them. The first word is the program. Words with a dash are options. The rest are arguments.
@run ls -l -h /srv/class/logs
ls :: the program: list files
-l :: an option: long list, with details
-h :: an option: sizes for humans, like 12K
/srv/class/logs :: the argument: which folder to list
@see
Three log files with their sizes. Short options can share a dash, so `ls -lh` does the same.

@step Let the shell type for you
Type `cat /srv/cl` and press **Tab**. The shell fills in the rest. Then type `da`, press Tab, then `fr` and Tab again. Press Enter.

Use Tab all the time. It's faster, and it proves the file exists.
@run cat /srv/class/data/fruit.txt
Tab :: fill in the rest of a name. Press it twice to see the choices
Up arrow :: the command before this one
Ctrl+C :: stop what's running
@see
A list of fruit, some of them more than once.

@step Look back
The shell remembers what you typed. Press **Ctrl+R** and type `fruit` to search it. Press Ctrl+C to leave the search.

You can also print the list.
@run history | tail -5
history :: every command you've typed
| tail -5 :: only the last 5
@see
Your last five commands, each with a number.

@watch MSgoeuMqUmU :: The Missing Semester, lecture 1: Introduction to the shell :: MIT :: 7:06-28:02
This is the lecture MIT gives to its own new students. It covers this lesson, and looks ahead to the next modules.
- How does the shell find the program when you type only its name?
- What does a space mean to the shell?
@watch TBsxgbGwtnA :: Linux SysAdmin DeCal: Introduction to Unix :: Open Computing Facility, UC Berkeley :: 4:26-17:08 :: extra
A second explanation, from Berkeley's student-run Linux course.
- Which commands do they show first, and which do you already know?

@read
## Terminal and shell are two things
A **terminal** used to be a real machine: a keyboard and a screen, wired to a computer in another room. Today it's a window that pretends to be one. It draws characters and passes on your key presses, and that's all it does.

The **shell** is a program running on the server. It prints the prompt, reads your line, and works out what to do. It's called a shell because it's the layer around the kernel.

The difference matters when something goes wrong. Strange colours or broken line wrapping is the terminal. "Command not found" is the shell.

Yours is **bash**. Others are `zsh` (on Macs), `dash` (small and fast, used by system scripts) and `fish`. What you learn here works in nearly all of them.

## What happens when you press Enter
Take `ls -lh /srv`:

1. The shell splits the line at the spaces into words: `ls`, `-lh`, `/srv`.
2. It replaces special signs, such as `~` or `*`, with what they stand for.
3. It looks for the first word. Is it built into the shell? If not, is there a program with that name in one of the folders it searches?
4. It asks the kernel to start that program and gives it the words.
5. It waits until the program ends, notes whether it worked, and prints the prompt again.

Step 1 explains many beginner mistakes. `cd My Folder` sends **two** words to `cd`. If a name has a space in it, put quotes around it: `cd "My Folder"`.

## Options, short and long
Most commands accept two styles:

| Style | Example | Notes |
| --- | --- | --- |
| Short | `ls -l -a` | One dash, one letter |
| Short, joined | `ls -la` | The same as above |
| Long | `ls --all` | Two dashes, a whole word. Easier to read in scripts |
| With a value | `head -n 5`, `head --lines=5` | The value belongs to the option |

A lone `--` means "no more options after this". That's how you handle a file whose name starts with a dash: `cat -- -notes.txt`.

Linux is case sensitive. `-r` and `-R` are different options, and `Notes.txt` and `notes.txt` are two different files.

## Did it work?
In Unix, success is quiet. Copy a file and you get nothing back but a new prompt. No message means it worked.

Every command also leaves a number behind, its **exit code**. `0` means fine, and anything else means a problem. The shell keeps the last one in `$?`:

```
$ ls /srv
$ echo $?
```

Scripts and automation depend on that number, so you'll meet it again and again.

## The keys worth learning today
| Keys | What they do |
| --- | --- |
| Tab | Fill in a name |
| Up, Down | Older and newer commands |
| Ctrl+R | Search old commands |
| Ctrl+A, Ctrl+E | Jump to the start or end of the line |
| Ctrl+W | Delete one word back |
| Ctrl+C | Stop the running command |
| Ctrl+D | "No more input". On an empty prompt it logs you out |
| Ctrl+L | Clear the screen |

@lab

@setup
mk $W/shell
[ -e "$W/shell/my notes.txt" ] || { echo "the password for the coffee machine is 1969" > "$W/shell/my notes.txt"; own $W/shell; }
[ -e "$W/shell/-odd.txt" ] || { echo "you found the odd one" > "$W/shell/-odd.txt"; own $W/shell; }
@task A name with a space
The file `my notes.txt` in `~/work/shell` has a year in it. Read the file, then save only the year in `~/work/shell/year.txt`.
@hint Quotes keep a name with a space together.
@hint cat ~/work/shell/"my notes.txt"
@hint echo 1969 > ~/work/shell/year.txt
@check is $W/shell/year.txt 1969
@solve cat ~/work/shell/"my notes.txt"; echo 1969 > ~/work/shell/year.txt
@task A name that starts with a dash
Copy the contents of the file `-odd.txt` (same folder) into `~/work/shell/odd-copy.txt`.

Go to the folder first with `cd ~/work/shell`. Plain `cat -odd.txt` fails. Work out why, and find a way around it.
@hint cat thinks -odd.txt is a set of options.
@hint Tell it there are no more options with --
@hint cd ~/work/shell && cat -- -odd.txt > odd-copy.txt
@check is $W/shell/odd-copy.txt "you found the odd one"
@solve cd ~/work/shell && cat -- -odd.txt > odd-copy.txt
@task The number for "it failed"
Run `ls /nothing-here`. Directly after it, save its exit code in `~/work/shell/code.txt`.
@hint The exit code of the last command is in $?
@hint Any command you run in between changes $?, so do it straight away.
@hint ls /nothing-here; echo $? > ~/work/shell/code.txt
@check is $W/shell/code.txt 2
@solve ls /nothing-here; echo $? > ~/work/shell/code.txt

@quiz
@q In `head -n 3 notes.txt`, what is `3`?
* The value of the option -n
- The program
- The file to read
- The exit code
= `-n` needs a value: how many lines. `notes.txt` is the argument.

@q `cd My Documents` fails with "too many arguments". Why?
* The shell split the name into two words at the space
- The folder is locked
- cd only works in your home folder
- Linux doesn't allow capital letters
= Spaces separate words. Quotes keep them together: `cd "My Documents"`.

@q You copy a file and the shell prints nothing except a new prompt. What does that mean?
* It worked
- It failed quietly
- It's still copying
- You need to press Enter again
= Success is quiet in Unix. Errors are what gets printed.

@q What do you type to see the exit code of the last command?
~ echo \$\?
~ echo "\$\?"
~ printf .*\$\?.*
! echo $?
= The shell keeps the last exit code in `$?`. 0 means it worked.

@q Which program prints "command not found"?
* The shell
- The terminal
- The kernel
- The command itself
= The shell looked for a program with that name and there wasn't one, so nothing else ever ran.

@remember
- The terminal is the window. The shell is the program that reads your commands.
- Program first, then options (with dashes), then arguments. Spaces separate them.
- Tab fills in names, Ctrl+R searches old commands, Ctrl+C stops.
- Quiet means it worked. `$?` holds the exit code.
@books
The Linux Command Line, chapters 1 and 5 :: https://linuxcommand.org/tlcl.php :: Required reading :: What is the shell, and working with commands.
MIT Missing Semester: course notes for the shell :: https://missing.csail.mit.edu/2020/course-shell/ :: Recommended :: Written notes for the lecture, with exercises at the end.

@lesson help :: Finding answers in the manual :: 45
@goals
- Read a manual page and understand its SYNOPSIS line
- Search the manual when you don't know the command's name
- Tell a program, a shell builtin and an alias apart
@big Every command comes with its own manual on the server. Reading it is quicker and more exact than searching the web.
@like The booklet in the car's glove box. It's about your exact model, and it works without internet.
@words
man page :: the manual page of a command. Open one with man
synopsis :: the line in a manual page that shows how the command must be written
pager :: a program that shows long text one screen at a time. Yours is less
builtin :: a command that is part of the shell, not a separate program
section :: the manual is split in numbered parts: 1 is commands, 5 is file formats, 8 is admin commands

@step Open a manual page
Open the manual for `ls`. Move with the **Space** bar and the arrow keys. Type `/size` and Enter to search for a word, `n` for the next match, and `q` to leave.
@run man ls
man :: open the manual
ls :: the command you want to read about
@see
A page that starts with NAME and SYNOPSIS. Press `q` when you're done, or the terminal stays inside the manual.

@step Read the synopsis
The synopsis is a small code. Square brackets mean **you may leave this out**. Three dots mean **you may give more than one**. Capital words are for you to fill in.

Print the one for `cp`.
@run man cp | head -12
[OPTION]... :: zero or more options
SOURCE :: fill in what to copy. No brackets, so you must give it
DEST :: fill in where to
@see
`cp [OPTION]... [-T] SOURCE DEST`. So the shortest possible copy is `cp SOURCE DEST`.
@ask What does `mkdir [OPTION]... DIRECTORY...` tell you?
* You must give at least one folder name, and may give several
- You must give an option
- You can make only one folder at a time
= DIRECTORY has no brackets, so it's needed. The dots after it mean more than one is fine.

@step Search when you don't know the name
You want to count words, but which command does that? Search the short descriptions of every manual page.
@run apropos -s 1 count
apropos :: search the manual's descriptions
-s 1 :: only section 1, ordinary commands
count :: the word to look for
@see
A short list. One of them is `wc`: *print newline, word, and byte counts for each file*.

@step What kind of command is it?
Some commands are programs in a file. Some are part of the shell. `type` tells you which.
@run type ls cd grep ll
type :: say what the shell would run for each name
@see
`cd` is a **shell builtin**. `ll` is an **alias**, a nickname for a longer command. For builtins the manual is `help cd`, not `man cd`.

@watch RzAkjX_9B7E :: Mastering Linux man pages, a definitive guide :: Linux Training Academy :: 0:00-28:24
A slow, complete walk through one manual page. After this, no manual page looks strange.
- How do you search inside a page, and jump to the next match?
- What is the difference between sections 1 and 5?
@watch kgII-YWo3Zw :: The Missing Semester, lecture 2: finding how to use commands :: MIT :: 27:58-30:52 :: extra
Three minutes on where the lecturers themselves look things up.
- What do they use when the manual is too long?

@read
## Four places to ask
| You want | Use |
| --- | --- |
| A quick reminder of the options | `ls --help` |
| The full story | `man ls` |
| Help with something built into the shell | `help cd` |
| The name of a command you don't know | `apropos word` |

Start with `--help`. It's short, and you can filter it: `ls --help | grep size`.

## How a manual page is built
Every page has the same parts in the same order, so you can jump straight to the part you need:

- **NAME:** one line that says what it does.
- **SYNOPSIS:** how to write the command.
- **DESCRIPTION:** the details, and each option.
- **EXAMPLES:** not always there. When it is, read it first.
- **EXIT STATUS:** what its exit codes mean.
- **FILES:** files it reads or writes. Useful when you're looking for its settings.
- **SEE ALSO:** related commands. A good way to discover new ones.

Don't read a manual page from top to bottom. Read NAME and SYNOPSIS, look for EXAMPLES, then search for your question with `/`.

## The numbered sections
Sometimes a name means two things. `passwd` is a command that changes a password, and also a file, `/etc/passwd`, that lists users. The manual keeps them apart with section numbers:

| Section | About |
| --- | --- |
| 1 | Commands |
| 2 | System calls (asking the kernel) |
| 3 | Library functions for programmers |
| 4 | Devices |
| 5 | File formats and settings files |
| 7 | Overviews and background |
| 8 | Commands for administrators |

`man passwd` gives section 1. `man 5 passwd` gives the file. When you see `crontab(5)` in a text, the number in brackets is the section.

Section 5 is the one beginners miss. When you need to edit a settings file on a server without internet, `man 5 name-of-the-file` often explains every line.

Section 7 has some of the best writing in Linux. Try `man 7 signal` or `man 7 hier` later in this course.

## Reading well is a skill
Senior engineers don't know every option. They know how to find one in thirty seconds. A good habit for this course: when a lesson shows an option you haven't seen, look it up before you go on, even if the lesson explains it.

Also be careful with commands from the web or from an AI. Before you run one, look up each option. A command that's right on one system can do harm on another, and you're the one who pressed Enter. The manual on the server is always about the exact version you have.

@lab
Only use the manual on the server for these: man, --help, help and apropos. No web searches.
@setup mk $W/help
@task Find an option
`ls` can sort files by size, largest first. Find the one-letter option in its manual. Use it to list `/srv/class/photos`, one name per line, and save the list in `~/work/help/by-size.txt`.
@hint In man ls, search with /sort
@hint ls prints one name per line by itself when its output goes to a file.
@hint ls -S /srv/class/photos > ~/work/help/by-size.txt
@check
f $W/help/by-size.txt
diff -q <(ls -S /srv/class/photos) $W/help/by-size.txt >/dev/null || no "The list isn't in order of size, largest first, with only the names."
@solve ls -S /srv/class/photos > ~/work/help/by-size.txt
@task Find a command
There's a command that prints a file with its lines in reverse order, last line first. Find it with `apropos`. Then use it on `/srv/class/text/poem.txt` and save the result in `~/work/help/poem-reversed.txt`.
@hint Search for the word reverse.
@hint Its name is cat, spelled backwards.
@hint tac /srv/class/text/poem.txt > ~/work/help/poem-reversed.txt
@check is $W/help/poem-reversed.txt "$(tac /srv/class/text/poem.txt)"
@solve tac /srv/class/text/poem.txt > ~/work/help/poem-reversed.txt
@task Section 5
Each line of `/etc/passwd` has seven fields with colons between them. Use section 5 of the manual to find out what the **last** field holds. Save the last field of your own line (user `student`) in `~/work/help/field.txt`.
@hint man 5 passwd
@hint Your line: grep student /etc/passwd
@hint echo /bin/bash > ~/work/help/field.txt
@check is $W/help/field.txt "$(getent passwd student | cut -d: -f7)"
@solve echo /bin/bash > ~/work/help/field.txt

@quiz
@q A synopsis reads `mv [OPTION]... SOURCE... DIRECTORY`. Which command is allowed?
* mv a.txt b.txt old/
- mv
- mv old/
- mv -v
= You need at least one SOURCE and a DIRECTORY. The dots allow several sources.

@q You want the manual page about the format of the file /etc/crontab. What do you type?
~ man 5 crontab
~ man -s ?5 crontab
~ man crontab\.5
~ man 'crontab\(5\)'
! man 5 crontab
= File formats are in section 5. `man crontab` would show the command, from section 1.

@q `man cd` finds nothing useful. Why?
* cd is built into the shell, so its help is `help cd`
- cd has no options
- The manual is broken
- You need to be root to read it
= `type cd` says it's a builtin. Builtins are described by `help`, and in the bash manual.

@q Which command searches the manual's short descriptions for the word "password"? Type it.
~ apropos password
~ man -k password
! apropos password
= `apropos` and `man -k` do the same thing.

@q You're inside a manual page. Which key takes you out?
* q
- Esc
- Ctrl+Z
- x
= The pager less uses `q` for quit. Ctrl+Z would only pause it.

@remember
- `--help` for a reminder, `man` for the full story, `help` for builtins, `apropos` when you don't know the name.
- In a synopsis, [brackets] can be left out, and dots mean one or more.
- Section 5 is about files, section 8 about admin commands.
@books
The Linux Command Line, chapter 5 :: https://linuxcommand.org/tlcl.php :: Required reading :: Working with commands: type, which, help, man, apropos.
LPI Linux Essentials 2.2: getting help :: https://learning.lpi.org/en/learning-materials/010-160/ :: Recommended :: The certification body's own lesson, with exercises.

@solo Find your way alone
Use only the manual. Find the option of `sort` that puts human-readable sizes (like `2K` and `1G`) in the right order. The file `~/work/solo/sizes.txt` has such sizes. Save them, smallest first, in `~/work/solo/sorted.txt`.
@setup
mk $W/solo; rm -f $W/solo/sorted.txt
printf '4M\n900K\n2G\n12K\n1G\n35M\n' > $W/solo/sizes.txt; own $W/solo
@check is $W/solo/sorted.txt "12K 900K 4M 35M 1G 2G"
@solve sort -h ~/work/solo/sizes.txt > ~/work/solo/sorted.txt

@exam
@q A colleague says "Linux is an operating system". Another says "Linux is only a kernel". Who is right?
* Both use the word in a common way: strictly it's the kernel, and in daily speech the whole system
- Only the first
- Only the second
- Neither
= Linus Torvalds wrote a kernel. People also use the name for the complete system built around it.

@q What must happen before a normal program can send data over the network?
* It must ask the kernel with a system call
- It must become root
- It must be written in C
- Nothing, it talks to the network card itself
= All hardware goes through the kernel. Being root isn't needed for ordinary connections.

@q In `tar --create --file=backup.tar photos`, which word is the argument?
* photos
- tar
- --create
- --file=backup.tar
= `--file` takes backup.tar as its value. `photos` is what tar should work on.

@q Which manual section describes commands for system administrators? Type the number.
~ 8
! 8
= Section 8 holds admin commands, such as useradd(8) and mount(8).

@q A command ends and `echo $?` prints 127. The screen said "command not found". What is a sensible conclusion?
* The shell couldn't find a program with that name
- The program ran and worked
- The program ran out of memory
- The disk is full
= Any code except 0 is a problem. The shell uses 127 for a name it couldn't find.
