@module services :: Software, services and logs
How programs get onto a server, how they're started and kept running, what they write down, and how to run things on a schedule.
@goals
- Install, inspect, hold and remove software with apt
- Write a safe service of your own, and debug one that fails
- Answer questions with the journal, and schedule work with cron and timers

@lesson packages :: Installing software :: 45
@goals
- Explain what a package and a repository are, and why you can trust them
- Install, search, hold and remove packages
- Find out which package a file came from
@big A package is a program with its files, its settings and a list of what else it needs. `apt` fetches it, checks its signature and installs everything it depends on.
@like A good library. You ask for a book. The librarian brings it, and also the dictionary you'll need to read it.
@words
package :: a program packed for installing, a .deb file on Debian and Ubuntu
repository :: a server that offers packages, with a signed list of them
dependency :: another package that this one needs
upgrade :: replace installed packages by newer versions

@step Get the newest list
apt keeps a local copy of the lists. Refresh it first.
@run sudo apt-get update 2>&1 | tail -3
apt-get update :: fetch the lists of what's available. Installs nothing
@flags wait=60
@see
*Reading package lists... Done*. In scripts use `apt-get`. When you type by hand, `apt` is nicer.

@step Look before you install
What is it, how big, and what would come along?
@run apt-cache show cowsay | grep -e ^Package -e ^Version -e ^Depends -e ^Description-en; apt-get install -s cowsay | grep ^Inst
apt-cache show :: details of a package
apt-get install -s :: simulate: say what would happen, and do nothing
@see
The details, then the packages that would be installed. That's another dry run for your collection.

@step Install, and see what you got
Install it, and list its files.
@run sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq cowsay >/dev/null 2>&1; dpkg -L cowsay | head -8; /usr/games/cowsay "installed"
apt-get install cowsay :: install this package
-y :: say yes to the question
-qq :: print as little as possible
DEBIAN_FRONTEND=noninteractive :: ask me nothing. For scripts
dpkg -L :: which files belong to this package?
@flags wait=90
@see
A list of files, and a cow. `/usr/games` isn't in your PATH, so you used the full path.

@step Has anyone changed it?
The package remembers the checksum of each file. Change one, and ask.
@run echo '# changed' | sudo tee -a /usr/games/cowsay > /dev/null; dpkg -V cowsay
dpkg -V :: compare the files on the disk with what the package brought. No output means that all is as it was
@flags fails
@see
A line such as `??5?????? /usr/games/cowsay`. The `5` says that the contents differ. (It's named after MD5, a kind of checksum.)

@step Keep a version
Sometimes a program must not be upgraded yet, because something else needs exactly this version. Put it on hold.
@run sudo apt-mark hold less; apt-mark showhold; sudo apt-mark unhold less
apt-mark hold :: don't upgrade this package
apt-mark showhold :: which ones are on hold?
apt-mark unhold :: allow it again
@see
`less set on hold.`, the list with `less` in it, and then the hold is gone.

@step Remove it
`remove` leaves the settings, `purge` takes them too.
@run sudo apt-get purge -y -qq cowsay >/dev/null 2>&1; sudo apt-get autoremove -y -qq >/dev/null 2>&1; dpkg -l cowsay 2>&1 | tail -1
purge :: remove, with its settings
autoremove :: remove packages that only came along, and that nobody needs now
@flags wait=60 fails
@see
*no packages found*. Read the list that `autoremove` shows before you agree to it on a real server.
@ask What's the difference between `apt update` and `apt upgrade`?
* update refreshes the lists, upgrade installs newer versions
- They're the same
- update is for the system, upgrade for programs
= So always update first, or you'll upgrade to yesterday's versions.

@watch 1kicKTbK768 :: The apt command :: Learn Linux TV :: 2:16-16:27
Everything from searching to extra repositories.
- Where does apt keep its list of servers?
@watch ccBGsPedE9Q :: The Missing Semester, lecture 2 :: MIT :: 2:37-10:26 :: extra
How options and arguments work for tools such as apt.
- What does -- mean in a command?

@read
## What a package manager does for you
Before package managers, you downloaded the source code, compiled it, and hunted for the missing pieces yourself. A package manager keeps a database of everything it installed. So it can upgrade, check and remove cleanly.

Two tools share the work on Debian and Ubuntu:

- **dpkg** installs one `.deb` file, and keeps the database.
- **apt** finds packages in repositories, works out what else is needed, and calls dpkg.

On Red Hat, Fedora and friends they're called **rpm** and **dnf**. On Alpine, which you'll meet inside containers, **apk**. The ideas are the same.

## Why can you trust it?
Every repository signs its list with a private key. Your system has the public key. The list holds a checksum for each package. So apt can prove that a package is exactly what the maker published, even when it came over an insecure line.

That's a big difference to `curl https://some.site/install.sh | sudo bash`. There, you run whatever that server sends you today, as root. If you must, download it first, read it, then run it.

Adding a repository means trusting its owner with **root on your machine**, because packages run scripts as root when they're installed. Add few.

## Commands
| You want | Command |
| --- | --- |
| refresh lists | `apt update` |
| install, or upgrade one | `apt install nginx` |
| upgrade all | `apt upgrade` |
| what would change? | `apt list --upgradable` |
| search | `apt search word` |
| which versions, from where? | `apt policy nginx` |
| a certain version | `apt install nginx=1.26.3-3` |
| keep this version | `apt-mark hold nginx` |
| files of a package | `dpkg -L nginx` |
| package of a file | `dpkg -S /usr/sbin/nginx` |
| have files been changed? | `dpkg -V nginx` |

## Upgrades on servers
Security fixes should arrive quickly. Debian and Ubuntu can install them by themselves with `unattended-upgrades`. For everything else: read what will change, try it on a test machine, and then upgrade in groups, not all servers at once.

After an upgrade, running programs still use the **old** library in memory, until they're restarted. (You know why: the old file was removed, but it's still open.) `needrestart` lists them. A new kernel only counts after a restart of the machine.

If your settings file changed and the new package also brings a new one, dpkg asks you. Keep yours, compare the two, and move over what's new.

## Broken state
If an installation was interrupted: `sudo dpkg --configure -a`, and then `sudo apt-get install -f`. If apt says that it could not get a **lock**, another apt is running, often the automatic upgrade. Wait for it. Don't delete the lock file.

@lab
@setup mk $W/packages; echo '# changed by hand' >> /etc/cron.daily/dpkg 2>/dev/null; true
@task Install a tool
Install the package `sl`, and save the full path of its **program** (the file in `/usr/games`) in `~/work/packages/program.txt`.
@hint sudo apt-get install -y sl, and then dpkg -L.
@timeout 60
@check dpkg -s sl 2>/dev/null | grep -q 'install ok installed' || no "sl isn't installed."; is $W/packages/program.txt /usr/games/sl
@solve sudo apt-get update -qq >/dev/null 2>&1; sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq sl >/dev/null 2>&1; dpkg -L sl | grep '^/usr/games/sl$' > ~/work/packages/program.txt
@task Don't touch this one
Make sure that `rsync` keeps its version at the next upgrade.
@hint You did this in Start, with the package less.
@check apt-mark showhold | grep -qx rsync || no "rsync isn't on hold."
@solve sudo apt-mark hold rsync >/dev/null
@task What did someone change?
One file of the package `cron` was changed after it was installed. `dpkg -V` compares files with the package. Save the changed file's path in `~/work/packages/changed.txt`.
@setup grep -q 'campus was here' /usr/share/doc/cron/README.Debian 2>/dev/null || { [ -e /etc/init.d/cron ] && echo '# campus was here' >> /etc/init.d/cron; }
@hint dpkg -V cron. A 5 in the line means that the contents differ. The path is at the end of that line.
@check is $W/packages/changed.txt "$(dpkg -V cron | grep '^..5' | awk '{print $NF}' | head -1)"
@solve dpkg -V cron | grep '^..5' | awk '{print $NF}' | head -1 > ~/work/packages/changed.txt

@quiz
@q What proves that a package from a repository wasn't changed on the way?
* The repository's signature over a list of checksums
- The https address
- The size of the file
- The version number
= apt checks the signature each time.

@q You upgraded the library OpenSSL. Is your web server safe now?
* Only after it's restarted, because it still has the old one in memory
- Yes, right away
- Only after a new installation
- Never
= needrestart shows what must be restarted.

@q Type the command that shows which package /usr/bin/curl belongs to.
~ (sudo )?dpkg (-S|--search) /usr/bin/curl
! dpkg -S /usr/bin/curl
= S for search. -L goes the other way.

@q apt says it can't get a lock. What do you do?
* Wait, because another apt is working
- Delete the lock file
- Restart the server
- Reinstall apt
= Two package managers at once could break the database. The lock prevents it.

@q Why is `curl ... | sudo bash` risky?
* You run whatever that server sends at this moment, as root, unread
- bash can't read from a pipe
- curl is slow
- It isn't
= Download, read, then run.

@remember
- `apt update` for the lists, `apt upgrade` for the programs.
- `dpkg -L`, `dpkg -S`, `dpkg -V`: files, owner, changes.
- Adding a repository means trusting its owner with root.

@lesson boot :: From power to prompt :: 40
@goals
- Name the steps from the power button to the login
- Say where a machine that doesn't start is stuck
- Read how long a start took
@big Each step loads the next, larger one: firmware, boot loader, kernel, and then systemd, which starts everything else.
@like Waking up a hotel in the morning. The night guard lets in the manager, the manager calls the heads of the departments, and they bring their own people.
@words
firmware (UEFI) :: software on the main board that runs first
boot loader :: loads the kernel. On PCs it's usually GRUB
initramfs :: a tiny system in memory, that helps the kernel to find the real disk
target :: a named state of the system, such as "ready for many users"

@step How was it started?
The kernel remembers its own command line.
@run cat /proc/cmdline; uname -r; ps -p 1 -o comm=
/proc/cmdline :: the options that the boot loader gave the kernel
ps -p 1 :: the first process
@see
Something with `root=` in it: where the real disk is. Then the kernel's version, and `systemd`.

@step How long did it take?
systemd keeps the time for each part.
@run systemd-analyze; systemd-analyze blame | head -5
systemd-analyze :: total time
blame :: the slowest services first
@see
Under a second here, because your campus server has no firmware, no boot loader and no kernel of its own. On your Pi, the first line also shows `kernel`.

@step What should be running?
A target is a goal. Everything it wants gets started.
@run systemctl get-default; systemctl list-dependencies multi-user.target --plain | head -12
get-default :: the state the system goes to at start
list-dependencies :: what that state needs
--plain :: as a simple list, without the lines of a tree
@see
`graphical.target` or `multi-user.target`, then a list with `cron.service`, `ssh.service` and more.
@ask On a server without a screen, which target makes the most sense?
* multi-user.target
- graphical.target
- rescue.target
= Graphical adds a desktop. Rescue is for repairs, with a single root shell.

@step Is everything fine?
Two commands you should run after every restart.
@run systemctl is-system-running; systemctl --failed
is-system-running :: one word for the whole system
--failed :: services that failed
@flags fails
@see
`running` and `0 loaded units listed`. The word would be `degraded` if one had failed.

@step Choose the target
`set-default` changes where the system goes at the next start. Nothing changes right now.
@run sudo systemctl set-default graphical.target; systemctl get-default
systemctl set-default :: use this target from the next start on
@see
`graphical.target`. In the lab, you'll set the one that fits a server.

@watch EjrAzulPsT4 :: How Linux boots :: Joe Collins (EzeeLinux) :: 15:23-35:00
BIOS and UEFI, the kernel, and then systemd.
- What does the initramfs do, and why is it needed?
@watch XpFsMB6FoOs :: How does the Linux boot process work? :: ByteByteGo
The whole chain in five minutes, drawn.
- Say the steps aloud after watching, without looking.

@read
## The chain
1. **Firmware** (UEFI, or BIOS on old machines) tests the hardware and looks for something to start.
2. **The boot loader**, GRUB on most PCs, shows a menu, loads the kernel and the initramfs into memory, and starts the kernel. (A Raspberry Pi has its own loader on the board and reads `config.txt` and `cmdline.txt`.)
3. **The kernel** sets up memory and processors, finds the hardware, and unpacks the initramfs.
4. **The initramfs** loads the drivers for the real disk: for RAID, LVM or an encrypted disk. Then it mounts `/`. Why the detour? The driver for the disk may be **on** that disk.
5. **systemd** starts as process 1. It reads its units, mounts what's in fstab, and starts services, many at the same time.
6. **The login** is ready.

## Where is it stuck?
| You see | Look at |
| --- | --- |
| nothing at all | power, screen, firmware |
| the firmware's menu, or *no bootable device* | boot order, a dead disk, a missing loader |
| `grub>` or `grub rescue>` | the loader can't find its files |
| *Kernel panic: unable to mount root* | wrong `root=`, or a broken initramfs |
| *emergency mode* | often a bad line in fstab |
| the login works, a service doesn't | `systemctl --failed` |

## Getting in when it won't start
In GRUB's menu press `e`, find the line that starts with `linux`, and add `systemd.unit=rescue.target` at the end. That start goes to a root shell. You repair fstab, and restart.

That also shows something important: whoever stands in front of a machine owns it. Only an encrypted disk helps against that.

## Restarting is a test
A server that has been running for 900 days isn't something to be proud of. Nobody knows whether it will come back. All changes since then may exist only in memory: a mount done by hand, a service that was started but never enabled. Teams restart regularly, on purpose, while someone is watching.

After each restart: `systemctl --failed`, `findmnt`, and `journalctl -b -p warning`.

@lab
@setup mk $W/boot
@task Order the steps
In `~/work/boot/order.txt`, write these six words in the order in which they get to work, one per line: `systemd`, `kernel`, `firmware`, `login`, `bootloader`, `initramfs`
@hint The kernel is loaded before the initramfs is unpacked.
@check is $W/boot/order.txt "firmware bootloader kernel initramfs systemd login"
@solve printf '%s\n' firmware bootloader kernel initramfs systemd login > ~/work/boot/order.txt
@task A server without a desktop
Set the default target of your campus server to the one for many users without a desktop.
@hint It's the command from the last step of Start, with the other target.
@check [ "$(systemctl get-default)" = multi-user.target ] || no "The default is $(systemctl get-default)."
@solve sudo systemctl set-default multi-user.target >/dev/null 2>&1

@quiz
@q Why does the kernel need an initramfs?
* The drivers for reading the real disk may have to be loaded first
- To check your password
- To store logs
- To make the start prettier
= It's a small system in memory that finds and opens the real disk.

@q A server stops in "emergency mode" after someone edited a file yesterday. Which file do you suspect first?
* /etc/fstab
- /etc/hosts
- /etc/motd
- ~/.bashrc
= A mount that fails, without nofail, stops the start.

@q Type the command that lists services that failed.
~ (sudo )?systemctl (--failed|list-units --failed|--state=failed)
! systemctl --failed
= Make it a habit after each restart.

@q A service works, but after a restart it's not there. What was forgotten?
* systemctl enable
- systemctl start
- apt update
- chmod
= start is for now, enable is for each boot.

@q Why restart a healthy server on purpose now and then?
* To prove that it comes back, while someone is watching
- To make it faster
- To empty the disk
- There's no reason
= Changes that exist only in memory show up then, and not in the middle of the night.

@remember
- Firmware, boot loader, kernel, initramfs, systemd, login.
- Emergency mode: look at fstab. After a restart: `systemctl --failed`.
- `start` is for now, `enable` is for each boot.

@lesson systemd :: Services and systemctl :: 45
@goals
- Start, stop, reload and enable services
- Read `systemctl status` line by line
- Change a packaged service without editing its files
@big systemd starts services, watches them, and starts them again when they fall over. `systemctl` is how you talk to it.
@like A stage manager. They know who must be on stage, in which order, and what to do when someone faints.
@words
unit :: something systemd looks after: a service, a timer, a mount
service :: a program that runs in the background
enable :: start it at each boot
reload :: read the settings again without stopping
drop-in :: a small file with your changes, next to the original

@step Read a status
Take the ssh service. Every line tells you something.
@run systemctl status ssh --no-pager | head -14
systemctl status ssh :: how is the service ssh doing?
--no-pager :: print it, and don't open it in less
Loaded :: which file describes it, and whether it's enabled
Active :: is it running, and since when
Main PID :: its number
the last lines :: its newest log entries
@see
`active (running)`, green on your screen. The file is `/usr/lib/systemd/system/ssh.service`.

@step Now, and at each boot
Two different switches. See both.
@run systemctl is-active cron; systemctl is-enabled cron; sudo systemctl stop cron; systemctl is-active cron; systemctl is-enabled cron; sudo systemctl start cron
is-active :: is it running now?
stop, start :: end it, and start it again. This needs sudo
is-enabled :: will it start at the next boot?
@flags fails
@see
`active`, `enabled`, then `inactive` and still `enabled`. Stopping doesn't change what happens at the next boot.
@ask You want a service to run now and after each restart. Which command?
* systemctl enable --now shop
- systemctl start shop
- systemctl enable shop
= --now does both at once.

@step Both at once
`enable` only counts from the next boot. `--now` also does it right away.
@run sudo systemctl disable --now cron 2>/dev/null; systemctl is-active cron; systemctl is-enabled cron; sudo systemctl enable --now cron 2>/dev/null; systemctl is-active cron; systemctl is-enabled cron
systemctl disable --now :: don't start it at boot any more, and stop it now
systemctl enable --now :: start it at each boot, and also now
@flags fails
@see
`inactive`, `disabled`, and then `active`, `enabled`.

@step Read the recipe
`cat` shows the unit, with all its changes.
@run systemctl cat cron
systemctl cat cron :: print the file that describes the service cron
[Unit] :: what it is, and what it comes after
[Service] :: how to run it
[Install] :: which target wants it when it's enabled
@see
About ten lines, with `ExecStart=` in the middle: the command that's run.

@step Change it, the right way
Put your change in a drop-in. The original stays as the package made it.
@run sudo mkdir -p /etc/systemd/system/cron.service.d && printf '[Service]\nNice=5\n' | sudo tee /etc/systemd/system/cron.service.d/nice.conf >/dev/null && sudo systemctl daemon-reload && sudo systemctl restart cron && systemctl show cron -p Nice; systemctl cat cron | tail -4
cron.service.d/ :: the folder for changes to this unit
sudo tee FILE :: write the lines from the pipe into this file, as root
daemon-reload :: tell systemd to read the files again
restart :: stop and start the service, so it gets the new settings
show cron -p Nice :: print one setting that counts now
@see
`Nice=5`, and your file at the end of the recipe. `sudo systemctl edit cron` does the same in an editor.

@step Read a failure
Make a service with a mistake on purpose, start it, and find out what's wrong.
@run
printf '[Unit]\nDescription=A broken one\n[Service]\nExecStart=/usr/bin/no-such-program\n' | sudo tee /etc/systemd/system/broken.service > /dev/null
sudo systemctl daemon-reload; sudo systemctl start broken; sleep 0.5
systemctl status broken --no-pager; sudo journalctl -u broken -n 5 --no-pager
---
/etc/systemd/system/broken.service :: a new service called broken. Its file is a **unit**
ExecStart= :: the program it should run. This one doesn't exist
journalctl -u broken -n 5 :: the last 5 log lines of this service
@flags fails
@see
`Active: failed` and `status=203/EXEC`: the program wasn't found. The log says so in words: *No such file or directory*. These two commands are always the first step when a service doesn't run.

@watch 5JVBpXiYMKo :: systemd: using the systemctl command :: Learn Linux TV :: 2:24-26:31
Installing, starting, enabling, reading unit files. Calm and complete.
- What does "masked" mean?
- When do you use reload and when restart?

@read
## Why something like systemd?
You could start a web server by typing its name. Then who starts it after a restart? Who starts it again after a crash at night? Who keeps its messages, and limits its memory? Those are the jobs of an **init system**. On nearly all large distributions that's systemd.

It works with **units**. The end of the name tells the kind: `.service`, `.timer`, `.mount`, `.socket`, `.target`.

## Where unit files live
| Folder | Who writes there |
| --- | --- |
| `/usr/lib/systemd/system` | packages. Don't edit |
| `/etc/systemd/system` | you. Wins over the first |
| `/run/systemd/system` | created while running. Gone after a restart |

A drop-in, `/etc/systemd/system/NAME.service.d/anything.conf`, changes only some lines. To replace a list such as `ExecStart=`, first empty it with a line `ExecStart=`, and then set it.

After each change of a file: `sudo systemctl daemon-reload`. And then restart the service, since it doesn't notice by itself.

## The verbs
| Command | Does |
| --- | --- |
| `start`, `stop`, `restart` | now |
| `reload` | read the settings without stopping. Not all services can |
| `enable`, `disable` | at each boot |
| `enable --now` | both |
| `mask` | make it impossible to start, even by accident |
| `status`, `cat`, `show` | look |
| `list-units --type=service` | everything that's running |

Prefer `reload` to `restart` if the service can do it: nobody's connection is cut. And test the settings first: `nginx -t && sudo systemctl reload nginx`.

## Reading a failure
```
Active: failed (Result: exit-code) since ...
Process: 812 ExecStart=/usr/bin/shop (code=exited, status=203/EXEC)
```

`status=` helps a lot. Below 200, it's the program's own exit code. These come from systemd:

| Status | Meaning |
| --- | --- |
| 200/CHDIR | the working folder doesn't exist |
| 203/EXEC | the program wasn't found, isn't executable, or has a bad first line |
| 217/USER | the user doesn't exist |
| 226/NAMESPACE | one of the protected folders is missing |

*start request repeated too quickly* means that it crashed several times in a row and systemd gave up. The real reason is further up in the log. After the repair: `systemctl reset-failed NAME`.

@lab
@setup
mk $W/systemd
[ -e $W/systemd/.ready ] || {
printf '[Unit]\nDescription=Campus hello service\n[Service]\nExecStart=/usr/bin/sleep infinity\n[Install]\nWantedBy=multi-user.target\n' > /etc/systemd/system/hello.service
printf '[Unit]\nDescription=The ticket printer\n[Service]\nUser=printers\nExecStart=/usr/bin/sleep infinity\n[Install]\nWantedBy=multi-user.target\n' > /etc/systemd/system/tickets.service
systemctl daemon-reload; systemctl start tickets 2>/dev/null; touch $W/systemd/.ready; }
@task Now, and forever
The service `hello` exists but isn't running. Start it, and make sure it starts at each boot.
@hint One command can do both.
@check
[ "$(systemctl is-active hello)" = active ] || no "It isn't running."
[ "$(systemctl is-enabled hello)" = enabled ] || no "It won't start at the next boot."
@solve sudo systemctl enable --now hello 2>/dev/null
@task What's wrong with the ticket printer?
`tickets` fails to start. Read its status, find the reason, and repair it **on the side of the system**: create what's missing. Don't change the unit.
@hint systemctl status tickets, as in the last step of Start. Look for a number and a word after status=.
@hint status=217/USER: the user in the unit doesn't exist. Look with systemctl cat tickets.
@hint sudo useradd -r -s /usr/sbin/nologin printers
@check
grep -qx 'User=printers' /etc/systemd/system/tickets.service || no "Leave the unit as it was."
[ "$(systemctl is-active tickets)" = active ] || no "tickets is $(systemctl is-active tickets). Did you start it again?"
@solve sudo useradd -r -s /usr/sbin/nologin printers; sudo systemctl restart tickets
@task A change that survives updates
Give `hello` the memory limit `MemoryMax=64M`, with a drop-in. The file `hello.service` itself stays as it is. The limit must count for the running service.
@hint Do what you did with cron in Start: a file in /etc/systemd/system/hello.service.d, with [Service] on the first line. Then daemon-reload and restart.
@check
! grep -q MemoryMax /etc/systemd/system/hello.service || no "Use a drop-in, and leave the unit file alone."
[ "$(systemctl show hello -p MemoryMax --value)" = 67108864 ] || no "systemd doesn't know about the limit. daemon-reload?"
[ "$(systemctl is-active hello)" = active ] && [ "$(cat /sys/fs/cgroup$(systemctl show hello -p ControlGroup --value)/memory.max)" = 67108864 ] || no "The running service doesn't have the limit yet. Restart it."
@solve sudo mkdir -p /etc/systemd/system/hello.service.d; printf '[Service]\nMemoryMax=64M\n' | sudo tee /etc/systemd/system/hello.service.d/mem.conf >/dev/null; sudo systemctl daemon-reload; sudo systemctl restart hello

@quiz
@q You edited a unit file, but the service still runs with the old settings. What's missing?
* daemon-reload, and then a restart of the service
- Only a restart of the computer
- apt update
- chmod +x
= systemd keeps its own copy of the files in memory.

@q `status=203/EXEC`. What's the likely problem?
* The program in ExecStart wasn't found or can't be run
- The user doesn't exist
- Not enough memory
- The network is down
= Check the path, the x permission, and the first line of a script.

@q Type the command that makes nginx start at each boot and also starts it now.
~ (sudo )?systemctl enable --now nginx(\.service)?
~ (sudo )?systemctl --now enable nginx(\.service)?
! sudo systemctl enable --now nginx
= enable alone doesn't start it now.

@q Where do you put a change to a service that came from a package?
* In a drop-in under /etc/systemd/system/NAME.service.d/
- In /usr/lib/systemd/system
- In /etc/passwd
- You can't change it
= Files in /usr/lib are replaced at the next upgrade.

@q "start request repeated too quickly". Where's the real cause?
* Further up in its log, at the first failure
- In the network
- systemd is broken
- It's too fast a computer
= systemd gave up after several crashes in a row.

@remember
- `start` now, `enable` at boot, `enable --now` both.
- Your changes go in a drop-in. Then `daemon-reload` and `restart`.
- 203: program. 217: user. 200: folder.

@lesson units :: Writing your own service :: 50
@goals
- Write a unit for a program of your own
- Run it as its own user, restarted after a crash, with limits
- Lock down what it may touch
@big A short text file turns any program into a proper service: started at boot, restarted after a crash, with its own user and limits.
@like A job description. Who does the work, where, what they may use, and what happens when they're ill.
@words
unit file :: the text file that describes a service
Type :: how systemd knows that the service has started
Restart :: what to do when it ends
sandboxing :: limits on what a program can see and touch

@step A program to run
A tiny web server in Python that says hello.
@run
sudo mkdir -p /opt/hi && sudo tee /opt/hi/app.py >/dev/null <<'X'
import http.server, os
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/crash": os._exit(1)
        self.send_response(200); self.end_headers(); self.wfile.write(f"hi from {os.getenv('NAME', 'nobody')}\n".encode())
http.server.HTTPServer(("127.0.0.1", 8900), H).serve_forever()
X
echo written
---
/opt/hi/app.py :: answers on port 8900, and crashes when you ask for /crash
@see
`written`. It's not running yet.

@step The unit
Each line answers one question. The first line makes a user for the program.
@run
id hi >/dev/null 2>&1 || sudo useradd -r -s /usr/sbin/nologin hi
sudo tee /etc/systemd/system/hi.service >/dev/null <<'X'
[Unit]
Description=Says hi
After=network.target

[Service]
User=hi
Environment=NAME=campus
ExecStart=/usr/bin/python3 /opt/hi/app.py
Restart=on-failure
RestartSec=1

[Install]
WantedBy=multi-user.target
X
sudo systemctl daemon-reload && sudo systemctl enable --now hi 2>/dev/null; sleep 1; curl -s localhost:8900
---
[Unit], [Service], [Install] :: what it is, how to run it, and when to start it
curl -s ADDRESS :: ask a web server for a page, as a browser would. localhost is this machine, and 8900 is the port
User=hi :: run it as this user, not as root
enable --now hi :: start it at each boot, and also right now
Environment= :: settings from outside
Restart=on-failure :: start it again if it crashes
RestartSec=1 :: wait a second before that
@see
`hi from campus`. It's a real service.

@step Make it crash
Ask for `/crash`, and wait two seconds.
@run systemctl show hi -p MainPID; curl -s localhost:8900/crash; sleep 2.5; systemctl show hi -p MainPID -p NRestarts; curl -s localhost:8900
NRestarts :: how often systemd has restarted it
@see
Another PID, `NRestarts=1`, and it answers again. Nobody had to get up at night.
@ask Why `Restart=on-failure` and not `always`, for a program that sometimes ends on purpose with code 0?
* on-failure leaves a clean ending alone
- always is slower
- on-failure is the only one that works
= For a server that should never end, always is a good choice too.

@step How exposed is it?
systemd gives each service a mark for safety. 10 is wide open, 0 is locked down.
@run systemd-analyze security hi --no-pager | tail -1; systemd-analyze security cron --no-pager | tail -1
systemd-analyze security :: what may this service still do?
--no-pager | tail -1 :: print it, and keep only the last line, with the total
@see
Two marks, and both are high. `cron` must be able to run anything as anyone. `hi` only says hi, so it could be locked down much more. You'll do that in the lab.

@step Its own folder, and some locks
Add a folder that it may write to, and three limits, with a drop-in.
@run
sudo mkdir -p /etc/systemd/system/hi.service.d
sudo tee /etc/systemd/system/hi.service.d/more.conf >/dev/null <<'X'
[Service]
StateDirectory=hi
NoNewPrivileges=yes
CapabilityBoundingSet=
MemoryMax=100M
X
sudo systemctl daemon-reload; sudo systemctl restart hi; sleep 1; ls -ld /var/lib/hi; systemctl show hi -p NoNewPrivileges -p MemoryMax; curl -s localhost:8900
---
StateDirectory=hi :: make the folder /var/lib/hi, and give it to the user of this service
NoNewPrivileges=yes :: it can never get more rights than it has now
CapabilityBoundingSet= :: with nothing behind the =, it has none of root's special rights
MemoryMax=100M :: it may use no more memory than this
@see
A folder that belongs to `hi`, then `NoNewPrivileges=yes` and `MemoryMax=104857600` (that's 100 MB in bytes). And it still says hi.

@watch N1vgvhiyq0E :: systemd: introduction and unit files :: tutoriaLinux :: 0:51-9:14
Section by section, from the simplest unit to restart rules.
- What's the difference between Requires, Wants and After?
@watch 5JVBpXiYMKo :: systemctl: unit files :: Learn Linux TV :: 18:53-26:31 :: extra
Reading the unit files that came with your system.
- Which lines does nearly every unit have?

@read
## The three parts
**[Unit]** describes it and its place among the others.

- `After=postgresql.service` is about **order**: start after that one.
- `Wants=` and `Requires=` are about **need**: start that one as well. With `Requires`, this one stops if the other one fails to start.
- They're separate. If you need the database, and need it first, write both `Wants=` and `After=`.

**[Service]** says how to run it.

| Line | Meaning |
| --- | --- |
| `Type=exec` | started as soon as the program runs. A good default |
| `Type=notify` | the program tells systemd when it's really ready |
| `Type=oneshot` | does one thing and ends, such as a backup |
| `ExecStart=` | the command, with its **full path** |
| `ExecStartPre=` | something to do first, such as a check of the settings |
| `User=`, `WorkingDirectory=` | as whom, and where |
| `Environment=`, `EnvironmentFile=` | settings |
| `Restart=`, `RestartSec=` | after a crash |
| `TimeoutStopSec=` | how long after TERM until KILL |

`ExecStart` isn't a shell line. Pipes, `>` and `&&` don't work there. If you need them, put them in a script.

**[Install]** says which target pulls it in when you enable it. For servers, `multi-user.target`.

## Don't run it as root
If someone breaks into your program, they get what the program has. Give it its own user, made with `useradd -r`. If it must keep files, add `StateDirectory=shop`: systemd creates `/var/lib/shop`, and gives it to that user.

On a full machine there's also `DynamicUser=yes`, which invents a user for the time the service runs. It needs powers that your campus server doesn't have.

## Lock it down
A few lines remove most of what an attacker could use:

```
NoNewPrivileges=yes      # sudo and setuid don't work in here
ProtectSystem=strict     # the whole system is read-only
ProtectHome=yes          # home folders are invisible
PrivateTmp=yes           # its own /tmp
ReadWritePaths=/var/lib/shop
MemoryMax=300M
```

Add them one at a time, and test after each. If something breaks, the journal says what was refused. This is **defence in depth**: each layer only helps when the one before it has failed, and one day it will.

> **An honest note.** Your campus server is a container, so it can't build a private view of the disk. It accepts `ProtectSystem`, `ProtectHome` and `PrivateTmp`, and then quietly leaves them out. `systemctl show` lists what you asked for, not what you got. On your Pi they really work: put `ProtectHome=yes` on a service there, and let it try to read `/home`. Always test a protection by trying to break it.

## Old habits to drop
You'll find guides that start programs with `nohup ... &` in `/etc/rc.local`, or with a `while true` loop. Those have no restarts, no logs, no limits, and no clean stop. A unit file has 12 lines and does all of it.

## A web server for a folder
Python has a small web server built in. It shows the files of the folder it's started in:

```
cd /srv/class/site
python3 -m http.server 8900 --bind 127.0.0.1
```

`-m http.server` starts it, the number is the port, and `--bind 127.0.0.1` means that only this machine can reach it. In a unit, use the full path `/usr/bin/python3`, and choose the folder with `WorkingDirectory=`. That's enough for a few simple pages.

`curl` can also **send** something to a web service: `curl -X PUT -d 'some text' localhost:8900/name` sends a text. `-X` says what kind of request it is, and `-d` is the data.

To ask in a script whether a service is running, use `systemctl is-active --quiet NAME`. It prints nothing. The answer is the exit code.

@lab
@setup
mkdir -p /opt/quotes; mk $W/units
cat > /opt/quotes/quotes.py <<'X'
import http.server, os, pathlib, signal, sys
port = int(os.environ["QUOTES_PORT"]); state = pathlib.Path("/var/lib/quotes"); (state / "started").write_text("yes")
signal.signal(signal.SIGTERM, lambda *a: sys.exit(0))
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/crash": os._exit(7)
        self.send_response(200); self.end_headers(); self.wfile.write(b"Simplicity is a great virtue.\n")
    def log_message(self, *a): pass
http.server.HTTPServer(("127.0.0.1", port), H).serve_forever()
X
@task Put it into service
`/opt/quotes/quotes.py` is a small web server. Write `/etc/systemd/system/quotes.service` for it, so that: it runs with `python3`, gets the port `8950` in the variable `QUOTES_PORT`, doesn't run as root, can write to `/var/lib/quotes`, comes back within 3 seconds after a crash, and starts at boot.
@hint Start from hi.service in Start (sudo cat /etc/systemd/system/hi.service). Change the name, the user, the variable and the path.
@hint Make a system user first, with useradd -r. StateDirectory=quotes gives it the folder.
@hint Read the journal if it doesn't start: journalctl -u quotes -n 20
@timeout 40
@check
systemctl cat quotes >/dev/null 2>&1 || no "There's no quotes.service, or systemd hasn't read it yet."
[ "$(systemctl is-enabled quotes 2>/dev/null)" = enabled ] || no "It won't start at boot."
curl -s -m 3 localhost:8950 | grep -q Simplicity || no "Nothing answers on port 8950. journalctl -u quotes"
p=$(systemctl show quotes -p MainPID --value); [ "$(ps -o uid= -p $p | tr -d ' ')" != 0 ] || no "It runs as root."
f /var/lib/quotes/started
curl -s -m 3 localhost:8950/crash; for i in $(seq 9); do sleep 0.5; curl -s -m 1 localhost:8950 2>/dev/null | grep -q Simplicity && exit 0; done; no "It didn't come back after a crash."
@solve
sudo useradd -r -s /usr/sbin/nologin quotes
sudo tee /etc/systemd/system/quotes.service >/dev/null <<'X'
[Unit]
Description=Quotes
After=network.target
[Service]
User=quotes
StateDirectory=quotes
Environment=QUOTES_PORT=8950
ExecStart=/usr/bin/python3 /opt/quotes/quotes.py
Restart=on-failure
RestartSec=1
[Install]
WantedBy=multi-user.target
X
sudo systemctl daemon-reload; sudo systemctl enable --now quotes 2>/dev/null; sleep 1.2
@task Lock it down
Give `quotes` these protections, and it must still work: no new privileges, no capabilities at all, the system read-only, home folders hidden, its own `/tmp`, and at most 100 MB of memory.
@hint The reading has five of these lines. For no capabilities, set CapabilityBoundingSet= to nothing.
@hint A drop-in keeps your unit readable. Then daemon-reload and restart.
@timeout 40
@check
s(){ systemctl show quotes -p "$1" --value; }
[ "$(s NoNewPrivileges)" = yes ] || no "It can still get new privileges."
[ -z "$(s CapabilityBoundingSet)" ] || no "It still has capabilities."
[ "$(s ProtectSystem)/$(s ProtectHome)/$(s PrivateTmp)" = strict/yes/yes ] || no "ProtectSystem, ProtectHome and PrivateTmp are: $(s ProtectSystem), $(s ProtectHome), $(s PrivateTmp)."
[ "$(s MemoryMax)" = 104857600 ] || no "The memory limit isn't 100M."
p=$(s MainPID); grep -q '^NoNewPrivs:[[:space:]]*1' /proc/$p/status || no "The running process doesn't have it yet. Restart the service."
curl -s -m 3 localhost:8950 | grep -q Simplicity || no "The service doesn't answer any more."
@solve
sudo mkdir -p /etc/systemd/system/quotes.service.d; printf '[Service]\nNoNewPrivileges=yes\nCapabilityBoundingSet=\nProtectSystem=strict\nProtectHome=yes\nPrivateTmp=yes\nMemoryMax=100M\n' | sudo tee /etc/systemd/system/quotes.service.d/lock.conf >/dev/null; sudo systemctl daemon-reload; sudo systemctl restart quotes; sleep 1.2

@quiz
@q Your service needs PostgreSQL to be started before it. Which lines?
* Wants=postgresql.service and After=postgresql.service
- Only After=
- Only Wants=
- Before=postgresql.service
= Need and order are two separate things.

@q `ExecStart=/opt/run.sh > /var/log/run.log` doesn't write a log. Why?
* ExecStart isn't a shell line, so > is just an argument
- The disk is full
- .sh files can't be services
- It needs sudo
= The output goes to the journal by itself, so you rarely need a log file.

@q Type the unit line that restarts a service only when it crashes.
~ Restart ?= ?on-failure
! Restart=on-failure
= A clean stop, or exit code 0, is left alone.

@q What does `ProtectSystem=strict` do?
* The service sees the whole system as read-only
- It needs a strong password
- It stops the service at night
- It hides the service
= Use StateDirectory or ReadWritePaths for the places where it must write.

@q Why give each service its own user?
* A break-in into one can't touch the files of the others
- It's faster
- systemd demands it
- To save memory
= Least privilege again.

@remember
- [Unit] order and need, [Service] how, [Install] when.
- Own user, `Restart=on-failure`, limits, then the Protect lines.
- ExecStart needs a full path, and isn't a shell.

@lesson logs :: Reading the logs :: 45
@goals
- Ask the journal by service, time and importance
- Find the first error, not the loudest
- Keep logs from filling the disk
@big The journal is one place for the messages of all services. The skill is to ask it a narrow question.
@like A ship's logbook. Nobody reads it from page one. You ask: what happened in the engine room between two and three?
@words
journal :: systemd's store of log messages
priority :: how serious a message is, from 0 (emergency) to 7 (debug)
log rotation :: put the old log aside and start a new one
retention :: how long logs are kept

@step One service
`-u` is the option you'll use most.
@run journalctl -u ssh -n 5 --no-pager
-u ssh :: only this unit
-n 5 :: the last five lines
--no-pager :: print, don't open less
@flags fails
@see
Time, machine, program with its PID, message. If it says that you can't see everything, add `sudo`.

@step One time span
Give it words that you'd say.
@run sudo journalctl --since "10 minutes ago" --until now --no-pager | tail -5
--since, --until :: from and to. "yesterday" and "2026-12-29 03:00" also work
@see
The last lines of the last ten minutes.

@step Only what's serious
`-p` sets the level. `-b` means: since the last start.
@run sudo journalctl -b -p warning --no-pager | tail -5
-p warning :: warnings and worse
-b :: this boot. -b -1 is the one before
@see
Perhaps a few lines, perhaps *No entries*. After a crash, `journalctl -b -1 -e` shows the last words before it.
@ask A service failed at about 3 a.m. Which question is best?
* That service, from 2:55 to 3:05
- All logs of today
- All errors since the installation
= One service and a small window. You can always widen it.

@step Write something yourself
`logger` puts a line into the journal. Handy for your scripts.
@run logger -t mybackup -p user.warning "disk almost full"; sleep 0.3; sudo journalctl -t mybackup -n 1 -o short-iso --no-pager; sudo journalctl -t mybackup -n 1 -o json | jq '{MESSAGE, PRIORITY, _UID}'
logger -t mybackup :: with this name as the sender
-p user.warning :: how serious it is
-o short-iso :: exact times
-o json :: all fields, for programs
@see
Your line. In JSON you see that each entry has many fields, and `_UID` can't be faked: the kernel adds it.

@step Only the messages
For counting and searching, the time and the name in front are in the way. `-o cat` prints only the message.
@run for i in 1 2 3; do logger -t mybackup -p user.err "cannot write part $i"; done; sleep 0.3; sudo journalctl -t mybackup -p err -o cat --no-pager | grep -c '^cannot'
-o cat :: only the text of each message
-p err :: errors and worse, so the warning from before is left out
grep -c '^cannot' :: count the lines that start with this word
@see
`3`, or more if you've run it several times.

@step Rotate a log
Rules for `logrotate` are small files. Make a log and a rule for it, and force one rotation.
@run
echo "line one" | sudo tee /var/log/demo.log > /dev/null
sudo tee /etc/logrotate.d/demo > /dev/null <<'X'
/var/log/demo.log {
    weekly
    rotate 4
    compress
    missingok
    create 644 root root
}
X
sudo logrotate -f /etc/logrotate.d/demo; ls -l /var/log/demo.log*
---
weekly :: how often. `daily` also works
rotate 4 :: keep four old ones
compress :: pack the old ones with gzip
missingok :: no error if the log isn't there
create 644 root root :: make a new, empty log with this mode and owner
logrotate -f :: do it now, and don't wait for the week to end
@see
A new, empty `demo.log`, and the old one as `demo.log.1.gz`.

@watch 0dG3vUYt7Uk :: journalctl basics :: Learn Linux TV :: 1:15-19:34
All the filters, and a real SSH problem solved with them.
- How does he find out why the login fails?
@watch L2BFDyYknIg :: Filtering logs for failed logins :: Hackpens :: 1:12-7:45 :: extra
Text logs, with the tools from module 4.
- Which part would journalctl do for you?

@read
## Two places
- **The journal** holds everything services print, plus messages from the kernel. You read it with `journalctl`.
- **Text files in `/var/log`**: many programs, such as nginx and databases, write their own.

Look for both. `systemctl status` shows the first few lines, and the program's settings say whether it has its own file.

## Filters
| Question | Command |
| --- | --- |
| follow one service live | `journalctl -fu shop` |
| the kernel only | `journalctl -k` |
| this boot, the one before | `-b`, `-b -1` |
| errors and worse | `-p err` |
| by program name | `-t sudo` |
| by user | `_UID=1000` |
| with a word in it | `-g "timeout"` |
| jump to the end, with explanations | `-xe` |

They can be combined: `journalctl -u shop -b -p err --since "1 hour ago"`.

## How to read
1. **Start at the time of the problem,** and go back to the **first** odd line. What follows is often only damage from the first one. A hundred *connection refused* come after one *disk full*.
2. **Compare with a good day.** Is this warning always there? Then it's not the cause.
3. **Mind the clock.** Is the log in UTC and your user in another zone? Servers should run in UTC.
4. **Look at the neighbours.** What else changed at that minute? A package upgrade? A deployment?

Write down what you find while you go, with times. If it turns into a serious problem, that list is the start of your report.

## Levels
0 emerg, 1 alert, 2 crit, 3 err, 4 warning, 5 notice, 6 info, 7 debug. In your own programs: *error* means that a person should look at it. If nobody has to do anything, it isn't an error. Too many false errors teach people not to look.

And never write passwords, tokens or personal data into logs. Logs are copied, collected and read by many.

## Keeping it small
The journal limits itself, by default to 10% of the disk. `SystemMaxUse=500M` in `/etc/systemd/journald.conf` sets it. `journalctl --vacuum-time=14d` cleans up now.

Text files are handled by **logrotate**, once a day: rename, start a new one, compress the old one, remove the oldest. The rules are in `/etc/logrotate.d/`. After renaming, the program has to be told to open the new file, or it goes on writing to the old one. You know why from module 3.

With more than a few servers, you send all logs to one place, such as Loki or Elasticsearch. You already run Loki at home. That's a course of its own, in year three.

@lab
@setup
mk $W/logs
[ -e $W/logs/.ready ] || {
cat > /usr/local/bin/checkoutd <<'X'
#!/bin/bash
echo "<6>checkoutd: starting"; echo "<6>checkoutd: connected to stock"; echo "<4>checkoutd: certificate for payments.example expired"; for i in {1..25}; do echo "<3>checkoutd: payment failed: connection reset"; done; echo "<3>checkoutd: giving up"; exit 9
X
chmod 755 /usr/local/bin/checkoutd; printf '[Unit]\nDescription=Checkout\n[Service]\nExecStart=/usr/local/bin/checkoutd\n' > /etc/systemd/system/checkoutd.service; systemctl daemon-reload; systemctl start checkoutd; sleep 0.5
[ -e /var/log/journeys.log ] || { for i in {1..200}; do echo "$i trip"; done > /var/log/journeys.log; chmod 644 /var/log/journeys.log; }; touch $W/logs/.ready; }
@task The first cause
The service `checkoutd` failed, with a lot of errors. Find the message that shows the **real cause** (it came before the errors), and save the whole message in `~/work/logs/cause.txt`. Only the message, starting with `checkoutd:`.
@hint sudo journalctl -u checkoutd -o cat shows only the messages. The first error isn't the first odd line.
@check is $W/logs/cause.txt "checkoutd: certificate for payments.example expired"
@solve sudo journalctl -u checkoutd -o cat --no-pager | grep certificate | head -1 > ~/work/logs/cause.txt
@task Count the serious ones
How many messages of priority `err` or worse did the unit `checkoutd` itself print? Save the number in `~/work/logs/count.txt`. Count only the lines that start with `checkoutd:`.
@hint -p err and -o cat, then grep -c.
@check is $W/logs/count.txt "$(journalctl -u checkoutd -p err -o cat --no-pager | grep -c '^checkoutd:')"
@solve sudo journalctl -u checkoutd -p err -o cat --no-pager | grep -c '^checkoutd:' > ~/work/logs/count.txt
@task Rotate it
`/var/log/journeys.log` only ever grows. Write a rule `/etc/logrotate.d/journeys`: daily, keep 7 old ones, compress them, no error if the file is missing. Then force one rotation with `sudo logrotate -f /etc/logrotate.d/journeys`.
@hint It's the rule from the last step of Start, with other numbers. sudo cat /etc/logrotate.d/demo shows it.
@check
f /etc/logrotate.d/journeys; for w in daily 'rotate 7' compress missingok; do grep -Eq "^[[:space:]]*$w[[:space:]]*$" /etc/logrotate.d/journeys || no "I can't find: $w"; done
logrotate -d /etc/logrotate.d/journeys >/dev/null 2>&1 || no "logrotate finds a mistake: sudo logrotate -d /etc/logrotate.d/journeys"
ls /var/log/journeys.log.1* >/dev/null 2>&1 || no "It hasn't been rotated yet. Force it once."
@solve
printf '/var/log/journeys.log {\n    daily\n    rotate 7\n    compress\n    missingok\n    create 644 root root\n}\n' | sudo tee /etc/logrotate.d/journeys >/dev/null; sudo logrotate -f /etc/logrotate.d/journeys

@quiz
@q The server crashed and restarted. How do you see the last messages before the crash?
* journalctl -b -1 -e
- journalctl -b
- journalctl -f
- They're lost
= -b -1 is the boot before this one. (It needs a journal that's kept on disk.)

@q You see 500 "connection refused" and before them one "disk full". What do you repair?
* The disk
- The network
- The firewall
- Both at once
= Look for the first odd line. The rest is damage.

@q Type the command that follows the log of the unit shop live.
~ (sudo )?journalctl (-fu|-f -u|-u shop -f|-uf) ?(shop)?(\.service)?
! journalctl -fu shop
= f for follow, u for unit.

@q Why must a program be told after its log was rotated?
* It still has the old file open, and would go on writing there
- It would crash
- The log would be deleted
- It isn't necessary
= A signal, often HUP or USR1, makes it open the new file.

@q What must never be in a log?
* Passwords and tokens
- Times
- Error numbers
- Names of services
= Logs are copied and read by many people and systems.

@remember
- `journalctl -u NAME -b -p err --since "1 hour ago"`.
- Find the **first** odd line, not the loudest.
- No secrets in logs. Rotate what grows.

@lesson schedule :: Cron and timers :: 45
@goals
- Write a crontab line and a systemd timer
- Avoid the five usual mistakes with scheduled jobs
- Notice when a job stops running
@big Cron runs a command at set times. systemd timers do the same, with logs, limits, and catching up after a power cut.
@like An alarm clock. It rings at the right time. But it doesn't tell you if you slept through it.
@words
crontab :: the table of scheduled jobs of a user
timer :: a unit that starts a service at certain times
OnCalendar :: the line in a timer that says when
overlap :: a job starts while the last one is still running

@step Five stars
A crontab line has five times and a command. See yours.
@run (crontab -l 2>/dev/null | grep -v cron-demo; echo '* * * * * date >> $HOME/work/cron-demo.txt') | crontab -; crontab -l
* * * * * :: minute, hour, day of the month, month, day of the week. All stars: each minute
crontab -l :: show your table
grep -v cron-demo :: without the line from an earlier try
crontab - :: read the new table from the pipe. Normally you use crontab -e, which opens it in an editor
@see
Your line. In a minute at most, `cron-demo.txt` appears in `~/work`.

@step Check a time before you use it
systemd can work out when something would run.
@run systemd-analyze calendar "Mon..Fri 03:30" --iterations=3 | grep -e Normal -e Next -e Iter
systemd-analyze calendar "TIME" :: explain this time, and say when it comes next
Mon..Fri 03:30 :: on weekdays at half past three
--iterations=3 :: show the next three times
@see
The next three dates. No guessing.
@ask What does the cron time `30 3 * * 1` mean?
* Mondays at 3:30
- The 3rd of January at 1:30
- Each 30 minutes
= Minute 30, hour 3, any day, any month, weekday 1.

@step A timer has two files
A service that does the work, and a timer that starts it.
@run printf '[Unit]\nDescription=Write a stamp\n[Service]\nType=oneshot\nExecStart=/usr/bin/logger -t stamp it-is-time\n' | sudo tee /etc/systemd/system/stamp.service >/dev/null; printf '[Unit]\nDescription=Stamp every 5 seconds\n[Timer]\nOnCalendar=*:*:0/5\nAccuracySec=1s\n[Install]\nWantedBy=timers.target\n' | sudo tee /etc/systemd/system/stamp.timer >/dev/null; sudo systemctl daemon-reload; sudo systemctl start stamp.timer; sleep 11; sudo journalctl -t stamp --no-pager -o short-iso | tail -3; sudo systemctl stop stamp.timer
Type=oneshot :: it does its work and ends
OnCalendar=*:*:0/5 :: every 5 seconds, from second 0
AccuracySec=1s :: be exact. The default is one minute
@see
Two or three lines, 5 seconds apart. You can also run the job by hand, with `systemctl start stamp.service`. Try that with cron.

@step All timers at once
What's planned on this machine?
@run systemctl list-timers --all --no-pager | head -8
systemctl list-timers :: the plan of all timers
--all :: also those that are switched off
NEXT, LEFT :: when it runs next, and how long until then
LAST, PASSED :: when it ran last
@see
The system's own jobs, such as `logrotate.timer` and `apt-daily.timer`.

@watch 7cbP7fzn0D8 :: Scheduling tasks with cron :: Learn Linux TV :: 1:00-19:25
The five stars, and good habits.
- Why does he write full paths?
@watch n6BuUgkZ5T0 :: Automate your tasks with systemd timers :: Learn Linux TV :: 2:30-33:01
The same with timers, and what you gain.
- What does Persistent=true do?

@read
## The five columns
```
┌ minute (0-59)
│ ┌ hour (0-23)
│ │ ┌ day of the month (1-31)
│ │ │ ┌ month (1-12)
│ │ │ │ ┌ day of the week (0-7, both 0 and 7 are Sunday)
30 3 * * 1  /usr/local/bin/backup
```

`*/15` means every 15. `1-5` is a range, and `1,15` a list. `@daily` and `@reboot` are shortcuts. If both day columns are set, the job runs when **either** fits, which surprises people.

Your own table: `crontab -e`. The system's: files in `/etc/cron.d/`, with an extra column for the user. Scripts in `/etc/cron.daily/` run once a day.

## Five usual mistakes
1. **PATH is short,** and `.bashrc` isn't read. Use full paths.
2. **The folder is your home,** not where the script is. Use full paths.
3. **`%` is special** in crontabs and means a new line. Write `\%`, or put the command in a script.
4. **The output disappears,** or goes to a mailbox nobody reads. Send it to a log.
5. **Two runs overlap.** The backup takes 70 minutes and starts each hour. Use a lock: `flock -n /run/backup.lock /usr/local/bin/backup`.

The best test is to run the job with cron's poor surroundings: `env -i HOME=$HOME PATH=/usr/bin:/bin sh -c '/usr/local/bin/backup'`.

And choose an odd minute. Everyone's jobs start at 0:00, and databases and web services feel it. `17 3 * * *` is kinder.

## Cron or timer?
| | cron | timer |
| --- | --- | --- |
| to set up | one line | two files |
| logs | your problem | the journal |
| missed while off | lost | `Persistent=true` catches up |
| overlap | your problem | never two of the same service |
| limits, own user | no | everything a service can do |
| run it by hand | copy the line | `systemctl start` |

Use cron for something small. Use timers for anything that matters.

`RandomizedDelaySec=10min` spreads the start, when 500 servers have the same timer.

## The job that stopped
A job that fails makes noise. A job that no longer **runs** is silent. The server was replaced, the timer was never enabled, and three months later you need the backup.

The cure is to turn it around: the job reports each success, and something else raises an alarm **if the report doesn't come**. That's called a dead man's switch. Your homelab does this for its backups. A simple version is a file with the time of the last success, and a check of its age.

## Keep only the last few
A backup each night fills the disk one day. So the job also removes old ones. If the date is in the name (`notes-2026-12-29.tar.gz`), sorting by name also sorts by time:

```
cd /var/backups/notes
ls notes-*.tar.gz | sort -r | tail -n +8 | xargs -r rm --
```

Read it from left to right: list the backups, the newest first, skip seven of them (so start at number 8), and remove the rest. `xargs -r` does nothing if the list is empty. Try it with `echo rm` in place of `rm` first.

@lab
@setup
mk $W/schedule; mkdir -p /srv/notes; [ -e /srv/notes/a.txt ] || { echo one > /srv/notes/a.txt; echo two > /srv/notes/b.txt; }
cat > /usr/local/bin/count-visitors <<'X'
#!/bin/bash
echo "visitors: 42"
X
chmod 755 /usr/local/bin/count-visitors
@task A line for cron
Add a job to **your** crontab: on weekdays (Monday to Friday) at 6:45, run `/usr/local/bin/count-visitors`, and add its output **and** its errors to `/home/student/work/schedule/visitors.log`.
@hint The five times are 45 6 * * 1-5. Open your table with crontab -e. Output and errors go to the file with >> FILE 2>&1.
@check
l="$(crontab -u student -l 2>/dev/null | grep count-visitors)"; [ -n "$l" ] || no "I can't find the job in your crontab."
[[ "$l" =~ ^45[[:space:]]+0?6[[:space:]]+\*[[:space:]]+\*[[:space:]]+(1-5|[Mm]on-[Ff]ri)[[:space:]] ]] || no "The five times aren't right yet: $l"
[[ "$l" =~ /usr/local/bin/count-visitors[[:space:]]*(\>\>[[:space:]]*(/home/student|~|\$HOME)/work/schedule/visitors.log[[:space:]]+2\>\&1) ]] || no "Output and errors should both be added to visitors.log."
@solve (crontab -l 2>/dev/null; echo '45 6 * * 1-5 /usr/local/bin/count-visitors >> /home/student/work/schedule/visitors.log 2>&1') | crontab -
@task A backup with a timer
Make `notes-backup.service` and `notes-backup.timer`. The service packs `/srv/notes` into `/var/backups/notes.tar.gz` and ends. The timer runs it each day at 02:20, also catches up after a power cut, and is on now and at each boot. Run the service once by hand.
@hint Start from stamp.service and stamp.timer in Start: two files in /etc/systemd/system, then daemon-reload.
@hint Type=oneshot, and ExecStart=/usr/bin/tar -czf /var/backups/notes.tar.gz -C /srv notes
@hint In the timer: OnCalendar=*-*-* 02:20:00 and Persistent=true
@check
systemctl cat notes-backup.timer >/dev/null 2>&1 && systemctl cat notes-backup.service >/dev/null 2>&1 || no "Both units should exist."
[ "$(systemctl is-active notes-backup.timer)/$(systemctl is-enabled notes-backup.timer)" = active/enabled ] || no "The timer should be running and enabled."
[ "$(systemctl show notes-backup.timer -p Persistent --value)" = yes ] || no "It wouldn't catch up after a power cut."
systemctl show notes-backup.timer -p TimersCalendar --value | grep -q '02:20:00' || no "The time isn't 02:20."
[ "$(systemctl show notes-backup.service -p Type --value)" = oneshot ] || no "The service should be of the type oneshot."
tar -tzf /var/backups/notes.tar.gz 2>/dev/null | grep -q 'notes/a.txt' || no "There's no good backup yet. Start the service once."
@solve
printf '[Unit]\nDescription=Back up notes\n[Service]\nType=oneshot\nExecStart=/usr/bin/tar -czf /var/backups/notes.tar.gz -C /srv notes\n' | sudo tee /etc/systemd/system/notes-backup.service >/dev/null
printf '[Unit]\nDescription=Back up notes each night\n[Timer]\nOnCalendar=*-*-* 02:20:00\nPersistent=true\n[Install]\nWantedBy=timers.target\n' | sudo tee /etc/systemd/system/notes-backup.timer >/dev/null
sudo systemctl daemon-reload; sudo systemctl enable --now notes-backup.timer 2>/dev/null; sudo systemctl start notes-backup.service

@quiz
@q Type the five cron times for "each day at 4:15 in the morning".
~ 15 0?4 \* \* \*
! 15 4 * * *
= The minute comes first.

@q A job works by hand and fails from cron with "command not found". Why?
* cron's PATH is short, and your .bashrc isn't read
- cron is broken
- The script has no comments
- It needs a password
= Full paths solve it.

@q The mini PC was off at 02:20. Which one makes up for the missed job?
* A timer with Persistent=true
- cron
- Both
- Neither
= cron simply waits for the next day. (anacron was made to fill that gap.)

@q A backup sometimes takes longer than the time between two runs. What prevents trouble in cron?
* flock with a lock file
- nice
- A second server
- & at the end
= The second run sees the lock and ends.

@q How do you notice that a job no longer runs at all?
* It reports each success, and something raises an alarm if the report is missing
- It sends an error
- You'd see it in top
- You can't
= Silence isn't success.

@remember
- Minute, hour, day, month, weekday.
- Full paths, a log, a lock.
- Raise an alarm when the success is **missing**.

@solo Bring it back
The service `weather` should answer on port 8970, and doesn't. Several things are wrong. Repair the service (you may change the unit), so that `curl localhost:8970` answers, it doesn't run as root, and it starts at boot.
@setup
systemctl disable --now weather >/dev/null 2>&1; rm -rf /etc/systemd/system/weather.service* /opt/weather; userdel weather 2>/dev/null; mkdir -p /opt/weather
cat > /opt/weather/serve.sh <<'X'
#!/usr/bin/env pyton3
import http.server, os
os.chdir(os.environ.get("WEATHER_DIR", "/nowhere"))
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(open("today.txt","rb").read())
http.server.HTTPServer(("127.0.0.1", 8970), H).serve_forever()
X
echo sunny > /opt/weather/today.txt; chmod 600 /opt/weather/today.txt; chmod 644 /opt/weather/serve.sh
printf '[Unit]\nDescription=Weather\n[Service]\nUser=weather\nEnvironment=WEATHER_DIR=/opt/wether\nExecStart=/opt/weather/serve.sh\n[Install]\nWantedBy=multi-user.target\n' > /etc/systemd/system/weather.service; systemctl daemon-reload; systemctl start weather 2>/dev/null; true
@check
curl -s -m 3 localhost:8970 | grep -q sunny || no "curl localhost:8970 doesn't answer with the weather yet. Read: journalctl -u weather -n 20"
p=$(systemctl show weather -p MainPID --value); [ "$p" != 0 ] || no "Something answers, but it's not the service."
[ "$(ps -o uid= -p $p | tr -d ' ')" != 0 ] || no "It runs as root."
[ "$(systemctl is-enabled weather)" = enabled ] || no "It won't start at the next boot."
@solve
sudo useradd -r -s /usr/sbin/nologin weather; sudo sed -i '1s/pyton3/python3/' /opt/weather/serve.sh; sudo chmod 755 /opt/weather/serve.sh; sudo chmod 644 /opt/weather/today.txt
sudo sed -i 's#/opt/wether#/opt/weather#' /etc/systemd/system/weather.service; sudo systemctl daemon-reload; sudo systemctl reset-failed weather 2>/dev/null; sudo systemctl enable weather 2>/dev/null; sudo systemctl restart weather; sleep 1.2

@exam
@q A service is `active` but `disabled`. What happens at the next restart?
* It won't be started
- It starts as usual
- It's removed
- The machine doesn't start
= Someone started it by hand and forgot enable.

@q `Main process exited, code=exited, status=217/USER`. What do you check?
* Whether the user in User= exists
- Whether the program exists
- The memory
- The port
= 203 would be the program.

@q Type the journalctl command that shows errors and worse of the unit nginx since the last boot (options in any order).
~ (sudo )?journalctl (?=.*-u ?nginx)(?=.*(-b|--boot))(?=.*(-p ?(err|3|error)|--priority[= ](err|3))).*
! journalctl -u nginx -b -p err
= Unit, boot, priority.

@q You changed /usr/lib/systemd/system/nginx.service by hand. What will go wrong?
* The next upgrade of the package replaces your change
- nginx can't start
- systemd refuses it
- Nothing
= Use a drop-in in /etc/systemd/system.

@q A nightly job writes "backup done" even when tar fails. Which change matters the most?
* Make it end with a failure code when tar fails
- Write the message in capitals
- Run it twice
- Give it more memory
= systemd, cron and monitoring look at the code, not at the text.
