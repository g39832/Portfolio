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
operating system :: the main software of a computer. It starts first and runs all other programs. Windows, Android and macOS are others
file :: a piece of saved text or data, with a name
folder :: a place that holds files, and other folders
Unix :: the operating system from Bell Labs (1969) that Linux copies its ideas from
Linux :: a free system that behaves like Unix, started by Linus Torvalds in 1991
server :: a computer whose job is to answer other computers
source code :: the text a programmer writes, before it becomes a program
open source :: software whose source code anyone may read, change and share

@step What you're looking at
You don't need to know anything yet. Let's start with what's on your screen.

Next to this text is a black window, the **terminal**. It has no buttons and no menus. You type a line of text and press **Enter**, and the computer answers with text. A line like that is called a **command**. It's like sending messages to a computer.

The computer that answers isn't the one in front of you. It's a **server**: a computer that has no screen of its own, and that people use from somewhere else. This one was made for this course. It's called **campus**, and it's all yours.

Your first command asks for the date. Click into the black window, type `date` and press Enter. Or press **Run** here, and it's typed for you.
@run date
date :: print today's date and the time
@see
A line with the date and the time. Below it, the terminal waits for your next command.

The time may be off by some hours. Servers often use one time for the whole world, called UTC, so that computers in different countries agree.

**If nothing happened:** click once into the black window, and press Enter. The terminal only listens when you've clicked into it.

@step Read your first file
Everything a computer remembers is in **files**. A file is a piece of saved text or data with a name. Files are in **folders**, which are like drawers with labels.

To say which file you mean, you write the way to it. In `/etc/os-release`, the last part, `os-release`, is the file. `/etc/` in front of it is the folder it's in.

To read a file, use `cat`. It prints the whole file on your screen. Leave a space between `cat` and the name, because the space tells the computer where one word ends and the next begins.

This file says which system your server runs.
@run cat /etc/os-release
cat :: print a file on the screen
/etc/os-release :: the file you want: os-release, in the folder etc
@see
Several lines. Look for the one that starts with `PRETTY_NAME`. It says **Debian GNU/Linux** and a number.

So your server runs Linux, and Debian is one kind of it. What those words mean comes in the next steps.

**You can't break anything that matters.** This server is for practice. If a command never ends, hold the **Ctrl** key, at the bottom left of your keyboard, and press **C**. That stops it.

@step Ask for more than one thing
Each computer has an **operating system**. That's the main software, which starts first and runs all the other programs. On your own computer it's probably Windows or macOS. On this server it's **Linux**.

`uname` prints the name of the system's core. The commands below show two new ideas.

First, an **option**. That's a word with a dash in front, and it says *how* you want the command to work. `-s` asks for the name, and `-r` asks for the version.

Second, `&&`. It joins two commands on one line: do the first one, and if it worked, do the second.
@run uname -s && uname -r
uname :: print facts about the core of the system
-s :: an option: show its name
&& :: if that worked, do the next command too
-r :: another option: show its version (release)
@see
`Linux`, and on the next line a version such as `7.0.0`.

You saw another number a moment ago, next to Debian. They're different on purpose, and the question below is about that.
@ask Debian has a version number and so does the core. Why two numbers?
* They are two different things: the core, and the whole system built around it
- One of them is out of date
- One is for phones
= The core (the kernel) is made by one project. Debian packs it together with thousands of other programs. The next lesson is about this.

@step Old ideas, still here
Linux copies its ideas from an older system called **Unix**, made in 1969. Most commands you'll learn are from that time, and so is their way of working: many small tools, each good at one thing.

There's a short text about it on your server. All the practice files of this course are in the folder `/srv/class`. Read the way to this file from left to right: the folder `srv`, in it the folder `class`, in it the folder `text`, and in it the file `unix.txt`.
@run cat /srv/class/text/unix.txt
cat :: print a file, as before
/srv/class :: the folder with the practice files of this course
text/unix.txt :: in there: the folder text, and in it the file unix.txt
@see
Three short paragraphs. Read them, and look for the line about a garden hose. You connect one hose to the next, and the water runs through. In the same way, you'll soon connect one command to the next.

If you get `No such file or directory`, there's a typing mistake in the name. That's the most common error there is, and it does no harm. Press the **Up arrow** to get your line back, correct it, and press Enter.

@step Ask for your server's name
People give computers names, because a company may have hundreds of them. When you work on several servers, you must know which one you're on. Restarting the wrong one is a mistake that people remember for years.

A computer's name is called its **hostname**. (*Host* is another word for a computer on a network.) The command has the same name.
@run hostname
hostname :: print the name of the computer you're working on
@see
One word: `campus`.

Now look at the text in front of your cursor: `student@campus`. That's your user name, then `@` ("at"), and then the same hostname. So it's always in front of you, and you only have to look.

@step Print a word yourself
`echo` prints back whatever you write after it, just like an echo in the mountains.

That looks useless. Why would you want the computer to repeat what you said? On its own you don't. But it's the simplest way to *make* some text, and in the next step you'll put that text into a file.
@run echo hello
echo :: print the words that come after it
hello :: the word to print
@see
`hello`

**Try it yourself:** let it print your own name, or a whole sentence. Press the Up arrow to get the last command back, change it, and press Enter.

@step Save it in a file
Until now, every answer went to your screen and was gone. To keep something, put it into a file.

The sign for that is `>`. Think of it as an arrow: what the command prints goes **into** the file on the right. If there's no such file yet, it's made. If there is one, its old contents are **replaced**, without a question.

Where do you put the file? You have a folder of your own on this server, your **home folder**. Its full name is `/home/student`, and the short way to write it is `~`. That sign is called a tilde. On a US keyboard it's at the top left, with Shift.
@run echo hello > ~/hello.txt && cat ~/hello.txt
echo hello :: make the text
> :: don't show it on the screen, but put it into this file
~/hello.txt :: the file hello.txt in your home folder
&& :: if that worked, do the next command
cat ~/hello.txt :: print the file, to check that it's there
@see
`hello`, once. It comes from `cat`, and not from `echo`. The `echo` printed nothing on your screen, because its text went into the file.

**Try it yourself:** run `echo goodbye > ~/hello.txt`, and then `cat ~/hello.txt`. The word *hello* is gone. That's what "replaced" means, so be careful with `>` and a file you need.
@ask What does `hostname > ~/me.txt` do?
* It puts the server's name into the file me.txt in your home folder
- It gives the server the name me.txt
- It prints the name on the screen
= Anything a command prints can go into a file this way, not only the words of echo.

@step Make a folder and look into it
In each lab of this course you save answers in a folder inside `~/work`. So let's practise that once.

`mkdir` makes a folder. The name is short for *make directory*, and **directory** is only another word for folder. With the option `-p` it makes all the folders on the way, and doesn't mind if they're already there.

`ls` lists what's in a folder. It's short for *list*.

Below are three commands on one line, and you know nearly everything in them. Read it slowly, one piece at a time.
@run mkdir -p ~/work/story && date > ~/work/story/today.txt && ls ~/work/story
mkdir -p ~/work/story :: in your home folder, make the folder work, and in it the folder story
date > ~/work/story/today.txt :: print the date, but into the file today.txt in that folder
ls ~/work/story :: list what's in the folder now
@see
`today.txt`. There may be other files too, if you've already done the lab.

These are your two tools for checking your own work. `ls` tells you whether the file is in the right place, and `cat` tells you what's in it. Use both before you press **Check my work** in a lab.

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
In the 1960s a computer filled a room and cost more than a house. So many people shared one. Three organisations, Bell Labs (the research centre of a telephone company), the university MIT, and General Electric, worked on a big shared system called **Multics**. It was meant to do everything, and it was very late. Bell Labs left the project in 1969.

Two of the researchers there, **Ken Thompson** and **Dennis Ritchie**, missed having a good system to work on. Thompson found a little-used small computer and wrote a much simpler system for it. A colleague made a joke on the name Multics, and it became **Unix**.

Then came the step that made Unix famous. Programmers write instructions in a **programming language**. At that time, an operating system was written in a language that only worked on **one** kind of computer. If you bought another kind, you had to write the whole system again.

In 1973 Unix was rewritten in a new language, **C**, which Ritchie had made. A program in C can be translated for many kinds of computers. So Unix could move to a new machine with a little work, and not with years of it. That was a new idea, and it's why Unix spread.

## The Unix way of thinking
Unix had little memory to work with, so its programs had to be small. The team turned that limit into a style:

- Each program does one job well.
- Programs work together. The output of one can be the input of another.
- Text is the shared language, because every program can read and write it.

You'll see why this matters in module 4. With ten small tools you can answer thousands of questions nobody planned for. One big program can only answer what its author thought of.

## From Unix to Linux
What a programmer writes is called the **source code**. With it, you can see how a program works, and change it. Without it, you can only use the program as it is.

Unix belonged to a company, AT&T. At first, universities could get its source code cheaply, and learned a lot from it. But in the 1980s companies sold their own versions, each a little different, and kept the source code secret.

In 1983 **Richard Stallman** started the **GNU** project, to write a complete system like Unix that everyone may use, study, change and share. By 1991 GNU had nearly everything, including commands you've just used, such as `ls` and `cat`. Only the core was missing: the part that controls the computer itself.

That year **Linus Torvalds**, a student in Finland, wrote a core for his own PC, called it a hobby, and put it on the internet. People joined in. The Linux core and the GNU tools fit together, and there was a complete free system. That's why your server calls itself *GNU/Linux*.

## Free, and who pays
"Free" here isn't mainly about the price. It's about what you're **allowed** to do. Every program comes with a **licence**, a text that says what you may do with it. The Linux core uses one called the **GPL**. It says: you may use, read, change and share this. But if you give your changed version to others, you must give them its source code too. That way it stays open for everybody.

Software like this is also called **open source**.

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
Your first two answers go into files, as in the last steps of Start. Every lab works like this. **Check my work** looks at your server to see what you did.
@setup mk $W/story
@task Save your server's name
You asked for your server's name in Start. Now save it in the file `~/work/story/name.txt`.

It's one line: the command, then `>`, then the file. Look at the file with `cat` before you press Check.
@hint The command that prints the name is hostname. Try it on its own first.
@hint hostname > ~/work/story/name.txt
@check is $W/story/name.txt "$(hostname)"
@solve hostname > ~/work/story/name.txt
@task Answer from the text
Read `/srv/class/text/unix.txt`. In which year were pipes added? Save only the year in `~/work/story/year.txt`.

`echo` and `>` do this together, as with the word hello.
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
In the last lesson you met "the core of the system". Its real name is the **kernel**. (A kernel is the seed inside a nut.)

Many programs run on a computer at the same time, and they all want the same two things. One is the **processor**, the part that does the calculating. A processor has several **cores**, and each one can work on something different. The other is **memory**, the fast place where running programs keep what they're working on. It's empty when the power goes off.

The kernel shares these out. Ask how much there is.

There's also a new sign, the **pipe**: `|`. Remember the garden hose? The pipe connects two commands. What the left one prints isn't shown, but goes to the right one. Here `head -2` gets the text, and only lets the first 2 lines through.
@run nproc && free -h | head -2
nproc :: how many processor cores are there?
free -h :: how much memory is there, and how much is in use? -h means sizes that are easy to read for humans
| :: give what it prints to the next command, and don't show it
head -2 :: show only the first 2 lines
@see
A number, which is the cores. Then a line with titles, and one that starts with `Mem:` (memory). In that line, the first number is how much there is in total, and the second how much is used. `Gi` means gigabytes.

The `|` is called a pipe or a vertical bar. On a US keyboard it's above Enter, with Shift.

@step Count the programs around it
The kernel alone can't do much for you. Everything you've used so far, such as `cat` and `ls`, is an ordinary program.

How do programs get onto a server? On Debian they come as **packages**. A package is one program, packed up with everything that belongs to it. `dpkg` keeps the list of them, and `dpkg -l` prints that list, one line for each package.

It's a long list, so don't read it. Count it. `grep` looks for text, and lets through only the lines that have it. With `-c` it only tells you **how many** lines there were.

In `^ii`, the `^` means "at the start of the line". In the list, a line that starts with `ii` is a package that's installed.
@run dpkg -l | grep -c ^ii
dpkg -l :: list all packages, one on each line
| :: give that list to the next command
grep -c :: count the lines that have this text
^ii :: the text to look for: ii, at the start of a line
@see
One number, a few hundred. That's a small server. A computer with windows and a mouse pointer has a few thousand.

**Try it yourself:** run `dpkg -l | head -10` to see what the list looks like. The names in the second column are the packages.
@ask The kernel is one of those packages on a normal server. What are the others?
* Ordinary programs that run in user space
- More kernels
- Drivers for the screen
= Shells, editors, web servers and commands such as ls are all ordinary programs. They ask the kernel when they need hardware. "User space" is the name for everything outside the kernel.

@step Watch a program ask the kernel
Here's the most important idea of this lesson. An ordinary program **may not touch the hardware**: not the disk, not the screen, not the network. Only the kernel may. So whenever a program wants to print a letter or read a file, it has to ask the kernel to do it. Such a request is called a **system call**.

Normally you don't see that. But there's a tool that shows it. `strace` runs a program for you, and writes down each request it makes.

Take the simplest program you know, `echo hello`. It makes dozens of requests just to get started, so ask only for the ones called `write`.
@run strace -e trace=write echo hello
strace :: run a program, and show its system calls
-e trace=write :: only show the requests to write something
echo hello :: the program to watch
@see
A line that says `write(1, "hello\n", 6)`, mixed with the word `hello`.

Read it as a sentence: "Kernel, please write, to place number 1, the text hello, which is 6 characters long." Place number 1 is your screen. And why 6, when *hello* has 5 letters? The `\n` at the end is the line break, and that counts as one.

You don't have to remember this. Just keep the picture: programs ask, and the kernel does.

@step Count the requests
How often does a tiny program ask? `strace` can count for you. That's useful at work: when a program is slow, the count shows what it's busy with.

There are two new options. `-c` means *count*. And `-o` (for *output*) says which file the report should go into. This time you don't use `>`, because the report would get mixed with what the program itself prints. Many programs have an option like that.
@run strace -c -o ~/count.txt echo hello && head -5 ~/count.txt
strace -c :: count the requests, and don't show each one
-o ~/count.txt :: write the report into this file
echo hello :: the program to watch
head -5 ~/count.txt :: show the first 5 lines of the report. head can read a file by itself
@see
`hello`, which comes from the program. Then the top of a table. Each line is one kind of request. The column `calls` says how often it was made, and the last column, `syscall`, is its name.

You'll do this again in the lab, with another program. All you need are the two options `-c` and `-o`.

@step Add a line to a file
You know that `>` puts text into a file, and that the old contents are gone. But often you want to **add** something, and keep what's there. For that you write the arrow twice: `>>`.

There's also a third way to put commands on one line, the semicolon `;`. It only means "this command ends here, now do the next one". It's different from `&&`, which goes on only if the first one worked.
@run echo one > ~/list.txt; echo two >> ~/list.txt; cat ~/list.txt
echo one > ~/list.txt :: start the file with one line. If it was there, its old contents are gone
; :: the end of this command. Go on with the next one, whatever happened
echo two >> ~/list.txt :: add a second line at the end
cat ~/list.txt :: print the file
@see
`one`, and below it `two`.

**Try it yourself:** run `echo three >> ~/list.txt` and look at the file again. Then run `echo four > ~/list.txt`, with one arrow. Now only `four` is left. Do it once on purpose here, and you won't do it by accident with a file you need.
@ask You use `>` on a file that already has 100 lines. What happens?
* The old lines are gone, and only the new text is in it
- The new text is added at the end
- You're asked first
= Nobody asks. If you want to add, use >>.

@step Find one line in a file
You used `grep` to count lines. Without `-c` it does what it's really made for: it **shows** the lines that have your word in them, and hides the rest.

It needs to know two things, in this order: the word, and then the file. So you can read it as "look for VERSION in the file os-release".

You'll use `grep` nearly every day. Files on a server can have thousands of lines, and you only want one of them.
@run grep VERSION /etc/os-release
grep :: show only the lines that have this text
VERSION :: the text to look for. Capitals matter: version in small letters is something else
/etc/os-release :: the file to look in. You read it in the last lesson
@see
A few lines that all have `VERSION` in them. One is `VERSION_CODENAME=`, and the word after the `=` is the **codename**. Each Debian version has a number and also a name, taken from the film Toy Story.

If `grep` shows nothing at all, that's an answer too: the word isn't in the file. Check your capitals first.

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

- **Processes:** a **process** is a program that's running. There are many more of them than cores. So the kernel lets one work for a moment, then the next, thousands of times a second. It changes so quickly that they all seem to run at the same time.
- **Memory:** give each program its own memory, and keep programs out of each other's.
- **Files and devices:** a disk itself knows nothing of files. The kernel turns what's on it into files and folders. It also talks to the hardware, and for each kind it has a **driver**, a piece of software that knows how that device works.
- **Network:** move data between programs and the network card.

Notice what's not on the list. There's no text editor, no desktop, not even a command to list files. Those are ordinary programs.

## Two modes
What stops a program from touching the disk anyway? It's not only a rule. The processor itself enforces it.

A processor has two ways of working. In **kernel mode** everything is allowed: reading all the memory, and talking to every device. In **user mode** the processor refuses to do those things. Only the kernel runs in kernel mode. All other programs, including yours, run in user mode.

It's like a bank. Customers stay on their side of the counter, and only the staff can go to the safe. If you want money, you ask. The staff check who you are and whether the money is yours. Then they go and get it.

That's a system call. Your program asks the kernel to open a file. The kernel checks whether this program may do that. If so, it does the work and hands over the result.

This wall is the reason one crashing program doesn't take the whole server down. The worst a normal program can do is ask, and the kernel can say no. When you read "Permission denied" later, that's the kernel saying no.


## What a distribution adds
A kernel alone is like an engine without a car. It would start, find no program to run, and stop. Somebody has to put a complete system together around it. Such a complete system is called a **distribution**, or **distro**. Debian is one. It adds the rest:

- the **GNU tools**, such as `ls`, `cp` and the shell
- an **init system**: the first program that runs, which then starts all the others (module 10)
- a **package manager**: the tool that installs and removes programs, with a big library to choose from
- **security updates**, for a promised number of years
- choices: default settings, where things go, how fast new versions arrive

There are hundreds of distributions, but most belong to a few families. You don't need to learn this table. It's here so that you recognise the names when you hear them at work.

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

The codename is inside `/etc/os-release`: you saw its line in the last step of Start. Use `>` for the first line, and `>>` for the second.
@hint You know the command for the kernel's version from the last lesson.
@hint The codename is on the line VERSION_CODENAME=
@hint uname -r > ~/work/parts/versions.txt; echo trixie >> ~/work/parts/versions.txt
@check is $W/parts/versions.txt "$(uname -r) $(. /etc/os-release; echo $VERSION_CODENAME)"
@solve uname -r > ~/work/parts/versions.txt; echo trixie >> ~/work/parts/versions.txt
@task Count the requests
In Start you counted the system calls of `echo hello`. Now count those of `ls /`, and save the summary table in `~/work/parts/calls.txt`.
@hint You need two options: one to count, and one that names the file.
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
Before each command, the computer prints a short text, and then waits for you: `student@campus:~$`. That's called the **prompt**. It's its way of saying "I'm ready".

It looks like a code, but it's four facts in a row:

- `student` is who you are
- `campus`, after the `@`, is the computer you're on
- `~`, after the colon, is the folder you're in. `~` is your home folder
- `$` at the end means that you're an ordinary user

You can ask for the same facts with commands. Compare the answers with your prompt.
@run whoami; hostname; pwd
whoami :: who am I? It prints your user name
; :: the end of this command. Go on with the next
hostname :: the name of the computer
pwd :: the folder you're in. It's short for print working directory
@see
`student`, `campus` and `/home/student`. That last one is the full name of your home folder. The prompt writes `~` because it's shorter.

Make it a habit to glance at the prompt before you press Enter. It answers "am I on the right computer, and in the right folder?"
@ask One day your prompt ends in a hash sign (`#`), and not in `$`. What does it mean?
* You are root, the user who may do anything. Be careful
- The server is busy
- Your command had a mistake
= Many people check that sign before every risky command. Root is the administrator: nothing stops root from removing something important.

@step Take a command apart
Every command you'll ever type is built the same way. If you can see its parts, you can read commands that you've never met.

1. The **first word** is the program.
2. Words that start with a **dash** are **options**. They change *how* it works.
3. The other words are **arguments**. They say *what* it should work on.

It's like an order in a restaurant: "pizza" (what), "without onions" (how).

Spaces separate the parts. So `ls -l` is two words, and `ls-l` is one word that doesn't exist.
@run ls -l -h /srv/class/logs
ls :: the program: list what's in a folder
-l :: an option: a long list, with details for each file
-h :: an option: show sizes that are easy to read, such as 12K
/srv/class/logs :: the argument: the folder to list
@see
A line for each log file. In the middle is the size, and at the end the name. The rest of the columns come in module 2.

Options with one letter can share a dash: `ls -lh` does exactly the same as `ls -l -h`.

**Try it yourself:** leave out both options: `ls /srv/class/logs`. You get only the names. Same program, same argument, but without the "how".

@step Let the shell type for you
Long names are slow to type, and one wrong letter gives an error. The **Tab** key solves both. (It's at the left, above Caps Lock.) You type the beginning of a name and press Tab, and the rest is filled in.

Try it by hand this time:

1. Type `cat /srv/cl` and press **Tab**. It becomes `cat /srv/class/`.
2. Type `da` and press Tab. It becomes `/srv/class/data/`.
3. Type `fr` and press Tab. There's the file. Press Enter.

Nothing happened when you pressed Tab? Then several names fit, or none does. Press Tab a **second** time. If there are several, you get a list. If there's no list, there's no such name, and you've found your mistake before pressing Enter.
@run cat /srv/class/data/fruit.txt
cat :: print a file
Tab :: fill in the rest of a name. Twice: show the choices
Up arrow :: bring back the command before this one
Ctrl+C :: hold Ctrl and press C: stop what's running, or throw away the line you're typing
@see
A list of fruit, and some of them appear more than once.

People who are quick in a terminal don't type faster than you. They press Tab all the time.

@step Look back
You'll often need a command again that you typed ten minutes ago. Don't type it again. Who read your commands? Not the window itself, but a program inside it that's called the **shell**. And the shell remembers every line.

There are three ways to get a line back:

- The **Up arrow** goes back one command at a time.
- **Ctrl+R** searches. Press it, type `fruit`, and the last command with that word appears. Enter runs it, and Ctrl+C leaves the search.
- `history` prints the whole list, oldest first.

The list can be long, so give it to `tail`. You know `head`, which shows the first lines. `tail` shows the **last** ones.
@run history | tail -5
history :: print every command you've typed
| :: give that list to the next command
tail -5 :: show only the last 5 lines
@see
Your last five commands, each with a number in front. The newest one, at the bottom, is the command you just ran.

@step Keep a name together
The shell splits your line at the spaces, and that's how it finds the words. But what if a file's name has a space **in** it, such as `shopping list.txt`? The shell sees two words, and looks for two files.

The answer is quotes. Everything between `"` and `"` stays together as one word.

There's another new command here, `cd`, short for *change directory*. It takes you into a folder. Once you're in it, you can write only the file's name, without the folders in front.
@run mkdir -p ~/work/shell && cd ~/work/shell && echo tea > "shopping list.txt" && cat "shopping list.txt"
mkdir -p ~/work/shell :: make the folder, if it isn't there
cd ~/work/shell :: go into it
echo tea > "shopping list.txt" :: put the word tea into a file with a space in its name
cat "shopping list.txt" :: print that file. The quotes are needed again
@see
`tea`. And your prompt has changed: it now ends in `~/work/shell$`, because you're in that folder.

**Try it yourself:** leave out the quotes: `cat shopping list.txt`. You get **two** errors, one about `shopping` and one about `list.txt`. When an error shows only half of a name, think of quotes.

That's also why people on servers write `shopping-list.txt`, without spaces.

@step A name with a dash in front
Here's a small trap. Somebody has made a file whose name starts with a dash, such as `-list.txt`. You type `cat -list.txt`. But to `cat`, a word with a dash is an **option**, and it doesn't have options like that. So it complains.

You need a way to say "from here on there are no more options, only names". That's what two dashes on their own mean: `--`.

It won't happen often. But it happens in the lab, and one day on a server, when somebody makes such a file by accident.
@run cd ~/work/shell && echo milk > -list.txt && cat -- -list.txt
cd ~/work/shell :: go to the folder
echo milk > -list.txt :: make the awkward file. After > the shell always expects a name, so there's no problem here
cat -- :: no more options after this
-list.txt :: so this is a file's name, although it starts with a dash
@see
`milk`.

**Try it yourself:** run `cat -list.txt`, without the `--`. The answer is `cat: invalid option -- 'l'`. So now you know what *invalid option* means: the program took something for an option, and doesn't know it.

@step Did it work?
When a command works, it often says nothing. So how do you know for sure? And how could another program know?

Every command leaves a number behind when it ends, its **exit code**. `0` means "it worked". Any other number means "there was a problem". That seems the wrong way round, but there's a reason: there's only one way to succeed, and there are many ways to fail. So each kind of failure can have its own number.

The shell keeps the number of the last command in `$?`. To see it, print it with `echo`.
@run ls /srv; echo $?; ls /not-there; echo $?
ls /srv :: list a folder that exists
echo $? :: print the exit code of the command right before it
ls /not-there :: list a folder that doesn't exist. This fails on purpose
@see
What's in `/srv`, and then `0`: it worked. Then an error, `No such file or directory`, and a `2`: it didn't.

It's always about the command **right before** it. If you run anything in between, even another `echo`, you get the number of that one.

@watch MSgoeuMqUmU :: The Missing Semester, lecture 1: Introduction to the shell :: MIT :: 7:06-28:02
This is the lecture MIT gives to its own new students. It covers this lesson, and looks ahead to the next modules.
- How does the shell find the program when you type only its name?
- What does a space mean to the shell?
@watch TBsxgbGwtnA :: Linux SysAdmin DeCal: Introduction to Unix :: Open Computing Facility, UC Berkeley :: 4:26-17:08 :: extra
A second explanation, from Berkeley's student-run Linux course.
- Which commands do they show first, and which do you already know?

@read
## Terminal and shell are two things
People use the two words as if they were the same. They aren't, and knowing the difference helps when something goes wrong.

A **terminal** used to be a real machine: a keyboard and a screen, with a wire to a computer in another room. Today it's a window that does the same job. It shows letters, and passes on the keys you press. It doesn't understand a word of it.

The **shell** is a program that runs on the server. It prints the prompt, reads your line, and works out what to do. It's called a shell because it's the layer around the kernel, like the shell around a nut.

So when you type `date`, the terminal sends the letters, the shell understands them and starts the program, and the terminal shows the answer.

Now you can tell whose fault something is. Strange colours or lines in the wrong place come from the terminal. `command not found` comes from the shell: it looked for a program with that name, and there isn't one. Usually that's a typing mistake.

There are several shells, like there are several web browsers. Yours is **bash**, the most common one on servers. A Mac uses `zsh`. Nearly everything you learn here works in both.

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

Capital and small letters are different things on Linux. `-r` and `-R` are two options, and `Notes.txt` and `notes.txt` are two files. If a name isn't found although you're sure it's there, check the capitals.

## Did it work?
In Unix, success is quiet. Copy a file and you get nothing back but a new prompt. No message means it worked.

Every command also leaves a number behind, its **exit code**. `0` means fine, and anything else means a problem. The shell keeps the last one in `$?`:

```
$ ls /srv
$ echo $?
```

Why does it matter? Later you'll let commands run without you, at night for example. Nobody is there to read the screen. But a program can look at the number and decide: go on, or stop and call for help. All of automation is built on this.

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

Go to the folder first with `cd ~/work/shell`. Plain `cat -odd.txt` fails, for the reason you saw in Start.
@hint cat thinks -odd.txt is a set of options.
@hint Tell it there are no more options with --
@hint cd ~/work/shell && cat -- -odd.txt > odd-copy.txt
@check is $W/shell/odd-copy.txt "you found the odd one"
@solve cd ~/work/shell && cat -- -odd.txt > odd-copy.txt
@task The number for "it failed"
Run `ls /nothing-here`. Directly after it, save its exit code in `~/work/shell/code.txt`. You know how to print it, and how to send something into a file.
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
Nobody knows all the options of all the commands. What experienced people know is **where to look**. And the best place is on the server itself: nearly every command comes with its own manual. You open it with `man`, short for *manual*.

The page fills the whole window, and your prompt is gone for a while. These keys work in it:

- **Space** goes one screen down, and the arrow keys go one line
- **/** and a word and Enter searches for the word
- **n** goes to the next place where the word is found
- **q** leaves the manual (*quit*)

Open the one for `ls`, look around, and leave it with `q`.
@run man ls
man :: open the manual
ls :: the command you want to read about
@see
A page that starts with `NAME`, then `SYNOPSIS`, and then `DESCRIPTION`.

It looks dry, and nobody reads such a page from top to bottom. In the next steps you'll learn to find the one line you need.

**Stuck?** If your commands don't seem to do anything, you're probably still in the manual. Press `q`.

@step Read the synopsis
Near the top of each page is the **synopsis**. It shows how to write the command, in a kind of code. It's worth learning, because it's the same for every command:

- a word in **CAPITALS** is for you to fill in, for example with the name of a file
- **[square brackets]** mean: you may leave this out
- **three dots** `...` mean: you may give more than one

Print the one for `cp`, the command that copies a file. You only want the top of the page, so give it to `head`.
@run man cp | head -12
man cp :: the manual of cp
| head -12 :: only the first 12 lines, printed on your screen
[OPTION]... :: options. In brackets, so you don't need any. With dots, so you may give several
SOURCE :: fill in the file you want to copy. No brackets, so you must give it
DEST :: short for destination. Fill in where the copy should go
@see
The line `cp [OPTION]... [-T] SOURCE DEST`, and a few others.

Now leave out everything in brackets. What's left is the shortest way to use it: `cp SOURCE DEST`. So to copy a file, you'd write something like `cp notes.txt copy.txt`. You've just learned a command only from its manual.
@ask What does `mkdir [OPTION]... DIRECTORY...` tell you?
* You must give at least one folder name, and may give several
- You must give an option
- You can make only one folder at a time
= DIRECTORY has no brackets, so it's needed. The dots after it mean more than one is fine.

@step Search inside a manual
Here's how you'd use it at work. You have a folder full of logs, and you want the **newest** one at the top. `ls` can probably do that, but which option is it?

Don't read the page. Search it:

1. Open the manual with the command below.
2. Type `/newest` and press Enter. You jump to the first place with that word.
3. If that's not the right one, press `n` for the next.
4. Press `q` when you've found it.

If a word isn't found, try another one. `sort` or `time` would lead you there too.
@run man ls
man ls :: open the manual of ls
/newest :: type this in the manual: search for the word newest
n :: go to the next place where it's found
q :: leave
@flags screen
@see
You land on a line like `-t   sort by time, newest first`. So the option is `-t`.

**Try it yourself:** leave the manual and use what you found: `ls -t /srv/class/logs`. In the lab you'll look for another option in exactly this way.

@step Search when you don't know the name
Sometimes you know what you want to do, but not which command does it. Each manual page has a short description of one line. `apropos` searches all of those. (It's an old word for "about".)

Say you want to count the words in a text. Search for *count*.

The manual is split into numbered **sections**. Section 1 has the ordinary commands. With `-s 1` you only search there, and the list stays short.
@run apropos -s 1 count
apropos :: search the short descriptions of all manual pages
-s 1 :: only in section 1, the ordinary commands
count :: the word to look for
@see
A list with a name and a description on each line. One of them is `wc`: *print newline, word, and byte counts for each file*. That's the one. The name is short for *word count*.

**Try it yourself:** run `wc /etc/hostname`. You get three numbers and the file's name: lines, words, and bytes (about the number of letters).

If you get *nothing appropriate*, nothing was found. Try a simpler word, or one that means the same.

@step What kind of command is it?
You type a word, and something happens. But what did you start? Usually it's a program, which is a file on the disk. But some commands are a part of the shell itself. Those are called **builtins**. And some are only a nickname for a longer command, called an **alias**.

Why should you care? Because it tells you where the manual is, and because a nickname can surprise you: it may add options that you didn't type.

`type` tells you. Ask it about four words at once.
@run type ls cd grep ll
type :: say what the shell would run for each of these words
ls cd grep ll :: four words to ask about
@see
One answer for each word:

- `ls is aliased to 'ls --color=auto'`. So `ls` is a nickname here. Each time you type it, the option for colours is added.
- `cd is a shell builtin`. It's a part of the shell.
- `grep is /usr/bin/grep`. That's a program, and this is its file.
- `ll: not found`. There's nothing with that name on this server. On some other systems there is, as a nickname for a long list.

For a builtin, `man cd` doesn't help. Type `help cd` and you get the shell's own explanation.

@step Sort some lines
Here's one more command that you'll use a lot. `sort` puts the lines of a file in order. It doesn't change the file. It only prints the lines in another order.

It has many options, and you may only want to know one thing: can it sort **numbers**? You don't have to open the manual for that. Give the whole page to `grep`, and only look at the lines that have your word.
@run sort /srv/class/data/fruit.txt; man sort | grep numeric
sort /srv/class/data/fruit.txt :: print the lines of this file in the order of the alphabet
; :: then the next command
man sort | grep numeric :: take the manual of sort, and show only the lines with the word numeric in them
@see
The fruit, in order, with the same kinds next to each other. Then a few lines from the manual. One has `-n`, which sorts by number.

Is that needed? Yes, because in the order of the alphabet, 10 comes before 9: the 1 is before the 9. With `-n`, 9 comes first.

@step The manual of a settings file
The manual also has pages about **files**. That's the part that most beginners never find, and it's very useful: you open a settings file on a server, and have no idea what the columns mean.

Those pages are in **section 5**. To ask for a page from a certain section, write its number in front of the name.

Here it's about `/etc/hosts`, a small address book. Computers on a network have a number as their address, and this file gives names to some of them. Look at the explanation, and then at a line from the real file.
@run man 5 hosts | head -20; grep localhost /etc/hosts
man 5 hosts :: from section 5, the page about the file hosts
| head -20 :: only the first 20 lines
grep localhost /etc/hosts :: show the lines of the real file that have the word localhost
@see
The page says how a line is built: first an address, then a name, and then maybe more names. The line from the file is exactly that: `127.0.0.1`, and then `localhost`. That's the address by which every computer calls **itself**.

In the lab you'll do the same with another file, `/etc/passwd`.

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

Start with `--help`. It's an option that nearly every command has, and it prints a short summary. If that's still too long, let `grep` find the right line for you: `ls --help | grep size`.

## How a manual page is built
Every page has the same parts in the same order, so you can jump straight to the part you need:

- **NAME:** one line that says what it does.
- **SYNOPSIS:** how to write the command.
- **DESCRIPTION:** the details, and each option.
- **EXAMPLES:** not always there. When it is, read it first.
- **EXIT STATUS:** what its exit codes mean. (That's the number in `$?`, from the last lesson.)
- **FILES:** files it reads or writes. Useful when you're looking for its settings.
- **SEE ALSO:** related commands. A good way to discover new ones.

Don't read a manual page from top to bottom. Read NAME and SYNOPSIS, look for EXAMPLES, then search for your question with `/`.

## The numbered sections
Sometimes a name means two things. `passwd` is a command that changes a password, and also a file, `/etc/passwd`, that lists users. The manual keeps them apart with section numbers:

| Section | About |
| --- | --- |
| 1 | Commands |
| 2 | System calls (asking the kernel) |
| 3 | Ready-made pieces of code for programmers |
| 4 | Devices, such as disks |
| 5 | File formats and settings files |
| 7 | Overviews and background |
| 8 | Commands for administrators |

You only need to remember 1, 5 and 8. `man passwd` gives you the command, from section 1. `man 5 passwd` gives you the file. And when you read something like `passwd(5)` in a text, the number in brackets is the section.

Section 5 is the one beginners miss. When you need to edit a settings file on a server without internet, `man 5 name-of-the-file` often explains every line.

Section 7 explains bigger subjects. In the next module you'll learn which folder is for what, and `man 7 hier` has that on one page.

## Reading well is a skill
Senior engineers don't know every option. They know how to find one in thirty seconds. A good habit for this course: when a lesson shows an option you haven't seen, look it up with `man`, even if the lesson explains it.

Also be careful with commands from the web or from an AI. Before you run one, look up each option. A command that's right on one system can do harm on another, and you're the one who pressed Enter. The manual on the server is always about the exact version you have.

@lab
For these you look something up in the manual on the server, in the ways you've just tried. The lab doesn't tell you the option or the command, because finding it is the exercise.
@setup mk $W/help
@task Find an option
`ls` can sort files by size, largest first. Find the one-letter option in its manual. Use it to list `/srv/class/photos`, one name per line, and save the list in `~/work/help/by-size.txt`.
@hint Open man ls, and search with /size or /sort. The option is a capital letter.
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
@hint man 5 passwd explains the seven fields, one after another.
@hint Your line: grep student /etc/passwd
@hint Read the text after the last colon, and save it with echo.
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
