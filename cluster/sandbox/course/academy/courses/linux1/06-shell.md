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
variable :: a value that the shell keeps under a name. $NAME puts the value into your line

@step Three ways to say it
You type a line and press Enter. You might think that the command gets exactly what you typed. It doesn't. First **the shell** goes through your line and replaces some things. You've seen it: `*.txt` becomes a list of files, and `~` becomes your home folder. Only then does it start the command.

Here's another thing it replaces. The shell can store a value under a name, and that's called a **variable**. A `$` in front of the name means "put the value here". One that's always there is `HOME`, which holds the path of your home folder.

@run echo $HOME
echo :: print
$HOME :: the value of the variable HOME: the path of your home folder
@see
`/home/student`. The shell filled it in. `echo` never saw the `$HOME`.
@then Without quotes
Now put some words with a lot of space between them behind it.
@run echo $HOME has     space
no quotes :: the shell fills in variables, and only uses spaces to tell words apart
@see
`/home/student has space`. The value is there, but the five spaces have become one. Why? Without quotes, `echo` got three separate words, and it prints them with one space between them.
@then In double quotes
With **quotes** you decide what the shell may touch. First double quotes around the same text.
@run echo "$HOME has     space"
"..." :: double quotes: variables are filled in, and everything else stays
@see
`/home/student has     space`. The value is there, and so are the spaces.
@then In single quotes
And now single quotes. What do you expect?
@run echo '$HOME has     space'
'...' :: single quotes: nothing is touched at all
@see
`$HOME has     space`. Exactly what you typed.

In short: **double quotes fill in, single quotes don't.**

@step The bug everyone writes
Now you'll make the most common mistake in all of shell scripting, on purpose. First a folder.
@run mkdir -p ~/work/quoting && cd ~/work/quoting
mkdir -p ~/work/quoting && cd ~/work/quoting :: make a folder for this lesson, and go there
@see
Your prompt ends in `~/work/quoting$`.
@then A name with a space
This file has a space in its name. That's what will cause the trouble.
@run echo hello > "my notes.txt"
echo hello > "my notes.txt" :: make a file with a space in its name
@see
Nothing. The file is made.
@then A variable of your own
You make a variable of your own by writing its name, an equals sign, and the value: `f="my notes.txt"`. There must be **no spaces** around the `=`. When you make it, you write no `$`. When you use it, you do.

@run f="my notes.txt"
f="my notes.txt" :: store that name in a variable called f
@see
Nothing. The shell remembers it.
@then Use it without quotes
Show the file, with the name from the variable. This goes wrong.
@run cat $f
cat $f :: without quotes: the shell fills it in, and then cuts it at the space
@flags fails
@see
Two errors: there's no file `my`, and no file `notes.txt`. `cat` was given **two** names.
@then Use it with quotes
Now the same with quotes around it.
@run cat "$f"
cat "$f" :: with quotes: it stays one name
@see
`hello`.

Nobody notices this bug at first, because it works as long as no name has a space. And then one day one does. With `rm` in place of `cat`, it removes the wrong files.
@ask What's the simplest rule that prevents this?
* Always put double quotes around variables
- Never use spaces in file names
- Use sudo
= You can't control what names other people choose. You can control your quotes.

@step Put a command inside a command
Sometimes you need the **result** of a command in the middle of a line. For example, a backup file should have today's date in its name. You don't want to type the date by hand, and a script can't.

Write `$( )` around a command. The shell runs it first, takes what it prints, and puts it in that place. The name for that is **command substitution**.

`date` prints the date, and with a `+` you choose its form. `date +%A` gives only the day of the week, and `date +%F` gives the date as 2026-12-29.
@run echo "Today is $(date +%A), and /etc has $(ls /etc | wc -l) entries."
$(date +%A) :: run date, and put the day of the week here
$(ls /etc | wc -l) :: run this pipeline, and put its number here
"..." :: in double quotes, $( ) works. In single quotes it wouldn't
@see
A whole sentence, such as `Today is Saturday, and /etc has 125 entries.`

**Try it yourself:** make a file with today's date in its name: `touch "notes-$(date +%F).txt"`, and then `ls`. You'll do that in nearly every backup script.

@step Look over the shell's shoulder
When a command does something you don't understand, you'd like to know what it **really** got, after the shell had replaced everything. There's a switch for that.
@run set -x
set -x :: from now on, show each command as it really is
@see
Nothing yet. (You may see extra lines with a `+` in front from now on. That's the switch at work.)
@then Type something the shell will change
Here's a line with four things that the shell replaces: the `~`, a variable, a star, and the braces that you know from module 2. Try to guess what `echo` gets.
@run echo ~ "$HOME" *.txt {1..3}
echo ~ "$HOME" *.txt {1..3} :: four things that the shell will replace
@see
First a line that starts with a `+`. That's what `echo` really got: two times your home folder, the files that end in .txt (or the star itself, if there are none in this folder), and `1 2 3`. Below it is what `echo` printed.
@then Switch it off
Minus is on and plus is off. It's an old oddity.
@run set +x
set +x :: stop showing them
@see
`+ set +x`, and then it's quiet again.

`echo` never saw a `~`, a `$` or a brace. When a script of yours goes wrong, put `set -x` at its top. You'll see at once in which line your idea and the truth are different.

@step A quote inside quotes
Here's a small puzzle. In single quotes nothing is special, so a text in single quotes ends at the next `'`. Then how do you write a text that **has** one in it, such as `It's`?

There are three ways:

- Use double quotes: `"It's"`. That's the easiest, if there's no `$` in the text.
- Write `'\''` in its place. It looks wild, but it's three simple things: the first `'` ends the text, `\'` is a real quote, and the last `'` starts the text again. (A backslash takes away the special meaning of the next character.)
- Use a here document, as in module 4. In there, quotes are just characters.
@run
echo 'It'\''s 5 o'\''clock'
cat <<'END'
It's $5, isn't it?
END
---
'\'' :: end the text, add one real quote, and start the text again
cat <<'END' :: print the lines below, up to END, with nothing changed in them
@see
`It's 5 o'clock`, and then the second line exactly as you wrote it, with its quote and its `$`.

Which one do you like better? Most people find the here document easier to read. In the lab you'll write a line that has nearly every special character in it.

@watch VIUoHnFwEH4 :: Bash quoting is really not that difficult :: anthonywritescode
Eight clear minutes by an engineer who writes developer tools for a living.
- How do you put a single quote inside single quotes?
@watch MSgoeuMqUmU :: The Missing Semester, lecture 1 (2026): the shell as a language :: MIT :: 58:50-74:43
How the shell reads a line, as part of a tour of its language.
- What's the difference between `$x`, `"$x"` and `'$x'`?

@read
## The order of things
You don't have to learn this list by heart. But it's good to have seen it once, and to know where it is when something puzzles you. When you press Enter, bash works through your line in this order:

1. **Braces:** `{a,b}` is written out.
2. **Tilde:** `~` becomes your home folder.
3. **Variables, commands, sums:** `$name`, `$(command)`, `$((2+3))`.
4. **Word splitting:** results of step 3 that aren't in quotes are cut at spaces, tabs and line breaks.
5. **File names:** `*.txt` becomes the list of files.
6. **Quotes are taken away,** and the command starts.

The command only sees what's left at the end. Most puzzles in the shell are solved by asking in which step something happened.

The order explains some odd things. Suppose `n` is 5, and you write `{1..$n}`. You don't get 1 2 3 4 5. Braces are done first, and at that moment there's no 5 yet, only the text `$n`.

## Three kinds of quoting
| | Variables, `$( )` | Spaces | `*` |
| --- | --- | --- | --- |
| nothing | filled in | split | turned into names |
| `"double"` | filled in | kept | stays a star |
| `'single'` | not touched | kept | stays a star |
| `\x` | takes the meaning away from one character | | |

Inside single quotes nothing is special, not even a backslash. So you can't put a single quote in there. Close, add an escaped quote, and open again: `'it'\''s'`. Or use double quotes: `"it's"`.

## The rule
**Put double quotes around every variable and every `$( )`,** unless you know why not. So write `"$file"` and `"$(pwd)"`.

Here's a true story about what can go wrong. In 2015, the game program Steam had a script with the line `rm -rf "$STEAMROOT/"*`. It means: remove everything in the folder whose path is in the variable STEAMROOT. But on some computers that variable was **empty**. Put nothing in its place, and the line says `rm -rf "/"*`: remove everything. Some people lost all their files.

The quotes were there, and they didn't help. What would have helped is this question: **what does my line look like when the variable is empty?** You can write `"${STEAMROOT:?}"`. Then the shell stops with an error if there's no value.

## When you want splitting
Sometimes you do want to store several words, for example a list of options. Then use an **array**: a variable that holds a list. You make it with round brackets. It's enough to recognise this for now. You'll use it in module 11.

```
opts=(-l -h --sort=size)
ls "${opts[@]}" /var/log
```

`"${opts[@]}"` gives each item as its own word, spaces and all.

## Sums
With **two** pairs of brackets, `$(( ))`, the shell calculates: `echo $((7 * 6))` prints 42. It only knows whole numbers, so `$((7 / 2))` is 3. For numbers with a dot, use `awk`.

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
script :: a text file with commands in it, which can be run like a program
PID :: the number that each running program has

@step Yours alone, or passed on
In the last lesson you made a variable. But who can see it? Make one, and find out.
@run mine=tea
mine=tea :: a normal variable. It stays in your shell
@see
Nothing. Your shell remembers it.
@then Ask another program
You need another program that can show you what it got. A second shell will do. `bash -c '...'` starts one, and it runs just the line between the quotes.
@run bash -c 'echo "mine is: [$mine]"'
bash -c '...' :: start a second shell, which runs this line
'...' :: in single quotes, so that your own shell doesn't fill in the variables. The second one should
@see
`mine is: []`. There's nothing between the brackets. The second shell knows nothing about your variable.
@then Pass it on
Often programs need to be told things: which language to use, which database to talk to. So there's a second kind of variable, one that's **passed on** to each program you start. You make it with `export`. All of these together are called the **environment**.
@run export shared=coffee
export shared=coffee :: this one is passed on to programs you start
@see
Nothing again.
@then Ask again
Does the second shell know this one?
@run bash -c 'echo "shared is: [$shared]"'
bash -c '...' :: a second shell, which prints what it got
@see
`shared is: [coffee]`. It was passed on.

Notice that this is no error. A variable that doesn't exist is simply empty. That's why typing mistakes in names are so hard to find.

@step For one command only
Sometimes a program should get a setting just this once. You could export it, run the program, and then remove it again. There's a shorter way: write the setting **in front of** the command, on the same line. It counts only for that one command.

Many programs look at a variable called `TZ`, for *time zone*. `date` is one of them. So you can ask what time it is in Tokyo, without moving your server to Japan.
@run TZ=Asia/Tokyo date; date
TZ=Asia/Tokyo date :: run date, with this time zone just for this one command
date :: run it again, as always
@see
Two times, some hours apart. In the second line everything is as before. So the setting is gone again.

Between `TZ=Asia/Tokyo` and `date` there's only a space, and no `;`. With a `;` they'd be two separate commands. You can also write several settings, one after the other, with spaces between them. You'll need that in the lab.

@step How a command is found
When you type `ls`, how does the shell know where that program is? It's a file, `/usr/bin/ls`, but you never type that.

The answer is a variable called `PATH`. It holds a list of folders, with colons between them. The shell looks into the first folder for a file called `ls`. If it isn't there, it looks into the second, and so on. It takes the **first** one it finds. If it gets to the end without finding any, it says `command not found`.

The list is hard to read on one line. `tr` can swap characters, so let it turn each colon into a new line.
@run echo "$PATH" | tr ':' '\n'; type -a ls
echo "$PATH" :: print the list of folders
tr ':' '\n' :: turn each colon into a new line
type -a ls :: show every place where ls can be found, in order
@see
The folders, one below the other, from first to last. Then all the answers for `ls`. First the nickname from module 1, and then the program, in one or two folders. The one at the top wins.

So `command not found` means: "in none of **these** folders is there a program with this name". Either you typed it wrong, or it isn't installed, or it's in a folder that isn't on the list.
@ask You put a program called `deploy` in ~/tools. Typing `deploy` says "command not found". Why?
* ~/tools isn't in PATH
- The program is broken
- Programs only run in /usr/bin
= Add the folder to PATH, or type the full path.

@step Make a command of your own
Now you can make your own command. First you need a folder for it. People use `~/bin` for their own commands.
@run mkdir -p ~/bin
mkdir -p ~/bin :: make a folder for your own commands
@see
Nothing, so it worked.
@then Write a script
A file with commands in it is called a **script**. Its first line is always `#!/bin/bash`. It tells the system which program should read the rest. Below it you write commands, just as you'd type them.
@run printf '#!/bin/bash\necho "my own command"\n' > ~/bin/hey
printf '#!/bin/bash\necho "my own command"\n' > ~/bin/hey :: write a script with two lines into the file hey
@see
Nothing. The script is written. (Look at it with `cat ~/bin/hey` if you like.)
@then Allow it to run
A new file is only text. `chmod +x` marks it as something that may be run. (`x` is for *execute*. Module 7 explains this fully.)
@run chmod +x ~/bin/hey
chmod +x ~/bin/hey :: allow it to be run
@see
Nothing again.
@then Put the folder in PATH
The shell only looks in the folders in `PATH`. So put yours in front of the old list. Read it as "the new list is my folder, a colon, and the old list".
@run PATH="$HOME/bin:$PATH"
PATH="$HOME/bin:$PATH" :: put your folder at the front of the list
@see
Nothing. The list is longer now.
@then Run it
Now the moment of truth. Just type its name.
@run hey
hey :: run it, just by its name
@see
`my own command`. You typed a word that didn't exist on this server a moment ago, and it worked.

Never write `PATH="$HOME/bin"` without the rest. Then your folder is the **only** one, and even `ls` is `command not found`. If that happens to you, close the terminal and open a new one.

This change only lasts as long as this terminal. To keep it, you'd write it into a file that the shell reads whenever it starts: `~/.bashrc`.

@step Look at another program's settings
A program is running, and it behaves strangely. Which settings did it get when it was started? To have something to look at, start a program that does nothing but wait, and give it a setting. The `&` at the end runs it **in the background**, so you get your prompt back.
@run LEVEL=debug sleep 60 &
LEVEL=debug :: a setting, only for this one program
sleep 60 & :: wait 60 seconds, in the background
@see
A line such as `[1] 317`. You have a minute for the next parts.
@then Find its number
Each running program has a **number**, its process ID, or **PID**. `pgrep` finds it by the program's name.
@run pgrep sleep
pgrep sleep :: print the numbers of all running programs called sleep
@see
One or more numbers.
@then Read its settings
In module 2 you met `/proc`, where the kernel shows what it knows. Each program has a folder there, and the file `environ` in it holds its environment. The shell keeps the number of the last program you put in the background in `$!`.

In that file the settings are separated by null bytes, the invisible character from the last module. `tr` turns them into new lines.
@run tr '\0' '\n' < /proc/$!/environ | grep LEVEL
tr '\0' '\n' :: turn each null byte into a new line
< /proc/$!/environ :: read this program's environment
grep LEVEL :: only the line we want
@see
`LEVEL=debug`. That's what the program was given when it started.
@then Stop it
You're done with it.
@run kill $!
kill $! :: stop the program that's waiting
@see
Nothing, or the word `Terminated` at your next Enter.

If the program belongs to root, you may not read that file. Then begin with `sudo cat`, and send it through the pipe: `sudo cat /proc/317/environ | tr '\0' '\n'`. In the lab you'll find out in this way which database a program uses.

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
A **shell variable** exists only in your shell. An **environment variable** is passed on to the programs you start. `export NAME` turns the first kind into the second. To see your whole environment, type `env`.

A program that you start is called a **child** of your shell, and your shell is its **parent**. The child gets a **copy** of the environment, at the moment when it starts. Two things follow from that:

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
Why is this so important for your job? A program usually runs in several places: on a developer's laptop, on a test server, and on the real one. Everywhere it needs another database. Nobody wants three versions of the program. So the program reads the address from its environment, and each place sets its own. You'll see this again with Docker, and in nearly every project you work on.

Be careful with passwords, though. You've just seen how easy it is to read another program's environment. It's also passed on to every child. Later you'll learn better places for secrets.

## How a command is found
For the word `deploy`, bash tries in this order:

1. an alias, which is a nickname, such as the one for `ls`
2. a word of the shell's own language, such as `if`, which comes in the next lesson
3. a function, which is a small command that you define yourself (module 11)
4. a builtin, which is a part of the shell, such as `cd`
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

You don't need these now. They're here so that you can look them up when you see one in somebody's script. The first is the most useful: `${PORT:-80}` means "the value of PORT, or 80 if nobody has set it".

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
Some commands you type twenty times a day, always with the same options. That's slow, and each time you can mistype it. So give the long command a short name of your own. Such a name is called an **alias**.

The shell swaps the short word for the long command before it runs the line. So `ll ~` becomes `ls -lah --group-directories-first ~`.

There are no spaces around the `=`. The quotes keep the long command together as one piece.

This one only lasts until you close the shell. In the next step you make it stay.
@run alias ll='ls -lah --group-directories-first'
alias ll='...' :: from the next line on, the word ll stands for the command between the quotes
ls -lah :: list the files: with details (l), also the hidden ones (a), and with sizes that are easy to read (h)
--group-directories-first :: folders first, then files
@see
Nothing. The shell remembers your word. If you get `command not found` or `not found`, look for a space next to the `=`.
@then Use it
Now use the new word, like any command.
@run ll ~
ll ~ :: use the new word, like any command
@see
Your home folder, with the folders at the top.
@then Which ones do you have?
If you ever wonder what a short word stands for, ask.
@run alias
alias :: with nothing behind it: list all your aliases
@see
A list. One line is yours: `alias ll='ls -lah --group-directories-first'`.

@step Make it stay
An alias is gone when you close the shell. To keep it, write it into `.bashrc`, which each new shell reads. First check whether it's there already, so you don't add it twice.
@run grep "alias ll=" ~/.bashrc
grep "alias ll=" :: look for this text
~/.bashrc :: in your shell's settings file
@flags fails
@see
Nothing, if it isn't there yet. (If you see a line, you've done this before. Then skip the next part.)
@then Add the line
The quotes keep it in one piece, and `>>` adds it at the end. Look twice: with one arrow, the whole file would be gone.
@run echo "alias ll='ls -lah --group-directories-first'" >> ~/.bashrc
echo "..." :: print this line
>> ~/.bashrc :: and add it at the end of the file
@see
Nothing, so it worked.
@then Look at the end of the file
Is it there, once?
@run tail -3 ~/.bashrc
tail -3 :: the last 3 lines
@see
The last line is your alias.
@then Read it now
Your shell read this file when it started, before you changed it. Let it read the file again.
@run source ~/.bashrc
source :: run the commands of a file in **this** shell
@see
Nothing. From now on `ll` works in every new shell too.
@ask Why `source ~/.bashrc` and not `bash ~/.bashrc`?
* bash would start a new shell, set everything there, and then end
- bash can't read that file
- source is faster
= A child can't change its parent. source runs the lines right here.

@step When a word isn't enough
An alias only replaces a word. A **function** can also use what you give it. This one makes a folder and goes into it, in one go.

Nothing happens yet. You only tell the shell what the new word means.
@run mkcd() { mkdir -p "$1" && cd "$1"; }
mkcd() { ... } :: a function called mkcd
"$1" :: the first word you give it
@see
Nothing. The shell knows a new word now.
@then Use it
Type your new word, and the folder you want.
@run mkcd ~/work/startup/new
mkcd :: your own command
~/work/startup/new :: this becomes $1
@see
The text in front of your cursor shows the new folder.
@then Where are you?
Check that it really worked.
@run pwd
pwd :: where am I?
@see
`/home/student/work/startup/new`. It made the folder and went inside.

@step A clean shell
One day your shell does something odd. A command gives strange output, or it isn't found. Is the server broken, or is it a line in your own `.bashrc`? There's a quick way to find out: start a shell that doesn't read your settings, and try the same thing there. If it's fine there, the cause is in your own file.

Here you ask such a clean shell about `ll`. The command `type` says what a word stands for.
@run bash --norc -c 'type ll'
bash :: start a new shell
--norc :: but don't read .bashrc ("no rc")
-c '...' :: run the command between the quotes, and end
type ll :: what does the word ll stand for?
@flags fails
@see
`ll: not found`. Your alias is in `.bashrc`, and this shell didn't read it. So this is how a server looks without your settings.

**Try it yourself:** type only `type ll`, in your own shell. (It says that `ll` is an alias, and shows the long command.)

Scripts are in the same position: they don't read `.bashrc` either. So don't use your aliases in a script. Write the real command.

@step Keep a function
A function goes into `.bashrc` just like an alias. `hi() { ... }` makes one called `hi`, and `$1` is the word you type behind it.
@run echo 'hi() { echo "hi $1"; }' >> ~/.bashrc
echo '...' >> ~/.bashrc :: add the function. Single quotes, so that $1 stays as it is
@see
Nothing, so it worked.
@then Test it in a new shell
A new shell reads the file by itself. So start one, and let it run your function.
@run bash -ic 'hi Ada'
bash -ic '...' :: a new interactive shell, which reads .bashrc, runs this
@see
`hi Ada`. So the new shell found your function in `.bashrc`, and it put `Ada` in the place of `$1`.

If you see `hi: command not found`, look at the last line of the file with `tail -1 ~/.bashrc`. Is a quote or a bracket missing?

@step A setting for every login
There's a second file, `.profile`. Bash reads it once, when you log in. It's the place for **environment variables**: settings with a name, which your shell passes on to every program it starts. You know them from the lesson before this one.

Programs look for such settings. Many of them read `EDITOR`, for example, to find out which editor to open. Here you make one of your own, called `WORKPLACE`, to see that it works.

Use `>>` with two arrows again, so that the line is added at the end.
@run echo 'export WORKPLACE=campus' >> ~/.profile
echo '...' :: print the line between the quotes
export WORKPLACE=campus :: the line: set the variable, and pass it on to all programs
>> ~/.profile :: write it at the end of this file
@see
Nothing, so it worked. Your shell of now doesn't know the variable yet, because it read the file before you changed it.
@then Test it as a new login
You don't have to log out for that. Start a shell that acts as if you'd just logged in, and let it print the variable. The single quotes matter: without them, your shell of now would fill in `$WORKPLACE`, and it doesn't have it.
@run bash -lc 'echo $WORKPLACE'
bash -lc :: a new shell that acts like a login (l), and runs one command (c)
'echo $WORKPLACE' :: print what's in the variable
@see
`campus`. So from your next login on, it's set by itself.

If the line is empty, look at the end of the file with `tail -3 ~/.profile`. Is your line there, and is the name spelled the same?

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
script :: a text file with commands in it, which can be run like a program

@step Look at the number
You've met this before: when a command ends, it leaves a number behind, its **exit code**. 0 means "it went well". Anything else means "something went wrong". In this lesson you'll learn to **use** it, so that one command can depend on another.

First a command that works.
@run ls /etc/hostname
ls /etc/hostname :: this file exists
@see
`/etc/hostname`.
@then Read the number
The number is in the special variable `$?`. It always belongs to the **last** command. So read it at once. Even an `echo` is a command, and it replaces the number with its own.

@run echo "code: $?"
echo "code: $?" :: print the exit code of the ls
@see
`code: 0`. It went well.
@then Now one that doesn't
Ask for something that isn't there, and read the number right away.
@run ls /nope; echo "code: $?"
ls /nope :: this one doesn't
echo "code: $?" :: print the number right after it
@see
An error, and `code: 2`.

Why 2, and not 1? Each program decides what its numbers mean. They're explained in its manual, under EXIT STATUS. For most things you only need to know: is it zero or not?

@step Zero is yes
The number isn't only for errors. It's also how a command answers a question with **yes or no**. 0 is yes, and 1 is no. That feels the wrong way round at first. Think of it like this: "How many problems were there?" Zero problems is good.

`true` is a command that does nothing, and always says yes.
@run true; echo $?
true :: does nothing, and ends with 0
echo $? :: print the answer of the command before it
@see
`0`. That's a yes.
@then A no
`false` is the opposite. It does nothing, and always says no.
@run false; echo $?
false :: does nothing, and ends with 1
@see
`1`. That's a no.
@then A real question
`test` answers real questions. `test -f NAME` asks "is there a file with this name?" It prints nothing. Its whole answer is the number.
@run test -f /etc/hostname; echo $?
test -f /etc/hostname :: is there a normal file with this name?
@see
`0`. Yes, the file is there.

**Try it yourself:** ask about a file that doesn't exist: `test -f /etc/nothing; echo $?`. It says 1. There's no error message, because "no" is an answer and not a mistake.

@step Go on only if it worked
Now use the answer. You've written `&&` between commands many times, and here's what it really does. The second command only runs if the first one ended with 0.
@run mkdir -p ~/work/codes && cd ~/work/codes
mkdir -p ~/work/codes && cd ~/work/codes :: make a folder. Only if that worked, go there
@see
Your prompt ends in `~/work/codes$`. Both worked.
@then When the first one fails
There's no folder `/nope`. So what happens to the `echo`?
@run cd /nope && echo "never printed"
cd /nope && echo "never printed" :: this cd fails, so the echo isn't run
@flags fails
@see
An error from `cd`. And `never printed` really isn't there.
@then With a semicolon
A `;` is different. It always goes on, whatever happened.
@run cd /nope; echo "printed anyway"
cd /nope :: fails again
; echo "printed anyway" :: and this runs all the same
@see
The same error, and then `printed anyway`.

Most of the time, `&&` is what you want. If the first step fails, the second shouldn't even start. That's a small difference in typing, and a big one in what can go wrong. Look at the question below.
@ask What's dangerous about `cd /old-data; rm -r *`?
* If cd fails, rm runs in the folder you're in now
- Nothing
- rm needs sudo
= With && in place of ; the rm wouldn't run.

@step Or else
There's an opposite. `||` means "or else": the second command only runs if the first one **failed**. (The sign is the one you use for a pipe, twice. But it has nothing to do with pipes.)

It's good for messages such as "this didn't work". It's also good for a plan B: "use this file, or else make a new one".

Remember that `grep` also answers a question. It ends with 0 if it found something, and with 1 if it didn't. And `-q` makes it **q**uiet, so that it only leaves the number and prints no lines.
@run grep -q error /srv/class/text/poem.txt || echo "no errors in the poem"
grep -q error /srv/class/text/poem.txt :: is the word error in this file? Print nothing, and only answer
|| :: if the answer was no, or if it failed
echo "no errors in the poem" :: then do this
@see
`no errors in the poem`. The word wasn't there, so `grep` ended with 1, and the second command ran.

You can read such lines aloud. `A && B` is "A, **and then** B". `A || B` is "A, **or else** B".

@step If this, then that
With `&&` and `||` you can say short things. When there's more to do, use `if`. It's nearly English: **if** this is true, **then** do that, **else** do the other thing. At the end comes `fi`, which is *if* written backwards. It marks where it stops.

After `if` comes a command, and the shell looks at its exit code. Mostly that command is `test`. And `test` has a second way of writing that's easier to read, with square brackets: `[ -s FILE ]` is the same as `test -s FILE`.

The brackets need a **space** on the inside, on both sides. That's the mistake everybody makes: with `[-s FILE]` you get `[-s: command not found`.
@run if [ -s /etc/hostname ]; then echo "there's something in it"; else echo "missing or empty"; fi
if [ -s /etc/hostname ] :: is there such a file, with something in it? (s for size)
then echo "there's something in it" :: if yes, do this
else echo "missing or empty" :: if no, do this
fi :: the end of the if
@see
`there's something in it`.

There are other questions you can ask in the brackets:

- `-f` is it a normal file?
- `-d` is it a folder?
- `-n "$x"` is there any text in the variable x?

**Try it yourself:** ask about `/dev/null`, which is always empty. Press the Up arrow, and change the name.

@step Put it in a script
In the last lesson you made a small script. Now write one that's really useful: you give it the name of a folder, and it says whether the folder exists.

How does a script get the name? What you write behind the script's name ends up in `$1`. Start with a script that only shows that.
@run
cat > ~/work/codes/isfolder.sh <<'X'
#!/bin/bash
echo "you gave me: $1"
X
---
cat > ~/work/codes/isfolder.sh <<'X' :: write the next lines, up to the X, into a file
#!/bin/bash :: the first line of each script: bash should read it
$1 :: the first word behind the script's name
@see
Nothing. The file is written.
@then Allow it to run
You know this from the last lesson.
@run chmod +x ~/work/codes/isfolder.sh
chmod +x ~/work/codes/isfolder.sh :: allow the script to be run
@see
Nothing, so it worked.
@then Try it
Give it the word `/etc`.
@run ~/work/codes/isfolder.sh /etc
~/work/codes/isfolder.sh /etc :: run it, and give it the word /etc
@see
`you gave me: /etc`. So the word arrives.
@then Let it decide
Now write the real one. `[ -d "$1" ]` asks: is this a folder? If yes, say so. If not, print a message and end with the number 1, like every other program would.

The message about the problem goes to the way out for errors, number 2, which you know from module 4. `>&2` sends it there.
@run
cat > ~/work/codes/isfolder.sh <<'X'
#!/bin/bash
if [ -d "$1" ]; then
  echo "yes"
else
  echo "no folder: $1" >&2
  exit 1
fi
X
---
[ -d "$1" ] :: is the first word that was given to the script a folder?
echo "no folder: $1" >&2 :: print the message as an error
exit 1 :: end here, and leave the code 1
@see
Nothing. You replaced the old script. It may still be run.
@then A folder that exists
Ask about `/etc`, and read the number.
@run ~/work/codes/isfolder.sh /etc; echo "code: $?"
~/work/codes/isfolder.sh /etc :: is /etc a folder?
@see
`yes` and `code: 0`.

There's no `exit 0` for the good case. If a script simply reaches its end, its code is that of its last command, which was an `echo` that worked.

@then One that doesn't
And now about `/nope`.
@run ~/work/codes/isfolder.sh /nope; echo "code: $?"
~/work/codes/isfolder.sh /nope :: is /nope a folder?
@see
`no folder: /nope` and `code: 1`.

In the lab you'll write one that's very much like this.
@flags fails

@step Choose by the name
What if there are more than two possibilities? "If it's a picture, do this. If it's a text, do that. Otherwise do something else." You could write many `if`s. `case` is shorter.

It takes a word, and compares it with one pattern after the other. The patterns are the same as for file names, with stars. The first one that fits wins. Each choice ends with two semicolons, `;;`. The last pattern is often a star alone, which fits everything that's left. And the end is `esac`, which is *case* written backwards.

First a word to look at.
@run f="photo.jpg"
f="photo.jpg" :: the word to look at, in a variable
@see
Nothing. The shell remembers it.
@then Two possibilities
Start small: is it a picture, or something else?
@run case "$f" in *.jpg) echo "a picture";; *) echo "something else";; esac
case "$f" in :: compare it with the patterns that follow
*.jpg) :: does it end in .jpg?
;; :: the end of this choice
*) :: everything else
esac :: the end of the case
@see
`a picture`.
@then Add more
Now add a second ending to the first choice, with a `|` for "or". And put in a choice for texts.
@run case "$f" in *.jpg|*.png) echo "a picture";; *.txt) echo "a text";; *) echo "something else";; esac
*.jpg|*.png) :: does it end in .jpg or in .png?
*.txt) :: or does it end in .txt?
@see
`a picture`, as before.

**Try it yourself:** run `f="notes.txt"`, press the Up arrow twice, and run the `case` again. Then try `f="song.mp3"`. That one fits nothing but the star.

You'll see `case` in many scripts that take a word such as `start` or `stop`.

@watch 6N4RNPRx0xs :: Exit codes :: Learn Linux TV :: 0:54-20:55
What the numbers mean, and how a script decides with them.
- What's the exit code of a script, if you don't set one?
@watch ccBGsPedE9Q :: The Missing Semester, lecture 2: return codes :: MIT :: 21:08-26:04
Short and precise, with `&&` and `||`.
- Why is 0 success, and not 1?

@read
## A promise between programs
Text on the screen is for people. The exit code is for programs. On a real server, most scripts are started by other programs: one that runs the backup each night, or one that tests new code. They never read your friendly message. They only look at the number.

So a script that prints *Backup failed!* and ends with 0 tells them that everything is fine, and nobody is called. This really happens, and quite often.

## The numbers
| Code | Usually means |
| --- | --- |
| 0 | success |
| 1 | a general failure, or "no" |
| 2 | used wrongly, such as an unknown option |
| 126 | found, but not allowed to run |
| 127 | command not found |
| 130 | somebody pressed Ctrl+C |
| 137 | it was stopped by force, often because the memory was full |
| 143 | it was asked to stop, and it did |

Remember 127, 137 and 143. In this job you'll see them again and again. With 137, look at the memory first. 143 is usually a normal stop. (Why these odd numbers? You'll find out in module 8.)

Each program may use its own numbers between 1 and 125. grep uses 1 for "nothing found" and 2 for a real error. The section EXIT STATUS in the man page tells you.

## Joining
| Write | Means |
| --- | --- |
| `A ; B` | A, then B, whatever happens |
| `A && B` | B only if A succeeded |
| `A \|\| B` | B only if A failed |
| `A &` | start A in the background, and go on at once |
| `! A` | turn the answer around |
| `{ A; B; }` | take two commands together as one |
| `( A; B )` | the same, in a second shell. If you use `cd` in there, you yourself stay where you are |

`A && B || C` looks like if-then-else, but it isn't quite. If A succeeds and **B** fails, C runs too. For anything important, write a real `if`.

## In a script
`exit 3` ends a script with code 3. Without it, the script ends with the code of its **last command**. So a script whose last line is `echo done` always reports success.

There's also a switch that makes a script stop at the first failure. You'll learn it in module 11.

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
