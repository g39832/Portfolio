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
On your own computer you get a program from a website or an app store. On a Linux server there's something better: the **package manager**. You say the name of a program, and it fetches it, installs it, and also brings everything else that the program needs.

A program that's packed for this is called a **package**. The packages are kept on big servers, the **repositories**. On Debian and Ubuntu, the package manager is called **apt**.

apt doesn't ask the repository each time. It keeps a **list** of all packages on your own server. This list gets old, so the first step is always: fetch the newest one. That's `update`. It installs nothing. It only brings you the new list.
@run sudo apt-get update 2>&1 | tail -3
sudo :: installing things is root's job
apt-get update :: fetch the newest lists of packages
2>&1 | tail -3 :: take the messages too, and only show the last three lines
@flags wait=60
@see
`Reading package lists...` at the end, and no line that starts with `E:` (for error).

You'll see both `apt` and `apt-get`. They do the same. `apt` looks nicer, and it's for people who type. `apt-get` never changes the way it prints, so it's for scripts.

@step Look before you install
Before you put something on a server, you want to know: what is it, and what else comes with it? Many programs need others to work. Those are called **dependencies**. You ask for one small program, and sometimes you get fifty packages.

As an example you'll install `cowsay`. It's a joke, a cow that says something. That makes it perfect for practice.

`apt-cache show` prints the details of a package. And `install` has an option `-s`, for *simulate*: it tells you what **would** happen, and does nothing.
@run apt-cache show cowsay | grep -e ^Package -e ^Version -e ^Depends -e ^Description-en; apt-get install -s cowsay | grep ^Inst
apt-cache show cowsay :: everything that's known about this package
grep -e ^Package -e ^Version ... :: only the lines that start with one of these words
apt-get install -s cowsay :: pretend to install it (simulate)
grep ^Inst :: only the lines about packages that would be installed
@see
First the name, the version, and what it depends on. Then one line for each package that would come along. cowsay is written in a language called Perl, so Perl comes too, if it isn't there yet.

Did you notice that `install -s` needed no `sudo`? It doesn't change anything.

@step Install, and see what you got
Now install it. Normally `apt-get` asks "Do you want to continue?", and you type `y`. With `-y` you say yes in advance.
@run sudo apt-get install -y cowsay
apt-get install -y cowsay :: install it, and say yes to everything
@flags wait=90
@see
A lot of text, and near the end `Setting up cowsay`. Then your prompt is back.

In scripts you'll see `DEBIAN_FRONTEND=noninteractive` in front. It's a setting for just that command, as you learned in module 6. It means "never ask me anything".
@then What did you get?
`dpkg` is apt's helper, which does the real unpacking. With `-L` it **l**ists all the files of a package.
@run dpkg -L cowsay | head -8
dpkg -L cowsay | head -8 :: which files does this package have? Only the first 8
@see
Some paths, such as `/usr/games/cowsay`. That's the program.
@then Run it
Type its full path, and a word behind it.
@run /usr/games/cowsay "installed"
/usr/games/cowsay "installed" :: run the new program, with its full path
@see
A cow that says *installed*.

Why the full path? Because the folder `/usr/games` isn't in your `PATH`. So the shell wouldn't find it by its name alone. You know that from module 6, and now you've met it in real life.

@step Has anyone changed it?
The package manager remembers every file it installed, and its checksum. So it can answer an important question: "are these files still the way they came?" If somebody breaks into a server, they often change a program. And sometimes a colleague changed something by hand, and forgot to tell you.

`dpkg -V` checks that (*verify*). To see it work, first change a file yourself: add a line to the cow.
@run echo '# changed' | sudo tee -a /usr/games/cowsay > /dev/null; dpkg -V cowsay
echo '# changed' | sudo tee -a /usr/games/cowsay :: add a line to the program's file, as root
> /dev/null :: and don't show what tee prints
dpkg -V cowsay :: compare the files with what the package brought
@flags fails
@see
`??5?????? /usr/games/cowsay`. At the end is the file. In front there are nine places, one for each check. A `5` means that the contents are different. (It's called that after MD5, a kind of checksum.) A `?` means "I couldn't check this", and that's fine.

If nothing has been changed, `dpkg -V` prints nothing at all. In the lab, somebody has changed a file, and you find out which one.

@step Keep a version
Upgrades are good, because they repair mistakes. But now and then a program must **not** be upgraded. Maybe your shop only works with exactly this version of the database, and nobody has tested the next one yet.

Then you put the package **on hold**. From now on, an upgrade of the whole system leaves it alone, until you take the hold away.

Do it with `less`, which you know well.
@run sudo apt-mark hold less
sudo apt-mark hold less :: don't upgrade the package less any more
@see
`less set on hold.`
@then What's on hold?
This is a good thing to look at when you take over a server.
@run apt-mark showhold
apt-mark showhold :: which packages are on hold?
@see
`less`.
@then Take the hold away
Undo it right away.
@run sudo apt-mark unhold less
sudo apt-mark unhold less :: allow it again
@see
`Canceled hold on less.`

Don't forget about a hold. A program that's never upgraded also never gets its security repairs.

@step Remove it
There are two ways to remove a package. `remove` takes away the program, but leaves its settings, in case you want it back. `purge` takes the settings too.

@run sudo apt-get purge -y cowsay
sudo apt-get purge -y -qq cowsay :: remove it, and its settings
-y :: yes to everything
@flags wait=60
@see
Near the end: `Removing cowsay`.
@then What came along with it
When you install a package, others may come with it. They're still there. `autoremove` removes those that nobody needs any more. On a real server, read the list before you say yes.
@run sudo apt-get autoremove -y
sudo apt-get autoremove -y -qq :: remove what only came along with it
@flags wait=60
@see
A list of what's removed, or `0 to remove` if there's nothing.
@then Is it gone?
Ask `dpkg`.
@run dpkg -l cowsay
dpkg -l cowsay :: is this package still known here?
@flags fails
@see
`no packages found matching cowsay`. That's an error message, and this time it's what you want. (If there's a line that starts with `un`, that also means: not installed.)

So you've done the whole life of a package: fetch the list, look, install, check, and remove. In the lab you'll do it with another one.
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
Before there were package managers, people had to fetch each program by hand, build it, and hunt for all the missing pieces themselves. Removing it again was even harder, because nobody knew which files belonged to it. A package manager writes down everything it installs. So it can upgrade, check and remove it cleanly.

Two tools share the work on Debian and Ubuntu:

- **dpkg** installs one `.deb` file, and keeps the database.
- **apt** finds packages in repositories, works out what else is needed, and calls dpkg.

Other Linux systems have their own. On Red Hat and Fedora they're called **rpm** and **dnf**. On Alpine, a tiny Linux that you'll meet later, it's **apk**. The names of the commands differ a bit, and the ideas are the same.

## Why can you trust it?
Each repository **signs** its list. In module 3 you read what that is: a code that only one person can make, and that everybody can check. And the list holds a checksum for each package. So apt can prove that a package is exactly what its makers published, and that nobody changed it on the way.

On websites you'll often find another way to install something: `curl https://some.site/install.sh | sudo bash`. `curl` fetches a file from the web, and here it goes straight into a shell that runs as root. So you run whatever that website sends you today, without having seen it. If you have to, fetch the file first, read it, and then run it.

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

After an upgrade, a program that's already running doesn't change. It was read into memory when it started, and it stays like that until you restart it. So after a security repair, the old and broken version may still be running. `needrestart` lists such programs. A new kernel only counts after a restart of the whole machine.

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
When a server starts, a small program called the boot loader starts the kernel, and gives it some options. The kernel remembers them.
@run cat /proc/cmdline
/proc/cmdline :: the options that the boot loader gave the kernel
@see
A line with options. On most servers there's a `root=` in it, which says where the real disk is.
@then Which kernel is it?
The version matters when you read about a problem or a repair.
@run uname -r
uname -r :: print the kernel's version (r for release)
@see
A version, such as `6.12`, with more behind it.
@then The first process
When the kernel is ready, it starts exactly one program, process number 1. That one starts all the others.
@run ps -p 1 -o comm=
ps -p 1 :: the first process
-o comm= :: only the name of the program, without a heading
@see
`systemd`.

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
unit file :: the text file that describes a service
boot :: the server starting up after it was switched on

@step Read a status
You've met the word **service**: a program that runs all the time in the background, such as a web server. Somebody has to start it when the server is switched on, and start it again if it crashes. That somebody is **systemd**. It's process number 1, which you saw in module 8, and it's the manager of everything that runs here.

You talk to it with `systemctl`. The most important question is: "how is this service doing?" Take `ssh`, the service that lets people log in from far away.
@run systemctl status ssh --no-pager | head -14
systemctl status ssh :: how is the service ssh doing?
--no-pager :: just print it, and don't open it in less
| head -14 :: only the first 14 lines
@see
A lot of text. These are the lines that matter:

- `Loaded:` the file that describes the service. After it comes `enabled`, which means that it's started when the server starts
- `Active:` the heart of it. `active (running)` is good. `failed` is bad. And you see since when
- `Main PID:` its process number, as in module 8
- Below that is how much memory it uses, and at the very end the last lines of its log

Whenever somebody says "the service doesn't work", this is the first command you type.

@step Now, and at each boot
Here are two things that beginners mix up. They're two different switches:

- Is it running **now**? That's `active`. You change it with `start` and `stop`.
- Will it start by itself when the server **boots**, so when it's switched on? That's `enabled`. You change it with `enable` and `disable`.

You'll use `cron`, which runs commands at set times. First question: is it running?
@run systemctl is-active cron
systemctl is-active cron :: is it running now?
@see
`active`.
@then The other switch
Second question: will it start at the next boot?
@run systemctl is-enabled cron
systemctl is-enabled cron :: will it start at the next boot?
@see
`enabled`. So both are on.
@then Stop it
Looking is allowed for everybody. For changing something you need `sudo`.
@run sudo systemctl stop cron
sudo systemctl stop cron :: stop it now
@see
Nothing, so it worked.
@then Is it running?
Look at the first switch.
@run systemctl is-active cron
systemctl is-active cron :: is it running now?
@flags fails
@see
`inactive`.
@then And at the next boot?
Now the second one. What do you expect?
@run systemctl is-enabled cron
systemctl is-enabled cron :: will it start at the next boot?
@see
Still `enabled`. So it would be back after the next restart. They really are two switches.

Each one can be on or off without the other. A classic mistake: somebody starts a service by hand, and all is well. Three months later the server is restarted, and the service isn't there. It was active, but not enabled.

@then Start it again
Leave things as you found them.
@run sudo systemctl start cron
sudo systemctl start cron :: start it again
@see
Nothing, so it worked.
@ask You want a service to run now and after each restart. Which command?
* systemctl enable --now shop
- systemctl start shop
- systemctl enable shop
= --now does both at once.

@step Both at once
Nearly always you want both: run it now, and also after each restart. You could type two commands. But there's an option, `--now`, that does it in one.

- `enable --now` switches both on
- `disable --now` switches both off

First both off.
@run sudo systemctl disable --now cron
sudo systemctl disable --now cron :: don't start it at boot any more, and stop it now
@see
Some lines about what it changes. You may see `Removed` and a path.
@then Look at both
Two questions on one line.
@run systemctl is-active cron; systemctl is-enabled cron
systemctl is-active cron; systemctl is-enabled cron :: look at both switches
@flags fails
@see
`inactive` and `disabled`. This time both of them changed. With `stop` in the last step, it was only the first.
@then Both on
Now the one you'll use most.
@run sudo systemctl enable --now cron
sudo systemctl enable --now cron :: start it at each boot, and also right now
@see
Some lines again, such as `Created symlink`.
@then Check
The same two questions.
@run systemctl is-active cron; systemctl is-enabled cron
systemctl is-active cron; systemctl is-enabled cron :: look at both switches
@see
`active` and `enabled`.

Get used to writing `enable --now` whenever you set up a service. Then the classic mistake can't happen to you.

@step Read the recipe
How does systemd know **how** to start a program? Each service has a small text file that describes it. It's called a **unit file**. It's like a recipe, and you'll write your own in the next lesson.

`systemctl cat` shows it. You don't have to know where the file is.

It has three parts, each with a heading in square brackets. Below the heading there are lines with a name, an equals sign, and a value.
@run systemctl cat cron
systemctl cat cron :: print the file that describes the service cron
@see
The first line shows where the file is. Then come the three parts:

- `[Unit]` says what it is, and what has to be started before it
- `[Service]` says how to run it. Look for `ExecStart=`. That's the command that's really run. And `Restart=on-failure` means: if it crashes, start it again
- `[Install]` says when it should be started, if it's enabled

You don't have to understand every line. Most unit files you'll ever see have only about ten.

@step Change it, the right way
You want to change one setting of a service. The file is in `/usr/lib/systemd/system`. Could you just edit it there? You could, but that file belongs to the **package**. With the next upgrade, it's replaced, and your change is gone.

The right way is to leave the original alone, and put your change into a small file of its own, next to it. That's called a **drop-in**. It goes into a folder in `/etc/systemd/system` that's named after the service, with `.d` at the end. systemd reads both, and yours wins.

First that folder.
@run sudo mkdir -p /etc/systemd/system/cron.service.d
sudo mkdir -p /etc/systemd/system/cron.service.d :: the folder for changes to this service
@see
Nothing, so it worked.
@then Write the small file
As an example, change `Nice`. That's how polite a process is: a higher number means that it lets others go first. The file needs two lines: a heading, and the setting.
@run printf '[Service]\nNice=5\n' | sudo tee /etc/systemd/system/cron.service.d/nice.conf
printf '[Service]\nNice=5\n' | sudo tee .../nice.conf :: write two lines into a file in there: the heading, and the setting
@see
The two lines. `tee` shows what it writes.
@then Tell systemd
systemd doesn't notice new files by itself. Tell it to read them again.
@run sudo systemctl daemon-reload
sudo systemctl daemon-reload :: tell systemd to read its files again
@see
Nothing, so it worked.
@then Restart the service
The running service still has the old setting. If you forget one of these two commands, nothing changes.
@run sudo systemctl restart cron
sudo systemctl restart cron :: stop the service and start it, so that it gets the new setting
@see
Nothing again.
@then Which value counts now?
Ask systemd.
@run systemctl show cron -p Nice
systemctl show cron -p Nice :: which value counts now?
@see
`Nice=5`.
@then Where does it come from?
`systemctl cat` shows the recipe, with all its changes.
@run systemctl cat cron | tail -4
systemctl cat cron | tail -4 :: the end of the recipe, with your change
@see
At the end there's your own file, with its path above it. So everybody can see what was changed, and where.

There's also `sudo systemctl edit cron`, which opens an editor and puts the file into the right place for you.

@step Read a failure
Services fail. What matters is that you can find out **why** within a minute. So make one that can't work, on purpose. Its file says that it should run a program that doesn't exist.
@run printf '[Unit]\nDescription=A broken one\n[Service]\nExecStart=/usr/bin/no-such-program\n' | sudo tee /etc/systemd/system/broken.service
printf '...' | sudo tee /etc/systemd/system/broken.service :: write a unit file for a new service called broken
ExecStart=/usr/bin/no-such-program :: the program it should run. There's no such program
@see
The four lines that were written.
@then Tell systemd
There's a new file, so let systemd read it.
@run sudo systemctl daemon-reload
sudo systemctl daemon-reload :: let systemd read the new file
@see
Nothing.
@then Start it
Now start the service that can't work.
@run sudo systemctl start broken
sudo systemctl start broken :: start it
@see
**Nothing**, as if all were well. That's why you should always look at the status after you've started something.
@then First question: the status
What does systemd say about it?
@run systemctl status broken --no-pager
systemctl status broken :: how is it doing?
--no-pager :: print it all, without opening less
@flags fails
@see
`Active: failed` in the status. Next to it there's `status=203/EXEC`. The number 203 is systemd's own way of saying "I couldn't start that program".

@then Second question: the log
What's in its log?
@run sudo journalctl -u broken -n 5 --no-pager
sudo journalctl -u broken -n 5 :: the last 5 lines of its log
@see
`Unable to locate executable '/usr/bin/no-such-program'`. The log says it in words.

These two commands are always your first step: `systemctl status NAME`, and then `journalctl -u NAME`. (`-u` is for *unit*.)

@watch 5JVBpXiYMKo :: systemd: using the systemctl command :: Learn Linux TV :: 2:24-26:31
Installing, starting, enabling, reading unit files. Calm and complete.
- What does "masked" mean?
- When do you use reload and when restart?

@read
## Why something like systemd?
You could start a web server by typing its name. Then who starts it after a restart? Who starts it again after a crash at night? Who keeps its messages, and limits its memory? Those are the jobs of an **init system**. On nearly all large distributions that's systemd.

Everything that systemd looks after is called a **unit**. The end of the name tells you the kind. `.service` is a program. `.timer` starts something at set times, and you'll make one in the last lesson of this module. `.target` is a name for a whole group, such as `multi-user.target`: "everything that a normal server needs".

## Where unit files live
| Folder | Who writes there |
| --- | --- |
| `/usr/lib/systemd/system` | packages. Don't edit |
| `/etc/systemd/system` | you. Wins over the first |
| `/run/systemd/system` | created while running. Gone after a restart |

A drop-in, `/etc/systemd/system/NAME.service.d/anything.conf`, changes only some lines. One case is odd. To replace the command in `ExecStart=`, you need two lines: first an empty `ExecStart=`, which throws away the old one, and then the new one.

After each change of a file: `sudo systemctl daemon-reload`. Then restart the service, because it doesn't notice by itself.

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

If a service can do it, use `reload` and not `restart`. Then it never stops, and no visitor is thrown out. And test the settings first, if the program has a command for that. For the web server nginx it's `nginx -t && sudo systemctl reload nginx`: only if the test is fine, reload.

## Reading a failure
```
Active: failed (Result: exit-code) since ...
Process: 812 ExecStart=/usr/bin/shop (code=exited, status=203/EXEC)
```

`status=` helps a lot. If the number is below 200, it's the exit code of the program itself. Then look into its log. These come from systemd:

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
port :: a number that says which program on a machine you want to talk to

@step A program to run
Until now you've looked at services that somebody else made. Now you'll make your own. In your job you'll do that often: the developers write a program, and you make sure that it runs, day and night.

Programs that don't come from a package are usually put in `/opt`. First a folder there.
@run sudo mkdir -p /opt/hi
sudo mkdir -p /opt/hi :: a folder for the program
@see
Nothing, so it worked.
@then The program
This is a tiny web server, written in Python. You don't have to understand the code. It does two things: when somebody asks it for a page, it says hi. And when somebody asks for the page `/crash`, it falls over on purpose. You'll need that in a moment.
@run
sudo tee /opt/hi/app.py <<'X'
import http.server, os
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/crash": os._exit(1)
        self.send_response(200); self.end_headers(); self.wfile.write(f"hi from {os.getenv('NAME', 'nobody')}\n".encode())
http.server.HTTPServer(("127.0.0.1", 8900), H).serve_forever()
X
---
sudo tee /opt/hi/app.py <<'X' :: write all the lines up to the X into this file, as root
"/crash": os._exit(1) :: if somebody asks for /crash, end at once with the code 1
os.getenv('NAME', 'nobody') :: read the variable NAME from the environment, or say nobody
("127.0.0.1", 8900) :: listen on this machine only, at the port 8900
@see
The lines of the program. So far it's only a file, and nothing is running.

A **port** is a number that belongs to one program. Many programs on a server talk to others, and the number says which one you mean, like a room number in a hotel. This one has 8900.

@step Write the unit file
In this step you turn that program into a service. It needs a user of its own, as you learned in module 7. Never root, if you can avoid it.
@run id hi || sudo useradd -r -s /usr/sbin/nologin hi
id hi || :: if there's no user hi yet, then:
sudo useradd -r -s /usr/sbin/nologin hi :: make a system user that can't log in
@see
`no such user`, and then it's made.
@then The smallest recipe
A unit file needs very little to work. Write only three things for now: what it is, who runs it, and the command. The command always needs the **full path**.
@run
sudo tee /etc/systemd/system/hi.service <<'X'
[Unit]
Description=Says hi

[Service]
User=hi
ExecStart=/usr/bin/python3 /opt/hi/app.py
X
---
sudo tee /etc/systemd/system/hi.service :: write the unit file. Its name is the name of the service
Description= :: what's this?
User=hi :: run it as this user
ExecStart=/usr/bin/python3 /opt/hi/app.py :: the command
@see
The lines you wrote.
@then Let systemd read it
A new file, so you know what comes now.
@run sudo systemctl daemon-reload
sudo systemctl daemon-reload :: read the files again
@see
Nothing.
@then Start it
The moment of truth.
@run sudo systemctl start hi
sudo systemctl start hi :: start your service
@see
Nothing. And you've learned that this doesn't prove anything.
@then Ask for its page
`curl` asks a web server for a page, like a browser, and prints the answer.
@run sleep 1; curl -s localhost:8900
sleep 1; :: give the program a second to start
curl -s localhost:8900 :: ask for its page. localhost is this machine, and 8900 is the port
@see
`hi from nobody`. It's a real service now! (If you get no answer, wait a second and try again.)
@then The full recipe
Now add the lines that a good service has. Each one answers a question:

- Which settings does it need? `Environment=`
- What if it crashes? `Restart=` and `RestartSec=`
- When should it start? `WantedBy=multi-user.target` means: whenever the server boots normally
@run
sudo tee /etc/systemd/system/hi.service <<'X'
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
---
After=network.target :: wait until the network is ready
Environment=NAME=campus :: give it the variable NAME, with the value campus
Restart=on-failure :: if it crashes, start it again
RestartSec=1 :: but wait one second before that
WantedBy=multi-user.target :: start it at each normal boot
@see
The whole file.
@then Read it, and restart
The file has changed, and the service is running with the old one.
@run sudo systemctl daemon-reload && sudo systemctl restart hi
sudo systemctl daemon-reload :: read the files again
sudo systemctl restart hi :: stop it and start it with the new recipe
@see
Nothing.
@then At each boot
Switch on the second switch too.
@run sudo systemctl enable --now hi
sudo systemctl enable --now hi :: start it now, and at each boot
@see
`Created symlink`, and two paths.
@then Ask again
Did the setting arrive?
@run sleep 1; curl -s localhost:8900
curl -s localhost:8900 :: ask for the page
@see
`hi from campus`. The word `campus` came from your `Environment=` line.

If you ever get no answer here, then the first command to type is `systemctl status hi`, and the second is `sudo journalctl -u hi -n 20`.

@step Make it crash
This is the best part. You'll make your service crash, and then watch what systemd does about it.

Each time a program starts, it gets a new process number. So first write down the number it has now.
@run systemctl show hi -p MainPID
systemctl show hi -p MainPID :: the process number of the service
@see
`MainPID=` and a number. Remember it.
@then Make it crash
Ask for the page that makes it fall over.
@run curl -s localhost:8900/crash
curl -s localhost:8900/crash :: ask for the page that makes it fall over
@flags fails
@see
Nothing. It died before it could answer.
@then Wait, and look
The recipe says: start it again after one second. systemd also counts how often it had to do that.
@run sleep 3; systemctl show hi -p MainPID -p NRestarts
sleep 3; :: wait three seconds
systemctl show hi -p MainPID -p NRestarts :: the number now, and how often it was restarted
@see
A different number for `MainPID`, and `NRestarts=1`. It was started again.
@then Does it answer?
Ask for the normal page.
@run curl -s localhost:8900
curl -s localhost:8900 :: does it answer again?
@see
`hi from campus`, as if nothing had happened.

Think of what that means. It's three in the morning, the program crashes, and one second later it's back. Nobody had to get up. That's what one line in a text file does for you.
@ask Why `Restart=on-failure` and not `always`, for a program that sometimes ends on purpose with code 0?
* on-failure leaves a clean ending alone
- always is slower
- on-failure is the only one that works
= For a server that should never end, always is a good choice too.

@step How exposed is it?
Suppose somebody finds a mistake in your program, and can make it do what they want. How much damage could they do? That depends on what the service **may** do. Can it read everybody's files? Can it write to the system?

systemd can take many of these things away, and that's called **sandboxing**. Think of children in a sandbox: they can do what they like in there, but they can't get at anything outside.

`systemd-analyze security` looks at a service, and gives it a mark. 10 means "may do nearly everything", and 0 means "locked in completely". So here a **low** number is good.
@run systemd-analyze security hi --no-pager | tail -1; systemd-analyze security cron --no-pager | tail -1
systemd-analyze security hi :: go through everything that this service could still do
--no-pager | tail -1 :: print it, and keep only the last line, with the mark
systemd-analyze security cron :: the same for cron, to compare
@see
Both are above 9, and it says `UNSAFE`. Don't be frightened. Most services look like that, because nobody has taken anything away from them yet.

For `cron` it makes sense: it must be able to run any command. But `hi` only says hi. It could be locked in much more. That's the next step.

**Try it yourself:** leave out the `| tail -1`, and you see the whole list.

@step Its own folder, and some locks
Now take some things away from your service. You do that in a drop-in, as in the last lesson, so that the unit file itself stays short.
@run sudo mkdir -p /etc/systemd/system/hi.service.d
sudo mkdir -p /etc/systemd/system/hi.service.d :: the folder for changes to hi
@see
Nothing, so it worked.
@then A limit, and a folder
Most programs need one place where they may **write**, such as for a small database. You don't make that folder by hand. With `StateDirectory=hi`, systemd makes `/var/lib/hi`, and gives it to the right user.
@run
sudo tee /etc/systemd/system/hi.service.d/more.conf <<'X'
[Service]
StateDirectory=hi
MemoryMax=100M
X
---
sudo tee .../more.conf >/dev/null <<'X' :: write the lines up to the X into a file in there
StateDirectory=hi :: make the folder /var/lib/hi, and give it to the service's user
MemoryMax=100M :: no more memory than this
@see
The three lines you wrote.
@then Read it, and restart
You know these two.
@run sudo systemctl daemon-reload && sudo systemctl restart hi
sudo systemctl daemon-reload; sudo systemctl restart hi :: read the files again, and restart it
@see
Nothing.
@then Did you get the folder?
Look at it. Whose is it?
@run sleep 1; ls -ld /var/lib/hi
sleep 1; :: give it a second to start
ls -ld /var/lib/hi :: whose is the new folder?
@see
The folder is there, and it belongs to `hi`.
@then Does it still work?
This is the most important question. **After each lock, check that the program still works.**
@run curl -s localhost:8900
curl -s localhost:8900 :: and does it still work?
@see
`hi from campus`.
@then Two more locks
In module 7 you read that root's power is divided into pieces, the capabilities. `CapabilityBoundingSet=` with nothing behind it means: this service gets **none** of them.
@run
sudo tee /etc/systemd/system/hi.service.d/more.conf <<'X'
[Service]
StateDirectory=hi
MemoryMax=100M
NoNewPrivileges=yes
CapabilityBoundingSet=
X
---
NoNewPrivileges=yes :: it can never get more rights than it has now. So sudo doesn't work in there
CapabilityBoundingSet= :: none of root's special powers
@see
The five lines you wrote.
@then Read it, and restart
The same as before.
@run sudo systemctl daemon-reload && sudo systemctl restart hi
sudo systemctl daemon-reload && sudo systemctl restart hi :: read the files again, and restart it
@see
Nothing.
@then Do they count?
Ask systemd which values it uses.
@run systemctl show hi -p NoNewPrivileges -p MemoryMax
systemctl show hi -p NoNewPrivileges -p MemoryMax :: which values count now?
@see
`NoNewPrivileges=yes`, and `MemoryMax=104857600`. That's 100 megabytes, written in bytes.
@then And does it still work?
You added locks, so you ask again.
@run sleep 1; curl -s localhost:8900
curl -s localhost:8900 :: ask for the page
@see
`hi from campus`. If you add ten locks at once and it breaks, you don't know which one it was.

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
| `Type=exec` | it counts as started as soon as the program runs. Good for most |
| `Type=notify` | the program itself tells systemd when it's ready |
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

> **An honest note.** Your practice server is a container, and some of these locks can't work in there. It accepts `ProtectSystem`, `ProtectHome` and `PrivateTmp`, and then quietly leaves them out. `systemctl show` lists what you asked for, and not what you got. On a real machine they work. So always test a lock by trying to break it.

## Old habits to drop
On the internet you'll find old guides that start a program with an `&` at the end, or in a loop that never ends. Then nobody restarts it properly, there's no log, no limit, and no clean way to stop it. A unit file has 12 lines and does all of that.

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
When something goes wrong, the answer is nearly always in a **log**. That's a file in which programs write down what they do, line by line, with the time. On this system, most of them go to one place: systemd's **journal**. You read it with `journalctl`.

But the journal holds the messages of **all** services, and on a busy server there are thousands each hour. Nobody reads that from the top. The skill is to ask a narrow question.

The first way to make it narrow is: only one service. `-u` stands for *unit*.
@run sudo journalctl -u ssh -n 5 --no-pager
sudo journalctl :: read the system's log. Without sudo you'd only see your own messages
-u ssh :: only from the service ssh
-n 5 :: only the last five lines
--no-pager :: just print them, and don't open them in less
@flags fails
@see
Each line has four parts: the time, the name of the server, the program with its process number in brackets, and then the message.

It's also possible that there are fewer than five, or that it says `No entries`. That only means that this service hasn't said anything yet.

**Try it yourself:** add `-f` in place of `-n 5`. It keeps watching, and shows each new line as it comes, like `tail -f`. You leave it with Ctrl+C.

@step One time span
"The shop was down at three last night." Then you only want the lines from around three. You can tell `journalctl` **from** when **until** when, and it understands quite normal words.

- `"10 minutes ago"`, `"1 hour ago"`, `yesterday`, `today`, `now`
- or an exact time, such as `"2026-12-29 02:55"`

Put it in quotes, because there are spaces in it.
@run sudo journalctl --since "10 minutes ago" --until now --no-pager | tail -5
sudo journalctl :: read the system's log
--since "10 minutes ago" :: from this time on
--until now :: up to this time
--no-pager | tail -5 :: print it, and keep only the last five lines
@see
The last five messages on this server. They're from different programs, because you didn't say which service you want. And the newest are about yourself: your own `sudo` was written down, as you saw in module 7.

You can put the questions together, and that's where it gets powerful: `-u shop --since "02:55" --until "03:05"`. One service, and ten minutes.

@step Only what's serious
Not every line is equally important. Most only say "all is well". So each message has a **priority**, a number from 0 to 7. 0 is the worst. These are the ones you'll use:

- 3 is `err`: an error
- 4 is `warning`: something's odd
- 6 is `info`: all is normal

With `-p warning` you get warnings **and everything worse**. That's often a very short list, and a good start.

And `-b` means "since the last boot". So you leave out everything that happened before the server was started.
@run sudo journalctl -b -p warning --no-pager | tail -5
sudo journalctl :: read the system's log
-b :: only since the last start of the server
-p warning :: warnings, and everything that's worse
| tail -5 :: the last five
@see
A few lines, perhaps about services that failed in your own exercises. Or `No entries`, and that's the best answer there is.

Here's one to remember for later. After a server has crashed and is running again, `journalctl -b -1 -e` shows the messages from the time **before** the restart, and jumps to the end. Those are its last words.
@ask A service failed at about 3 a.m. Which question is best?
* That service, from 2:55 to 3:05
- All logs of today
- All errors since the installation
= One service and a small window. You can always widen it.

@step Write something yourself
Your own scripts can write into the journal too. That's much better than a text file somewhere that nobody finds. The command is `logger`. You give it a name for the sender, and how serious it is.
@run logger -t mybackup -p user.warning "disk almost full"
logger -t mybackup :: write a line into the journal, with this name as the sender
-p user.warning :: as a warning
"disk almost full" :: the message
@see
Nothing. The message is in the journal.
@then Find it
Look for that sender with `-t` (for *tag*, which means label).
@run sudo journalctl -t mybackup -n 1 --no-pager
sudo journalctl -t mybackup -n 1 :: the last line from this sender
@see
One line, with the date, your name for the sender, and the message.
@then With the exact time
The normal date is easy to read. If you compare two servers, you want the full one.
@run sudo journalctl -t mybackup -n 1 -o short-iso --no-pager
-o short-iso :: print it with the exact date and time
@see
The same line. The date now starts with the year, and ends with the time zone.
@then What's really stored
Inside the journal, a message is more than one line of text. It has many **fields**. `-o json` prints them all, in a format for programs, and `jq` picks out three of them. (You'll learn `jq` properly in a later stage.)
@run sudo journalctl -t mybackup -n 1 -o json | jq '{MESSAGE, PRIORITY, _UID}'
-o json | jq '{MESSAGE, PRIORITY, _UID}' :: print it with all its fields, and keep these three
@see
Three fields. `PRIORITY` is `4`, which is a warning. And `_UID` is `1000`. That's you.

You never wrote that number. The system added it by itself, and a program can't fake it. So if a message is strange, you can always find out who really wrote it.

@step Only the messages
Often you want to **count** something: how many times did this error come? Or compare two days. Then the time and the name at the front of each line are in the way, because they're always different.

To have something to count, write three errors into the journal. You could type the command three times. A **loop** does that for you.
@run for i in 1 2 3; do logger -t mybackup -p user.err "cannot write part $i"; done
for i in 1 2 3; do ...; done :: do this three times, with i as 1, then 2, then 3
logger -t mybackup -p user.err "cannot write part $i" :: write an error, with the number in it
@see
Nothing. The three messages went into the journal.
@then Read them back
First look at them the normal way.
@run sudo journalctl -t mybackup -p err --no-pager
sudo journalctl -t mybackup -p err :: only errors from this sender. So the warning from before isn't there
--no-pager :: print it all at once, without opening a viewer
@see
Your three errors. Each line starts with a time, a name and a number. That's the part that's in the way.
@then Only the message
Ask for the text and nothing else.
@run sudo journalctl -t mybackup -p err -o cat --no-pager
-o cat :: only the text of the messages
@see
Only `cannot write part 1`, `2` and `3`. Much easier to work with.
@then Count them
Now you can use everything you know from module 4: `grep`, `sort` and `uniq -c`.
@run sudo journalctl -t mybackup -p err -o cat --no-pager | grep -c '^cannot'
grep -c '^cannot' :: count the lines that start with cannot
@see
`3`. If you've run the step more than once, it's more, because the old ones are still there.

In the lab there's a service with dozens of errors. You'll count them like this. And you'll find the one line that came **before** them, and that's the real reason.

@step Rotate a log
Not everything goes into the journal. Many programs write a text file of their own, in `/var/log`. Such a file only ever grows. If nobody does anything, it fills the disk one day. You saw that in module 9.

The answer is **rotation**. Once a day or a week, the log is put aside under another name, and a new, empty one is started. The old ones are compressed, and after a while the oldest is thrown away. A program called `logrotate` does that. You only write the rules, one small file for each log.

First a log to practise with.
@run echo "line one" | sudo tee /var/log/demo.log
echo "line one" | sudo tee /var/log/demo.log :: a small log, to practise with
@see
`line one`. It's also in the file now.
@then Write the rule
Each rule is a small file in `/etc/logrotate.d`.
@run
sudo tee /etc/logrotate.d/demo <<'X'
/var/log/demo.log {
    weekly
    rotate 4
    compress
    missingok
    create 644 root root
}
X
---
sudo tee /etc/logrotate.d/demo > /dev/null <<'X' :: write the rule, up to the X
/var/log/demo.log { ... } :: this rule is for that log
weekly :: once a week. You could also write daily
rotate 4 :: keep four old ones, and throw away the rest
compress :: pack the old ones with gzip
missingok :: if the log isn't there, that's no error
create 644 root root :: make a new, empty log, with this mode, owner and group
@see
The rule you wrote.
@then Don't wait for a week
Force it to happen now.
@run sudo logrotate -f /etc/logrotate.d/demo
sudo logrotate -f /etc/logrotate.d/demo :: do it now (force)
@see
Nothing, so it worked.
@then What's there now?
Look at all the files that start with this name.
@run ls -l /var/log/demo.log*
ls -l /var/log/demo.log* :: which files are there now?
@see
`demo.log` is new and has the size 0. Next to it is `demo.log.1.gz`, the old one, compressed. Next week it would become number 2, and so on.

@then Read the old one
It's compressed, but you know how to read that.
@run zcat /var/log/demo.log.1.gz
zcat :: unpack it while printing
@see
`line one`.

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

Look for both. `systemctl status` shows the last few lines from the journal. Whether a program also has a file of its own is written in its settings.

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

Text files are handled by **logrotate**, which runs once a day. There's one catch. When a log gets a new name, the program that writes to it doesn't notice. It holds on to the file itself, and not to the name. (Remember the hard links in module 3.) So it goes on writing into the **old** one. That's why many rules also tell the program to open its log again.

With more than a few servers, nobody wants to log in to each of them to read its logs. Then you send all logs to one place, and search there. You'll do that in a later stage.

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
Many jobs on a server must be done again and again, without anybody thinking of them: a backup each night, a report each Monday. The oldest tool for that is **cron**. It's a service that looks at a table once a minute, and runs what's due.

Each user has such a table, the **crontab**. Each line in it is a job, with five fields for the time, and then the command:

minute, hour, day of the month, month, day of the week

A star means "every". So five stars are "every minute of every hour of every day". And `30 3 * * 1` is minute 30, hour 3, any day, any month, and weekday 1, so Monday at 3:30.

First look at your table.
@run crontab -l
crontab -l :: print your table (list)
@flags fails
@see
`no crontab for student`, because you don't have one yet.
@then Add a job
Normally you open your table with `crontab -e`, in an editor. You can also hand it a finished table through a pipe. Here it's a table with one line.
@run echo '* * * * * date >> $HOME/work/cron-demo.txt' | crontab -
echo '* * * * * date >> $HOME/work/cron-demo.txt' :: the new line: every minute, add the date to this file
| crontab - :: take this as my whole table. The - means: read it from the pipe. (What was in it before is replaced)
@see
Nothing, so it worked.
@then Look at the table
Is the line in there?
@run crontab -l
crontab -l :: print your table
@see
Your table, with one line in it.

Now wait for a minute, and then look with `cat ~/work/cron-demo.txt`. There's a date in it, and each minute there's one more. You did nothing. That's the point.

When you've seen enough, open the table with `crontab -e`, and delete the line.

@step Check a time before you use it
It's easy to get a time wrong. Then the backup runs at three in the afternoon, when everybody is working. Or it never runs, and nobody notices.

systemd can also start things at set times. It writes them in another way, which is easier to read: `Mon..Fri 03:30` is Monday to Friday, at half past three. And it has a command that tells you **when that would be**. So you can check it before you use it.
@run systemd-analyze calendar "Mon..Fri 03:30" --iterations=3 | grep -e Normal -e Next -e Iter
systemd-analyze calendar "Mon..Fri 03:30" :: explain this time
--iterations=3 :: and show the next three times it comes
grep -e Normal -e Next -e Iter :: only the lines that matter
@see
`Normalized form` is the same time, written out in full: `Mon..Fri *-*-* 03:30:00`. The three parts with stars are the year, the month and the day. Then come the next three dates.

**Try it yourself:** ask about `"*-*-01 02:00"`. Can you say what it means before you press Enter? (It's the first day of each month, at two in the morning.)
@ask What does the cron time `30 3 * * 1` mean?
* Mondays at 3:30
- The 3rd of January at 1:30
- Each 30 minutes
= Minute 30, hour 3, any day, any month, weekday 1.

@step A timer has two files
In systemd, a job that runs at set times is called a **timer**. It needs two files with the same name:

- `stamp.service` says **what** is done. It's a unit file, as you know it. `Type=oneshot` means that it does its work once and ends, and doesn't keep running.
- `stamp.timer` says **when**. The line for that is `OnCalendar=`.

First the **what**. This job only writes a line into the journal.
@run printf '[Unit]\nDescription=Write a stamp\n[Service]\nType=oneshot\nExecStart=/usr/bin/logger -t stamp it-is-time\n' | sudo tee /etc/systemd/system/stamp.service
printf '...' | sudo tee /etc/systemd/system/stamp.service :: write the first file: what to do
ExecStart=/usr/bin/logger -t stamp it-is-time :: the job: write a line into the journal
Type=oneshot :: do the work once, and end
@see
The lines you wrote.
@then Run the job by hand
This is something that cron can't do. You can try the job at any time, exactly as the timer would run it. So you don't have to wait until three in the morning to find out whether your backup works.
@run sudo systemctl daemon-reload && sudo systemctl start stamp.service
sudo systemctl daemon-reload :: read the new file
sudo systemctl start stamp.service :: do the job once, now
@see
Nothing.
@then Did it write something?
Look in the journal.
@run sudo journalctl -t stamp --no-pager | tail -3
sudo journalctl -t stamp :: what did it write?
tail -3 :: only the last three lines
@see
A line with `it-is-time`. So the job is fine.
@then Now the when
The second file is the timer. So that you don't have to wait, this one runs every 5 seconds. `*:*:0/5` is: any hour, any minute, and the seconds 0, 5, 10 and so on.
@run printf '[Unit]\nDescription=Stamp every 5 seconds\n[Timer]\nOnCalendar=*:*:0/5\nAccuracySec=1s\n[Install]\nWantedBy=timers.target\n' | sudo tee /etc/systemd/system/stamp.timer
printf '...' | sudo tee /etc/systemd/system/stamp.timer :: write the second file: when to do it
OnCalendar=*:*:0/5 :: every 5 seconds
AccuracySec=1s :: be exact. Without this line, systemd may be up to a minute late
WantedBy=timers.target :: if it's enabled, start it together with all the other timers
@see
The lines you wrote.
@then Start the timer
You start the **timer**, and not the service. The timer starts the service.
@run sudo systemctl daemon-reload && sudo systemctl start stamp.timer
sudo systemctl start stamp.timer :: start the timer, and not the service
@see
Nothing. It's ticking now.
@then Wait, and look
This takes about 11 seconds.
@run sleep 11; sudo journalctl -t stamp --no-pager -o short-iso | tail -3
sleep 11 :: wait, so that it runs a few times
-o short-iso :: with the exact time
@flags wait=30
@see
Lines with `it-is-time`, 5 seconds apart. Nobody typed them.
@then Switch it off
Otherwise it goes on forever.
@run sudo systemctl stop stamp.timer
sudo systemctl stop stamp.timer :: switch it off again
@see
Nothing, so it worked.

Two files are more to write than one line in a crontab. But you get a lot for it: a log, limits, its own user, and everything else that a service has.

@step All timers at once
What's planned on this server? When you take over a machine, that's something you want to know on the first day. Maybe there's a backup, and maybe there's a job that restarts something every Sunday, and everybody has forgotten why.

systemd shows you all its timers in one table. You didn't make these. They came with the system.
@run systemctl list-timers --all --no-pager | head -8
systemctl list-timers :: the plan of all timers
--all :: also those that are switched off right now
--no-pager | head -8 :: print it, and only the first lines
@see
Read it from the left:

- `NEXT` and `LEFT`: when it runs next, and how long until then
- `LAST` and `PASSED`: when it ran last, and how long ago that was
- `UNIT`: the timer, and `ACTIVATES`: the service that it starts

You'll recognise one: `logrotate.timer`. That's what rotates the logs each night.

But this table only has the timers. For the jobs in cron you also have to look at `crontab -l` for each user, and into the folder `/etc/cron.d`. In the lab you'll make both: a line for cron, and a backup with a timer.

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

Number 1 is the most common. You test a script by hand, and it works. Then cron runs it, and it says `command not found`. Your own shell has a long `PATH`, and cron has a short one. To test it the way cron would run it, start it with an almost empty environment: `env -i HOME=$HOME PATH=/usr/bin:/bin sh -c '/usr/local/bin/backup'`.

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

`Persistent=true` is a good friend. If the server was switched off at the planned time, the job runs as soon as it's back. cron would just leave it out.

## The job that stopped
A job that fails makes noise. A job that no longer **runs** is silent. The server was replaced, the timer was never enabled, and three months later you need the backup.

The cure is to turn it around: the job reports each **success**, and something else raises an alarm if the report **doesn't come**. In its simplest form, the job writes the time into a file each time it has worked. And another job checks how old that file is.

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
