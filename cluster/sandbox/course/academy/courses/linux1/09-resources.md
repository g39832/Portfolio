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
Get the load and the number of cores.
@run uptime; nproc
uptime :: how long the server has been on, and its load
load average :: over the last 1, 5 and 15 minutes
nproc :: how many cores there are
@see
For example `load average: 3.02, 3.00, 3.20` and `8`. Three of eight checkouts are busy. That's fine. (Your campus server is a container, so these numbers are those of the whole mini PC.)

@step Make some load
Keep one core busy for a few seconds, and watch the first number.
@run cat /proc/loadavg; timeout 12 sh -c 'while :; do :; done'; cat /proc/loadavg
timeout 12 :: stop it after 12 seconds
sh -c '...' :: run this in a new, simple shell
while :; do :; done :: a loop that does nothing, as fast as it can
/proc/loadavg :: the same three load numbers, straight from the kernel
@flags wait=30 fails
@see
The first number has moved up a bit, and the third hardly at all. The 1-minute number reacts quickly, the 15-minute number shows the trend.
@ask Load is 9, 4, 2 on 4 cores. What's happening?
* It has become busy in the last minutes, and it's too much
- It was busy and is calming down
- Everything's fine
= The newest number is the highest, and it's more than the cores can do.

@step What are the cores doing?
`vmstat` prints a line each second. Look at the last columns.
@run vmstat 1 4
vmstat 1 4 :: every second, four times. The first line is the average since the start
r :: processes waiting for a core
b :: processes stuck waiting for the disk
us sy id wa :: your programs, the kernel, idle, waiting for the disk
@see
Four lines. `us + sy + id + wa` is about 100. A high `id` means the processor is bored.

@step How long does a command need?
`time` splits it into three.
@run time sleep 1; time sh -c 'i=0; while [ $i -lt 300000 ]; do i=$((i+1)); done'
the long loop :: it counts from 0 to 300000. -lt means less than, and $(( )) calculates
real :: time on the clock
user :: time the processor worked for the program
sys :: time the kernel worked for it
@see
`sleep` takes 1 second of real time and almost no user time: it waits. The loop's user time is close to its real time: it works. That difference tells you whether a faster processor would help.

@step Divide two numbers
A lab in this lesson needs a division. The shell only knows whole numbers, but awk can do it.
@run echo $((3 / 2)); echo "3 2" | awk '{print $1 / $2}'
$((3 / 2)) :: the shell throws away what's behind the dot
$1 / $2 :: awk: the first number divided by the second
@see
`1`, then `1.5`.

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
On Linux, load counts processes that are **running**, **ready to run**, and also those in state `D`, **waiting for the disk**. Other systems leave the last group out.

So a high load has two very different causes:

| Load | Idle | Cause |
| --- | --- | --- |
| high | near 0 | too much calculating |
| high | high, with `wa` or many `D` | slow disk or network storage |

Adding cores helps in the first case, and does nothing in the second. Always look at `vmstat` next to the load.

As a rule: load per core below 0.7 is comfortable, around 1 is full, above 1 means that work is waiting. But don't panic at a number. If users are happy, a load of 1.2 per core during a nightly job isn't a problem.

## us, sy, id, wa, st
- **us:** your programs. High means: find the program with top.
- **sy:** the kernel, on behalf of programs. High means very many small system calls, or processes starting all the time.
- **wa:** waiting for storage.
- **st:** stolen. On a virtual machine, the host gave your time to someone else. If it's often above a few percent, your cloud provider has put too many customers on one computer.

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

It takes two minutes and stops you from staring at the one number you happen to know. That's the difference between an experienced engineer and a beginner: not more commands, but a fixed order.

## Limits in containers
A container sees the numbers of the whole computer, but may only use its share. Your campus server sees all cores, and is limited to 1.5 of them. When a container is slow although the computer is idle, it may have used up its share and be paused many times per second. That's called **throttling**. `cat /sys/fs/cgroup/cpu.stat` counts it.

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

@step How much is there?
Look at the last column, not at `free`.
@run free -h
total :: all memory
free :: not used for anything at all
buff/cache :: used to speed up files. Can be given back
available :: what a new program could really get
@see
`free` is small and `available` is large. That's healthy.
@ask `free` shows 200 MB free and 20 GB available. Is this server short of memory?
* No
- Yes, badly
- You can't tell
= Available counts. The cache gives way when needed.

@step See the cache at work
Read a file twice.
@run head -c 300M /dev/zero > /tmp/big; sync; time md5sum /tmp/big; time md5sum /tmp/big; rm /tmp/big
head -c 300M /dev/zero > /tmp/big :: make a file of 300 MB
sync :: write everything to the disk now
md5sum :: reads the whole file to work out a checksum
time :: how long does it take?
@flags wait=60
@see
Both are quick, because the file is still in the cache from writing it. On your Pi, try it after a restart, and the first one is much slower.

@step Give a program a limit, and watch it die
This runs a program that wants 200 MB, in a box of 50 MB.
@run sudo systemd-run --wait --collect -p MemoryMax=50M -p MemorySwapMax=0 python3 -c 'x = bytearray(200*1024*1024)' 2>&1 | grep -e result -e code -e peak
systemd-run --wait :: run a command as a small service, and wait for it
--collect :: forget the service afterwards
-p MemoryMax=50M :: it may use no more than this
-p MemorySwapMax=0 :: and it may not use swap instead
python3 -c '...' :: a one-line Python program that takes 200 MB
@flags fails
@see
`oom-kill`, and *status=9/KILL*. The program did nothing wrong in its code. It was stopped from outside, without a chance to write a message.

@step Find the victim afterwards
The program's own log is silent. The system's isn't.
@run sudo journalctl --no-pager -n 200 | grep -i -e 'oom' | tail -3
journalctl :: show the system's log, the journal
--no-pager :: print it, and don't open it in less
-n 200 :: the last 200 lines
-i oom :: out of memory
@see
Lines with *killed by the OOM killer* and *oom-kill*. When a program "just disappears", this is the first place to look.

@step Ask the service itself
A program that runs in the background under the system's care is called a **service**. `systemctl show` tells you how one ended. This makes one that takes too much, and then asks.
@run sudo systemd-run --quiet --unit=greedy -p MemoryMax=50M -p MemorySwapMax=0 python3 -c 'x = bytearray(200*1024*1024)'; sleep 2; systemctl show greedy -p Result; systemctl show greedy -p Result --value; sudo systemctl reset-failed greedy
systemd-run --quiet :: start a service, and print nothing about it
--unit=greedy :: give the service this name
show NAME -p Result :: print one property: how it ended
--value :: only the value, without the name
reset-failed :: forget the failure, so you can do this again
@see
`Result=oom-kill`, then only `oom-kill`.

@step One number from the table
You know awk. Take one value out of what `free` prints.
@run free -m | awk '/^Swap/ {print $2}'
free -m :: in whole megabytes, without letters behind the numbers
/^Swap/ :: only the line that starts with Swap
@see
One number: the size of the swap space in megabytes.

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
A program doesn't use real memory addresses. It uses **virtual** ones, starting from its own zero. The processor translates each access to a real place, in pages of 4 KB, with a table that the kernel keeps for each process.

That gives you three things:

- **Safety.** A program can't even name another program's memory.
- **Sharing.** The same library is in memory once, and appears in a hundred processes.
- **Promises.** When a program asks for 1 GB, it gets addresses, not memory. Real memory is only given at the first touch.

The third is the difference between VSZ and RSS that you saw in ps. It also means that Linux can promise more than it has. That's called **overcommit**. It usually works, because programs ask for more than they use.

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

With **cgroups** you set limits for groups of processes. If a service goes over its limit, only it is killed, and the neighbours live. That's what `MemoryMax=` in systemd and `--memory` in Docker do. In Kubernetes the state is called *OOMKilled*, and you'll meet it often.

What to do about it: first find out whether the limit is too low or the program leaks. Watch the memory over hours. If it only ever climbs, it's a leak, and a higher limit just moves the crash to next week.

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

@step How full?
`df` asks each filesystem.
@run df -hT -x tmpfs; df -i /
-hT :: readable sizes, and the type
-x tmpfs :: leave out those that only live in memory
-i :: the inodes, not the space
@see
The disk behind `/`, how full it is, and then the same question about inodes.

@step What fills it?
`du` walks through the files and adds up. Go down one level at a time.
@run sudo du -xh --max-depth=1 / 2>/dev/null | sort -rh | head -6
-x :: stay on this filesystem
--max-depth=1 :: only totals for the first level
sort -rh :: largest first, and it understands M and G
@flags wait=60
@see
The largest folders. Pick the top one, run it again there, and in three steps you've found the culprit.
@ask `df` says 95 GB used, `du` finds only 40 GB. What could be missing?
* Files that were removed but are still open in some program
- du can't count over 40 GB
- The disk is broken
= You know this from module 3. lsof +L1 shows them.

@step Make a filesystem
You don't need a real disk. A file will do, because everything's a file.
@run mkdir -p ~/work/disk && cd ~/work/disk && truncate -s 50M disk.img && mkfs.ext4 -q -L practice disk.img && file disk.img
truncate -s 50M :: a file of 50 MB
mkfs.ext4 -L practice :: put an ext4 filesystem in it, with this label
-q :: quiet: don't print what it's doing
@see
*Linux ... ext4 filesystem data* and *volume name "practice"*.

@step Look inside, without mounting
`debugfs` reads and writes the structure directly.
@run cd ~/work/disk && echo "hello disk" > hello.txt && debugfs -w -R "write hello.txt hello.txt" disk.img 2>/dev/null; debugfs -R "ls -l" disk.img 2>/dev/null; dumpe2fs -h disk.img 2>/dev/null | grep -e 'Inode count' -e 'Block count' -e 'Block size' -e 'Free blocks'
debugfs -R "..." :: run one command inside the filesystem
-w :: allow it to write
"write A B" :: copy the file A into the filesystem, and call it B there
dumpe2fs -h :: show its header, the superblock
@see
Your file, with its inode number. And the numbers from module 3: a fixed count of inodes, and blocks of 1024 or 4096 bytes.

@step Empty a file, and keep it
A log that a program is writing to must not be removed. Set its size to 0 instead.
@run cd ~/work/disk && head -c 5M /dev/zero > old.log && ls -lh old.log && truncate -s 0 old.log && ls -lh old.log
truncate -s 0 :: make this file 0 bytes long. The file itself stays, and programs can go on writing to it
@see
`5.0M`, then `0`. For a log of root, put `sudo` in front.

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

A Pi's SD card is `/dev/mmcblk0`. On many Ubuntu servers, your mini PC included, there's LVM in between, which makes it possible to grow a filesystem while it's in use.

## Where does the space go?
The usual suspects, in order: logs in `/var/log`, old container images, a cache of packages, a forgotten backup, a program that writes a crash file every minute.

Quick tools: `du -xh --max-depth=1 | sort -rh`, `ncdu` (the same, but you can walk through it), and `find / -xdev -size +500M`.

**When df and du disagree:**

- A removed file is still open. `sudo lsof +L1`. Restart the program, or empty the file through `/proc/PID/fd/N`.
- Something is mounted **over** a folder that has files in it. They still take space, and nobody sees them.
- ext4 keeps 5% for root. At 95% normal users are out of space, while root still can work.

## Freeing space, calmly
At 100%, databases stop and logins fail. Win some room first, then look for the cause:

- `sudo journalctl --vacuum-size=200M`
- `sudo apt clean`
- `docker system df`, and then prune with care

**Don't remove an active log with rm.** The program keeps it open, and you win nothing. Empty it instead: `sudo truncate -s 0 /var/log/big.log`.

## Which filesystem?
**ext4** is a safe choice for nearly everything. **XFS** is made for large files and many processes writing at once, and it can't be made smaller. **Btrfs** and **ZFS** add snapshots, and checksums for all data, so they notice when a disk returns wrong bytes.

All of them keep a **journal**: they write down what they're about to do, then do it. After a power cut they read the diary and finish or undo the last step. This protects the **structure**. It doesn't promise that the last seconds of your data are there. A program that must be sure, such as a database, calls `fsync` and waits.

> A journal isn't a backup. Neither is RAID. Both protect you from a power cut or a dead disk, and neither from `rm`.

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
`/dev/sdb1` may be `/dev/sdc1` after a restart. The UUID stays.
@run mkdir -p ~/work/mount && cd ~/work/mount && truncate -s 20M data.img && mkfs.ext4 -q data.img && blkid -p data.img
blkid -p :: look into this disk or file, and show UUID, label and type
@see
`UUID="..."` and `TYPE="ext4"`. This is what you write in fstab.

@step Check a list before you trust it
Write two lines, one good and one bad, and let `findmnt` judge.
@run cd ~/work/mount && printf 'tmpfs /tmp tmpfs size=100M 0 0\n/dev/nothere /srv/data ext4 defaults 0 2\n' > try.fstab && findmnt --verify --tab-file try.fstab
--verify :: check the file, mount nothing
--tab-file :: use this file and not /etc/fstab
@flags fails
@see
Complaints about the second line: the device doesn't exist, and neither does the folder. On a real server, such a line can keep the machine from starting.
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
