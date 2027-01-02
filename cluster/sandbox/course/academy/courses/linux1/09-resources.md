@module resources :: CPU, memory and disk
How to tell what a slow or full machine is short of, and what's under the files: disks, filesystems and mounts.
@goals
- Judge load, memory and disk use without falling for the usual misreadings
- Explain what happens when memory runs out, and find the victim in the logs
- Make a filesystem, look inside it, and write a correct fstab line

@lesson load :: Is the processor busy? :: 45
@goals
- Read the load average together with the number of cores
- Tell "busy calculating" from "waiting for the disk"
- Use the USE method as a checklist
@big Load is the length of the queue: how many processes are running or waiting. It only means something next to the number of cores.
@like Checkouts in a supermarket. Four customers at four open checkouts is fine. Four customers at one checkout is a queue.
@words
load average :: the average number of processes running or waiting, over 1, 5 and 15 minutes
core :: one worker in the processor. Each does one thing at a time
iowait :: time in which the processor had nothing to do, because everyone waited for the disk
saturation :: more work than can be done now, so a queue builds up

@step Three numbers and one more
"The server is slow." You'll hear that often. There are four things that can be too small for the work: the **processor**, the **memory**, the **disk** and the **network**. In this module you learn to check the first three, and not to guess. First the processor.

A processor is made of **cores**. Think of a supermarket, where each core is an open checkout. Each one serves one customer at a time. The customers are your processes.

The **load** is the number of customers: those being served, and those standing in line. `uptime` shows it, as an average over the last 1, 5 and 15 minutes. But the number alone says nothing. Four customers at four checkouts is fine. Four customers at one checkout is a queue. So you also need the number of cores, and `nproc` tells you that.
@run uptime; nproc
uptime :: how long the server has been running, and at the end its load
load average :: three numbers: the last minute, the last 5 minutes, and the last 15
nproc :: how many cores there are
@see
For example `load average: 2.00, 0.59, 0.31`, and `16` cores. Now **divide**: 2 divided by 16 is about 0.1. So most of the checkouts are empty.

- well below 1 for each core: there's room
- about 1: all are busy, and nobody is waiting
- above 1: there's a queue

(Your practice server is only a part of a bigger computer. These numbers are those of the whole computer.)

@step Make some load
Why are there three numbers? So that you can see **where it's going**. Look at them first, before anything happens.
@run cat /proc/loadavg
cat /proc/loadavg :: the same three numbers, straight from the kernel
@see
Three numbers with a dot in them: for the last minute, the last 5, and the last 15. Remember the first one. (Ignore the last two things in the line.)
@then Make some load
This keeps one core busy for 12 seconds, with a loop that does nothing, as fast as it can. `timeout` stops it. So be patient.
@run timeout 12 sh -c 'while :; do :; done'
timeout 12 :: stop the following command after 12 seconds
sh -c '...' :: run what's in the quotes in another shell. sh is a simple relative of bash
while :; do :; done :: again and again: do nothing
@flags wait=30 fails
@see
Nothing for 12 seconds, and then your prompt.
@then Look again
Compare the three numbers with the ones from before.
@run cat /proc/loadavg
cat /proc/loadavg :: the three numbers now
@see
The first number went up a bit. The third has hardly changed, because 12 seconds are little in 15 minutes.

So if the first is the highest, it's getting busier right now. If the last is the highest, the worst is over.
@ask Load is 9, 4, 2 on 4 cores. What's happening?
* It has become busy in the last minutes, and it's too much
- It was busy and is calming down
- Everything's fine
= The newest number is the highest, and it's more than the cores can do.

@step What are the cores doing?
A high load can have two very different reasons. Either the cores are really **working**. Or they have nothing to do, because all the processes are **waiting for the disk**. On Linux, those who wait for the disk are counted in the load too. A faster processor would help in the first case, and not at all in the second.

`vmstat` shows you which one it is. It prints one line each second. There are many columns, and you only need a few of them for now.
@run vmstat 1 4
vmstat 1 4 :: print a line every second, four times
r :: how many processes want a core right now (running)
b :: how many are stuck, waiting for the disk (blocked)
us :: percent of the time spent on your programs (user)
sy :: percent spent by the kernel (system)
id :: percent with nothing to do (idle)
wa :: percent waiting for the disk (wait)
@see
Four lines. Ignore the first one. It's the average since the server was started. The others are what's happening now.

Look at the four columns `us`, `sy`, `id` and `wa`. Together they make about 100. If `id` is high, the processor is bored. If `us` is high, it's working hard. And if `wa` is high, the disk is the problem.

@step How long does a command need?
You can ask the same question about one single command: is it working, or is it waiting? Put `time` in front of it.

You get three times. `real` is what a clock on the wall would show. `user` is how long the processor really worked for your program. `sys` is how long the kernel worked for it.

Compare two commands. `sleep 1` only waits. The second one counts from 0 to 300000, and never stops to rest. (`-lt` means "less than", and `$(( ))` calculates, as you know from module 6.)
@run time sleep 1; time sh -c 'i=0; while [ $i -lt 300000 ]; do i=$((i+1)); done'
time sleep 1 :: how long does it take to do nothing for a second?
time sh -c '...' :: and how long does this loop take?
i=0 :: start at 0
while [ $i -lt 300000 ] :: as long as i is less than 300000
i=$((i+1)) :: add one
@see
For `sleep`, `real` is one second, but `user` is almost zero. It was waiting. For the loop, `real` and `user` are nearly the same. It was working the whole time.

So if somebody says "this job takes an hour", put `time` in front. If `user` is small, a faster processor won't help you. The job is waiting for something else, such as a disk or another server.

@step Divide two numbers
In the lab you'll need a division with a dot in the result, such as 1.5. The shell can calculate, but it only knows **whole numbers**. It simply throws away what's behind the dot, and doesn't tell you.

`awk` can do it. You know it from module 4: it reads a line, and `$1` and `$2` are the first and the second column. So give it a line with two numbers, and let it divide them.
@run echo $((3 / 2)); echo "3 2" | awk '{print $1 / $2}'
echo $((3 / 2)) :: the shell calculates, with whole numbers only
echo "3 2" | :: hand a line with two numbers to awk
awk '{print $1 / $2}' :: divide the first by the second, and print the result
@see
`1`, which is wrong, and then `1.5`.

In the lab, the two numbers are in a file, on one line. Then you don't need the `echo`: `awk` can read the file itself.

@watch 4bJmzHh4pg0 :: How to interpret load average :: Learn Linux TV :: 2:20-15:22
Load, step by step, with the number of cores.
- Which of the three numbers would you alert on?
@watch FJW8nGV4jxY :: Linux performance tools :: Brendan Gregg (then at Netflix) :: 0:00-12:00
A conference talk by the best-known performance engineer. He starts with wrong methods that everyone uses.
- What's the "streetlight" method? When did you last do that?
@watch FJW8nGV4jxY :: Linux performance tools: the USE method, live :: Brendan Gregg :: 36:36-42:09 :: extra
He applies the checklist to a real problem.
- In which order does he look?

@read
## What load really counts
On Linux, load counts the processes that are **running**, those that are **ready and waiting for a core**, and also those that are **waiting for the disk**. (In `ps`, the last ones have the letter `D`, as you saw in module 8.)

So a high load has two very different causes:

| Load | Idle | Cause |
| --- | --- | --- |
| high | near 0 | too much calculating |
| high | high, with `wa` or many `D` | slow disk or network storage |

Adding cores helps in the first case, and does nothing in the second. Always look at `vmstat` next to the load.

As a rule: load per core below 0.7 is comfortable, around 1 is full, above 1 means that work is waiting. But don't panic at a number. If users are happy, a load of 1.2 per core during a nightly job isn't a problem.

## us, sy, id, wa, st
- **us:** your programs. If it's high, find the program with `top`.
- **sy:** the kernel, working for the programs. If it's high, somebody is asking the kernel for very many small things, or starting new processes all the time.
- **id:** nothing to do.
- **wa:** waiting for the disk.
- **st:** *stolen*. Many servers in the cloud aren't real computers. They're parts of a big one, and several customers share it. If `st` is often above a few percent, the others are taking your share.

## A method, not a guess
Brendan Gregg's **USE method** is a checklist. For every resource (processor, memory, disk, network) ask three things:

- **Utilization:** how busy is it?
- **Saturation:** is there a queue?
- **Errors:** does anything fail?

| | Utilization | Saturation | Errors |
| --- | --- | --- | --- |
| CPU | `vmstat` us+sy | `r` above the number of cores | |
| Memory | `free` available | swapping: `si`, `so` | OOM kills in the journal |
| Disk | `df`, `iostat -x` %util | `aqu-sz`, state `D` | kernel log |
| Network | `ip -s link` | `ss` queues | errors, dropped |

You don't know all of these commands yet, and you don't need to. What matters is the idea. Go through the four resources in a fixed order, and ask the same three questions each time. It takes two minutes, and it stops you from staring at the one number you happen to know.

## Limits in containers
Your practice server is a **container**: a part of a bigger computer that looks like a server of its own. You'll learn all about them in a later stage. One thing matters here. A container **sees** all the cores of the computer, but it may only **use** its share of them.

The share is written in the file `/sys/fs/cgroup/cpu.max`, as two numbers. For example, `50000 100000` means: in every period of 100000, it may work for 50000. So that's half a core. If a program wants more, it's paused until the next period begins. That's called **throttling**. Then the program is slow, although the computer has nothing to do.

@lab
@setup
mk $W/load
cat > $W/load/cases.txt <<'X'
A: cores=8 load=7.8 us=94 sy=4 id=2 wa=0
B: cores=4 load=12.1 us=3 sy=2 id=20 wa=75
C: cores=16 load=4.0 us=22 sy=3 id=75 wa=0
D: cores=2 load=9.5 us=91 sy=8 id=1 wa=0
X
own $W/load
@task Four machines
`~/work/load/cases.txt` describes four servers. Write one line for each into `~/work/load/answers.txt`, such as `A full`. Use these words: `fine` (plenty of room), `full` (cores just about all used, almost no queue), `overloaded` (too much calculating, long queue), `disk` (waiting for storage).
@hint Divide the load by the cores first: below 0.7 is fine, about 1 is full, far above 1 is a queue. Then look at us (calculating) and wa (waiting for the disk).
@check is $W/load/answers.txt "A full B disk C fine D overloaded"
@solve printf 'A full\nB disk\nC fine\nD overloaded\n' > ~/work/load/answers.txt
@task Is it throttled?
Your campus server has a processor limit. Read the file `cpu.max` in `/sys/fs/cgroup`: the first number is the time it may use, in each period given by the second. Save the number of **cores** that makes, such as `0.5`, in `~/work/load/cores.txt`.
@hint cat /sys/fs/cgroup/cpu.max, and divide the first number by the second.
@check is $W/load/cores.txt "$(awk '{printf "%g", $1/$2}' /sys/fs/cgroup/cpu.max)"
@solve awk '{printf "%g\n", $1/$2}' /sys/fs/cgroup/cpu.max > ~/work/load/cores.txt

@quiz
@q A server with 16 cores has a load of 8. What do you think?
* Half of its cores are busy. It's fine
- It's overloaded
- It needs a restart
- Half of the users are gone
= Always compare the load with the cores.

@q Load is 30 on 8 cores, but the processor is 80% idle. What's the most likely cause?
* Many processes are waiting for a slow disk
- A virus
- Too few cores
- The load is measured wrongly
= Processes in state D count as load.

@q `time ./job` shows real 60s, user 2s, sys 1s. Would a faster processor help?
* Hardly. It spends most of its time waiting
- Yes, a lot
- Only with more memory
- It would double the speed
= 57 of the 60 seconds it waits for something: disk, network, another service.

@q Type the command that prints the number of cores.
~ nproc( --all)?
! nproc
= Or count them in /proc/cpuinfo.

@q On a cloud server, `st` is 25%. What does it mean?
* The host gives a quarter of your processor time to others
- A quarter of the disk is used
- Someone is stealing data
- The clock is wrong
= Steal time. Move to another machine or another type.

@remember
- Load compared with cores. Above 1 per core, work is waiting.
- High load with an idle processor means: look at the disk.
- USE: utilization, saturation, errors, for each resource.

@lesson memory :: Memory, and running out of it :: 50
@goals
- Read `free` correctly
- Explain virtual memory, the page cache and swap
- Recognise an out-of-memory kill, and set a limit
@big Linux uses spare memory to speed up the disk, and gives it back when a program needs it. So "free" is always small, and "available" is the number that counts.
@like A desk. An empty desk is wasted. You cover it with books you might need, and push them away when real work arrives.
@words
page :: a small piece of memory, 4 KB
page cache :: copies of files in memory, so the disk is needed less
swap :: space on the disk where rarely used memory is put
OOM killer :: the part of the kernel that ends a process when no memory is left
swap :: a place on the disk for things in memory that nobody has used for a long time

@step How much is there?
**Memory** (RAM) is where programs keep what they're working with right now. It's very fast, and it's empty again after a restart. Think of it as your desk, and of the disk as the shelf at the wall.

If the memory gets full, bad things happen, so you need to know how to check it. And here nearly every beginner makes the same mistake. `free` shows a column that's called `free`, and the number in it is often tiny. Is that bad?

No. Linux uses spare memory for copies of files from the disk, so that it's faster the next time. As soon as a program needs the space, those copies are thrown away. An empty desk would be a waste.

So the number that counts is in the **last** column, `available`: what a new program could really get.
@run free -h
free -h :: show the memory, with sizes that are easy to read
total :: all there is
used :: what programs are using
free :: what nobody uses at all. Don't worry if it's small
buff/cache :: copies of files. This can be given back at any time
available :: what programs can still get. Look at this one
@see
In the line `Mem:`, compare `total` with `available`. If a good part is still available, all is well.

The second line, `Swap:`, is a place on the **disk**. Linux can put things there that nobody has used for a long time. The disk is much slower. So a little swap in use is fine, and a lot of moving in and out is bad.
@ask `free` shows 200 MB free and 20 GB available. Is this server short of memory?
* No
- Yes, badly
- You can't tell
= Available counts. The copies give way when the space is needed.

@step See the copies at work
The copies of files in memory are called the **page cache**. You can see that it's there. First a big file.
@run head -c 300M /dev/zero > /tmp/big
head -c 300M /dev/zero > /tmp/big :: make a file of 300 MB. /dev/zero gives as many zeros as you like
@flags wait=60
@see
Nothing. The file is made.
@then Read all of it
`md5sum` works out a checksum, and for that it has to read every byte. `time`, from the last lesson, tells you how long that took.
@run time md5sum /tmp/big
time md5sum /tmp/big :: read the whole file, and measure how long it takes
@flags wait=60
@see
Look at `real`. It takes only about a second or less. If it came from the disk, reading 300 MB would often take longer. But you've just written the file, so it was still in memory.

On a real server you notice this after a restart. The memory is empty then, and everything is slow for the first few minutes. That's normal.
@then Clean up
300 MB is a lot to leave lying around.
@run rm /tmp/big
rm /tmp/big :: remove it again
@see
Nothing, so it worked.

@step Give a program a limit, and watch it die
What happens when a program wants more memory than there is? The kernel can't make more. So it picks a process and **ends it by force**. The part that does this is called the **OOM killer**. OOM stands for *out of memory*.

You don't want to fill up the whole server to see that. So give one program a small box: it may only use 50 MB. Then let it ask for 200 MB.

`systemd-run` runs a command under the care of **systemd**, the manager of this server, which can set such limits. You'll get to know it in the next module. The program itself is one short line of Python, a language you'll learn in the next stage. It only takes memory.
@run sudo systemd-run --wait --collect -p MemoryMax=50M -p MemorySwapMax=0 python3 -c 'x = bytearray(200*1024*1024)' 2>&1 | grep -e result -e code -e peak
sudo systemd-run :: run this command under the care of systemd
--wait --collect :: wait until it has ended, and then forget about it
-p MemoryMax=50M :: it may use 50 MB, and no more
-p MemorySwapMax=0 :: and it may not use the swap on the disk in its place
python3 -c '...' :: a small program that takes 200 MB
grep -e result -e code -e peak :: only show the lines we care about
@flags fails
@see
`Finished with result: oom-kill`, and `status=9/KILL`. You know number 9 from module 8: the plug was pulled.

Notice that the program had no mistake in it, and it left **no message**. It was ended from the outside, and had no time to say anything. That's why this problem is so puzzling when you don't know it: the program is simply gone.

@step Find the victim afterwards
So imagine that you come to work, and a program isn't running any more. Its own log just stops in the middle. Nothing about an error. What now?

The program couldn't say anything, but the **system** did. It wrote down that it killed a process, and which one. You find that in the system's log, the journal. You used `journalctl` in module 7.

Search in it for the letters `oom`.
@run sudo journalctl --no-pager -n 200 | grep -i -e 'oom' | tail -3
sudo journalctl :: show the system's log
--no-pager :: just print it, and don't open it in less
-n 200 :: only the last 200 lines
grep -i -e 'oom' :: lines with oom in them, in capital or small letters
tail -3 :: only the last three of those
@see
Lines such as *A process of this unit has been killed by the OOM killer* and *Failed with result 'oom-kill'*.

Remember this for your job: **when a program has "just disappeared", search the system's log for `oom` first.** It's one of the most common reasons, and it takes ten seconds to check.

@step Ask the service itself
Many programs on a server run all the time in the background, under the care of systemd. Such a program is called a **service**. When a service ends, systemd remembers how. You don't even need the log. You can ask it directly.

Start a service that takes too much memory, as before, and call it `greedy`.
@run sudo systemd-run --quiet --unit=greedy -p MemoryMax=50M -p MemorySwapMax=0 python3 -c 'x = bytearray(200*1024*1024)'
sudo systemd-run --quiet --unit=greedy :: start a service with the name greedy, and say nothing about it
-p MemoryMax=50M -p MemorySwapMax=0 :: with the same limits as before
python3 -c '...' :: the program that wants too much
@see
Nothing. But behind the scenes it fails.
@then Ask what became of it
`systemctl` is the command for talking to systemd, and `show` prints the facts about a service. There are hundreds of them. With `-p Result` you only ask for one.
@run sleep 2; systemctl show greedy -p Result
sleep 2; :: give it two seconds to fail
systemctl show greedy -p Result :: how did it end?
@see
`Result=oom-kill`. The kernel ended it, because it wanted too much memory.

If the program had ended by itself, it would say `success`, or `exit-code` if it had failed.
@then Only the answer
In a script you don't want the name in front.
@run systemctl show greedy -p Result --value
--value :: print only the answer, without the name in front
@see
`oom-kill`. In the lab there's a service that disappeared, and you find out why in this way.
@then Forget about it
systemd remembers a failed service until you say it's fine.
@run sudo systemctl reset-failed greedy
sudo systemctl reset-failed greedy :: forget about it, so that you can run this step again
@see
Nothing, so it worked.

@step One number from the table
For a script, or for a small report, you often want just **one** number, and not a whole table. You have the tools for that.

`free -m` prints whole megabytes, without any letters behind them. So you can calculate with them. Then `awk` picks the line and the column. A pattern between slashes in front of the braces means "only for lines that fit this", as in `grep`.
@run free -m | awk '/^Swap/ {print $2}'
free -m :: the memory in megabytes, as plain numbers
/^Swap/ :: only the line that starts with Swap
{print $2} :: print its second column
awk :: picks the line and the column out of that table
@see
One number, such as `4096`. That's the size of the swap, in megabytes.

In the lab you need another number from the same table: the available memory. Look at the output of `free -m` first, and count the columns. The word `Mem:` at the front is column 1.

@watch _3AM9fY1Rjw :: Linux memory explained, animated :: Bit Byte Talks
Virtual memory, cache, swap and the OOM killer, all drawn.
- Why does Linux promise more memory than it has?
@watch XTMyJ5l0GLg :: Understanding memory and swap usage :: Learn Linux TV :: 3:40-20:55
free, line by line, and whether you should switch swap off.
- What does swappiness change?
@watch Cm3-6cOwICU :: What happens when Linux runs out of memory? :: Nir Lichtman :: extra
Three minutes. He makes it happen.
- How does the kernel choose its victim?

@read
## Every program lives in its own world
Each program thinks that it has the memory all to itself. It doesn't see the real places. It sees **virtual** ones, and the processor translates them into real ones, with a table that the kernel keeps for each process. It works with small pieces of 4 KB, which are called **pages**.

That gives you three things:

- **Safety.** A program can't even name another program's memory.
- **Sharing.** The same library is in memory once, and appears in a hundred processes.
- **Promises.** When a program asks for 1 GB, it gets addresses, not memory. Real memory is only given at the first touch.

The third is the difference between `VSZ` (asked for) and `RSS` (really used) that you saw in `ps`. It also means that Linux can promise more than it has. That usually works, because programs ask for more than they use. But if all of them want what they were promised at the same time, there isn't enough.

## The page cache
Every file you read or write goes through memory, and stays there as long as there's room. The second reading comes from memory, a thousand times faster. That's why a database server with "no free memory" is just right.

When a program needs memory, clean cache pages are dropped at once. *Available* is the kernel's estimate of what can be freed that way.

## Swap
Swap is a part of the disk used as an overflow. Pages nobody has touched for a long time are moved there, to make room for something useful. A bit of used swap is no problem.

The problem is constant moving in and out. Look at `si` and `so` in `vmstat 1`. If both are above 0 all the time, the machine is **thrashing**: it does little but shovel pages, and everything feels frozen.

## When nothing is left
Then the kernel chooses a process and kills it, with SIGKILL. That's the **OOM killer**. It gives each process points, mostly for its size. So the victim is usually the largest, not the guilty one. Your database dies because a small script leaked memory.

What you see:

- the process is gone, with exit code **137**
- nothing in its own log
- in the kernel log or journal: *Out of memory: Killed process ...*

That's why it's good to give each service a **limit**, as you did with `MemoryMax=`. If it goes over that, only this one is killed, and its neighbours live. Docker and Kubernetes, which you'll learn later, do the same. There it's called *OOMKilled*, and you'll see it often.

What do you do about it? First find out whether the limit is too low, or whether the program has a **leak**. That's a mistake in a program: it keeps taking memory, and never gives any back. Watch the memory for some hours. If it only ever climbs, it's a leak. Then a higher limit only moves the crash to next week.

@lab
@setup
mk $W/memory
cat > /usr/local/bin/leaky <<'X'
#!/usr/bin/python3
import time
keep = []
while True:
    keep.append(bytearray(4 * 1024 * 1024)); time.sleep(0.1)
X
chmod 755 /usr/local/bin/leaky
printf '[Unit]\nDescription=A program that leaks memory\n[Service]\nExecStart=/usr/local/bin/leaky\nMemoryMax=80M\nMemorySwapMax=0\n' > /etc/systemd/system/leaky.service; systemctl daemon-reload
[ -e $W/memory/.ready ] || { systemctl reset-failed leaky 2>/dev/null; systemctl start leaky; touch $W/memory/.ready; own $W/memory; }
@task Why did it disappear?
The service `leaky` was running a moment ago, and now it's gone. Ask systemd for its **Result** (`systemctl show leaky -p Result`). Save only the value in `~/work/memory/result.txt`.
@hint Wait about five seconds. It needs a while to fail.
@hint systemctl show leaky -p Result --value
@check
[ "$(systemctl show leaky -p Result --value)" = oom-kill ] || no "It's still running. Give it a few more seconds."
is $W/memory/result.txt oom-kill
@solve sleep 8; systemctl show leaky -p Result --value > ~/work/memory/result.txt
@task The right number
Save the **available** memory in megabytes (`free -m`), only the number, in `~/work/memory/available.txt`. Use a pipeline, and don't type it by hand.
@hint It's the last step of Start, with the line for Mem. Which column is available?
@hint free -m | awk '/^Mem/ {print $7}'
@check
f $W/memory/available.txt; a=$(tr -d '[:space:]' < $W/memory/available.txt); n=$(free -m | awk '/^Mem/{print $7}'); [[ "$a" =~ ^[0-9]+$ ]] || no "It should hold one number."
d=$(( a > n ? a - n : n - a )); [ $d -lt $(( n / 4 + 50 )) ] || no "Available is about $n MB now, and you have $a."
@solve free -m | awk '/^Mem/{print $7}' > ~/work/memory/available.txt

@quiz
@q Which column of `free` tells you whether a new program will fit?
* available
- free
- used
- shared
= The cache counts as used, but it can be given back.

@q A process vanished, its log ends in the middle, and its exit code is 137. Where do you look?
* The journal or kernel log, for "oom"
- Its settings file
- The network
- /etc/passwd
= 137 is SIGKILL. The kernel writes down why.

@q The OOM killer ended your database. Is the database the culprit?
* Not necessarily. The largest process is chosen, not the one that leaked
- Yes, always
- No, never
- Only if it was new
= Look at how the memory of every process grew before that.

@q In `vmstat 1`, si and so stay high all the time. What's going on?
* The machine keeps moving memory to and from the disk
- The network is busy
- The processor is idle
- Files are being compressed
= That's thrashing. It needs more memory, or fewer programs.

@q A service's memory climbs by 50 MB each hour and never falls. You double its limit. What happens?
* It crashes later. The leak is still there
- The problem is solved
- It gets faster
- It uses half as much
= Find the leak. Until then, a planned restart is the honest workaround.

@remember
- Look at **available**, not at free.
- 137 and a silent log: look for `oom` in the journal.
- Limits protect the neighbours. A leak needs a fix, not a bigger limit.

@lesson disk :: Disks and filesystems :: 50
@goals
- Find what fills a disk, quickly
- Explain why df and du can disagree
- Make a filesystem and look inside it
@big A disk is a long row of blocks. A filesystem turns those blocks into files and folders.
@like An empty warehouse, and the shelves, labels and list of contents that make it useful.
@words
block device :: a disk, or a part of one, that's read in blocks
partition :: a part of a disk, treated like a disk of its own
filesystem :: the structure on it: ext4, XFS, Btrfs
journal :: a small diary in the filesystem, so it survives a power cut
inode :: the record behind a file: its number, size and owner, and where its contents are

@step How full is it?
A full disk is one of the most common reasons why a server stops working. Databases can't write any more, logs can't be written, and sometimes you can't even log in. And it always happens at night.

`df` shows how full the disks are (*disk free*). It prints one line for each **filesystem**. That's the structure on a disk which makes files and folders out of it. An empty disk is like an empty warehouse. The filesystem is the shelves, the labels, and the list of what's where. On Linux, the usual one is called **ext4**.

There are two ways to run out. The space can be used up. But there's also a fixed number of files that a filesystem can hold, because each file needs an entry in that list, its inode. With millions of tiny files, those can run out first. `-i` shows that.
@run df -hT -x tmpfs; df -i /
df :: how full is each filesystem?
-hT :: sizes that are easy to read (h), and the type (T)
-x tmpfs :: leave out the ones that only live in memory
df -i / :: how many files can / still hold?
@see
Look at the column `Use%`, in the line that ends with `/`. That's the disk your system is on. Above 80% you should think about it, and above 90% you should do something.

In the second table it's `IUse%`. It's nearly always low. But if a server says *No space left on device*, and `df -h` shows lots of room, then look here.

@step What fills it?
`df` says **that** it's full. To find out **what** fills it, there's `du` (*disk usage*). It walks through a folder, and adds up the sizes of all the files in it.

Don't look at everything at once. Work like a detective: look at the top level, and take the largest folder. Go into that one, and do the same again. After three or four times, you're standing in front of the culprit.

For that you tell `du` to show only one level. And `sort` has an option for sizes such as `2K` and `5M`: with `-h` it knows that a megabyte is more than a kilobyte.
@run sudo du -xh --max-depth=1 / 2>/dev/null | sort -rh | head -6
sudo du / :: add up the sizes, starting at the top. As root, so that no folder is closed
-x :: stay on this one disk
-h :: sizes that are easy to read
--max-depth=1 :: only print the totals for the first level
2>/dev/null :: throw away error messages
sort -rh | head -6 :: the largest first, and only the top six
@flags wait=60
@see
The first line is the total. Below it are the largest folders. Here it's probably `/usr`, where the programs are.

On a server with a problem, it's usually `/var`, where the logs and the data are. Then the next command would be the same with `/var` in place of `/`. You'll do that in the lab.
@ask `df` says 95 GB used, `du` finds only 40 GB. What could be missing?
* Files that were removed but are still open in some program
- du can't count over 40 GB
- The disk is broken
= When you remove a file, only its name is gone at first. As long as a program still has it open, the contents stay on the disk. du can't see it, because it has no name any more. If you restart that program, the space is free again.

@step Make a filesystem
A new disk is empty. Before you can put files on it, somebody has to build the shelves: it needs a filesystem. The command for that is `mkfs` (*make filesystem*).

First a folder for this lesson.
@run mkdir -p ~/work/disk && cd ~/work/disk
mkdir -p ~/work/disk && cd ~/work/disk :: make a folder for this lesson, and go there
@see
Your prompt ends in `~/work/disk$`.
@then A file that plays the disk
Making a filesystem wipes everything that was there before, so nobody practises it on a real disk. But there's a nice trick: you can use a **file** as if it were a disk.
@run truncate -s 50M disk.img
truncate -s 50M disk.img :: make a file that's 50 MB big
@see
Nothing. You have an empty "disk" of 50 MB.
@then Build the shelves
Now make a filesystem in it. You can also give it a name, called a **label**, so that you can tell your disks apart.
@run mkfs.ext4 -q -L practice disk.img
mkfs.ext4 :: build an ext4 filesystem
-q :: quietly, without a long report
-L practice :: with this label
disk.img :: in this file. On a real server, this would be the name of a disk
@see
Nothing, because of the `-q`.
@then What is it now?
Ask `file`.
@run file disk.img
file disk.img :: what is it now?
@see
`Linux rev 1.0 ext4 filesystem data`, and near the end `volume name "practice"`.

So `file` sees it as a disk now, and not as an ordinary file. Cloud servers and virtual machines are made in just this way: their "disks" are often only big files on a bigger computer.

@step Look inside it
Your small disk is ready, but how do you get a file onto it? Normally you'd **mount** it, which means that it's hung into the tree as a folder. Your practice server isn't allowed to do that. (Remember, it's a container.) But there's a tool that can look directly into a filesystem.

First a small file, here in the normal folder.
@run cd ~/work/disk && echo "hello disk" > hello.txt
cd ~/work/disk :: go to your practice folder
echo "hello disk" > hello.txt :: make a small file, here in the normal folder
@see
Nothing. The file is made.
@then Copy it onto the disk
The tool is called `debugfs`. You don't have to learn it. You'll rarely need it.
@run debugfs -w -R "write hello.txt hello.txt" disk.img
debugfs -w -R "write hello.txt hello.txt" disk.img :: copy it into the filesystem. -w allows writing, and -R runs one command
@see
One or two lines, such as `Allocated inode: 12`. That's the number the file got.
@then List what's in there
Is the file on the disk?
@run debugfs -R "ls -l" disk.img
debugfs -R "ls -l" disk.img :: list what's in there
@see
`hello.txt` is in the list. The number at the start of its line is its **inode**, which you know from module 3.
@then Facts about the disk
Every filesystem knows how big it is, and how much room is left.
@run dumpe2fs -h disk.img | grep -e 'Inode count' -e 'Block size'
dumpe2fs -h disk.img :: show the facts about the whole filesystem
grep -e '...' :: only two of the lines
@see
`Inode count` is how many files this disk can ever hold. `Block size` is the size of one piece. A file always takes whole pieces, so even a tiny file uses a whole one. That's why `ls` and `du` sometimes show different sizes.

@step Empty a file, and keep it
You've found the culprit: a log of 20 GB. So you remove it with `rm`, and nothing happens. The disk is as full as before. Why?

Because a program still has the file open, and is writing to it. `rm` only took away the name, as you saw with the hard links. As long as the program holds on to the file, the space isn't given back.

Make a "log" to practise with.
@run cd ~/work/disk && head -c 5M /dev/zero > old.log
cd ~/work/disk :: go to your practice folder
head -c 5M /dev/zero > old.log :: make a log of 5 MB, for practice
@see
Nothing. The file is made.
@then How big is it?
Look first.
@run ls -lh old.log
ls -lh old.log :: look at its size
@see
`5.0M`.
@then Empty it
The right way is to **empty** the file, and leave it where it is. `truncate` sets the size of a file. So you set it to 0. The program doesn't notice, and goes on writing.
@run truncate -s 0 old.log
truncate -s 0 old.log :: set its size to 0. The file itself stays
@see
Nothing, so it worked.
@then Look again
Is the file still there?
@run ls -lh old.log
ls -lh old.log :: the size now
@see
`0`. It's still there, with the same owner and the same switches.

What was in it is gone, of course. So before you empty a log on a real server, look at its last lines, or copy them somewhere else. Maybe they tell you why it got so big.

@watch ZRs5zVv_1UU :: The df and du commands :: Learn Linux TV :: 2:14-20:27
From the first look to the folder that's to blame.
- Why does he leave out some types?
@watch 2Z6ouBYfZr8 :: Formatting and mounting disks :: Learn Linux TV :: 2:08-25:53
A real second disk: partition, filesystem, mount. Your campus server can't do this part, so watch closely. You'll do it on your Pi.
- Why does he check with lsblk before every step?
@watch 9UQza7XNt6M :: CS 162: filesystems :: UC Berkeley, John Kubiatowicz :: extra
How a file is spread over the disk. University level.
- What changes when a disk has no moving parts?

@read
## The layers
From the bottom up:

| Layer | Look with |
| --- | --- |
| disk: `/dev/sda`, `/dev/nvme0n1` | `lsblk` |
| partition: `/dev/sda1`, `/dev/nvme0n1p1` | `lsblk`, `fdisk -l` |
| (often) LVM: disks joined and cut up freely | `lvs`, `vgs` |
| filesystem: ext4, XFS | `lsblk -f`, `blkid` |
| mount point: `/srv/data` | `findmnt` |

Read it from the top down. A disk shows up as a file in `/dev`. It can be cut into parts, the **partitions**. On a partition there's a filesystem. And the filesystem is hung into the tree at some folder, its **mount point**. `lsblk` shows all of that in one picture.

Many servers have one more layer in between, called LVM. It makes it possible to join disks, and to make a filesystem bigger while it's in use.

## Where does the space go?
The usual suspects, in order: logs in `/var/log`, old container images, a cache of packages, a forgotten backup, a program that writes a crash file every minute.

Quick tools: `du -xh --max-depth=1 | sort -rh`, `ncdu` (the same, but you can walk through it), and `find / -xdev -size +500M`.

**When df and du disagree:**

- A removed file is still open. `sudo lsof +L1` lists such files, and the program that holds them. Restart that program.
- Something is mounted **over** a folder that has files in it. They still take space, and nobody sees them.
- ext4 keeps 5% for root. At 95% normal users are out of space, while root still can work.

## Freeing space, calmly
At 100%, databases stop and logins fail. Win some room first, then look for the cause:

- `sudo journalctl --vacuum-size=200M`
- `sudo apt clean`
- old backups and copies that nobody needs. Ask before you delete them

**Don't remove an active log with rm.** The program keeps it open, and you win nothing. Empty it instead: `sudo truncate -s 0 /var/log/big.log`.

## Which filesystem?
**ext4** is a safe choice for nearly everything. **XFS** is made for large files and many processes writing at once, and it can't be made smaller. **Btrfs** and **ZFS** add snapshots, and checksums for all data, so they notice when a disk returns wrong bytes.

What happens if the power goes off in the middle of writing? Most of them keep a **journal**, a small diary. They write down what they're about to do, and then they do it. After a power cut they read the diary, and finish or undo the last step. So the structure stays intact. (It has the same name as the system's log, but it's something else.)

It doesn't promise that the last few seconds of your data are there.

> A journal isn't a backup. It protects you from a power cut, and not from `rm`.

## Only the number, for a script
`df -h /` prints a table for people. In a script you often need one value:

```
df --output=pcent / | tail -1 | tr -d ' %'
```

`--output=pcent` prints only the column with the percentage. `tail -1` skips the heading, and `tr -d ' %'` removes the spaces and the percent sign. What's left is a number, such as `41`.

@lab
@setup
mk $W/disk
[ -e /var/lib/oldapp ] || { mkdir -p /var/lib/oldapp/cache/x /var/lib/other; head -c 60M /dev/urandom > /var/lib/oldapp/cache/x/core.dump; head -c 8M /dev/urandom > /var/lib/other/a; }
[ -e /var/log/chatty.log ] || { head -c 20M /dev/zero | tr '\0' 'x' > /var/log/chatty.log; }
pgrep -f chatty-writer >/dev/null || { printf '#!/bin/bash\nexec 9>>/var/log/chatty.log\nwhile :; do echo tick >&9; sleep 1; done\n' > /usr/local/bin/chatty-writer; chmod 755 /usr/local/bin/chatty-writer; setsid /usr/local/bin/chatty-writer >/dev/null 2>&1 </dev/null & }
@task The largest file
Something under `/var` takes a lot of space. Go down with `du`, and save the full path of the largest **file** in `~/work/disk/largest.txt`.
@hint sudo du -xh --max-depth=1 /var | sort -rh, and then one level deeper.
@hint Or: sudo find /var -xdev -type f -size +30M
@check is $W/disk/largest.txt /var/lib/oldapp/cache/x/core.dump
@solve sudo find /var -xdev -type f -size +30M -printf '%s %p\n' | sort -rn | awk 'NR==1{print $2}' > ~/work/disk/largest.txt
@task Empty a log that's in use
`/var/log/chatty.log` is 20 MB, and a program is writing to it. Free the space, without stopping the program and without removing the file.
@hint It's the last step of Start, with sudo.
@check
f /var/log/chatty.log; [ "$(stat -c %s /var/log/chatty.log)" -lt 100000 ] || no "It's still $(stat -c %s /var/log/chatty.log) bytes."
p=$(pgrep -f bin/chatty-writer | head -1); [ -n "$p" ] || no "The program isn't running any more."
[ "$(readlink /proc/$p/fd/9)" = /var/log/chatty.log ] || no "The program is writing to a file that you removed."
@solve sudo truncate -s 0 /var/log/chatty.log
@task A filesystem of your own
Make `~/work/disk/backup.img`: 30 MB, with an ext4 filesystem in it, and the label `BACKUP`.
@hint truncate, then mkfs.ext4 with -L.
@check
f $W/disk/backup.img; [ "$(stat -c %s $W/disk/backup.img)" = 31457280 ] || no "The size should be 30M (31457280 bytes)."
[ "$(blkid -p -o value -s LABEL $W/disk/backup.img)/$(blkid -p -o value -s TYPE $W/disk/backup.img)" = BACKUP/ext4 ] || no "I can't find ext4 with the label BACKUP in it."
@solve cd ~/work/disk; truncate -s 30M backup.img; mkfs.ext4 -q -L BACKUP backup.img

@quiz
@q A 30 GB log fills the disk, and a service is writing to it. What frees the space right away?
* truncate -s 0 on the log
- rm on the log
- mv to another name on the same disk
- gzip on the log
= After rm, the service still has it open. gzip needs even more space first.

@q `df -h` shows 95% and normal users get "No space left", but root can still write. Why?
* ext4 keeps about 5% for root
- root has another disk
- The users are locked
- df is wrong
= That reserve lets you repair things when it's full.

@q Type the command that shows the size of each folder directly under /var, in readable form (any order).
~ (sudo )?du (?=.*(-d ?1|--max-depth[= ]1))(?=.*-\w*h)[-\w= ]+ /var/?( .*)?
~ (sudo )?du -sh /var/\*
! sudo du -h --max-depth=1 /var
= Add | sort -rh to see the largest first.

@q What does a filesystem's journal protect?
* The structure of the filesystem, after a power cut
- Your files, from being removed
- Your data, from a broken disk
- The system log
= It's not a backup.

@q You see `/dev/nvme0n1p2`. What is it?
* The second partition of the first NVMe disk
- The second NVMe disk
- A network drive
- A USB stick
= n1 is the disk, p2 the partition.

@remember
- `df -h` how full, `df -i` inodes, `du --max-depth=1 | sort -rh` what fills it.
- Don't `rm` an open log. `truncate -s 0`.
- Neither a journal nor RAID is a backup.

@lesson mounting :: Mounting and fstab :: 45
@goals
- Explain what mounting does and read what's mounted
- Write an fstab line that can't stop the machine from starting
- Check it before you need it
@big Mounting hangs a filesystem on a folder. `/etc/fstab` is the list of what to hang where at each start.
@like Hanging a painting on a hook. The hook (the folder) is there first. fstab is the plan that tells the staff what hangs where each morning.
@words
mount point :: the folder on which a filesystem is hung
UUID :: a long, unique number of a filesystem. It stays the same if the disk gets another name
mount options :: rules for it, such as read-only
bind mount :: show an existing folder at a second place

@step What's mounted?
`findmnt` draws the tree. Limit the columns, so it fits on the screen.
@run findmnt -o TARGET,FSTYPE,OPTIONS | cut -c1-90 | head -12
-o :: which columns
cut -c1-90 :: only the first 90 characters of each line
@see
`/` at the top, and below it many small ones such as `/proc` and `/run`. Those have no disk behind them.

@step Which one is this file on?
Ask with `-T`.
@run findmnt -T /etc/hostname -o TARGET,FSTYPE; findmnt -T /run/lock -o TARGET,FSTYPE
-T FILE :: the mount that holds this file
tmpfs :: a filesystem in memory. Empty after a restart
@see
Two different answers. `/run/lock` is only in memory.

@step The name that never changes
`/dev/sdb1` may be called `/dev/sdc1` after a restart. But each filesystem has a number of its own that never changes, its **UUID**. Look one up. First a folder.
@run mkdir -p ~/work/mount && cd ~/work/mount
mkdir -p ~/work/mount :: make the folder
cd ~/work/mount :: and go into it
@see
Your prompt ends in `~/work/mount$`.
@then A small disk
As in the last lesson: a file that plays the disk.
@run truncate -s 20M data.img && mkfs.ext4 -q data.img
truncate -s 20M data.img :: a file of 20 MB
mkfs.ext4 -q data.img :: with a filesystem in it
@see
Nothing, so it worked.
@then Its number
Ask what's in there.
@run blkid -p data.img
blkid -p :: look into this disk or file, and show UUID, label and type
@see
`UUID="..."` and `TYPE="ext4"`. This is what you write in fstab.

@step Check a list before you trust it
A mistake in `/etc/fstab` can keep a server from starting. So practise on a file of your own. It gets two lines, one good and one bad.
@run cd ~/work/mount && printf 'tmpfs /tmp tmpfs size=100M 0 0\n/dev/nothere /srv/data ext4 defaults 0 2\n' > try.fstab
cd ~/work/mount :: go to your practice folder
printf '...' > try.fstab :: write two lines into a file. The second names a disk that doesn't exist
@see
Nothing. The file is written.
@then Let it be checked
`findmnt` can judge such a list, without mounting anything.
@run findmnt --verify --tab-file try.fstab
--verify :: check the file, mount nothing
--tab-file :: use this file and not /etc/fstab
@flags fails
@see
Complaints about the second line: the device doesn't exist, and neither does the folder. Do this each time before you restart a server.
@ask What makes a bad fstab line harmless at start?
* The option nofail
- The option ro
- The number 0 at the end
= With nofail the system goes on without that disk.

@watch A7xH74o6kY0 :: Understanding fstab :: Learn Linux TV :: 7:15-26:00
Every column, then UUIDs, with a real extra disk.
- What do the last two numbers in a line mean?
@watch 2Z6ouBYfZr8 :: Automatic mounting :: Learn Linux TV :: 30:09-32:28
Two minutes: one line, tested without a restart.
- How does he test the line?

@read
## Mounting
`sudo mount /dev/sdb1 /srv/data` hangs the filesystem of `sdb1` on the folder `/srv/data`. From then on, everything in that folder is on the disk. `sudo umount /srv/data` takes it off.

If the folder had files in it, they're hidden while something is mounted there, and they come back afterwards. A common surprise: the disk isn't mounted one day, the service writes into the empty folder on the **system disk**, and fills it up.

*target is busy* on umount means that some process has a file open there, or stands in that folder. `sudo lsof +f -- /srv/data` or `fuser -vm /srv/data` names it.

## A line of fstab
```
UUID=b1a3b4e3-6f7a-44f3-9844-070827e7a37c  /srv/data  ext4  defaults,nofail,noatime  0  2
```

| Column | Meaning |
| --- | --- |
| 1 | what: a UUID, a label, a device or a network path |
| 2 | where: the folder |
| 3 | the type |
| 4 | options, with commas and no spaces |
| 5 | an old backup setting: 0 |
| 6 | the order of checks at start: 1 for `/`, 2 for others, 0 for never |

Useful options:

| Option | Does |
| --- | --- |
| `nofail` | go on starting if it's missing |
| `noatime` | don't write down each read: quicker, and kinder to SD cards |
| `ro` | read-only |
| `noexec`, `nosuid`, `nodev` | no programs, setuid or devices from here. Good for uploads |

## Testing without a restart
1. `sudo cp /etc/fstab /etc/fstab.bak`
2. Add the line.
3. `sudo findmnt --verify`
4. `sudo systemctl daemon-reload`, because systemd turns fstab into units
5. `sudo mount -a` mounts everything that's listed and not mounted yet
6. `findmnt /srv/data`

Do this while you still have a shell. A mistake found at the next restart means a server that waits at an emergency prompt, with nobody in front of it.

## More than disks
**tmpfs** is a filesystem in memory. **NFS** shows a folder of another machine. A **bind mount** (`mount --bind /srv/site /var/www`) shows a folder in a second place. Docker's volumes are bind mounts, and a container's whole root is an **overlay**: read-only layers with a thin writable one on top.

All of that is the same idea: one tree, with different things hung on it.

> **An honest note.** Your campus server is a container. It isn't allowed to mount disks, because that would give it access to the mini PC's real ones. Here you write and check fstab. The real mounting is in the exercise below, for your Pi with a USB stick.

## Try it on your Pi
With an **empty** USB stick: `lsblk -f` to find it, `sudo mkfs.ext4 -L usbdata /dev/sdX1` (check the letter three times!), make the folder, write the line with UUID and `nofail`, test as above, and restart. If the stick has anything on it, don't do this.

@lab
@setup
mk $W/mount
[ -e $W/mount/shop.img ] || { cd $W/mount; truncate -s 16M shop.img; mkfs.ext4 -q shop.img; own $W/mount; }
mkdir -p /srv/shopdata
@task A line that's right
Write **one** fstab line in `~/work/mount/fstab`, for the filesystem in `~/work/mount/shop.img`. By UUID, on `/srv/shopdata`, type ext4, no programs may be run from it, no writing down of reads, the system starts without it, and it's checked after `/`.
@hint blkid -p shop.img shows the UUID.
@hint Options: noexec,noatime,nofail. The last two numbers: 0 2.
@check
f $W/mount/fstab; [ "$(grep -vc -e '^#' -e '^$' $W/mount/fstab)" = 1 ] || no "I expect exactly one line."
read -r a b c d e g <<<"$(grep -v -e '^#' -e '^$' $W/mount/fstab)"
[ "$a" = "UUID=$(blkid -p -o value -s UUID $W/mount/shop.img)" ] || no "The first column isn't right."
[ "$b $c $e $g" = "/srv/shopdata ext4 0 2" ] || no "Check the folder, the type and the last two numbers."
for o in noexec noatime nofail; do [[ ",$d," == *",$o,"* ]] || no "An option is missing."; done
[[ ",$d," != *,ro,* ]] || no "It should be writable."
@solve cd ~/work/mount; echo "UUID=$(blkid -p -o value -s UUID shop.img) /srv/shopdata ext4 defaults,noexec,noatime,nofail 0 2" > fstab
@task What's on it?
Put a file `stock.txt` with the word `apples` **into the filesystem** in `shop.img`, without mounting it.
@hint You did this with debugfs in the last lesson. Make the file stock.txt first.
@hint debugfs -w -R "write stock.txt stock.txt" shop.img
@check [ "$(debugfs -R 'cat stock.txt' $W/mount/shop.img 2>/dev/null | xargs)" = apples ] || no "There's no stock.txt with apples in shop.img."
@solve cd ~/work/mount; echo apples > stock.txt; debugfs -w -R "write stock.txt stock.txt" shop.img 2>/dev/null

@quiz
@q Why UUID and not /dev/sdb1 in fstab?
* Device names can change when disks are added or start in another order
- UUIDs are faster
- /dev/sdb1 isn't allowed there
- UUIDs are easier to type
= The UUID is stored in the filesystem itself.

@q A server hangs at start after someone added a line for a USB disk that isn't plugged in. What was forgotten?
* nofail
- noatime
- sudo
- a restart
= Without nofail, the system waits for the disk and then stops at an emergency prompt.

@q Type the command that mounts everything in fstab that isn't mounted yet.
~ (sudo )?mount (-a|--all)
! sudo mount -a
= Run it right after each change, while you still have a shell.

@q umount says "target is busy". What does it mean?
* A process has a file open there, or is in that folder
- The disk is full
- The disk is broken
- You need to format it
= lsof or fuser shows which one. Often it's your own shell.

@q A service's data folder is suddenly empty, and the system disk fills up. What probably happened?
* The data disk isn't mounted, and the service writes into the bare folder
- The data was deleted by the kernel
- The disk was formatted
- The folder was renamed
= Check with findmnt /srv/data. The data is still on the disk.

@remember
- Mounting hangs a filesystem on a folder. `findmnt` shows it.
- fstab: UUID, folder, type, options, 0, 2. Use `nofail` for extra disks.
- `findmnt --verify`, then `mount -a`, before you restart.

@solo Detective work
Three questions about this server. Write the answers in `~/work/solo/facts.txt`, one per line: (1) the PID of the process of the user `batch` that uses the most memory, (2) the full path of the largest file under `/opt/warehouse`, (3) the **label** of the filesystem inside `/opt/warehouse/disk.img`.
@setup
mk $W/solo; rm -f $W/solo/facts.txt; id batch >/dev/null 2>&1 || useradd -r -s /bin/bash batch
pkill -9 -u batch; rm -rf /opt/warehouse; s=${SEED:-3}; d=/opt/warehouse/r$((s%7))/s$((s%5)); mkdir -p $d /opt/warehouse/r9/a
head -c 9M /dev/urandom > "$d/blob-$s.bin"; head -c 7M /dev/urandom > /opt/warehouse/r9/a/decoy.bin; truncate -s 5M /opt/warehouse/disk.img; mkfs.ext4 -q -L "VOL$((s%1000))" /opt/warehouse/disk.img
for m in 5 45 20; do setsid su batch -s /bin/bash -c "exec python3 -c 'import time; x=bytearray(b\"1\")*($m*1024*1024); time.sleep(1000000)'" >/dev/null 2>&1 </dev/null & done; sleep 1.2
@check
is $W/solo/facts.txt "$(ps -u batch -o pid= --sort=-rss | head -1 | tr -d ' ') $(find /opt/warehouse -type f -printf '%s %p\n' | sort -rn | awk 'NR==1{print $2}') $(blkid -p -o value -s LABEL /opt/warehouse/disk.img)"
@solve
{ ps -u batch -o pid= --sort=-rss | head -1 | tr -d ' '; find /opt/warehouse -type f -printf '%s %p\n' | sort -rn | awk 'NR==1{print $2}'; /usr/sbin/blkid -p -o value -s LABEL /opt/warehouse/disk.img; } > ~/work/solo/facts.txt

@exam
@q A server has 2 cores and a load of 2.1, us=98, wa=0, and users don't complain. What's the best description?
* It's fully used, with almost no queue. Watch it, and plan for growth
- It's broken
- The disk is slow
- It's idle
= Load per core is about 1.

@q After removing 60 GB of logs, df still shows 100%. Which command finds the reason?
~ (sudo )?lsof \+L1
! sudo lsof +L1
= It lists files that were removed but are still open.

@q A container with a 512 MB limit is killed again and again, although the host has 20 GB available. Why?
* The limit counts for the container, not what the host has
- The host lies
- The container has a virus
- Swap is off
= cgroup limits apply to the group, whatever the host has left.

@q Which fstab option stops people from running programs from an upload folder?
* noexec
- noatime
- nofail
- nouser
= Add nosuid and nodev as well.

@q real 10s, user 38s. What does that tell you about the program?
* It used about four cores at the same time
- It waited most of the time
- The clock is wrong
- It's a script
= User time adds up over all cores.
