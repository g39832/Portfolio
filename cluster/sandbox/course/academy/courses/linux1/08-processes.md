@module processes :: Processes
What happens when a program runs, how to watch it and steer it, and how to see what it asks of the kernel.
@goals
- Explain how a process is born, lives and ends
- Read ps and top, and send the right signal
- Use strace to find out why a program fails

@lesson birth :: How a process is born :: 50
@goals
- Explain fork, exec and wait
- Read a tree of processes
- Say what a zombie and an orphan are
@big A process is a running program. Each is started by another one: it makes a copy of itself, and the copy becomes the new program.
@like A cook who needs a helper. First they make a copy of themselves, and then the copy puts on another uniform and does another job.
@words
process :: a program that's running, with its own memory and number
PID :: the number of a process
PPID :: the number of its parent
fork :: the system call that copies a process
exec :: the system call that replaces the program inside a process
zombie :: a process that has ended, whose parent hasn't asked for the result yet

@step Your place in the family
Every process has a number, and every process has a parent that started it. First your own shell's number. It's in `$$`.
@run echo "my shell is $$"
$$ :: the number of this shell
@see
`my shell is 214`, or another number.
@then Who's its parent?
`ps` shows processes. You choose the columns yourself.
@run ps -o pid,ppid,user,comm -p $$
-o pid,ppid,user,comm :: show these columns: number, the parent's number, user, name of the program
-p $$ :: only this process
@see
One line under the headings. PID is your shell's number. PPID is the number of the process that started it.
@then The whole family line
That parent has a parent too. Follow the line all the way up.
@run pstree -ps $$
pstree -ps :: draw the line from process 1 down to this one
@see
A chain that starts at `systemd(1)` or at the program that opened your terminal.

@step A child
Now your shell becomes a parent. Start something in the background.
@run sleep 60 &
sleep 60 :: a program that waits 60 seconds
& :: start it, and don't wait
@see
A line such as `[1] 812`. The second number is the child's PID.
@then Remember the number
The shell keeps the number of the last process you started that way.
@run echo "child: $!"
$! :: the number of the last process started that way
@see
The same number again.
@then Show my children
`ps` can list all the children of one process.
@run ps -o pid,ppid,stat,comm --ppid $$
--ppid $$ :: show the children of my shell
stat :: a column that shows what the process is doing
@see
`sleep`, whose parent (PPID) is your shell. You may also see `ps` itself. It's a child of your shell too.
@then Clean up
End the program.
@run kill $!
kill $! :: end the process you started
@see
Nothing, or `Terminated` at your next Enter.

@step exec: same process, new program
`exec` replaces the shell itself. The number stays the same.
@run bash -c 'echo "before: $$"; exec sh -c "echo after: \$\$"'
exec :: don't make a child, turn into this program
@see
The same number twice, although it's another program now. Nothing after an `exec` would ever run, because the old program is gone.
@ask A script in a container ends with `exec nginx`. Why exec?
* nginx takes the script's place as process 1, and gets the stop signals
- It's faster
- nginx needs root
= Without it, the shell stays process 1 and often doesn't pass on the signal to stop.

@step Everyone's processes, with their state
`-e` means every process. The column STAT says what each one is doing.
@run ps -eo pid,ppid,stat,comm | head -6
-e :: every process on this server
pid,ppid,stat,comm :: the same columns as before
head -6 :: only the top of the table
@see
A table. Most lines have an `S` under STAT. That means sleeping: waiting for something to do.
@then How many of them sleep?
You know `awk`. Let it pick the lines whose third column starts with S, and count them.
@run ps -eo pid,ppid,stat,comm | awk '$3 ~ /^S/' | wc -l
$3 ~ /^S/ :: awk: only lines whose column 3 starts with S, which means sleeping
wc -l :: how many lines?
@see
Nearly all of them sleep, and that's normal. A zombie would have a `Z` there, and its PPID tells you who should have collected it.

@watch SwIPOf2YAgI :: How programs start: processes, fork and exec :: Core Dumped :: 0:43-14:42
Drawn step by step, with the memory of both processes on screen.
- What does the child get a copy of?
- Why are there two system calls and not one?
@watch IFEFVXvjiHY :: fork() and exec() :: Neso Academy
The same from a university course on operating systems, with short C programs.
- What does fork return in the parent, and what in the child?
@watch QSep-J6vtdc :: CS 162 lecture 3: threads and processes :: UC Berkeley, John Kubiatowicz :: 0:00-14:53 :: extra
How a real operating systems course starts this topic.
- What protects one process from another?

@read
## Program and process
A **program** is a file. A **process** is that program while it runs: with its own memory, open files, working folder, user and environment. Ten open shells are ten processes of one program.

Each process believes it has the computer's memory to itself. The kernel and the processor make that illusion, called **virtual memory**. One process can't read or damage another's memory. A crash stays inside.

## fork and exec
Unix starts programs in two steps, which is unusual and very clever:

1. **fork** makes a copy of the current process. Now there are two, almost the same. In the parent, fork returns the child's number. In the child, it returns 0. That's how each knows who it is.
2. **exec** replaces the program inside the child by a new one. The number, the open files and the environment stay.

Why two steps? Because in between, the child can prepare things **before** the new program starts. That's exactly how redirection works. For `ls > out.txt` the shell forks, the child opens `out.txt` as number 1, and only then turns into `ls`. And `ls` never knows.

Copying a big process sounds slow. It isn't: both share the memory at first, and only pages that someone changes are really copied. That's called **copy-on-write**.

3. **wait:** the parent waits for the child's exit code. That's what your shell does between two prompts. `&` tells it not to wait.

## Process number 1
The kernel starts one process itself, number 1. On most servers it's **systemd**. All others come from there. Number 1 has a special duty: if a parent ends before its child, the child is an **orphan**, and number 1 adopts it.

## Zombies
When a process ends, its memory is freed at once. Only a small record with the exit code stays, until the parent asks for it. In that time it's a **zombie**: state `Z` in ps, with `<defunct>` behind the name.

A zombie uses no memory and no processor. You can't kill it, because it's already dead. A few are normal. Thousands mean that the parent has a bug and never asks, and the system may run out of process numbers. The fix is to restart the **parent**.

In containers this is a common surprise: your program is process 1 there, and must do the adopting itself. `docker run --init` adds a tiny helper that does it.

## Threads
A process can do several things at once with **threads**. They share the same memory, which is quick but risky: one thread can spoil the data of another. `ps -T -p PID` shows them. To the Linux kernel, threads and processes are nearly the same kind of thing, and it schedules both alike.

@lab
@setup
mk $W/birth
pgrep -f zombie-maker >/dev/null || { cat > /usr/local/bin/zombie-maker <<'X'
#!/usr/bin/python3
import os, time
for i in range(3):
    if os.fork() == 0: os._exit(0)
while True: time.sleep(60)
X
chmod 755 /usr/local/bin/zombie-maker; setsid python3 /usr/local/bin/zombie-maker >/dev/null 2>&1 </dev/null & sleep 0.4; }
@task Who makes the zombies?
There are zombies on this server. Find their **parent**, and save its PID in `~/work/birth/parent.txt`.
@hint It's the last step of Start, with Z in place of S. The parent's number is in the column PPID.
@check is $W/birth/parent.txt "$(pgrep -f 'python3 /usr/local/bin/zombie-maker' | head -1)"
@solve ps -eo ppid,stat | awk '$2 ~ /^Z/ {print $1}' | sort | uniq -c | sort -rn | awk 'NR==1{print $2}' > ~/work/birth/parent.txt
@task Is the number the same?
Write a script `~/work/birth/turn.sh` that prints its own PID on the first line, and then **turns into** `sh -c 'echo $$'`. Both lines must show the same number.
@hint A script starts with #!/bin/bash. Make it with a here document, as in module 6.
@hint echo $$, and then: exec sh -c 'echo $$'
@check
f $W/birth/turn.sh; o="$(st 'bash ~/work/birth/turn.sh')"; [ "$(wc -l <<<"$o")" = 2 ] && [ "$(sort -u <<<"$o" | wc -l)" = 1 ] && [[ "$(head -1 <<<"$o")" =~ ^[0-9]+$ ]] || no "I expect the same number twice. I got: $(xargs <<<"$o")"
grep -q exec $W/birth/turn.sh || no "Use exec to turn into the other program."
@solve
printf '#!/bin/bash\necho $$\nexec sh -c '"'"'echo $$'"'"'\n' > ~/work/birth/turn.sh

@quiz
@q What does fork do?
* Makes a copy of the current process
- Starts a program from a file
- Ends a process
- Splits a file
= exec then puts another program in the copy.

@q You see 2000 zombies with the same parent. What helps?
* Restart the parent, which never collects its children's results
- kill -9 on each zombie
- Add memory
- Remove their files
= Zombies are dead already. Only the parent can clear them, or its end.

@q Why does redirecting `ls > out.txt` need no code in ls?
* The shell's child opens the file as number 1 before it turns into ls
- ls checks for >
- The kernel copies the screen
- The terminal does it
= That's the use of having fork and exec apart.

@q A parent ends while its child is still running. What happens to the child?
* Process 1 adopts it, and it goes on
- It stops too, always
- It becomes a zombie
- It waits
= It's called an orphan. (A shell may send its children a hangup signal, but that's another story.)

@q In a script, what happens to the lines after `exec python3 app.py`?
* They never run
- They run after Python ends
- They run at the same time
- They cause an error
= The shell is gone. The process is Python now.

@remember
- fork copies, exec replaces, wait collects the result.
- Process 1 adopts orphans. Zombies need their parent.
- `exec` at the end of a start script puts your program in charge.

@lesson watching :: Watching processes :: 45
@goals
- Read every column of ps and top that matters
- Name the process states and what they mean
- Find the process that's causing trouble
@big `ps` is a photo of all processes, and `top` is a film. Both read from /proc.
@like A photo of the office, and a camera. The photo is easier to study. The camera shows who's always running around.
@words
state :: what a process is doing: running, sleeping, waiting for the disk...
%CPU :: how much of one processor core it uses. Four busy cores can be 400%
RSS :: the real memory it uses right now
VSZ :: the memory it has asked for. Often huge, and mostly unimportant
daemon :: a program that runs in the background as a service

@step A photo of everything
A program that's running is called a **process**. The same program can run several times, and each one is a process of its own. Right now there are dozens on this server, and on a big one there are hundreds.

When a server is slow or acts strangely, the first question is always: **what's running here?** `ps` answers it (*process status*). It's like a photo: it shows all processes at this one moment.

On its own, `ps` only shows your own, in this terminal. With the letters `aux` it shows everything. They're written without a dash, for reasons that go back to the 1980s.
@run ps aux | head -5
ps :: show processes
a u x :: everybody's (a), with details such as the user (u), also those that run without a terminal (x)
| head -5 :: only the first five lines, because the list is long
@see
One process per line. The header tells you what the columns are. These matter most:

- `USER`: whom it runs as
- `PID`: its number. Each process has its own, and you need it to talk about one
- `%CPU` and `%MEM`: how much of the processor and of the memory it uses
- `STAT`: what it's doing. `S` means that it's sleeping, so waiting for something. That's normal
- `COMMAND`: which command started it

The first one always has the number **1**. It's the process that started all the others.

@step Your own columns, sorted
`ps aux` shows a lot, in an order that doesn't help you much. Usually you have a precise question, such as "who uses the most memory?" Then it's better to choose your own columns, and your own order.

`-e` means every process. After `-o` you list the columns you want, with commas and no spaces. And `--sort=-rss` sorts them. The `-` in front of the name means: the largest first.

What's `rss`? It's the memory that a process **really** uses right now, in kilobytes. So 12672 is about 12 megabytes.
@run ps -eo pid,user,stat,%cpu,%mem,rss,etime,comm --sort=-rss | head -6
ps -e :: every process
-o pid,user,stat,%cpu,%mem,rss,etime,comm :: with these columns, in this order
etime :: one of the columns: how long it has been running (elapsed time)
comm :: another one: the name of the program
--sort=-rss :: the one with the most memory at the top
| head -6 :: the header, and the top five
@see
A tidy table. The process at the top uses the most memory. On this small server nobody uses much.

`etime` of `00:04` means that it has been running for four seconds. On a real server you'll see days, such as `12-03:22:10`. If a process that should run for weeks has only been there for two minutes, then somebody, or something, has restarted it.
@ask Which column says how much real memory a process uses?
* RSS
- VSZ
- TIME
= VSZ, which ps aux shows as well, counts memory that was only asked for. Much of it may never be used.

@step The film
A photo doesn't show movement. For that there's `top`. It shows the processes too, but it **refreshes itself** every few seconds, and the busiest is always on top. People on a server usually type it first when something is slow.

It fills the whole screen, like `less`. So first learn how to get out: press **q**.

Press Run, and watch it for a few seconds. Then try these keys: a capital **M** sorts by memory, a capital **P** sorts by processor again, and **c** shows the full commands. At the end press **q**.
@run top
top :: a list of processes that refreshes itself
M and P :: sort by memory, or by processor. Use capital letters
c :: switch between the program's name and its whole command
q :: leave
@flags screen
@see
At the top there are five lines about the whole machine. Ignore them for now. They're the subject of the next module. Below them is the list, and it changes while you look.

`%CPU` in `top` is how busy a process is **now**. In `ps`, it's the average over its whole life. So if you want to know who's busy at this moment, use `top`.

@step Find by name
For nearly everything you do with a process, you need its number, the **PID**. You could search for it in `ps aux`, but there's a tool that does just that: `pgrep`. You know `grep`, which finds lines. `pgrep` finds **processes**, by their name, and prints their numbers.

With `-a` you also see the whole command, so that you can check whether it's the right one. With `-u` it only looks at one user's processes, and `-c` counts them.
@run pgrep -a systemd; pgrep -u root -c
pgrep systemd :: the numbers of all processes with systemd in their name
-a :: also show the whole command
pgrep -u root -c :: how many processes does root have?
@see
One or more lines such as `19 /usr/lib/systemd/systemd-journald`: first the number, then the command. Below it there's a single number, the count.

If nothing is found, `pgrep` prints nothing and ends with the code 1. So in a script you can ask: "is it running?" The answer is `pgrep -x nginx > /dev/null || echo "it's not running"`.

@step One user, with the full command
There's a problem with names. Many programs aren't started directly. They're scripts that are read by another program, such as `bash` or `python3`. Then the list only says `python3`, maybe five times, and you don't know which is which.

The column `comm` is only the name. The column **`args`** is the whole command, with everything that was written behind it (the arguments). There you can see the script.

And with `-u` in place of `-e`, you only see one user's processes.
@run ps -u root -o pid,rss,args --sort=-rss | head -4; ps -o args -p 1
ps -u root :: only root's processes
-o pid,rss,args :: the number, the memory, and the whole command
--sort=-rss | head -4 :: the largest at the top, and only the first lines
ps -o args -p 1 :: the whole command of one process, number 1
@see
Three processes with their full commands. One of them may say `python3 /usr/local/bin/...`: now you know which script it is. Then the command of process 1, which is `/sbin/init`.

In the lab there's one process that uses a lot of memory, and one that keeps the processor busy. For the second, the name alone won't help you.

@watch wYwGNgsfN3I :: The ps command :: Learn Linux TV :: 0:45-15:18
Column by column, and how processes are related.
- What does a question mark in the TTY column mean?
@watch WsR11EGF9PA :: Demystifying top :: Learn Linux TV :: 2:13-20:00
Every line of top explained, including zombies.
- What do us, sy, id and wa stand for?
@watch ls5cGi12kGw :: Processes overview :: tutoriaLinux :: extra
A working administrator's short summary.
- Which fields does he look at first?

@read
## What a process is doing
The column `STAT` has a letter for each process:

| Letter | Means |
| --- | --- |
| `R` | running, or ready to run |
| `S` | sleeping: waiting for something, such as a request |
| `D` | waiting for the disk, and can't be disturbed |
| `T` | stopped, for example with Ctrl+Z |
| `Z` | zombie |

Nearly everything on a healthy server is in `S`. That's normal: a web server sleeps until someone visits.

`D` deserves attention. Such a process is waiting for a disk, and nobody can interrupt it, not even root. If you see many of them, something is wrong with the disk.

A **zombie** sounds worse than it is. It has already ended, and uses nothing. Only its line in the list is left, until the process that started it has read its exit code.

There can be more small letters behind the first one. You can look them up in `man ps`, but you rarely need them.

## What %CPU means
In `ps`, `%CPU` is the average over the process's **whole life**. If a process has slept for a week, and is now very busy, `ps` still shows almost 0. `top` shows what was used since it last refreshed. So for "what's busy **now**", use `top`.

For a script or a report you can't use a program that fills the screen. `top -bn1 | head -15` prints it just once, as plain text.

A processor today has several **cores**. That's as if there were several processors in one. 100% means that **one** core is fully busy. So on a machine with 8 cores, one program can reach 800%.

## How much memory, really?
Many programs use the same helper files, and the kernel keeps only one copy of them in memory. But `RSS` counts that copy for **each** of them. So if you add up all the numbers, you get more than there really is. To compare processes with each other, RSS is good enough.

`VSZ` is what a program has asked for. Many ask for gigabytes, and never use them. So don't worry if it's huge.

## Searching safely
`ps aux | grep nginx` also finds itself, because the word nginx is in grep's own command. Use `pgrep -a nginx`.

`pgrep` compares only the name of the program, up to 15 characters. With `-f` it compares the full command. That's useful for scripts: they run under the name `python3` or `bash`.

## Better tools
`htop` and `btop` are friendlier versions of top, and you'll enjoy them. Still learn top and ps: they're on every machine, and on the worst day you won't be able to install anything.

@lab
@setup
mk $W/watching
id worker >/dev/null 2>&1 || useradd -r -s /bin/bash worker
cat > /usr/local/bin/report-builder <<'X'
#!/usr/bin/python3
import time, sys
sys.argv[0]
keep = bytearray(60 * 1024 * 1024)
for i in range(0, len(keep), 4096): keep[i] = 1
while True: time.sleep(5)
X
cat > /usr/local/bin/spinner <<'X'
#!/bin/bash
while :; do for i in {1..4000}; do :; done; sleep 0.01; done
X
chmod 755 /usr/local/bin/report-builder /usr/local/bin/spinner
pgrep -f report-builder >/dev/null || { setsid su worker -c 'exec python3 /usr/local/bin/report-builder' >/dev/null 2>&1 </dev/null & }
pgrep -f bin/spinner >/dev/null || { setsid su worker -c 'exec nice bash /usr/local/bin/spinner' >/dev/null 2>&1 </dev/null & }
sleep 1
@task The hungry one
Which process of the user `worker` uses the most memory? Save its PID in `~/work/watching/memory.txt`.
@hint It's the last step of Start, for the user worker.
@check is $W/watching/memory.txt "$(pgrep -u worker -f report-builder | head -1)"
@solve ps -u worker -o pid= --sort=-rss | head -1 | tr -d ' ' > ~/work/watching/memory.txt
@task The busy one
Which program (the script's full path) keeps the processor busy right now? Save the path in `~/work/watching/busy.txt`.
@hint top shows only bash. ps -o args -p PID, or /proc/PID/cmdline, shows the rest. In top, press c.
@check is $W/watching/busy.txt /usr/local/bin/spinner
@solve echo /usr/local/bin/spinner > ~/work/watching/busy.txt

@quiz
@q Many processes are in state D. What does that point to?
* A slow or broken disk, or network storage
- Too many users
- A memory leak
- A wrong password
= D means waiting inside the kernel for input or output.

@q In `ps`, a process shows 0.3% CPU, while `top` shows 98%. Which one is right?
* Both: ps gives the average of its whole life, top gives now
- Only ps
- Only top
- Neither
= For "what's busy now", use top.

@q A process has VSZ 20 GB on a machine with 4 GB of memory. Is that a problem?
* Not by itself. It only asked for it. Look at RSS
- Yes, the machine will crash
- Yes, it's a virus
- That's impossible
= Memory is only really given when it's touched.

@q Type the command that prints the PIDs and full commands of all processes called sshd.
~ pgrep (-a|-af|-fa|-l -a|-la|-al) sshd
! pgrep -a sshd
= Unlike ps with grep, it doesn't find itself.

@q top shows a program with 350% CPU. How is that possible?
* It uses three and a half cores
- top is wrong
- It's overheating
- It's a zombie
= 100% is one core.

@remember
- `ps aux`, or `ps -eo ... --sort=-rss` for your own table.
- `R` runs, `S` sleeps, `D` waits for storage, `Z` is a zombie.
- RSS is real memory. ps shows an average, top shows now.

@lesson signals :: Signals :: 40
@goals
- Send the right signal in the right order
- Explain what a clean stop is, and why it matters
- Catch a signal in a script
@big A signal is a short message from the kernel to a process. Most can be handled or ignored. Two can't.
@like Tapping someone on the shoulder: "please finish up". And if there's no answer, pulling the plug.
@words
signal :: a small message with a number and a name
SIGTERM (15) :: please stop. The program may tidy up first
SIGKILL (9) :: stop now. The program never sees it
SIGHUP (1) :: the terminal is gone. Many services take it as "read your settings again"
trap :: the shell command that says what to do with a signal

@step Ask politely
How do you stop a program that has no window to close? In the terminal you press Ctrl+C. But most programs on a server run in the background, and no terminal belongs to them.

First something to stop. It's harmless, and it runs in the background.
@run sleep 300 &
sleep 300 & :: start a program that waits 5 minutes, in the background
@see
A line such as `[1] 905`.
@then Ask it to stop
You send them a **signal**. That's a very short message from the system to a process. It has a number and a name, and no more. The usual one is number 15, called **SIGTERM** (from *terminate*, which means end). It says: "please stop".

The command for it is called `kill`. The name sounds brutal, but by default it only asks politely.
@run kill $!
kill :: send a signal. Without an option it's SIGTERM: please stop
$! :: to the program you just started
@see
Nothing. The message was sent.
@then What did it leave behind?
Every program leaves an exit code. `wait` waits until the program has ended, and takes over its code.
@run wait $!; echo "exit code: $?"
wait $! :: wait for it, and take over its exit code
echo "exit code: $?" :: print that code
@flags fails
@see
`exit code: 143`. You saw this number in the table in module 6, and now you can see where it comes from. A process that was ended by a signal leaves **128 plus the number of the signal**. 128 + 15 is 143.

So when you find 143 in a log, you know: nobody crashed. Something asked it to stop.

@step A program that tidies up
Why is asking better than forcing? Because the program can **finish its work first**. A database writes down what's still in memory. A web server answers the visitors that are still waiting.

To see that, you need a program that tidies up. First a folder.
@run mkdir -p ~/work/signals && cd ~/work/signals
mkdir -p ~/work/signals; cd ~/work/signals :: make a folder for this lesson, and go there
@see
Your prompt ends in `~/work/signals$`.
@then Write the script
A program decides for itself what it does when a signal comes. In a script you use `trap` for that: you write what should be done, and for which signal.

This script makes a file called `lock` while it's running. Many programs do that, as a sign for "I'm busy here". When it's asked to stop, it removes the file first.
@run
cat > tidy.sh <<'X'
#!/bin/bash
touch lock
trap 'rm -f lock; echo "tidied up"; exit 0' TERM
while :; do sleep 0.2; done
X
---
cat > tidy.sh <<'X' :: write the lines up to the X into a file
touch lock :: make the file that says "I'm running"
trap '...' TERM :: when SIGTERM comes, do what's in the quotes
rm -f lock :: this is in the trap: remove the file
while :; do ...; done :: do this again and again, without an end
@see
Nothing. The script is written.
@then Start it
Run it in the background, so that you can go on typing.
@run bash tidy.sh &
bash tidy.sh & :: start the script in the background
@see
A line with its number.
@then Is the lock there?
Look at the files.
@run ls
ls :: which files are there now?
@see
`lock` and `tidy.sh`. So it's running.
@then Ask it to stop
Send the polite signal.
@run kill $!; sleep 1
kill $! :: ask it to stop
sleep 1 :: give it a second to finish
@see
`tidied up`. The script says that itself.
@then Look again
Did it clean up behind itself?
@run ls
ls :: what's left?
@see
Only `tidy.sh`. Nobody removed `lock` from the outside. The program got the message, and did it itself.

@step Pull the plug
Take the same script, and stop it in the hard way. First start it again.
@run cd ~/work/signals; bash tidy.sh &
cd ~/work/signals; :: go to your practice folder
bash tidy.sh & :: start the script again, in the background
@see
A line with its number. (Give it a second to make the file.)
@then Pull the plug
What if a program doesn't react? It may be stuck, and then it can't hear you. For that there's signal number **9**, called **SIGKILL**. It isn't a request. The program never even sees it. The kernel simply ends it, at once.

What do you think happens to the file `lock`?
@run sleep 1; kill -9 $!
sleep 1; :: wait a second, in case the script has only just started
kill -9 $! :: end it at once, by force
@see
No `tidied up`. At your next Enter the shell says `Killed`.
@then What did it leave behind?
Look at the files.
@run ls
ls ~/work/signals :: what did it leave behind?
@see
`lock` is still there. The trap was never run.

It always works, and that's the problem. Imagine a database in its place, in the middle of writing. The file would be half old and half new. And many programs refuse to start the next time, because they find the `lock` and think that they're already running.
@then Clean up by hand
Now you have to do what the program couldn't.
@run rm -f lock
rm -f lock :: remove the file
@see
Nothing, so it worked.
@ask A service doesn't stop with `kill PID`. What do you do next?
* Wait some seconds and look why, and only then use -9
- Use -9 right away next time
- Restart the server
= It may be finishing requests. -9 is the last step, not the first.

@step Other signals, by name
There are about 30 signals, and not all of them mean "stop". A very useful one is number 1, called **HUP**. Long ago it meant "the telephone line was hung up". Today many services use it for something else: "read your settings again". So you can change a setting without stopping the program.

Then there's **USR1**, which has no fixed meaning at all. Each program decides what to do with it.

This script has one trap for each of the two. First write it.
@run
cat > ~/work/signals/radio.sh <<'X'
#!/bin/bash
trap 'echo "reading my settings again"' HUP
trap 'echo "bye"; exit 0' USR1
while :; do sleep 0.2; done
X
---
cat > ~/work/signals/radio.sh <<'X' :: write the script, up to the X
trap '...' HUP :: when HUP comes, print this line, and go on
trap '...' USR1 :: when USR1 comes, say goodbye, and end
@see
Nothing. The script is written.
@then Start it
In the background again.
@run bash ~/work/signals/radio.sh &
bash ~/work/signals/radio.sh & :: start it in the background
@see
A line with its number.
@then Send HUP
`kill` takes the name of a signal too, and that's easier to read than a number.
@run sleep 1; kill -HUP $!
sleep 1; :: wait a second, in case the script has only just started
kill -HUP $! :: send it the signal HUP
@see
`reading my settings again`. And the script goes on running.
@then Send USR1
The other one means "goodbye" in this script.
@run sleep 1; kill -USR1 $!
kill -USR1 $! :: and then the signal USR1
@see
`bye`, and it ends.

What if you don't have the number, but only the name? `pkill -USR1 -f radio.sh` sends the signal by name. The `-f` makes it look at the whole command, because otherwise it would only see `bash`. But first look whom you'd hit: `pgrep -af radio.sh`. And for a program that belongs to root, you need `sudo`.

@step Tidy up, however it ends
Your own scripts will often need a place for temporary files. `mktemp -d` makes a new, empty folder in `/tmp` with a name that nobody else has, and prints the name.
@run mktemp -d
mktemp -d :: make a temporary folder (d for directory)
@see
Something like `/tmp/tmp.iCLyNKFx9Z`. Run it again, and the name is different.
@then A script that cleans up
When the script is done, its folder should disappear. But what if it stops in the middle, because of a mistake, or because somebody presses Ctrl+C?

`trap` has a special word for that: **EXIT**. It isn't a real signal. It means "whenever this script ends, for whatever reason". (Only after a `-9` it doesn't work, because then nothing works.)

@run
cat > ~/work/signals/temp.sh <<'X'
#!/bin/bash
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
trap 'exit 143' TERM
echo "$tmp"
sleep 1
X
---
cat > ~/work/signals/temp.sh <<'X' :: write the script, up to the X
tmp=$(mktemp -d) :: make a temporary folder, and keep its name in tmp
trap 'rm -rf "$tmp"' EXIT :: when the script ends, remove that folder
trap 'exit 143' TERM :: when somebody asks it to stop, end. Then the line above is done too
echo "$tmp" :: print the name, so that we can check later
sleep 1 :: wait a second. It stands for real work
@see
Nothing. The script is written.
@then Run it, and keep the name
The script prints the name of its folder. Catch it in a variable, so that you can look afterwards.
@run d=$(bash ~/work/signals/temp.sh); echo "it was $d"
d=$(bash ~/work/signals/temp.sh) :: run the script, and keep what it printed
echo "it was $d" :: show the name
@see
`it was /tmp/tmp.` and some random characters.
@then Is it gone?
The script has ended. What about its folder?
@run ls -d "$d"
ls -d "$d" :: is the folder still there?
@flags fails
@see
`No such file or directory`. That's an error, and here it's just what you want: the folder is gone.

Make it a habit. Whenever a script makes something temporary, the **very next line** is the trap that removes it. In the lab you'll write one yourself.

@watch lP7xoqkqDZQ :: Process signals :: tutoriaLinux
The signals you'll use, and how to send them.
- Which two signals can't be caught?
@watch ccBGsPedE9Q :: The Missing Semester, lecture 2: signals :: MIT :: 26:04-31:59
With a small Python program that refuses to stop.
- What does Ctrl+C send? And Ctrl+Z?

@read
## The ones to know
| Number | Name | Meaning | Can be caught? |
| --- | --- | --- | --- |
| 1 | HUP | terminal closed. Services: read settings again | yes |
| 2 | INT | Ctrl+C | yes |
| 3 | QUIT | Ctrl+\\: stop, and leave a memory dump | yes |
| 9 | KILL | stop now | **no** |
| 11 | SEGV | the program touched memory that isn't its own | yes |
| 15 | TERM | please stop | yes |
| 18 | CONT | go on | yes |
| 19 | STOP | pause | **no** |
| 20 | TSTP | Ctrl+Z | yes |

The last column says whether a program can have a trap for it. For 9 and 19 it can't. The kernel does those itself.

You only need to remember four: **1** (HUP), **2** (INT, that's Ctrl+C), **9** (KILL) and **15** (TERM). `kill -l` lists them all.

## A clean stop
When a good service gets TERM, it does three things: it stops taking new requests, finishes the ones it has, and closes its files. That's called a **graceful shutdown**, and it's how you update a website without a single visitor noticing.

Most programs on a server are started and stopped by another program, a manager. In module 10 you'll meet **systemd**, which does that here. Later there'll be Docker and Kubernetes. All of them work in the same way: they send TERM, wait for a while, and if the program is still there, they send KILL. So if a program ignores TERM, each stop takes very long, and ends with the plug being pulled.

So the order is always:

1. `kill PID`
2. wait, and look at the log
3. only then `kill -9 PID`, and write down that you did

## Who may send?
You may send signals to your own processes. root may send them to all.

`pkill name` and `killall name` go by name. Be careful with `pkill -f`: it compares the whole command, and may hit more than you meant. Look first with `pgrep -af` and the same pattern. It's the `ls` before the `rm`.

## In scripts
```
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
```

`EXIT` isn't a real signal. Bash runs it whenever the script ends, for whatever reason, except `-9`. This is the right way to tidy up temporary files.

One surprise: if your script is in the middle of a command, such as a `sleep 30`, it only looks at the signal when **that command has ended**. So it seems not to react for up to 30 seconds. That's why the scripts here sleep in many short steps, and not in one long one.

@lab
@setup
mk $W/signals
cat > /usr/local/bin/stubborn <<'X'
#!/bin/bash
trap 'echo "TERM ignored" >> /var/tmp/stubborn.log' TERM
trap 'echo reloaded > /var/tmp/stubborn.state' HUP
trap 'echo clean > /var/tmp/stubborn.state; exit 0' USR1
while :; do sleep 0.2; done
X
chmod 755 /usr/local/bin/stubborn
[ -e $W/signals/.ready ] || { rm -f /var/tmp/stubborn.*; touch /var/tmp/stubborn.log; setsid bash /usr/local/bin/stubborn >/dev/null 2>&1 </dev/null & sleep 0.4; touch $W/signals/.ready; }
@task A stubborn service
`stubborn` is running as root and ignores TERM. Read its script `/usr/local/bin/stubborn`, find out which signal makes it stop **cleanly**, and use that one.
@hint cat /usr/local/bin/stubborn. The trap lines show what it does with each signal.
@hint sudo pkill -USR1 -f stubborn (look first with pgrep -af)
@check
! pgrep -f 'bin/stubborn' >/dev/null || no "It's still running."
[ "$(cat /var/tmp/stubborn.state 2>/dev/null)" = clean ] || no "It stopped, but not cleanly. Remove ~/work/signals/.ready, press Set up, and try again."
@solve sudo pkill -USR1 -f bin/stubborn; sleep 0.6
@task A script that tidies up
Write `~/work/signals/job.sh`: it makes a temporary folder with `mktemp -d`, writes that folder's path to `~/work/signals/where.txt`, then sleeps for 30 seconds in short steps (`for i in {1..150}; do sleep 0.2; done`). However it ends, except with -9, the folder must be gone.
@hint Start from temp.sh in Start. Change where the path is written, and how long it sleeps.
@hint trap 'rm -rf "$tmp"' EXIT; trap 'exit 143' TERM INT
@check
f $W/signals/job.sh; rm -f $W/signals/where.txt
su student -c 'cd ~ && exec bash work/signals/job.sh' >/dev/null 2>&1 & sleep 1
d="$(cat $W/signals/where.txt 2>/dev/null)"; [ -n "$d" ] && [ -d "$d" ] || { pkill -f signals/job.sh; no "where.txt should hold the path of a folder that exists while the script runs."; }
pkill -TERM -f signals/job.sh; sleep 1
[ ! -d "$d" ] || { pkill -9 -f signals/job.sh; no "After a TERM, the folder is still there."; }
@solve
cat > ~/work/signals/job.sh <<'X'
#!/bin/bash
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
trap 'exit 143' TERM INT
echo "$tmp" > ~/work/signals/where.txt
for i in {1..150}; do sleep 0.2; done
X

@quiz
@q Why is `kill -9` the last choice?
* The program can't finish its work or tidy up
- It needs a restart afterwards
- It's slower
- It stops other programs too
= Half-written files, lost requests and leftover locks are the price.

@q Type the command that politely asks process 4321 to stop.
~ (sudo )?kill( -(15|TERM|SIGTERM|s TERM))? 4321
! kill 4321
= 15 is what kill sends by itself.

@q Each `docker stop` of your container takes exactly 10 seconds. Why?
* The program doesn't react to TERM, so Docker waits and then kills it
- Docker is slow
- The network is slow
- The image is big
= Often a shell is process 1 and doesn't pass on the signal. Use exec.

@q What does SIGHUP usually do to a service such as nginx?
* It reads its settings again without stopping
- It stops at once
- It updates itself
- It clears its logs
= The name comes from "hang up", the end of a phone line.

@q In a script, how do you make sure a temporary folder is removed however the script ends?
* trap 'rm -rf "$tmp"' EXIT
- rm at the last line
- Run it with sudo
- kill -9 at the end
= The last line isn't reached if the script stops early.

@remember
- TERM first, wait, look, then KILL.
- A good service finishes its work when it gets TERM.
- `trap '...' EXIT` tidies up in scripts.

@lesson jobs :: Jobs, tmux and priorities :: 45
@goals
- Move work between the foreground and the background
- Keep a session alive after you disconnect
- Give a heavy job a lower priority
@big Your shell can run several things at once. tmux keeps them all running, even when your connection drops.
@like Pans on a stove. You work with the one in front of you while others simmer at the back. tmux keeps the kitchen running after you've gone home.
@words
job :: something started from this shell
foreground, background :: has the keyboard, or not
terminal multiplexer :: a program that holds many terminals, such as tmux
niceness :: from -20 to 19. The higher, the more it lets others go first

@step Background
`&` starts something at the back. `jobs` lists what you have there.
@run sleep 100 & sleep 200 & jobs; kill %1 %2
& :: don't wait for it
jobs :: the jobs of this shell
%1 :: job number 1
@see
Two lines, `[1]` and `[2]`, both *Running*.

@step Pause and carry on
Do this by hand. Start the first line, press **Ctrl+Z**, then type `bg`, then `fg`, then press **Ctrl+C**.
@run sleep 300
Ctrl+Z :: pause it, and give me the prompt
bg :: let it go on, in the background
fg :: bring it to the front again
Ctrl+C :: stop it
@flags screen
@see
`[1]+ Stopped`, then `[1]+ sleep 300 &`, and then it's in front again.
@ask You pressed Ctrl+Z in an editor and it's gone. What happened?
* It's paused. Type fg to get it back
- It crashed
- Your work is lost
= Ctrl+Z pauses. Everything is still in memory.

@step A session that survives
A tmux **session** goes on when you close the laptop. Make one that runs something, without opening it.
@run tmux new-session -d -s night 'for i in {1..60}; do echo "step $i"; sleep 1; done'
tmux :: the program that keeps terminals alive
new-session -d -s night :: a new session called night, in the background
'for i in {1..60}; do ...; done' :: what runs in it: say the step and wait a second, 60 times
@see
Nothing. It runs somewhere you can't see it.
@then Which sessions are there?
List them.
@run tmux ls
tmux ls :: list sessions
@see
A line that starts with `night`.
@then Look inside
You can look at its screen without going in.
@run tmux capture-pane -pt night | head -3
capture-pane -pt night :: print what's on the screen of night
head -3 :: only the top of it
@see
`step 1`, `step 2`, `step 3`. It works without you. It belongs to tmux, and not to your connection.
@then End it
You're done with it.
@run tmux kill-session -t night
kill-session -t night :: end it
@see
Nothing. The session is gone.

@step Be nice
A heavy job shouldn't slow down everyone else. `nice` starts a program politely: others go first.
@run nice -n 15 sleep 60 &
nice -n 15 :: start it with niceness 15
sleep 60 & :: the program: here one that only waits, in the background
@see
A line with its number.
@then How nice is it?
`ps` has a column for that.
@run ps -o pid,ni,comm -p $!
ni :: the column with the niceness
-p $! :: only this process
@see
`15` under NI.
@then Change it while it runs
You don't have to stop a program for this.
@run renice -n 19 -p $!
renice -n 19 :: set the niceness to 19
-p $! :: for this process
@see
A line that names the old and the new value: 15 and 19. As a normal user you can only go up. Lower values need root.
@then Clean up
End the program.
@run kill $!
kill $! :: end it
@see
Nothing.

@watch HzsgkzCL9ow :: Background and foreground :: Learn Linux TV :: 2:08-12:11
Ctrl+Z, bg, fg and jobs, with real programs.
- What's the difference between Stopped and Running in the list?
@watch U41BTVZLKB0 :: tmux for beginners :: Linux Training Academy
Everything you need for the first month, in twelve minutes.
- How do you leave a session without ending it?
@watch e8BO_dYxk5c :: The Missing Semester (2020): job control :: MIT :: 2:17-14:04 :: extra
How signals and jobs belong together.
- What does nohup do?

@read
## Jobs
| Keys or command | Does |
| --- | --- |
| `cmd &` | start in the background |
| Ctrl+Z | pause the one in front |
| `bg`, `bg %2` | let it go on at the back |
| `fg`, `fg %2` | bring it to the front |
| `jobs -l` | list, with PIDs |
| `wait` | wait until all jobs are done |

A background job can still write to your screen. Send its output to a file.

## When you disconnect
When a terminal closes, the kernel sends HUP to the programs in it, and most of them stop. Three ways around that:

- **tmux:** the best way for work you do by hand. Start it **before** the long job.
- `nohup cmd > out.log 2>&1 &`: starts a program that ignores HUP. `disown` does it for a job that's already running.
- **A systemd service** (module 10): the right way for anything that should always run. A web server that lives in someone's tmux isn't a service. It's an accident waiting for a restart.

## tmux in ten keys
Everything starts with **Ctrl+B**. Press it, let go, then:

| Then press | To |
| --- | --- |
| `d` | detach: leave, and let it run |
| `c`, `n`, `p` | new window, next, previous |
| `%`, `"` | split, side by side or above each other |
| arrow keys | go to the other pane |
| `[` | scroll back (q to leave) |

`tmux new -s work` starts a session, `tmux attach -t work` takes you back. A good habit is `tmux new -A -s main` right after you log in to a server: it attaches if the session is there, and makes it if not.

> The practice terminal on this page already runs inside tmux, and its keys are switched off. So start tmux there only with commands, or try the keys on your Pi.

## Who gets the processor?
The kernel divides processor time among all processes that are ready. Niceness changes the shares: each step is about 25%. A process with 0 next to one with 19 gets roughly 70 times as much. But **if nobody else wants it**, the nice one gets everything. So `nice` costs you nothing on a quiet machine.

`ionice` does the same for the disk: `nice -n 19 ionice -c3 tar ...` makes a backup that hardly bothers anyone.

Today, servers mostly use **cgroups** for this. They can set hard limits for a whole group of processes: this service gets at most one core and 512 MB. systemd and Docker both use them. You'll set such limits in module 10.

@lab
@setup mk $W/jobs
@task Leave something running
Start a tmux session called `watcher` that runs `~/work/jobs/count.sh`. Write that script: once a second it adds the time to `~/work/jobs/ticks.txt`, forever. (`date +%T` prints the time. You know the endless loop from the last lesson.) Leave it running.
@hint while :; do date +%T >> ~/work/jobs/ticks.txt; sleep 1; done
@hint tmux new-session -d -s watcher 'bash ~/work/jobs/count.sh'
@check
su student -c 'tmux has-session -t watcher' 2>/dev/null || no "There's no tmux session called watcher."
f $W/jobs/ticks.txt; a=$(wc -l < $W/jobs/ticks.txt); sleep 2.3; [ "$(wc -l < $W/jobs/ticks.txt)" -gt "$a" ] || no "ticks.txt isn't growing."
@solve
echo 'while :; do date +%T >> ~/work/jobs/ticks.txt; sleep 1; done' > ~/work/jobs/count.sh
tmux new-session -d -s watcher 'bash ~/work/jobs/count.sh'; sleep 1.2
@task Calm it down
A program called `cruncher` is running with normal priority, and bothers everyone. Give it the niceness 19, without stopping it.
@setup [ -e $W/jobs/.ready ] || { cp /bin/sleep /usr/local/bin/cruncher; setsid /usr/local/bin/cruncher 1000000 >/dev/null 2>&1 </dev/null & sleep 0.3; touch $W/jobs/.ready; }
@hint Find its number with pgrep cruncher. It belongs to root, so you need sudo for renice.
@check
p=$(pgrep -x cruncher | head -1); [ -n "$p" ] || no "cruncher isn't running any more. Remove ~/work/jobs/.ready and press Set up."
[ "$(ps -o ni= -p $p | tr -d ' ')" = 19 ] || no "Its niceness is $(ps -o ni= -p $p | tr -d ' ')."
@solve sudo renice -n 19 -p $(pgrep cruncher) >/dev/null

@quiz
@q You start a four-hour copy over SSH, and must close your laptop. What should you have done first?
* Started tmux on the server, and the copy in it
- Used sudo
- Added && to the command
- Raised its priority
= tmux runs on the server. Your connection only looks at it.

@q You pressed Ctrl+Z on a running program and want it to go on in the background. Type the command.
~ bg( %?\+?\d*)?
! bg
= fg would bring it back to the front.

@q A backup runs with nice 19 on a machine that has nothing else to do. How fast is it?
* As fast as without nice
- 70 times slower
- Half as fast
- It doesn't run
= Niceness only matters when others want the processor too.

@q What's the right home for a program that must always run?
* A systemd service
- A tmux session
- A job with &
- A terminal that stays open
= It starts at boot, comes back after a crash, and keeps logs.

@q In tmux, what does Ctrl+B and then d do?
* Leaves the session, while everything in it goes on
- Deletes the session
- Closes the window
- Splits the screen
= Come back with tmux attach.

@remember
- `&`, Ctrl+Z, `bg`, `fg`, `jobs`.
- Long work on a server: tmux first. Permanent work: a service.
- `nice -n 19` for heavy jobs. It costs nothing when the machine is quiet.

@lesson syscalls :: Watching system calls with strace :: 50
@goals
- Explain what a system call is
- Read a line of strace
- Find a missing file or a refused permission with it
@big A program can do nothing by itself except calculate. For everything else it must ask the kernel. `strace` lets you listen in.
@like Listening to someone's phone calls. You don't know what they think, but you hear every request they make, and each answer.
@words
system call :: a request from a program to the kernel
kernel mode, user mode :: the two states of the processor. Only in the first one is everything allowed
ENOENT :: no such file or folder
EACCES :: permission denied

@step Hear one command
Even `echo` makes dozens of calls. Look at the last few.
@run strace /bin/echo hello 2>&1 >/dev/null | tail -6
strace COMMAND :: run it, and print each system call
2>&1 >/dev/null :: strace writes to stream 2: send that into the pipe, and drop echo's own output
@see
A line `write(1, "hello\n", 6) = 6`. Read it as: write to number 1, this text, 6 bytes. The answer was: 6 written.

@step Which files does it open?
"Where does this program read its settings from?" You can watch it. strace shows every question a program asks the kernel. Filter for those about files.
@run strace -f -e trace=%file bash -lc true 2>&1 | head -5
strace :: show what a program asks the kernel
-f :: also follow the children
-e trace=%file :: only calls that have to do with files
bash -lc true :: the program to watch: a login shell that does nothing
2>&1 :: strace writes to the way out for errors. Send it to the pipe too
@see
Five long lines, each with a path in quotes. There are many more.
@then Only the ones that matter
Most of those are libraries. Keep only the lines about the startup files you know from module 6.
@run strace -f -e trace=%file bash -lc true 2>&1 | grep -e profile -e bashrc
grep -e profile -e bashrc :: lines with one of these two words
@see
Fewer lines. Some end in `ENOENT`, which means: it looked for this file, and there is none.
@then Only the paths
You know `grep -o`: show only the part that fits. Here that's whatever is in quotes and starts with a `/`.
@run strace -f -e trace=%file bash -lc true 2>&1 | grep -o '"/[^"]*"' | grep -e profile -e bashrc | sort -u
grep -o '"/[^"]*"' :: only the parts in quotes that start with /, so the paths
sort -u :: each path only once
@see
The startup files, such as `/etc/profile`. You don't have to believe the manual. You can watch it.
@ask A program says only "Error: could not start". How does strace help?
* The last failed calls before the message often name the file or the permission
- It repairs the program
- It translates the message
= Look for = -1 near the end.

@step Count
`-c` gives a summary in place of the list.
@run strace -c ls /etc 2>&1 >/dev/null | head -12
-c :: count calls and time
@see
A table of calls. `errors` shows how many failed. A few failures are normal: programs try several places.

@step Find the call that failed
Here are two failures, seen from the inside. Look at the end of each line.
@run strace cat /nope 2>&1 | grep 'openat.*nope'; strace cat /etc/shadow 2>&1 | grep 'openat.*shadow'
2>&1 :: strace writes to stream 2, so send that into the pipe too
grep 'openat.*nope' :: only the call that tries to open this file
= -1 :: this call failed. The reason is behind it
@see
`= -1 ENOENT (No such file or directory)`: it isn't there. Then `= -1 EACCES (Permission denied)`: it's there, and you may not read it.

@watch 2beOYY4S0B8 :: Kernel mode and user mode :: Ben Dicken :: 3:42-17:25
What really happens at the border between a program and the kernel, with strace on screen.
- Why can't a program simply read the disk itself?
@watch xKLgH_F93ow :: strace explained: see what any program is really doing :: Richard Blundell
Four small cases: a missing file, a refused one, one that hangs and one that's slow.
- What do you look for first?
@watch 8VYT9TcUmKs :: The Missing Semester: system call tracing :: MIT :: 24:36-35:15 :: extra
From MIT's lecture on debugging.
- When is strace better than print statements?

@read
## The border
The processor has two modes. In **user mode**, where your programs live, some instructions are simply forbidden: talking to the disk, the network card, or another program's memory. In **kernel mode** everything is allowed.

A **system call** is the only door. The program puts a number and some values in place and executes one special instruction. The processor switches to kernel mode and jumps to a fixed spot in the kernel. The kernel checks whether this is allowed, does it, and goes back.

This door is what makes a Linux system safe. Every permission you learned in module 7 is checked right there. No program can get around it.

There are about 350 calls. A handful does most of the work:

| Call | Asks for |
| --- | --- |
| `openat` | open a file |
| `read`, `write`, `close` | use it |
| `fstat` | the facts about a file |
| `mmap`, `brk` | memory |
| `clone`, `execve`, `wait4` | processes (fork, exec, wait) |
| `socket`, `connect`, `accept` | the network |
| `futex` | wait for another thread |
| `exit_group` | end |

## Reading a line
```
openat(AT_FDCWD, "/etc/shop.conf", O_RDONLY) = -1 ENOENT (No such file or directory)
```

The name of the call, its values, and after the `=` the answer. A number of 0 or more is a success. `-1` is a failure, with the reason behind it.

The reasons you'll see most: `ENOENT` (not there), `EACCES` (no permission), `ECONNREFUSED` (nobody listens at that port), `ETIMEDOUT` (no answer), `EADDRINUSE` (the port is taken), `ENOSPC` (disk full).

## Four problems, four commands
| Problem | Try |
| --- | --- |
| fails with a useless message | `strace -f -o out.txt cmd`, then read out.txt from the end |
| which settings file? | `strace -f -e trace=openat cmd` |
| hangs | `sudo strace -p PID`: it shows the call it's waiting in |
| slow | `strace -c`, or `-T` for the time of each call |

If a program hangs in `read(5, ...`, look at `/proc/PID/fd/5` to see what number 5 is.

## Mind the cost
strace stops the program at every call. It can become 100 times slower. On a busy production server, use it for a few seconds, or not at all. Modern tools based on **eBPF**, such as `bpftrace`, do the same with hardly any cost. You'll meet them in the third year.

`ltrace` shows calls to libraries, and `lsof -p PID` shows all open files at once, without slowing anything down.

@lab
@setup
mk $W/syscalls
cat > /usr/local/bin/shopctl <<'X'
#!/usr/bin/python3
import sys
try: open("/etc/shopctl/license.key").read()
except OSError: sys.exit("shopctl: fatal: startup failed")
print("shopctl 2.4 ready")
X
cat > /usr/local/bin/pricer <<'X'
#!/usr/bin/python3
import sys
try: open("/var/lib/pricer/rates.db").read()
except OSError: sys.exit("pricer: error 17")
print("prices loaded")
X
chmod 755 /usr/local/bin/shopctl /usr/local/bin/pricer
[ -e /var/lib/pricer ] || { mkdir -p /var/lib/pricer; echo 1 > /var/lib/pricer/rates.db; chmod 600 /var/lib/pricer/rates.db; }
@task What's missing?
`shopctl` stops with a message that says nothing. Find out with strace which file it needs (don't read its code). Create that file, with any contents, so that `shopctl` starts.
@hint strace shopctl 2>&1 | grep ENOENT | tail -5, or read the last 20 lines with tail -20.
@hint It's a file under /etc/shopctl, and the folder doesn't exist either.
@check o="$(st shopctl 2>&1)"; [ "$o" = "shopctl 2.4 ready" ] || no "shopctl says: $o"
@solve sudo mkdir -p /etc/shopctl; echo x | sudo tee /etc/shopctl/license.key >/dev/null
@task And why does this one fail?
`pricer` fails too, for another reason. Find the file with strace. Then let **others read** it, with the smallest change.
@hint This time the answer isn't ENOENT.
@check
o="$(st pricer 2>&1)"; [ "$o" = "prices loaded" ] || no "pricer says: $o"
[ "$(stat -c %a /var/lib/pricer/rates.db)" = 604 ] || [ "$(stat -c %a /var/lib/pricer/rates.db)" = 644 ] || no "It works, but the mode is $(stat -c %a /var/lib/pricer/rates.db). Only reading is needed."
@solve sudo chmod o+r /var/lib/pricer/rates.db

@quiz
@q Why can't a normal program write directly to a disk, past all permissions?
* In user mode the processor refuses such instructions. It must ask the kernel
- It would be too slow
- It doesn't know the address
- It can
= The system call is the only door, and the kernel checks everyone there.

@q strace shows `openat(..., "/etc/app.yml", O_RDONLY) = -1 EACCES`. What's the problem?
* The program isn't allowed to open that file
- The file doesn't exist
- The disk is full
- The file is empty
= Not there would be ENOENT.

@q A program hangs. Type the command that shows which system call process 812 is waiting in.
~ (sudo )?strace (-f )?-p ?812
! sudo strace -p 812
= Then look up the number of the open file in /proc/812/fd.

@q Why shouldn't you leave strace running on a busy production database?
* It stops the program at each call, and can make it many times slower
- It changes the data
- It needs a restart
- It fills the memory
= Use it briefly, or use tools based on eBPF.

@q `read(0, ` is the last line, and the program seems to hang. What is it waiting for?
* Input from your keyboard
- The disk
- The network
- Another program's end
= Number 0 is standard input.

@remember
- Programs ask, the kernel decides. That request is a system call.
- `strace -f cmd`, then look for `= -1` near the end.
- ENOENT: not there. EACCES: not allowed. ECONNREFUSED: nobody listening.

@solo A process in trouble
A service called `ledgerd` runs under the user `ledger`, and has stopped answering. Without stopping it: write in `~/work/solo/ledger.txt` three lines: its PID, the full path of the file it has open for writing, and the value of `LEDGER_ENV` in its environment. Then stop it cleanly: it must write `closed` to its own file.
@setup
mk $W/solo; id ledger >/dev/null 2>&1 || useradd -r -s /bin/bash ledger
pkill -9 -f bin/ledgerd; rm -f $W/solo/ledger.txt; rm -rf /var/lib/ledger; mkdir -p /var/lib/ledger; chown ledger: /var/lib/ledger
cat > /usr/local/bin/ledgerd <<'X'
#!/bin/bash
exec 6>>"/var/lib/ledger/book-$LEDGER_ENV.txt"
trap 'echo closed >&6; exit 0' TERM
while :; do sleep 0.3; done
X
chmod 755 /usr/local/bin/ledgerd
e=blue$(( ${SEED:-7} % 90 + 10 )); setsid su ledger -s /bin/bash -c "LEDGER_ENV=$e exec bash /usr/local/bin/ledgerd" >/dev/null 2>&1 </dev/null & sleep 0.6
printf '%s\n%s\n%s\n' "$(pgrep -u ledger -f bin/ledgerd | head -1)" "/var/lib/ledger/book-$e.txt" "$e" > /var/lib/ledger/.key; chmod 600 /var/lib/ledger/.key
@check
f $W/solo/ledger.txt; [ "$(xargs < $W/solo/ledger.txt)" = "$(xargs < /var/lib/ledger/.key)" ] || no "The three lines aren't right yet."
! pgrep -f bin/ledgerd >/dev/null || no "ledgerd is still running."
grep -q closed "$(sed -n 2p /var/lib/ledger/.key)" || no "It was stopped, but not cleanly."
@solve
p=$(pgrep -u ledger -f bin/ledgerd | head -1); { echo $p; sudo readlink /proc/$p/fd/6; sudo cat /proc/$p/environ | tr '\0' '\n' | sed -n 's/^LEDGER_ENV=//p'; } > ~/work/solo/ledger.txt; sudo kill $p; sleep 0.8

@exam
@q In which order do these happen when you type `date > now.txt`?
* fork, open now.txt as number 1, exec date
- exec date, fork, open now.txt
- open now.txt, exec date, fork
- date opens now.txt itself
= The child prepares its streams between fork and exec.

@q A process ignores TERM for 60 seconds, and its log says "finishing 12 requests". What do you do?
* Let it finish, as long as it makes progress
- Send -9 at once
- Restart the server
- Remove its files
= That's a graceful shutdown at work.

@q `strace -p` on a hung process shows `connect(7, {... 10.0.3.9, port 5432 ...}` and nothing more. What's the likely story?
* It's waiting for a database at 10.0.3.9 that doesn't answer
- It has run out of memory
- It can't open a file
- It's a zombie
= No answer at all often means a firewall or a machine that's down.

@q Type the ps option (with its value) that sorts the most memory-hungry processes first.
~ --sort[= ]-(rss|%mem|pmem)
! --sort=-rss
= The minus means: largest first.

@q A process is in state T. How do you let it go on?
* Send it SIGCONT, or use fg
- Send it SIGKILL
- Restart the parent
- Nothing helps
= T means stopped, for example with Ctrl+Z.
