@module shell :: The shell as a workplace
What the shell does with your line before anything runs, and how to make it yours.
@goals
- Predict what a command will really receive, after quoting and expansion
- Work with variables, the environment and PATH
- Change your shell for good, and read exit codes

@lesson quoting :: Quoting and expansion :: 50
@goals
- Say what single quotes, double quotes and a backslash each do
- List what the shell changes in a line before it runs
- Fix a command that breaks on spaces
@big The shell rewrites your line before it runs it. Quotes decide what it may touch.
@like An assistant who fills in your letter before sending it. Double quotes mean "fill in the names, leave the rest". Single quotes mean "don't touch anything".
@words
expansion :: the shell replacing something in your line by its value
word splitting :: cutting the result into separate words at the spaces
command substitution :: $(command): put the output of a command here
escape :: take away the special meaning of one character, with a backslash

@step Three ways to say it
The same text, with each kind of quoting.
@run echo $HOME has     space; echo "$HOME has     space"; echo '$HOME has     space'
$HOME :: a variable: your home folder
"..." :: double quotes: variables are filled in, spaces are kept
'...' :: single quotes: everything stays as you typed it
@see
First: the variable is filled in, and the spaces shrink to one. Second: filled in, with all the spaces. Third: exactly your text, with `$HOME` as it is.

@step The bug everyone writes
A file name with a space, in a variable, without quotes.
@run mkdir -p ~/work/quoting && cd ~/work/quoting && echo hello > "my notes.txt" && f="my notes.txt" && cat $f; echo ---; cat "$f"
f="my notes.txt" :: put the name in a variable. No spaces around the =
cat $f :: without quotes, cat gets two words
cat "$f" :: with quotes, cat gets one
@flags fails
@see
Two errors: no file `my`, no file `notes.txt`. Then, with quotes, `hello`.
@ask What's the simplest rule that prevents this?
* Always put double quotes around variables
- Never use spaces in file names
- Use sudo
= You can't control what names other people choose. You can control your quotes.

@step Put a command inside a command
`$( )` runs a command and puts its output in your line.
@run echo "Today is $(date +%A), and /etc has $(ls /etc | wc -l) entries."
$(date +%A) :: the output of date: the day of the week. `date +%F` gives a date like 2026-12-29
@see
A full sentence, with the day and a number filled in. `$( )` works inside double quotes, and not inside single quotes.

@step Look over the shell's shoulder
`set -x` makes the shell print each command as it really runs it.
@run set -x; echo ~ "$HOME" *.txt {1..3}; set +x
set -x :: print commands after all replacements
set +x :: stop doing that
@see
A line with `+` in front: `echo /home/student /home/student 'my notes.txt' 1 2 3`. That's what `echo` really got. When a command surprises you, this shows why.

@step A quote inside quotes
Single quotes end at the next single quote. So how do you write `It's`? Leave the quotes for a moment, or use a here document.
@run
echo 'It'\''s 5 o'\''clock'
cat <<'END'
It's $5, isn't it?
END
---
'\'' :: end the quotes, add one real quote (`\'`), and start new quotes
<<'END' :: the lines up to END, with nothing changed in them
@see
`It's 5 o'clock`, then the second line exactly as written. The here document is easier to read.

@watch VIUoHnFwEH4 :: Bash quoting is really not that difficult :: anthonywritescode
Eight clear minutes by an engineer who writes developer tools for a living.
- How do you put a single quote inside single quotes?
@watch MSgoeuMqUmU :: The Missing Semester, lecture 1 (2026): the shell as a language :: MIT :: 58:50-74:43
How the shell reads a line, as part of a tour of its language.
- What's the difference between `$x`, `"$x"` and `'$x'`?

@read
## The order of things
When you press Enter, bash works through your line in this order:

1. **Braces:** `{a,b}` is written out.
2. **Tilde:** `~` becomes your home folder.
3. **Variables, commands, sums:** `$name`, `$(command)`, `$((2+3))`.
4. **Word splitting:** results of step 3 that aren't in quotes are cut at spaces, tabs and line breaks.
5. **File names:** `*.txt` becomes the list of files.
6. **Quotes are taken away,** and the command starts.

The command only sees what's left at the end. Most puzzles in the shell are solved by asking in which step something happened.

The order explains some odd things. `{1..$n}` doesn't work, because braces come before variables. And a variable that holds `*` is turned into file names if you don't quote it.

## Three kinds of quoting
| | Variables, `$( )` | Spaces | `*` |
| --- | --- | --- | --- |
| nothing | filled in | split | turned into names |
| `"double"` | filled in | kept | stays a star |
| `'single'` | not touched | kept | stays a star |
| `\x` | takes the meaning away from one character | | |

Inside single quotes nothing is special, not even a backslash. So you can't put a single quote in there. Close, add an escaped quote, and open again: `'it'\''s'`. Or use double quotes: `"it's"`.

## The rule
**Put double quotes around every variable and every `$( )`,** unless you know why not. `"$file"`, `"$1"`, `"$(pwd)"`.

Without quotes your script works on your files, and fails on someone else's. In 2015 a bug in the Steam client for Linux removed all of some users' files, because a script ran `rm -rf "$STEAMROOT/"*` while the variable was empty. Quotes alone wouldn't have saved that one, but the lesson is the same: think about what your line looks like after the shell has filled it in. `"${STEAMROOT:?}"` stops with an error if the variable is empty.

## When you want splitting
Sometimes you do want several words, for example a list of options. Don't put them in one string. Use an array:

```
opts=(-l -h --sort=size)
ls "${opts[@]}" /var/log
```

`"${opts[@]}"` gives each item as its own word, spaces and all.

## Sums
`$(( ))` calculates with whole numbers: `echo $((7 * 6))`. For decimals use `awk` or `bc`: `echo "scale=2; 7/3" | bc`.

@lab
@setup
mk $W/quoting
[ -e $W/quoting/.ready ] || { cd $W/quoting; echo one > "report final (2).txt"; echo two > "-draft"; echo 'cost: $5 & up' > /dev/null; touch .ready; own $W/quoting; }
@task Awkward names
In `~/work/quoting` there's a file `report final (2).txt` and a file called `-draft`. Rename the first to `report.txt`, and the second to `draft.txt`.
@hint Quotes solve the first one.
@hint A name that starts with a dash looks like an option. Put -- in front of it, as in module 1, or write ./-draft.
@check is $W/quoting/report.txt one; is $W/quoting/draft.txt two; [ ! -e "$W/quoting/-draft" ] || no "-draft is still there."
@solve cd ~/work/quoting; mv "report final (2).txt" report.txt; mv ./-draft draft.txt
@task Exactly this text
Write this one line, exactly, into `~/work/quoting/price.txt`: `It's $5 & "up" *`
@hint The $ must not be filled in, and there's a single quote in it.
@hint cat > ~/work/quoting/price.txt <<'END', then the line, then a line with only END. Or: 'It'\''s $5 & "up" *'
@check f $W/quoting/price.txt; [ "$(cat $W/quoting/price.txt)" = "It's \$5 & \"up\" *" ] || no "The line isn't exactly the same yet."
@solve echo 'It'\''s $5 & "up" *' > ~/work/quoting/price.txt

@quiz
@q What does `echo '$HOME'` print?
* $HOME
- /home/student
- Nothing
- '$HOME'
= Single quotes stop every kind of replacement.

@q `f="a b.txt"; rm $f`. What does rm try to remove?
* Two files, a and b.txt
- One file, a b.txt
- Nothing
- A file called $f
= Without quotes the value is split at the space. Write rm "$f".

@q Type what you write to put the output of the command hostname into a line.
~ "?\$\(hostname\)"?
~ `hostname`
! $(hostname)
= Backticks do the same, but $( ) is easier to read and can be nested.

@q Why does `for i in {1..$n}` not count to n?
* Braces are written out before variables are filled in
- n must be a capital
- for can't count
- You need sudo
= Use for ((i=1; i<=n; i++)), or seq "$n".

@q What does `"${DIR:?}"` protect you from?
* An empty or missing variable: the shell stops with an error
- Spaces in the name
- Wrong permissions
- Typing the wrong folder
= So rm -r "${DIR:?}/old" can never become rm -r /old.

@remember
- Single quotes: nothing is touched. Double quotes: variables only.
- Always write `"$variable"` with double quotes.
- `set -x` shows what a command really receives.

@lesson env :: Variables, the environment and PATH :: 45
@goals
- Tell shell variables from environment variables
- Explain how the shell finds a command
- Pass settings to a program through its environment
@big A variable lives in your shell. Export it, and every program you start gets a copy.
@like A family recipe. What you keep in your head stays with you. What you write down gets passed on to your children, but if they change their copy, yours stays the same.
@words
variable :: a name with a value
environment :: the list of names and values that each process carries
export :: mark a variable, so that programs you start get it
PATH :: the list of folders where the shell looks for commands

@step Yours alone, or passed on
Set two variables, export one, and start a second shell to see what it got.
@run mine=tea; export shared=coffee; bash -c 'echo "mine is: [$mine], shared is: [$shared]"'
mine=tea :: a shell variable. No spaces around =
export shared=coffee :: an environment variable
bash -c '...' :: start another shell that runs this line
@see
`mine is: [], shared is: [coffee]`. Only the exported one was passed on.

@step For one command only
Put the setting in front of a command, and it only counts for that one.
@run TZ=Asia/Tokyo date; date
TZ=Asia/Tokyo :: the time zone, only for this command
@see
The time in Tokyo, then the time here. Your shell itself didn't change.

@step How a command is found
`PATH` is a list of folders with colons between them. The shell looks in each, from left to right, and takes the first match.
@run echo "$PATH" | tr ':' '\n'; type -a ls
tr ':' '\n' :: put each folder on its own line
type -a :: show every place where this command is found
@see
The list of folders, then all the versions of `ls`. The first one wins.
@ask You put a program called `deploy` in ~/tools. Typing `deploy` says "command not found". Why?
* ~/tools isn't in PATH
- The program is broken
- Programs only run in /usr/bin
= Add the folder to PATH, or type the full path.

@step Add a folder
Put your own folder in front of the list. This only counts for this shell. The next lesson makes it stay.
@run mkdir -p ~/bin && printf '#!/bin/bash\necho "my own command"\n' > ~/bin/hey && chmod +x ~/bin/hey && PATH="$HOME/bin:$PATH" && hey
printf ... > ~/bin/hey :: write two lines into a file: a small program, a **script**
#!/bin/bash :: always the first line of such a script. It says that bash should run it
chmod +x :: allow it to be run as a program
PATH="$HOME/bin:$PATH" :: my folder first, then everything that was there
@see
`my own command`. You made a command.

@step Look at another program's settings
The kernel shows the environment of each running program in `/proc/PID/environ`. The items are separated by null bytes, so turn those into new lines.
@run LEVEL=debug sleep 30 & sleep 1; pgrep sleep; tr '\0' '\n' < /proc/$!/environ | grep LEVEL; kill $!
pgrep NAME :: the numbers of all running programs with this name
/proc/$!/environ :: the environment of the program you just started
tr '\0' '\n' :: turn each null byte into a new line
@see
One or more numbers, then `LEVEL=debug`. If the program belongs to root, start with `sudo cat /proc/PID/environ`, and pipe that into `tr`.

@watch hk0RwVC6uts :: What is $PATH? :: Learn Linux TV :: 2:53-21:40
Shows a world without PATH first, so you see what problem it solves.
- Why isn't your home folder in PATH by itself?
@watch ccBGsPedE9Q :: The Missing Semester, lecture 2: environment variables :: MIT :: 16:19-21:08
How programs get their settings from the environment.
- Can a program change the environment of the shell that started it?
@watch uQE_4Q-HZZw :: Variables in bash :: Learn Linux TV :: 0:52-16:44 :: extra
Variables from the beginning, with small scripts.
- When do you write the $ and when not?

@read
## Two kinds of variable
A **shell variable** exists only in your shell. An **environment variable** is part of the environment, a list of `NAME=value` texts that the kernel gives to a program when it starts.

`export NAME` moves a variable from the first kind to the second. `env` shows the environment. `declare -p NAME` shows whether something is exported.

The environment is **copied**, from parent to child, at the start. So:

- A program can never change a variable in the shell that started it. That's why `cd` must be built into the shell.
- If you change a variable, programs that are already running don't notice. They must be restarted.

## Names you'll meet
| Name | Holds |
| --- | --- |
| `HOME`, `USER`, `PWD` | home folder, user name, current folder |
| `PATH` | where commands are looked for |
| `LANG`, `LC_ALL` | language, and the order for sorting |
| `TZ` | time zone |
| `EDITOR` | which editor other programs should open |
| `PS1` | the look of your prompt (a shell variable) |

## Settings from outside
Modern programs often read their settings from the environment: the address of a database, a port, a level of logging. The same program can then run on a laptop, in a test and in production, without a changed file. Docker and Kubernetes are built around this idea. You'll use it every week.

Mind secrets, though. A password in the environment is visible in `/proc/PID/environ` to the same user and to root. It's passed on to every child process, and often lands in error reports. A file with tight permissions is usually better, and later you'll use tools made for secrets.

## How a command is found
For the word `deploy`, bash tries in this order:

1. an alias
2. a word of the shell language, such as `if`
3. a function
4. a builtin, such as `cd`
5. a program in one of the folders in PATH, from left to right

If the word has a `/` in it, bash goes straight to that file.

`type deploy` tells you which of these it is. Bash remembers where it found a program. If you move one and get a strange "No such file" error, `hash -r` makes it forget.

> Never add `.` or an empty item (`::`) to PATH. It would make bash run programs from whatever folder you happen to be in.

## Handy forms
| Write | Get |
| --- | --- |
| `${name:-default}` | the value, or `default` if it's empty |
| `${name:?message}` | the value, or stop with an error |
| `${#name}` | the length |
| `${file%.txt}` | the value without `.txt` at the end |
| `${path##*/}` | only the part after the last `/` |
| `${name//a/b}` | every a replaced by b |

These save you a `sed` or `basename` each time, and make scripts much quicker.

@lab
@setup
mk $W/env
cat > /usr/local/bin/greeter <<'X'
#!/bin/bash
[ -n "$GREET_NAME" ] || { echo "greeter: GREET_NAME is not set" >&2; exit 3; }
echo "Hello, $GREET_NAME, from port ${GREET_PORT:-80}"
X
chmod 755 /usr/local/bin/greeter
pgrep -f envkeeper >/dev/null || { cp /bin/sleep /usr/local/bin/envkeeper; env -i PATH=/usr/bin DB_HOST=10.0.7.31 MODE=night setsid /usr/local/bin/envkeeper 1000000 >/dev/null 2>&1 </dev/null & sleep 0.3; }
@task Settings from outside
The program `greeter` reads `GREET_NAME` and `GREET_PORT` from its environment. Run it with the name `Ada` and the port `8080`, and save its output in `~/work/env/greet.txt`.
@hint You can put both settings in front of the command, with a space between them, as you did with TZ.
@check is $W/env/greet.txt "Hello, Ada, from port 8080"
@solve GREET_NAME=Ada GREET_PORT=8080 greeter > ~/work/env/greet.txt
@task Read a running program's settings
A program called `envkeeper` is running as root. Which database does it use? Find `DB_HOST` in its environment, and save the address in `~/work/env/db.txt`.
@hint You did this in Start with sleep. First get the number with pgrep envkeeper.
@hint sudo cat /proc/$(pgrep envkeeper)/environ | tr '\0' '\n'
@check is $W/env/db.txt 10.0.7.31
@solve sudo cat /proc/$(pgrep envkeeper)/environ | tr '\0' '\n' | sed -n 's/^DB_HOST=//p' > ~/work/env/db.txt

@quiz
@q You set `LEVEL=debug` and start a program, but it doesn't see it. What did you forget?
* export
- sudo
- quotes
- to restart the computer
= Without export, the variable stays in your shell.

@q You change an environment variable. What about a server program that has been running since yesterday?
* It keeps the old value until it's restarted
- It sees the new one at once
- It crashes
- It asks you
= The environment is copied once, when the program starts.

@q PATH is /home/ada/bin:/usr/bin. Both hold a program called python. Which one runs?
* The one in /home/ada/bin
- The one in /usr/bin
- The newer one
- Both
= The first match from left to right wins.

@q Type the command that adds /opt/tools to the end of PATH for this shell and its programs.
~ (export )?PATH="?(\$PATH|\$\{PATH\}):/opt/tools/?"?
! export PATH="$PATH:/opt/tools"
= PATH is exported already, so the word export is optional here.

@q file=/srv/app/data.csv. What does `${file##*/}` give?
* data.csv
- /srv/app
- csv
- /srv/app/data
= ## removes the longest match from the front, up to the last slash.

@remember
- `export` passes a variable on to programs. They get a copy.
- `NAME=value command` sets it for one command.
- PATH is searched from left to right. `type -a` shows what's found.

@lesson startup :: Making the shell your own :: 40
@goals
- Say which files bash reads, and when
- Add aliases, functions and settings that stay
- Repair a shell with a broken startup file
@big When bash starts, it reads a file of commands. Anything you put there is ready every time.
@like Setting up your desk once, so that everything's in its place each morning.
@words
.bashrc :: the file each new interactive bash reads
login shell :: the first shell after you sign in
alias :: a short word that stands for a longer command
function :: a small program inside the shell, with its own name
dotfiles :: your settings files, whose names start with a dot

@step An alias for now
Make a short word for a long command. It lasts until you close this shell.
@run
alias ll='ls -lah --group-directories-first'
alias
ll ~
---
alias name='command' :: from the next line on, this word stands for that command
alias :: with nothing behind it: list all your aliases
--group-directories-first :: folders first, then files
@see
The list of aliases, and your home folder in the new layout.

@step Make it stay
Add it to `.bashrc`, and read the file again.
@run grep -q "alias ll=" ~/.bashrc || echo "alias ll='ls -lah --group-directories-first'" >> ~/.bashrc; source ~/.bashrc; tail -3 ~/.bashrc
grep -q ... || :: only add the line if it isn't there yet
source :: run the commands of a file in **this** shell
@see
The end of the file, with your alias.
@ask Why `source ~/.bashrc` and not `bash ~/.bashrc`?
* bash would start a new shell, set everything there, and then end
- bash can't read that file
- source is faster
= A child can't change its parent. source runs the lines right here.

@step When a word isn't enough
An alias only replaces a word. A function can use what you give it.
@run mkcd() { mkdir -p "$1" && cd "$1"; }; mkcd ~/work/startup/new && pwd
mkcd() { ... } :: a function called mkcd
"$1" :: the first word you give it
@see
`/home/student/work/startup/new`. It made the folder and went inside.

@step A clean shell
When something odd happens, start a shell without any of your settings. If the problem is gone, it was in your own file.
@run bash --norc -c 'echo "a shell without .bashrc"; type ll'
--norc :: don't read .bashrc
@flags fails
@see
The sentence, then `ll: not found`. That shell knows nothing about your changes.

@step Keep a function
A function goes into `.bashrc` just like an alias. Then start a new shell to test it.
@run grep -q "^hi()" ~/.bashrc || echo 'hi() { echo "hi $1"; }' >> ~/.bashrc; bash -ic 'hi Ada'
echo '...' >> ~/.bashrc :: add the function. Single quotes, so that $1 stays as it is
bash -ic '...' :: a new interactive shell, which reads .bashrc, runs this
@see
`hi Ada`

@step A setting for every login
`.profile` is read when you log in. That's the place for environment variables.
@run grep -q WORKPLACE ~/.profile || echo 'export WORKPLACE=campus' >> ~/.profile; bash -lc 'echo $WORKPLACE'
export NAME=value :: set it, and pass it on to all programs you start
bash -lc '...' :: a new login shell, which reads .profile, runs this
@see
`campus`

@watch ccBGsPedE9Q :: The Missing Semester, lecture 2: customising the shell :: MIT :: 41:24-60:28
Aliases, startup files, and how to keep your settings in one place.
- Where would you keep your dotfiles, so that a new computer has them in a minute?
@watch e8BO_dYxk5c :: The Missing Semester (2020): dotfiles :: MIT :: 30:01-41:48
Shows the reason behind links from your home folder to one folder of settings.
- Why are symlinks useful here?

@read
## Which file is read?
| How bash starts | It reads |
| --- | --- |
| login: over SSH, or at the console | `/etc/profile`, then the first of `~/.bash_profile`, `~/.bash_login`, `~/.profile` |
| interactive, not login: a new terminal window | `/etc/bash.bashrc`, then `~/.bashrc` |
| a script | none of them |

On Debian and Ubuntu, `~/.profile` reads `~/.bashrc` as well. So in practice: put everything in `.bashrc`, and environment variables in `.profile`.

The last line of the table is the important one. **Scripts and scheduled jobs don't read your settings.** Your aliases, and your longer PATH, don't exist there. "It works when I type it" often ends here.

## Alias, function or script?
- **Alias:** a shorter word for one command. `alias gs='git status'`.
- **Function:** needs its arguments in the middle, or must change this shell, as `cd` does.
- **Script in `~/bin`:** anything longer, or anything other programs should use too.

An alias with the name of a real command, such as `alias rm='rm -i'`, is a mixed blessing. You get used to being asked, and one day you're on a server without the alias. `\rm` or `command rm` skips an alias.

## Settings worth having
```
HISTSIZE=50000            # remember more commands
HISTCONTROL=ignoreboth    # leave out repeats, and lines that start with a space
shopt -s histappend       # add to the history file, don't replace it
export EDITOR=vim
```

The history is a file, `~/.bash_history`. If you type a password in a command, it's saved there. Put a space in front of the command, or better, let the program ask for the password.

## Dotfiles in Git
Engineers keep their settings in a Git repository, with links from the home folder. A new machine is ready in a minute, every change has a history, and you can read other people's for ideas. Search GitHub for *dotfiles*.

Two warnings. Never put secrets in there. And don't copy 500 lines from a stranger. Add one line at a time, when you know what it does.

## When you've locked yourself out
A mistake in `.bashrc` can close every new shell at once. Ways back in:

- `ssh host -t bash --norc`
- edit the file from a shell that's still open. That's why you keep the old one open while you test a new one.

## Add a folder to PATH only once
If you write `PATH="$HOME/tools:$PATH"` into `.bashrc`, each `source ~/.bashrc` adds the folder again. These lines only add it if it's not there yet. Use them **in place of** the simple line, not as well:

```
case ":$PATH:" in
  *":$HOME/tools:"*) ;;
  *) PATH="$HOME/tools:$PATH" ;;
esac
```

`case` compares a text with patterns, from top to bottom. The first pattern says "the folder is in there somewhere, with colons around it", and then nothing is done. The second pattern, `*`, fits everything else, and then the folder is added. `;;` ends each choice, and `esac` ends the whole thing. (It's `case`, backwards.)

@lab
@setup mk $W/startup
@task A command that stays
Make a function `count` that prints the number of entries in the folder you give it (hidden ones not included), for example `count /srv/class/reports` prints `3`. It must work in every **new** shell.
@hint A function in ~/.bashrc: count() { ... "$1" ... ; }
@hint count() { ls "$1" | wc -l; }
@check
[ "$(st 'bash -ic "count /srv/class/reports" 2>/dev/null' | tail -1)" = 3 ] || no "In a new shell, count /srv/class/reports doesn't print 3."
[ "$(st 'bash -ic "count /srv/class/photos" 2>/dev/null' | tail -1)" = "$(ls /srv/class/photos | wc -l)" ] || no "It works for reports, but not for /srv/class/photos."
@solve echo 'count() { ls "$1" | wc -l; }' >> ~/.bashrc
@task Settings for every login
Set the environment variable `EDITOR` to `vim` and `CAMPUS` to `linux1` for every login shell, in `~/.profile`.
@hint Two lines, each with export, added to the end of ~/.profile with >>.
@check
[ "$(st 'env -i HOME=$HOME PATH=$PATH bash -lc "env" 2>/dev/null' | grep -xc -e EDITOR=vim -e CAMPUS=linux1)" = 2 ] || no "A new login shell doesn't pass on both variables yet."
@solve printf 'export EDITOR=vim\nexport CAMPUS=linux1\n' >> ~/.profile

@quiz
@q Your alias works in the terminal, but not in a script. Why?
* Scripts don't read .bashrc, and bash doesn't expand aliases in them
- Scripts need sudo for aliases
- The alias is too long
- It's a bug
= Write the full command in scripts, or use a function defined in the script itself.

@q You added a line to ~/.bashrc. Type a command that makes it count in the shell you have open.
~ (source|\.) (~|\$HOME|/home/\w+)/\.bashrc
~ exec bash
! source ~/.bashrc
= A dot does the same as the word source.

@q You type `mysql -u root -pSecret99`. What's the problem?
* The password is now in ~/.bash_history, and others can see it in ps
- The command is too short
- -p must come first
- There's none
= Leave out the password after -p, and mysql asks for it.

@q Which of these must be a function, and can't be a script?
* Something that changes the folder you're in
- Something that counts files
- Something that prints the date
- Something that copies files
= A script runs in a child process. A child can't change the folder of its parent.

@q Every new terminal closes at once since you edited .bashrc. What now?
* Start bash --norc, or use a shell that's still open, and fix the file
- Reinstall Linux
- Delete your home folder
- Wait for a restart
= --norc skips the broken file.

@remember
- `.bashrc` for new terminals, `.profile` for logins, nothing for scripts.
- `source` runs a file in this shell.
- Test in a second shell, and keep the first one open.

@lesson exitcodes :: Exit codes and joining commands :: 40
@goals
- Read and set exit codes
- Join commands with `&&`, `||` and `;`
- Know the special codes 126, 127, 137 and 143
@big Every program ends with a number. 0 means it went well. Anything else is a kind of failure, and other programs act on it.
@like A traffic light at the end of each program. Green, and the next one goes. Red, and it doesn't.
@words
exit code :: the number from 0 to 255 that a program leaves behind
&& :: go on only if the last command succeeded
|| :: go on only if it failed
$? :: the exit code of the last command

@step Look at the number
`$?` holds the code of the last command. Read it at once, because the next command replaces it.
@run ls /etc/hostname; echo "code: $?"; ls /nope; echo "code: $?"
$? :: how the last command ended
@see
`code: 0`, then `code: 2`. ls uses 2 for "couldn't open what you asked for".

@step Zero is true
Two small commands do nothing but succeed and fail.
@run true; echo $?; false; echo $?; test -f /etc/hostname; echo $?
true :: always ends with 0
false :: always ends with 1
test -f :: is this a normal file? The answer is only the exit code
@see
0, 1, 0. In the shell, 0 means yes. There's one way to succeed and many ways to fail, so failures need the numbers.

@step Go on only if it worked
This is the safest habit in the shell.
@run mkdir -p ~/work/codes && cd ~/work/codes && echo "in the right place"; cd /nope && echo "never printed"
A && B :: B only runs if A succeeded
@flags fails
@see
The sentence once. The second `cd` failed, so its `echo` never ran. Imagine `rm -r *` in place of that `echo`.
@ask What's dangerous about `cd /old-data; rm -r *`?
* If cd fails, rm runs in the folder you're in now
- Nothing
- rm needs sudo
= With && in place of ; the rm wouldn't run.

@step Or else
`||` runs the second part only when the first fails.
@run cd ~/work/codes && grep -q error /srv/class/text/poem.txt || echo "no errors in the poem"
A || B :: B only runs if A failed
@see
`no errors in the poem`. grep found nothing, which counts as a failure, so the second part ran.

@step If this, then that
`if` runs a command and looks at its exit code. `[ ... ]` is another way to write `test`.
@run if [ -s /etc/hostname ]; then echo "there's something in it"; else echo "missing or empty"; fi
[ -s FILE ] :: is there such a file, with something in it? Keep the spaces inside the brackets
then ... else ... fi :: what to do for yes, what to do for no, and the end (if, backwards)
@see
`there's something in it`. Other questions: `-f` is it a normal file, `-d` is it a folder, `-n "$x"` is this text not empty.

@step Put it in a script
A script is a file with commands. This one takes the name of a folder, and ends with a code that others can use.
@run
cat > ~/work/codes/isfolder.sh <<'X'
#!/bin/bash
if [ -d "$1" ]; then echo "yes"; else echo "no folder: $1" >&2; exit 1; fi
X
chmod +x ~/work/codes/isfolder.sh
~/work/codes/isfolder.sh /etc; echo "code: $?"; ~/work/codes/isfolder.sh /nope; echo "code: $?"
---
"$1" :: the first word you write after the script's name
>&2 :: send this message to stream 2, the one for errors
exit 1 :: end the script here, with the code 1
chmod +x :: allow it to be run as a program
@flags fails
@see
`yes` and `code: 0`, then the message and `code: 1`. If a script reaches its end without `exit`, its code is that of its last command.

@step Choose by the name
`case` compares a word with patterns, and runs the first one that fits.
@run f="photo.jpg"; case "$f" in *.jpg|*.png) echo "a picture";; *.txt) echo "a text";; *) echo "something else";; esac
*.jpg|*.png) :: if it fits one of these patterns
;; :: the end of this choice
*) :: everything else. It comes last
esac :: the end of case
@see
`a picture`. Press the Up arrow, change the name to `notes.txt`, and run it again.

@watch 6N4RNPRx0xs :: Exit codes :: Learn Linux TV :: 0:54-20:55
What the numbers mean, and how a script decides with them.
- What's the exit code of a script, if you don't set one?
@watch ccBGsPedE9Q :: The Missing Semester, lecture 2: return codes :: MIT :: 21:08-26:04
Short and precise, with `&&` and `||`.
- Why is 0 success, and not 1?

@read
## A promise between programs
Text on the screen is for people. The exit code is for programs. CI systems, Kubernetes, systemd and cron never read your friendly message. They look at the number.

So a script that prints *Backup failed!* and ends with 0 tells the machine that everything is fine. This is a real and common cause of silent failures.

## The numbers
| Code | Usually means |
| --- | --- |
| 0 | success |
| 1 | a general failure, or "no" |
| 2 | used wrongly, such as an unknown option |
| 126 | found, but not allowed to run |
| 127 | command not found |
| 128 + n | stopped by signal n |
| 130 | 128 + 2: Ctrl+C |
| 137 | 128 + 9: killed by force, often for lack of memory |
| 143 | 128 + 15: asked to stop, and it did |

Learn 127, 137 and 143. In containers you'll see them every week. 137 makes you check memory. 143 is usually a normal stop.

Each program may use its own numbers between 1 and 125. grep uses 1 for "nothing found" and 2 for a real error. The section EXIT STATUS in the man page tells you.

## Joining
| Write | Means |
| --- | --- |
| `A ; B` | A, then B, whatever happens |
| `A && B` | B only if A succeeded |
| `A \|\| B` | B only if A failed |
| `A &` | start A in the background |
| `! A` | turn the answer around |
| `{ A; B; }` | a group, in this shell |
| `( A; B )` | a group, in a child shell: `cd` in there doesn't affect you |

`A && B || C` looks like if-then-else, but it isn't quite. If A succeeds and **B** fails, C runs too. For anything important, write a real `if`.

## In a script
`exit 3` ends a script with code 3. Without it, the script ends with the code of its **last command**. So a script whose last line is `echo done` always reports success.

`set -e` makes a script stop at the first failure. You'll learn its limits in module 11.

## Words given to a script
| Write | It is |
| --- | --- |
| `$1`, `$2` | the first word, the second word |
| `$#` | how many words there are |
| `"$*"` | all of them, joined into one text |
| `"${2:-5}"` | the second word, or `5` if there's none |

Use them in a test like this. `-gt` means greater than, and `-eq` equal:

```
[ $# -gt 0 ] || { echo "usage: say WORDS" >&2; exit 1; }
echo "you said: $*"
```

The first line reads: there's more than 0 words, **or else** print how it's used, and end with 1. The braces keep the two commands together. Always put a space after `{` and a `;` before `}`.

@lab
@setup
mk $W/codes
cat > /usr/local/bin/healthcheck <<'X'
#!/bin/bash
echo "all systems normal"; exit 42
X
cat > /usr/local/bin/coin <<'X'
#!/bin/bash
[ "$1" = heads ]
X
chmod 755 /usr/local/bin/healthcheck /usr/local/bin/coin
@task It says normal, but is it?
Run `healthcheck`, and save its **exit code** in `~/work/codes/health.txt`.
@hint echo $? > file, right after it.
@check is $W/codes/health.txt 42
@solve healthcheck >/dev/null; echo $? > ~/work/codes/health.txt
@task A script that tells the truth
Write a script `~/work/codes/check.sh` that takes a file name. If the file exists **and** isn't empty, it prints `ok` and ends with 0. If not, it prints `missing or empty` to the **error** stream and ends with 1. Make it executable.
@hint It's the script from Start, with [ -s "$1" ] in place of [ -d "$1" ].
@hint #!/bin/bash, then: if [ -s "$1" ]; then echo ok; else echo "missing or empty" >&2; exit 1; fi
@check
f $W/codes/check.sh; [ -x $W/codes/check.sh ] || no "It isn't executable. chmod +x"
o="$(st '~/work/codes/check.sh /etc/hostname 2>/dev/null')"; c=$?; [ "$o/$c" = "ok/0" ] || no "For a good file I expect ok and code 0. I got: $o, code $c"
o="$(st '~/work/codes/check.sh /nope 2>/dev/null')"; c=$?; [ "$c" = 1 ] || no "For a missing file the code should be 1. I got $c"
[ -z "$o" ] || no "The message about a missing file should go to the error stream."
touch "/tmp/e m"; st '~/work/codes/check.sh "/tmp/e m" >/dev/null 2>&1'; [ $? = 1 ] || no "An empty file with a space in its name should give code 1."
@solve
cat > ~/work/codes/check.sh <<'X'
#!/bin/bash
if [ -s "$1" ]; then echo ok; else echo "missing or empty" >&2; exit 1; fi
X
chmod +x ~/work/codes/check.sh

@quiz
@q A container stopped with exit code 137. What do you check first?
* Whether it ran out of memory
- Whether the command exists
- The network
- The disk
= 137 is 128 + 9: it was killed by force, most often for using too much memory.

@q A nightly script ends with `echo "finished"`. Its backup command failed. What does cron see?
* Code 0, because the last command worked
- The code of the backup
- 127
- Nothing at all
= Check each important step, or use set -e.

@q You run a command and get code 127. What does it mean?
* The command wasn't found
- No permission
- It was killed
- It succeeded with warnings
= Check the spelling and the PATH. 126 would be "found, but not allowed to run".

@q Type a line that runs `make`, and only if it succeeds, `make install`.
~ make ?&& ?(sudo )?make install
! make && make install
= With ; in place of && it would install a broken build.

@q Why does `ls /nope; echo hi; echo $?` print 0 at the end?
* $? is the code of the last command, and that was echo
- ls succeeded
- /nope exists
- echo hides errors
= Read $? right after the command, or save it: code=$?

@remember
- 0 is success. `&&` goes on after success, `||` after failure.
- 127 not found, 137 killed (memory), 143 asked to stop.
- A script reports its last command, unless you say `exit`.

@solo A small command of your own
Make a command `newest` that prints the **name** (without folder) of the most recently changed normal file in the folder you give it. Folders and hidden files don't count. It must be a script in `~/bin`, work from any folder in a new terminal by typing only `newest FOLDER`, handle spaces in names, and end with code 1 if there's no file.
@setup
mk $W/solo; rm -rf $W/solo/n $U/bin/newest; mk $W/solo/n "$W/solo/n/a folder" $W/solo/empty; cd $W/solo/n
touch -d '3 days ago' old.txt; touch -d '1 hour ago' "the newest one.txt"; touch .hidden "a folder"; own $W/solo
@check
o="$(st 'cd / && bash -ic "newest ~/work/solo/n" 2>/dev/null')" || no "newest fails in a new terminal. Is ~/bin in PATH there? Is it executable?"
[ "$(tail -1 <<<"$o")" = "the newest one.txt" ] || no "I expected: the newest one.txt. I got: $(tail -1 <<<"$o")"
st 'bash -ic "newest ~/work/solo/empty" >/dev/null 2>&1' && no "For an empty folder, the exit code should be 1."; true
@solve
mkdir -p ~/bin; cat > ~/bin/newest <<'X'
#!/bin/bash
r=$(find "$1" -maxdepth 1 -type f ! -name '.*' -printf '%T@ %f\n' | sort -rn | head -1 | cut -d' ' -f2-)
[ -n "$r" ] || exit 1
echo "$r"
X
chmod +x ~/bin/newest; grep -q 'HOME/bin' ~/.bashrc || echo 'export PATH="$HOME/bin:$PATH"' >> ~/.bashrc

@exam
@q name="Ada L"; what does `printf '[%s]\n' $name` print?
* [Ada] and [L] on two lines
- [Ada L]
- [$name]
- An error
= Without quotes the value is split into two words, and printf repeats its format for each.

@q A program started from cron can't find `kubectl`, which works in your terminal. What's the most likely reason?
* cron uses a short PATH and doesn't read your .bashrc
- cron can't use the network
- kubectl needs a window
- The clock is wrong
= Give the full path, or set PATH in the crontab.

@q What does `test -f a && cp a b || echo "no a"` print if a exists, but b can't be written?
* cp's error, and also: no a
- Only cp's error
- Only: no a
- Nothing
= || runs when anything before it fails. That's why it isn't a true if-else.

@q Which command shows whether `ls` is an alias, a builtin or a program?
~ type( -a)? ls
~ command -[vV] ls
! type ls
= which only looks for programs in PATH.

@q You run `( cd /tmp && touch x )` in /home/ada. Where are you afterwards?
* /home/ada
- /tmp
- /
- It depends on touch
= The brackets start a child shell. Its cd doesn't affect you.
