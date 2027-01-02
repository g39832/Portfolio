@module scripting :: Bash scripting
From one line you typed to a program others can rely on.
@goals
- Write scripts with arguments, tests, loops and functions
- Make them fail loudly and early, and safe to run twice
- Debug a script with a method, and check it with shellcheck

@lesson first :: Your first real script :: 45
@goals
- Turn commands into a script with arguments
- Read input and give useful output
- Write a usage message
@big A script is a list of commands in a file. With arguments, one script can do the job for any folder, any name, any day.
@like A recipe with blanks: "take ___ eggs". You fill in the blanks when you cook.
@words
shebang :: the first line, #!/bin/bash, which says what program reads the script
argument :: a word after the script's name. Inside it's $1, $2 and so on
usage message :: one line that says how to call it
standard library :: here: the small tools you already know
default :: the value that's used if you don't give one
loop :: a part of a script that's repeated

@step Write one
You've already written a few small scripts. In this module you learn to do it properly, so that you can rely on them.

A **script** is a text file with commands in it, one below the other. You run the file, and bash does them all from top to bottom. Whenever you've typed the same commands three times, it's time for a script.

What makes a script really useful is a **blank** in it, like in a recipe: "take ___ eggs". You fill in the blank when you run it. What you write behind the script's name is called an **argument**. Inside the script, `$1` stands for the first one.

This one greets somebody. You say whom.
@run
mkdir -p ~/work/first && cd ~/work/first
cat > greet.sh <<'X'
#!/bin/bash
name="$1"
echo "Hello, $name. You are in $(pwd)."
X
chmod +x greet.sh && ./greet.sh Ada
---
mkdir -p ~/work/first && cd ~/work/first :: make a folder for this lesson, and go there
cat > greet.sh <<'X' :: write the lines up to the X into the file greet.sh
#!/bin/bash :: always the first line: run this file with bash
name="$1" :: take the first argument, and give it a better name
$(pwd) :: the output of pwd, so the folder you're in
chmod +x greet.sh :: allow the file to be run as a program
./greet.sh Ada :: run it, with Ada as the argument. The ./ means: it's here, in this folder
@see
`Hello, Ada. You are in /home/student/work/first.`

**Try it yourself:** run `./greet.sh` with your own name. Then without any name at all. It says `Hello, .` and doesn't complain. In a moment you'll make a script that does.

@step What else comes in
`$1` is the first argument, `$2` is the second, and so on. But what if you don't know how many there will be? Maybe somebody gives your script three files, and somebody else gives it twenty.

There are special names for that. `$#` is **how many** there are. And `"$@"` is **all of them**. You can go through them with a loop: `for a in "$@"` means "for each argument, call it `a`, and do the following". What's between `do` and `done` is repeated each time.

This script just shows what it was given. The square brackets in the output are only there so that you can see where each one begins and ends.
@run
cat > ~/work/first/args.sh <<'X'
#!/bin/bash
echo "script: $0"; echo "how many: $#"
for a in "$@"; do echo "got: [$a]"; done
X
bash ~/work/first/args.sh one "two words" three
---
cat > ~/work/first/args.sh <<'X' :: write the script, up to the X
$0 :: the name of the script itself
$# :: how many arguments there are
for a in "$@"; do ...; done :: for each argument: call it a, and do this
bash ~/work/first/args.sh one "two words" three :: run it with three arguments. The second has a space in it, so it's in quotes
@see
`how many: 3`, and then `[one]`, `[two words]` and `[three]`.

`two words` stayed in one piece. That's because there are quotes around `$@`. You know this from module 6: without the quotes, it would be cut at the space.

Here you ran the script with `bash` in front. Then it doesn't need `chmod +x`.
@ask What happens without the quotes, with $@ alone?
* "two words" would be split into two
- Nothing changes
- The script stops
= "$@" is nearly always what you want.

@step Say how to use it
In three months you'll have forgotten what your script wants. And your colleague never knew it. So a good script **checks** what it was given. If something is missing, it says how it should be used, and stops.

Such a line is called a **usage message**. It's a problem, so it goes to the way out for errors, `>&2`. And the script ends with the code **2**, which means "you called me in the wrong way". Many programs do it like that.

To compare numbers in square brackets, you use letters: `-eq` is equal, `-ne` is not equal, `-gt` is greater than, and `-lt` is less than.

This script shows how big a folder is. It wants exactly one argument.
@run
cat > ~/work/first/size.sh <<'X'
#!/bin/bash
if [ $# -ne 1 ]; then
  echo "usage: size.sh FOLDER" >&2
  exit 2
fi
du -sh -- "$1"
X
bash ~/work/first/size.sh; echo "code $?"; bash ~/work/first/size.sh /srv/class
---
if [ $# -ne 1 ]; then ... fi :: if the number of arguments isn't 1, then do this
echo "usage: size.sh FOLDER" >&2 :: say how it should be called, as an error message
exit 2 :: stop here, with the code 2
du -sh -- "$1" :: the size of this folder: only the sum (-s), easy to read (-h)
the -- :: after this there are no more options. So a folder whose name begins with a dash works too
bash ~/work/first/size.sh :: run it without an argument, and then with one
@see
The first run had no argument: you get the usage line and `code 2`. The second run shows the size of `/srv/class`.

The lines inside the `if` are moved in by two spaces. bash doesn't care, but people do. You can see at once what belongs together.

@step Read line by line
Scripts often have to go through a file, one line after the other: a list of servers, a table of users. For that there's a second kind of loop, `while`. It repeats **as long as** something works.

`read` takes one line, and puts it into variables. As long as there's a line, it succeeds. At the end of the file it fails, and the loop is over. So together: `while read ...; do ...; done`.

If you give `read` several names, it cuts the line into pieces. Normally it cuts at spaces. `IFS=,` tells it to cut at commas. The last name gets everything that's left over.

And where do the lines come from? From `<( )`, which you know from module 4: the output of a command, as if it were a file. The `<` in front feeds it into the loop.
@run while IFS=, read -r id name dept rest; do echo "$name works in $dept"; done < <(tail -n +2 /srv/class/data/staff.csv | head -3)
while ...; do ...; done :: repeat this as long as read gets a line
IFS=, :: cut the line at commas
read -r id name dept rest :: read one line into these four variables. With -r, a backslash stays a backslash
echo "$name works in $dept" :: use two of them
< <( ... ) :: feed the output of this command into the loop
tail -n +2 /srv/class/data/staff.csv | head -3 :: the table without its header, and only three people
@see
Three lines, such as `Karen K. works in web`.

The city, the salary and the date are all in `rest`. You didn't need them. If you leave out `rest`, they all end up in `dept`, because the last name always gets what's left. Try it, if you like.

@step A value if none is given
Some arguments should be **optional**. "Show me the top 3, unless I say another number." So you need a value that's used if none is given. It's called a **default**.

You write it like this: `${2:-3}`. Read it as "the second argument, or else 3". The curly braces hold it together, and `:-` is the "or else".

This script shows the people with the highest salaries. The first argument is the file, and the second is how many.
@run
cat > ~/work/first/longest.sh <<'X'
#!/bin/bash
file="$1"
n="${2:-3}"
sort -t, -k5,5nr "$file" | head -n "$n" | cut -d, -f2,5
X
bash ~/work/first/longest.sh /srv/class/data/staff.csv; echo ---; bash ~/work/first/longest.sh /srv/class/data/staff.csv 1
---
file="$1" :: the first argument: which file
n="${2:-3}" :: the second argument, or 3 if there's none
sort -t, -k5,5nr "$file" :: sort by column 5, the salary, the highest first
head -n "$n" :: as many lines as n says
cut -d, -f2,5 :: only the name and the salary
bash ~/work/first/longest.sh ... 1 :: run it again, and this time ask for only one
@see
Three people, and then only one.

Look at the line with the pipes. It's what you learned in module 4, and it works in a script just the same. So a script is often just a good pipeline with two blanks in it. In the lab you'll write one yourself, for the busiest visitors of a website.

@watch kgII-YWo3Zw :: The Missing Semester, lecture 2: shell scripts :: MIT :: 0:00-17:12
From a one-liner to a script with arguments.
- What do $0, $#, $? and $@ hold?
@watch uQE_4Q-HZZw :: Variables in bash :: Learn Linux TV :: 6:25-22:23
Slow and clear, with small scripts.
- What's the use of $( ) in a script?

@read
## The first line
`#!/bin/bash` tells the kernel which program should read this file. It's called the **shebang**. Without it, it depends on who starts the script, and that leads to strange surprises.

In many scripts you'll see `#!/bin/sh`. That's **not** bash. It's a smaller and simpler shell, and it doesn't know everything that bash knows. `<( )` for example doesn't work there. So write `#!/bin/bash`, unless you have a reason not to.

## Arguments
| Write | It is |
| --- | --- |
| `$0` | the name of the script |
| `$1` ... `$9`, `${10}` | the arguments |
| `$#` | how many |
| `"$@"` | all, each kept whole |
| `$?` | the last exit code |
| `$!` | the process number of the last thing you started with `&` |

Give them names at the top: `src="$1"`. After ten lines nobody remembers what `$3` was.

Defaults: `port="${2:-8080}"`. Required: `src="${1:?usage: copy.sh SOURCE}"`.

Some scripts also have real options, such as `-v` and `-o file`. bash has a helper for that, called `getopts`. You don't need it yet. When you see something like this in somebody's script, you'll know what it is: it goes through the options one by one, and `case` decides what to do with each.

```
while getopts "vo:" opt; do
  case "$opt" in
    v) verbose=1 ;;
    o) out="$OPTARG" ;;
    *) exit 2 ;;
  esac
done
shift $((OPTIND - 1))
```

`shift` throws away what's been handled, so `$1` is the first real argument again.

## Reading input
`read -rp "Continue? " answer` asks a person. `read -rs` doesn't show what's typed, for passwords. For a file, use `while IFS= read -r line; do ... done < file`. The empty `IFS=` keeps spaces at the start of the line.

Don't write `for line in $(cat file)`. It goes word by word, not line by line, and turns stars into file names.

There's one more trap. If you write `command | while read ...`, then the loop runs in a second shell. Variables that you change in there are gone when the loop is over. With `done < <(command)`, as in Start, that doesn't happen.

## Good manners
- A comment at the top: what it does, and how to call it.
- Results go out through number 1, and everything else through number 2 (`>&2`).
- 0 for success, something else for failure, and 2 for wrong use.
- Quiet when all is well.
- No questions, if it should also run at night. Nobody is there to answer.

Then your script behaves like `grep` and `sort`, and others can put it in a pipeline.

@lab
@setup mk $W/first
@task A tool for logs
Write `~/work/first/top.sh`. It takes a log file, and optionally a number: `top.sh FILE [N]`. It prints the N visitors (column 1) with the most lines, as `uniq -c | sort -rn` shows them. Without a number, N is 5. With no file at all, it prints a usage line to stream 2 and ends with 2.
@hint The pipeline is the "most useful line in Linux" from module 4: cut, sort, uniq -c, sort -rn, head.
@hint n="${2:-5}", as in the last step of Start. The usage message is in step 3.
@check
f $W/first/top.sh; L=/srv/class/logs/access.log
want(){ cut -d' ' -f1 $L | sort | uniq -c | sort -rn | head -$1 | awk '{print $1}'; }
[ "$(st "bash ~/work/first/top.sh $L" | awk '{print $1}')" = "$(want 5)" ] || no "Without a number, I expect the 5 busiest visitors with their counts."
[ "$(st "bash ~/work/first/top.sh $L 2" | awk '{print $1}')" = "$(want 2)" ] || no "With 2, I expect 2 lines."
o="$(st 'bash ~/work/first/top.sh 2>/dev/null')"; c=$?; [ $c = 2 ] && [ -z "$o" ] || no "Without a file: a message to stream 2, and code 2. I got code $c."
@solve
cat > ~/work/first/top.sh <<'X'
#!/bin/bash
# the busiest visitors of a web server log
[ $# -ge 1 ] || { echo "usage: top.sh FILE [N]" >&2; exit 2; }
cut -d' ' -f1 "$1" | sort | uniq -c | sort -rn | head -n "${2:-5}"
X
@task Read a table
Write `~/work/first/raise.sh`. It reads a CSV such as `/srv/class/data/staff.csv` from its **standard input**, skips the header, and prints `NAME DEPARTMENT` for everyone who works in the city given as `$1`.
@hint Columns: id, name, department, city, salary, start.
@hint tail -n +2 | while IFS=, read -r id name dept city rest; do ...
@check
f $W/first/raise.sh; for c in Austin Oslo; do
w="$(awk -F, -v c=$c 'NR>1 && $4==c {print $2, $3}' /srv/class/data/staff.csv)"
[ "$(st "bash ~/work/first/raise.sh $c < /srv/class/data/staff.csv")" = "$w" ] || no "For $c the result isn't right."; done
@solve
cat > ~/work/first/raise.sh <<'X'
#!/bin/bash
tail -n +2 | while IFS=, read -r _ name dept city _; do
  if [ "$city" = "$1" ]; then echo "$name $dept"; fi
done
X

@quiz
@q Which one passes all arguments on to another command, unchanged?
* "$@"
- $*
- $@
- "$*"
= "$*" makes one single word of them all.

@q A script starts with #!/bin/sh and uses arrays. On Debian it fails. Why?
* sh is dash there, which has no arrays
- Arrays need sudo
- The file isn't executable
- Arrays were removed from bash
= Write #!/bin/bash if you use what only bash can do.

@q Type how you write "the second argument, or 8080 if it's missing".
~ "?\$\{2:-8080\}"?
! ${2:-8080}
= :- gives a default for an empty or missing value.

@q Why does `cat list | while read x; do n=$((n+1)); done; echo $n` print nothing?
* The loop ran in a child shell because of the pipe
- read can't count
- n is a reserved word
- cat ate the lines
= Use done < list instead.

@q Where should a script's error messages go?
* To stream 2, with >&2
- To stream 1
- To /dev/null
- To /tmp
= Then the results stay clean for the next program.

@remember
- `#!/bin/bash`, arguments with names, usage message with code 2.
- `"$@"` keeps every argument whole.
- `while IFS= read -r line; do ... done < file`.

@lesson decisions :: Tests, loops and functions :: 50
@goals
- Decide with if, `[[ ]]` and case
- Repeat with for and while
- Split a script into functions
@big `if` runs a command and looks at its exit code. Everything else about decisions in the shell follows from that.
@like A railway switch. A train comes, the switch looks at one thing, and sends it left or right.
@words
condition :: a command whose exit code decides
[[ ... ]] :: bash's own test command, safer than [ ... ]
case :: compare one value with several patterns
function :: a named piece of the script, with its own arguments
local :: a variable that only exists inside its function
loop :: a part of a script that's repeated
continue, break :: go on with the next round, or leave the loop

@step if looks at an exit code
A script that can only go straight on isn't very clever. It should be able to **decide**: if the file is there, do this, otherwise do that. You know `if` from module 6. Let's look at it more closely.

After `if` comes a **command**. bash runs it, and looks at its exit code. 0 means yes, and anything else means no. So you can put any command there, also `grep`.

For questions about files and texts, you've used `[ ... ]`. bash also has **two** brackets, `[[ ... ]]`. They do the same, but they're kinder. They don't stumble over empty variables or spaces. And you can write `&&` for "and" inside them. In your own bash scripts, use these.
@run if grep -q '^student:' /etc/passwd; then echo "exists"; else echo "no such user"; fi; if [[ -d /srv/class && ! -e /nope ]]; then echo "both true"; fi
grep -q '^student:' /etc/passwd :: is there a line that starts with student: ? With -q it prints nothing, and only answers
then ... else ... fi :: what to do for yes, what to do for no, and the end
[[ ... && ... ]] :: are both of these true?
-d /srv/class :: is this a folder?
! -e /nope :: -e asks "does it exist?", and ! turns it around: it does not exist
@see
`exists`, and `both true`.

The spaces inside the brackets are needed, as before: `[[ -d ...` and not `[[-d ...`.

@step Compare numbers and text
Is 10 more than 9? Of course. But is the **text** "10" after the text "9"? No: in a dictionary, 1 comes before 9. You've seen this with `sort` in module 4, and here it comes again.

In `[[ ]]`, the signs `<` and `>` compare **as text**. For numbers, there are two round brackets: `(( ))`. In there, everything is a number, and you don't even need the `$`.

If you mix them up, there's no error. You only get the wrong answer now and then, and that's the worst kind of mistake.

Look at the same question, asked in both ways.
@run a=10; b=9; [[ $a > $b ]] && echo "text: 10 is after 9" || echo "text: 10 comes before 9"; (( a > b )) && echo "number: 10 is larger"
a=10; b=9 :: two variables
[[ $a > $b ]] :: compare them as text, letter by letter
&& echo "..." || echo "..." :: if yes, print the first. Or else print the second
(( a > b )) :: compare them as numbers
@see
`text: 10 comes before 9`, and then `number: 10 is larger`. So the two don't agree.

Remember: **`[[ ]]` for texts and files, `(( ))` for numbers.** You'll also see `-gt` and `-lt` in square brackets, which compare numbers too.

@step Choose between several
In module 6 you met `case`: it compares a word with one pattern after the other, and the first that fits wins. Now put it **inside a loop**, and you have something powerful. It goes through many things, and does the right thing with each.

Here are three file names. Which program would you need to open each of them? Two patterns can share one answer, with a `|` between them.
@run for f in a.tar.gz b.zip notes.txt; do case "$f" in *.tar.gz|*.tgz) echo "$f: tar";; *.zip) echo "$f: unzip";; *) echo "$f: leave it";; esac; done
for f in a.tar.gz b.zip notes.txt; do ...; done :: for each of these three names, call it f, and do this
case "$f" in ... esac :: compare the name with the patterns
*.tar.gz|*.tgz) :: if it ends in one or the other
;; :: the end of this choice
*) :: everything else. It has to come last
@see
Three names, and three different answers.

On one line that's hard to read. In a script you'd write each choice on a line of its own. You'll see that two steps further on.
@ask In what order does case try the patterns?
* From top to bottom, and the first that fits wins
- The longest first
- All that fit are run
= That's why the * comes last.

@step A function
Sometimes you need the same few lines in several places. Don't copy them. Put them into a **function**: you give them a name, and then you use that name like a command of your own.

A function has its own arguments, `$1`, `$2` and so on, just like a script. And it answers with an exit code. In a script that's `exit`, and in a function it's `return`.

`local` makes a variable that only exists inside the function. Without it, the function could change a variable of the same name somewhere else in your script.

This one checks whether a program is listening at a port. bash has a small trick for that: if you read from `/dev/tcp/ADDRESS/PORT`, it tries to make a connection. That isn't a real file. bash does it by itself. And `127.0.0.1` always means "this machine".
@run
check_port() {
  local name="$1" port="$2"
  if timeout 1 bash -c "</dev/tcp/127.0.0.1/$port" 2>/dev/null; then echo "$name: up"; else echo "$name: down"; return 1; fi
}
check_port ssh 22; check_port shop 9999 || echo "code was $?"
---
check_port() { ... } :: make a function with this name. What's in the braces is done when you use it
local name="$1" port="$2" :: its two arguments, with names that only count in here
timeout 1 :: give up after one second
bash -c "</dev/tcp/127.0.0.1/$port" :: try to connect to this port on this machine
return 1 :: end the function, with the exit code 1
check_port ssh 22 :: use it, like any command
|| echo "code was $?" :: if it failed, print its code
@see
`ssh: up`. Then `shop: down` and `code was 1`, because nobody is listening at port 9999.

You wrote the work once, and used it twice. And if you find a mistake in it, you only have to repair it in one place.

@step Go through a folder
Here's a pattern that you'll use in many scripts: go through all the files in a folder, and do something with some of them.

`for f in ./*` gives you one name after the other. Then there are three things to think of:

- There may be folders among them. So you check whether it's a normal file, and if not, `continue` skips to the next one.
- Some endings are written in capitals, such as `.JPG`. `${f,,}` is the name in small letters. So you only need one pattern.
- Names may have spaces. So there are quotes around `"$f"`, everywhere.
@run
mkdir -p ~/work/decisions/mix && cd ~/work/decisions/mix && touch A.JPG "b c.jpg" d.txt
for f in ./*; do
  [[ -f "$f" ]] || continue
  case "${f,,}" in
    *.jpg) echo "picture: $f" ;;
    *) continue ;;
  esac
done
---
mkdir -p ~/work/decisions/mix && cd ~/work/decisions/mix :: make a folder to practise in, and go there
touch A.JPG "b c.jpg" d.txt :: three empty files. One is in capitals, and one has a space in it
for f in ./* :: for each thing in this folder, call it f
[[ -f "$f" ]] || continue :: if it isn't a normal file, go on with the next
"${f,,}" :: the name in small letters. The file itself isn't renamed
*.jpg) echo "picture: $f" :: if it ends in .jpg, print it
*) continue :: everything else: go on with the next
@see
`picture: ./A.JPG` and `picture: ./b c.jpg`. The text file was skipped.

This is almost the whole solution of the first lab task. There you don't print the name, but move the file into a folder.

@step Wait, with an end
A script often has to **wait** for something: until a file appears, or until a service answers. So you look, and if it isn't there yet, you wait a moment and look again. That's a loop.

But what if it never comes? Then your script waits forever. And if it's a nightly job, it's still standing there in the morning. So a loop that waits always needs an **end**.

bash counts the seconds since it was started, in the variable `SECONDS`. So you work out when to stop: now, plus two seconds. The loop goes on as long as that time isn't reached. `break` leaves it earlier, if the file is there.
@run end=$((SECONDS + 2)); while (( SECONDS < end )); do [[ -e /tmp/never ]] && break; sleep 0.5; done; [[ -e /tmp/never ]] || echo "it didn't come"
end=$((SECONDS + 2)) :: the time to stop: two seconds from now
while (( SECONDS < end )); do ...; done :: as long as that time isn't reached, repeat
[[ -e /tmp/never ]] && break :: is the file there? Then leave the loop
sleep 0.5 :: wait half a second before you look again
[[ -e /tmp/never ]] || echo "it didn't come" :: afterwards: if it still isn't there, say so
@see
For two seconds nothing happens, and then `it didn't come`.

Don't forget the `sleep` in such a loop. Without it, the script would look a million times a second, and keep a whole core busy with waiting.

In a script of your own, you can write `exit 0` in place of `break`, and `exit 1` after the loop. Then the answer is in the exit code. That's the second lab task.

@step Is it a number?
People give your script all kinds of things. You ask for a number, and get "five", or nothing at all. If you calculate with that, you get a strange error, or worse, a wrong result. So **check first**.

You know how to describe what a text looks like: with a regular expression, from module 4. In `[[ ]]` there's a sign for it, `=~`. It asks "does this text fit that pattern?"

What's the pattern for a whole number? From the start to the end, only digits, and at least one: `^[0-9]+$`. Write it **without** quotes here. With quotes, bash would take it as plain text.
@run for x in 42 4x2 ""; do if [[ "$x" =~ ^[0-9]+$ ]]; then echo "[$x] is a number"; else echo "[$x] isn't"; fi; done
for x in 42 4x2 "" :: three values to test. The last one is empty
[[ "$x" =~ ^[0-9]+$ ]] :: does x consist of digits only, and at least one?
^ and $ :: the start and the end. Without them, 4x2 would fit too, because it has digits in it
@see
`[42] is a number`. The other two aren't, not even the empty one.

Now you can write at the top of a script: `[[ "$1" =~ ^[0-9]+$ ]] || { echo "usage: ..." >&2; exit 2; }`. Read it aloud: it's a number, **or else** print how to use it, and stop.

@watch YrE1Qg-Aw0Q :: If statements :: Learn Linux TV :: 1:13-22:00
Conditions, step by step, in useful scripts.
- What's the space between [ and the word for?
@watch HvzI7c3eK5k :: For loops :: Learn Linux TV :: 0:42-12:32
Lists, ranges and files.
- How do you loop over all .log files?
@watch 6inWQZLF50I :: Functions :: Learn Linux TV :: 0:43-9:38
Tidying up a script by giving its parts a name.
- Why must a function be written above its first use?
@watch R0tTsdQ_9Vw :: While loops :: Learn Linux TV :: extra
Waiting for something to happen.
- How do you make sure that a loop ends?

@read
## Conditions
`if COMMAND; then ... fi`. The command may be anything. Don't write `if [ $? -eq 0 ]` after a command. Put the command itself in the `if`.

Three kinds of brackets:

| | For | Notes |
| --- | --- | --- |
| `[ ]` | everywhere, also in `sh` | an ordinary command: needs quotes around variables, and spaces |
| `[[ ]]` | bash | no splitting, `&&` and `\|\|` inside, `==` with patterns, `=~` with a regular expression |
| `(( ))` | numbers | `<`, `>`, `==`, `%` as in other languages |

In bash scripts, use `[[ ]]` for text and files, and `(( ))` for numbers.

| Test | True if |
| --- | --- |
| `-e f`, `-f f`, `-d f` | exists, is a normal file, is a folder |
| `-s f` | isn't empty |
| `-r`, `-w`, `-x` | I may read, write, run it |
| `-z "$x"`, `-n "$x"` | is empty, isn't empty |
| `a -nt b` | a is newer than b |

## Loops
```
for f in /var/log/*.log; do
  [[ -e "$f" ]] || continue
  echo "$f"
done

for ((i = 1; i <= 5; i++)); do echo "$i"; done

until curl -fs localhost:8080/health; do sleep 1; done
```

These are the three other kinds of loops you'll see. The second one counts from 1 to 5. The third is the opposite of `while`: it repeats **until** the command works.

Look at the line with `-e` in the first one. What if there's no `.log` file at all? Then the star isn't replaced, and the loop runs once, with the text `/var/log/*.log` itself. There's no such file, so the line skips it.

`continue` goes to the next round, `break` leaves the loop.

**A loop that waits needs an end.** Otherwise a deployment hangs all night:

```
for try in {1..30}; do
  curl -fs localhost:8080/health && break
  sleep 1
done || exit 1
```

This looks right, and it has a mistake in it. Can you find it? If all 30 tries fail, the last command in the loop was `sleep`, and that one **worked**. So the loop counts as a success, and `|| exit 1` is never used. The script goes on as if the service had answered.

The cure is a function: `return 0` as soon as it works, and `return 1` after the loop.

## Functions
A function has its own `$1`, `$2` and `$#`. It gives back an exit code with `return`, and text by printing it: `now=$(timestamp)`.

Use `local` for all variables inside. Without it, they count for the whole script, and two functions that both use `i` will disturb each other.

If a script gets longer than a screen, this order is good: settings at the top, then the functions, and at the end a few short lines that use them. Then the end reads like a summary.

## Lists
A variable can hold a list of values, called an **array**:

```
names=()                      # an empty list
names+=("web")                # add one
names+=("data base")          # add another, with a space in it
for n in "${names[@]}"; do echo "$n"; done
echo "${#names[@]}"           # how many there are: 2
```

`"${names[@]}"` gives all of them, each kept whole. That's what you need if an option can be given several times: each time, add its value to the list. After that, go through the list.

@lab
@setup
mk $W/decisions
[ -e $W/decisions/.ready ] || { cd $W/decisions; mk in; for x in one.jpg two.JPG three.png notes.txt data.csv strange "with space.jpg"; do echo "$x" > "in/$x"; done; touch .ready; own $W/decisions; }
@task Sort by kind
Write `~/work/decisions/sort.sh FOLDER`. It moves pictures (`.jpg`, `.png`, in any case) into `FOLDER/pictures`, `.txt` and `.csv` into `FOLDER/texts`, and leaves all other files. Names can have spaces. Run on a folder **without** any pictures, it must not make a folder `pictures`. If FOLDER doesn't exist: a message, and code 1.
@hint The loop from Start does most of it. In each choice of case, set a variable to pictures or texts.
@hint Make the target folder only when you're about to move something.
@check
f $W/decisions/sort.sh; T=/tmp/dt; rm -rf $T; mk $T/a $T/b; touch $T/a/{1.jpg,2.PNG,"a b.JPG",x.txt,y.csv,z}; touch $T/b/{q.txt,k}
st "bash ~/work/decisions/sort.sh $T/a" >/dev/null || no "It ends with an error on a good folder."
[ "$(ls $T/a/pictures 2>/dev/null | wc -l)/$(ls $T/a/texts 2>/dev/null | wc -l)" = 3/2 ] && [ -f $T/a/z ] || no "My test folder wasn't sorted right. It had 3 pictures (one with a space), 2 texts and 1 other."
st "bash ~/work/decisions/sort.sh $T/b" >/dev/null 2>&1; [ ! -e $T/b/pictures ] && [ -f $T/b/texts/q.txt ] || no "For a folder without pictures, there should be no folder pictures."
st "bash ~/work/decisions/sort.sh $T/none" >/dev/null 2>&1; [ $? = 1 ] || no "For a folder that doesn't exist, the code should be 1."
@solve
cat > ~/work/decisions/sort.sh <<'X'
#!/bin/bash
dir="$1"
[[ -d "$dir" ]] || { echo "sort.sh: no such folder: $dir" >&2; exit 1; }
for f in "$dir"/*; do
  [[ -f "$f" ]] || continue
  case "${f,,}" in
    *.jpg|*.png) to=pictures ;;
    *.txt|*.csv) to=texts ;;
    *) continue ;;
  esac
  mkdir -p "$dir/$to" && mv -- "$f" "$dir/$to/"
done
exit 0
X
@task Wait, but not forever
Write `~/work/decisions/waitfor.sh FILE SECONDS`. It checks twice a second or so whether FILE exists. As soon as it does, it ends with 0. If it doesn't appear in time, it prints a message to stream 2 and ends with 1.
@hint It's the waiting loop from Start, with $1 and $2 in it, exit 0 inside and exit 1 after it.
@timeout 40
@check
f $W/decisions/waitfor.sh; rm -f /tmp/wf; (sleep 1.2; touch /tmp/wf) & s=$SECONDS; st 'bash ~/work/decisions/waitfor.sh /tmp/wf 6' >/dev/null 2>&1 || no "The file appeared after a second, and the script said no."
[ $((SECONDS - s)) -le 4 ] || no "It waited longer than necessary."
rm -f /tmp/wf; s=$SECONDS; o="$(st 'bash ~/work/decisions/waitfor.sh /tmp/wf 2 2>/dev/null')"; c=$?; [ $c = 1 ] || no "If the file never comes, the code should be 1. It was $c."
[ $((SECONDS - s)) -le 5 ] || no "It didn't stop in time."; [ -z "$o" ] || no "The message should go to stream 2."
@solve
cat > ~/work/decisions/waitfor.sh <<'X'
#!/bin/bash
file="$1"; end=$((SECONDS + $2))
while (( SECONDS <= end )); do
  [[ -e "$file" ]] && exit 0
  sleep 0.4
done
echo "waitfor: $file didn't appear in $2 seconds" >&2
exit 1
X

@quiz
@q What does `if` really look at?
* The exit code of the command after it
- The text that the command prints
- Whether the command exists
- The value of $1
= That's why `if grep -q ...` works.

@q In bash, `[[ 10 > 9 ]]` is false. Why?
* Inside [[ ]] the sign > compares as text
- 10 is smaller than 9
- > makes a file there
- Numbers need quotes
= Use (( 10 > 9 )) or [[ 10 -gt 9 ]].

@q Type a bash test (with double brackets) that's true if the folder in $dir exists.
~ \[\[ -d "?\$(dir|\{dir\})"? \]\]
! [[ -d "$dir" ]]
= -d: is it a folder.

@q `for f in *.log; do echo "$f"; done` runs in a folder without logs. What's printed?
* *.log
- Nothing
- An error
- All files
= A pattern without a match stays as it is. Test with -e, or set nullglob.

@q Why `local` inside functions?
* Otherwise the variable is global and can overwrite one with the same name
- It's faster
- Functions don't work without it
- To export it
= Two functions that both use i would disturb each other.

@remember
- `if` looks at an exit code. `[[ ]]` for text and files, `(( ))` for numbers.
- Every loop that waits needs an end.
- Functions with `local`, and a `main` at the bottom.

@lesson robust :: Scripts you can trust :: 50
@goals
- Stop at the first error, and tidy up
- Make a script that can be run twice
- Explain what `set -euo pipefail` does, and where it doesn't help
@big A good script stops when something is wrong, leaves nothing half-done, and gives the same result when it runs again.
@like A careful mechanic. They stop if a part doesn't fit, clean up their tools, and never tighten a bolt twice.
@words
strict mode :: set -euo pipefail: stop at errors and at missing variables
idempotent :: running it twice has the same result as running it once
atomic :: happens completely or not at all
race condition :: the result depends on who's faster

@step What goes wrong by itself
When you type commands by hand, you see at once if one of them fails, and you stop. A script doesn't. bash simply goes on with the next line, whatever happened before. Most people don't know that, and it's the reason for the worst accidents.

Look at this script. It wants to go into a folder, and then clean up there. But the folder doesn't exist. So `cd` fails. And what does the next line do?

`printf` writes the script into a file. Each `\n` is a new line.
@run printf '#!/bin/bash\ncd /nope\necho "now cleaning $(pwd)"\n' > ~/work/bad.sh; bash ~/work/bad.sh; echo "code: $?"
printf '...' > ~/work/bad.sh :: write a script with three lines
cd /nope :: its second line: go into a folder that doesn't exist
echo "now cleaning $(pwd)" :: its third line: say where we are
bash ~/work/bad.sh; echo "code: $?" :: run it, and look at its exit code
@flags fails
@see
An error from `cd`. Then `now cleaning /home/student`. That's **your home folder**! And at the end `code: 0`, so it even says that all went well.

Here it's only an `echo`. Now imagine `rm -rf *` in its place.

@step Strict mode
One line at the top of the script changes all that. Many people write it into every script they make, and you should too:

`set -euo pipefail`

It's three switches in one:

- `-e` (*error*): stop as soon as a command fails
- `-u` (*unset*): stop if a variable is used that was never set. That finds typing mistakes
- `-o pipefail`: if any part of a pipeline fails, the whole pipeline fails. You know this one from module 4

Here's the same script once more, with this line. Then there's a second, very short one with a typing mistake in the name of a variable.
@run printf '#!/bin/bash\nset -euo pipefail\ncd /nope\necho "now cleaning"\n' > ~/work/good.sh; bash ~/work/good.sh; echo "code: $?"; bash -c 'set -u; echo "hello $nmae"'
printf '...' > ~/work/good.sh :: the same script, with the line for strict mode
bash ~/work/good.sh; echo "code: $?" :: run it, and look at its exit code
bash -c 'set -u; echo "hello $nmae"' :: a tiny script with a typing mistake: nmae, and not name
@flags fails
@see
This time there's only the error, and `code: 1`. It never got to the cleaning.

Then `nmae: unbound variable`. Unbound means: nobody ever gave it a value. Without `-u`, it would have said `hello ` with nothing behind it, and you'd have searched for an hour.

@step Never half a file
Your script writes a report, and that takes ten seconds. What if somebody reads the file after five? They get half of it. And what if the script crashes in the middle? Then the good report from yesterday is gone, and there's only half of a new one.

The trick is to write into a **temporary** file first. When it's finished, you move it into place. A move within one folder happens in a single step: either it's done, or it isn't. So everybody sees the old report or the new one, and never half. The word for that is **atomic**.

`mktemp` makes an empty file with a random name. The `X`s are replaced by random characters.
@run cd ~/work && tmp=$(mktemp ./report.XXXXXX) && { date; df -h /; } > "$tmp" && mv "$tmp" report.txt && head -2 report.txt
tmp=$(mktemp ./report.XXXXXX) :: make a temporary file, right here in this folder, and keep its name in tmp
{ date; df -h /; } > "$tmp" :: run two commands, and write the output of both into that file
mv "$tmp" report.txt :: only when it's finished: put it in place, in one step
head -2 report.txt :: look at the first two lines
@see
The date, and the first line of the table from `df`.

All the parts are joined with `&&`. So if anything fails on the way, the `mv` never happens, and the old report stays.
@ask Why is the temporary file in the same folder, and not in /tmp?
* /tmp may be another disk, and then mv is a copy, not one step
- /tmp is too small
- It's easier to find
= Within one disk, mv only changes the name. To another disk, it has to copy all the contents first.

@step Safe to run twice
A script stops in the middle, because the network was gone. You repair that, and run it again. What happens with the things it had already done the first time? `mkdir` fails, because the folder is there. And `echo ... >> file` adds the same line a second time.

A good script doesn't mind. You can run it as often as you like, and the result is always the same. You've met the word for that: **idempotent**.

The trick is to think in another way. Don't say what should be **done**. Say how it should **be**. So not "add this line", but "this line should be in there". If it's there already, there's nothing to do.

This loop wants to add the same line three times.
@run cd ~/work && rm -f conf && for i in 1 2 3; do grep -qxF 'port=80' conf 2>/dev/null || echo 'port=80' >> conf; done; cat conf; mkdir -p data; mkdir -p data; ln -sfn data current; ln -sfn data current; echo "code: $?"
rm -f conf :: start without the file
for i in 1 2 3; do ...; done :: do this three times
grep -qxF 'port=80' conf 2>/dev/null :: is there a line that's exactly this? -x is the whole line, and -F is plain text
|| echo 'port=80' >> conf :: or else: add it
mkdir -p data; mkdir -p data :: make a folder, twice. With -p that's no error
ln -sfn data current; ln -sfn data current :: make a link, twice. With -sfn it's simply replaced
@see
`port=80`, only once, although the loop ran three times. And `code: 0`: none of the repeated commands has failed.

`grep -qxF LINE FILE || echo LINE >> FILE` is worth remembering. You'll need it in the second lab task.

@step Take a path apart
Scripts often get a whole path, such as `/srv/class/reports/2026`, and need only a **part** of it: just the name at the end, or just the folder before it.

There are two commands for that. `dirname` gives you the folder, and `basename` gives you the last part.

bash can also do it by itself, and cut something off a variable:

- `${p##*/}` cuts from the **front**, up to the last `/`
- `${x%...}` cuts something off the **end**

To remember which is which: on an English keyboard, `#` is to the left of `$`, and `%` is to the right of it. So `#` cuts on the left, and `%` on the right.
@run p="/srv/class/reports/2026 final"; dirname "$p"; basename "$p"; echo "${p##*/}"; echo "${p##* }"; x="91%"; echo "${x%\%}"
p="/srv/class/reports/2026 final" :: a path with a space in it
dirname "$p" :: the folder it's in
basename "$p" :: the last part
"${p##*/}" :: cut off everything up to the last slash. It's the same as basename
"${p##* }" :: cut off everything up to the last space
"${x%\%}" :: cut off one percent sign at the end. The backslash says that it's a real one
@see
`/srv/class/reports`, then `2026 final` twice, then `final`, and `91`.

Here's what you need it for. In module 3 you packed a folder with `tar -C`, which goes to the folder **above** it first. In a script you only have the whole path. So you write: `tar -czf out.tar.gz -C "$(dirname "$p")" "$(basename "$p")"`. The lab begins with just that.

@watch kgII-YWo3Zw :: The Missing Semester, lecture 2: a script with errors, and how to find them :: MIT :: 12:23-17:12
A script that handles files that might not have what it looks for.
- Where do they send the output of grep, and why?
@watch 6N4RNPRx0xs :: Exit codes in longer scripts :: Learn Linux TV :: 7:48-27:14
A script that decides after each step.
- Why does the order of the steps matter?
@read
## Strict mode, honestly
`set -euo pipefail` is a good start, and it isn't magic. `-e` does **not** stop the script when a command fails

- in a condition: `if cmd`, `cmd && other`, `cmd || other`, `! cmd`
- in a function that's called from a condition. There, `-e` is off for everything inside
- inside `local x=$(cmd)`: the code of `local` counts, and that's 0. Write two lines

So use it, and still check the important steps yourself:

```
cd "$dir" || exit 1
pg_dump shop > "$tmp" || { echo "dump failed" >&2; exit 1; }
[[ -s "$tmp" ]] || { echo "dump is empty" >&2; exit 1; }
```

Here `pg_dump` stands for any command that reads out a database. What matters is the third line: even if it reports no error, look whether the file really has something in it.

And some failures are fine. `grep` ends with 1 if it finds nothing, and with `-e` that would stop your script. Then write `grep -c x file || true`. It means "or else, never mind".

## Tidy up
```
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
```

This comes right after making it. Then you can't forget it, wherever the script ends.

Never use a fixed name such as `/tmp/backup`. If the script runs twice at the same time, the two would write into the same file. And everybody may write to `/tmp`, so somebody else could have put something there before you.

## Idempotent
Scripts get run twice: after an error, by a colleague, by a tool that isn't sure. Describe the **state** you want, not the **action**:

| Action (bad twice) | State (safe twice) |
| --- | --- |
| `mkdir x` | `mkdir -p x` |
| `ln -s a b` | `ln -sfn a b` |
| `useradd shop` | `id shop &>/dev/null \|\| useradd shop` |
| `echo line >> f` | `grep -qxF line f \|\| echo line >> f` |

Keep this idea in mind. In later stages you'll learn tools that set up whole servers, such as Ansible, Terraform and Kubernetes. All of them are built on it: you describe how things should be, and the tool works out what's still to be done.

## Only one at a time
```
exec 9>/run/lock/backup.lock
flock -n 9 || { echo "already running" >&2; exit 1; }
```

What if the backup from last night is still running when the next one starts? This prevents it. The first line opens a file, and gives it the number 9. (You know 0, 1 and 2. Your script may open more.) Then `flock` puts a lock on it. If somebody else already has the lock, it fails, and the script ends.

When the script is over, the kernel takes the lock away by itself, even after a `kill -9`. That's better than a lock file that you make with `touch`. You saw in module 8 how that one stays behind.

## Check before you change
A good order for any script that changes a system: check the arguments, check that everything needed is there, make a backup, change, **test the result**, and go back if the test fails. A `--dry-run` option that only says what would happen is worth its ten lines.

@lab
@setup
mk $W/robust /srv/notes; [ -e /srv/notes/a.txt ] || echo one > /srv/notes/a.txt; chmod 755 /srv/notes
@task A backup you can trust
Write `~/work/robust/backup.sh SOURCE TARGETDIR`. It packs SOURCE into `TARGETDIR/backup-YYYY-MM-DD.tar.gz` (today's date). It creates TARGETDIR if needed. If SOURCE doesn't exist, it ends with a code other than 0, and leaves **nothing** in TARGETDIR. It writes to a temporary file first and then moves it. Running it twice on one day is fine. Its paths may have spaces. Afterwards there's exactly one file for today, and nothing temporary.
@hint Check the source before you make anything. Put the temporary file into TARGETDIR.
@hint A trap removes the temporary file if something fails: trap 'rm -f "$tmp"' EXIT.
@hint dirname and basename, as in the last step of Start, let tar pack SOURCE with a short path.
@check
f $W/robust/backup.sh; T="/tmp/bk t"; rm -rf "$T"; mkdir -p "$T"; chown student "$T"; D=$(date +%F); mk "$T/my src"; echo hi > "$T/my src/file one"; own "$T"
st 'bash ~/work/robust/backup.sh "/tmp/bk t/my src" "/tmp/bk t/out"' >/dev/null 2>&1 || no "It fails with a good source (with spaces in the paths)."
tar -tzf "$T/out/backup-$D.tar.gz" 2>/dev/null | grep -q 'file one' || no "I can't find the file in backup-$D.tar.gz."
st 'bash ~/work/robust/backup.sh "/tmp/bk t/my src" "/tmp/bk t/out"' >/dev/null 2>&1 || no "The second run on the same day fails."
[ "$(ls -A "$T/out" | wc -l)" = 1 ] || no "There should be exactly one file in the target: $(ls -A "$T/out" | xargs)"
st 'bash ~/work/robust/backup.sh /tmp/nope "/tmp/bk t/out2"' >/dev/null 2>&1 && no "With a missing source it still says success."
[ -z "$(ls -A "$T/out2" 2>/dev/null)" ] || no "After a failure, something was left in the target."
grep -q mktemp $W/robust/backup.sh && grep -Eq '\bmv\b' $W/robust/backup.sh || no "Write to a temporary file first, and then move it."
@solve
cat > ~/work/robust/backup.sh <<'X'
#!/bin/bash
# backup.sh SOURCE TARGETDIR
set -euo pipefail
[[ $# -eq 2 ]] || { echo "usage: backup.sh SOURCE TARGETDIR" >&2; exit 2; }
src="$1" dir="$2"
[[ -e "$src" ]] || { echo "backup: no such source: $src" >&2; exit 1; }
mkdir -p "$dir"
tmp=$(mktemp "$dir/.tmp.XXXXXX")
trap 'rm -f "$tmp"' EXIT
tar -czf "$tmp" -C "$(dirname "$src")" "$(basename "$src")"
gzip -t "$tmp"
mv "$tmp" "$dir/backup-$(date +%F).tar.gz"
X
@task Run it twice
`~/work/robust/setup.sh` sets up a folder for a shop, but it fails the second time, and one line is added again each time. Change it so that it can be run as often as you like, with the same result.
@setup
[ -e $W/robust/setup.sh ] || { cat > $W/robust/setup.sh <<'X'
#!/bin/bash
set -e
base="$1"
mkdir "$base"
mkdir "$base/data"
ln -s data "$base/current"
echo "port=8080" >> "$base/shop.conf"
echo ready
X
own $W/robust; }
@check
T=/tmp/su; rm -rf $T; for i in 1 2 3; do st "bash ~/work/robust/setup.sh $T" >/dev/null 2>&1 || no "Run number $i fails."; done
[ "$(cat $T/shop.conf)" = "port=8080" ] || no "shop.conf should have the line exactly once."
[ "$(readlink $T/current)" = data ] && [ -d $T/data ] || no "current should still point to data."
[ -z "$(ls -A $T/data)" ] || no "Something ended up inside data: $(ls -A $T/data)"
rm -rf $T
@solve
cat > ~/work/robust/setup.sh <<'X'
#!/bin/bash
set -e
base="$1"
mkdir -p "$base/data"
ln -sfn data "$base/current"
grep -qxF "port=8080" "$base/shop.conf" 2>/dev/null || echo "port=8080" >> "$base/shop.conf"
echo ready
X

@quiz
@q What does `set -u` find?
* Variables that were never set, such as typos
- Unused variables
- Unknown users
- Upper-case names
= echo "$nmae" stops the script, and doesn't print an empty line.

@q With set -e: `if ! backup; then ...`. The third command inside the function backup fails. What happens?
* The function goes on, because -e is off inside a condition
- The script stops at once
- The function starts again
- bash prints a warning
= This surprises even experts. Check important steps yourself.

@q Why write to a temporary file and then mv?
* Readers never see a half-written file
- It's faster
- It saves space
- mv makes a backup
= The rename is atomic.

@q Which one is idempotent?
* mkdir -p /srv/shop
- echo x >> file
- useradd shop
- mv a b
= It gives the same result however often it's run.

@q Type the line that removes the folder in $tmp when the script ends, however it ends.
~ trap ['"]rm -(rf|fr|r) (-- )?\\?"?\$\{?tmp\}?\\?"?['"] EXIT
! trap 'rm -rf "$tmp"' EXIT
= Put it right after mktemp.

@remember
- `set -euo pipefail`, and still check the important steps.
- mktemp, `trap ... EXIT`, then `mv` into place.
- Describe the state you want, and the script can run twice.

@lesson debug :: Finding mistakes :: 45
@goals
- Find a bug with a method and not by guessing
- Use `bash -n`, `set -x` and shellcheck
- Write a small test for a script
@big Debugging is a search. You make the place where the mistake can be smaller with each step, until it has nowhere to hide.
@like Looking for a leak in a long pipe. You check the middle. Dry? Then it's in the second half. Check the middle of that.
@words
bug :: a mistake in a program
reproduce :: make the problem happen on purpose
hypothesis :: a guess that you can test
linter :: a program that reads your code and points out suspicious places

@step Check the grammar
`-n` reads a script without running it.
@run printf '#!/bin/bash\nif [ -f x ]; then\n  echo yes\n' > ~/work/half.sh; bash -n ~/work/half.sh; echo "code $?"
bash -n :: only check the grammar
@flags fails
@see
*unexpected end of file*. The `fi` is missing. The line number points to where bash noticed it, and that's often below the real mistake.

@step Let someone read it
`shellcheck` knows hundreds of usual mistakes, and explains each.
@run printf '#!/bin/bash\nfor f in $(ls *.txt); do\n  rm $f\ndone\ncd $1\nrm -rf old\n' > ~/work/risky.sh; shellcheck ~/work/risky.sh
SC2045, SC2086, SC2164 :: numbers of the mistakes. Each has a page in the wiki
@flags fails
@see
Several warnings: a loop over `ls`, missing quotes, and `cd ... || exit`. It's like having an experienced colleague look at it for free.

@step Watch it run
`-x` prints each command with its real values. `PS4` adds the line number.
@run
cat > ~/work/sum.sh <<'X'
#!/bin/bash
total=0
for n in 5 08 3; do
  total=$((total + n))
done
echo "total: $total"
X
PS4='line $LINENO: ' bash -x ~/work/sum.sh
---
bash -x :: print each command as it runs
PS4 :: what to print in front of each
@flags fails
@see
It stops at `08`: *value too great for base*. A number with a 0 in front is read as octal, and 8 isn't an octal digit. Without `-x` you'd wonder for a long time.
@ask Your script works on Monday to Friday and fails on the 8th and 9th of a month. What do you suspect now?
* A date with a leading zero in a calculation
- cron
- The weather
= Write $((10#$day)) to force the normal counting: 10# means "in tens". Try it: echo $((10#08 + 1)) prints 9.

@step Write a test
A few lines that prove it works, and keep proving it.
@run
cat > ~/work/test.sh <<'X'
#!/bin/bash
ok() { if [[ "$2" == "$3" ]]; then echo "ok   $1"; else echo "FAIL $1: wanted [$3], got [$2]"; fail=1; fi; }
ok "basename" "$(basename /a/b.txt)" "b.txt"
ok "upper case" "$(echo abc | tr a-z A-Z)" "ABC"
ok "a wrong one" "$((2 + 2))" "5"
exit "${fail:-0}"
X
bash ~/work/test.sh; echo "code $?"
---
ok NAME RESULT EXPECTED :: a function: compare, and say which one failed
"${fail:-0}" :: the value of fail, or 0 if it was never set
@flags fails
@see
Two *ok*, one *FAIL* with what was expected and what came out, and `code 1`. That's all a test is.

@watch 28Ygo05cLmo :: Linting and improving your scripts with ShellCheck :: Nick Janetakis :: 1:20-12:47
He runs it on a broken script, and goes through every warning.
- Which warning would you have missed?
@watch 8VYT9TcUmKs :: The Missing Semester: debugging :: MIT :: 0:11-24:36
Methods that work for any language.
- What does "rubber duck debugging" mean, and why does it work?

@read
## A method
1. **Reproduce it.** Find the shortest way to make it happen each time. A bug you can't repeat can't be tested.
2. **Read the message.** All of it, from the first line. People skip this more than anything else.
3. **Say what you expected, and what you got.** One sentence each. Quite often the answer appears while you write it.
4. **Make the place smaller.** What has changed since it last worked? Is the value still right in the middle of the script? Cut the input in half.
5. **Guess, and test that guess.** "If the variable is empty here, then this `echo` will show it." One change at a time.
6. **Repair the cause,** not the symptom. Then take your changes for debugging out again.
7. **Write a test,** so that it never comes back.

What beginners do instead is change something, run it, change something else, run it. After ten rounds nobody knows what helped.

## Tools
| Tool | Finds |
| --- | --- |
| `bash -n` | broken grammar |
| `shellcheck` | known traps |
| `bash -x`, `set -x` ... `set +x` | what really ran, for all or for a part |
| `declare -p name` | exactly what's in a variable, with its kind |
| `printf '%q\n' "$x"` | hidden characters: spaces at the end, `\r` |
| `trap 'echo "failed in line $LINENO" >&2' ERR` | where it stopped |
| `strace` | which file or permission |

## Usual suspects in bash
- a missing quote, and a name with a space
- a space around `=`: `x = 5` runs the command `x`
- no space after `[`
- Windows line endings
- a variable changed in a pipe's child shell
- a leading zero
- `=` in `[ ]` against `-eq`
- a relative path, and another folder

## Tests
For tools you'll keep, use a real test program such as **bats**. But ten lines like in the last step are far better than nothing. Test the normal case, the empty case, an odd name, and wrong use.

`shellcheck` and your tests belong in your CI pipeline, so nobody can forget them. You'll build that in the third year.

## Know when to stop using bash
Bash is right for joining programs and moving files. If you need nested data, lots of calculation, or more than about 100 lines, use Python. It's no defeat to switch. It's judgement.

@lab
@setup
mk $W/debug
[ -e $W/debug/.ready ] || {
cat > $W/debug/invoice.sh <<'X'
#!/bin/bash
# invoice.sh FILE: adds up "name,price" lines and prints the total
file=$1
total = 0
while IFS=, read -r name price; do
  total=$((total + price))
done < $file
if [ $total -gt 100]; then
  echo "large invoice"
fi
echo "total: $total"
X
printf 'pen,08\npaper roll,12\nlamp,95\n' > "$W/debug/march invoice.csv"
cat > $W/debug/clean.sh <<'X'
#!/bin/bash
cd $1
for f in $(ls *.tmp); do
rm $f
done
echo "removed the temporary files"
X
touch $W/debug/.ready; own $W/debug; }
@task Four mistakes
`~/work/debug/invoice.sh` should add up a file such as `march invoice.csv` and print `large invoice` and `total: 115`. It has four mistakes. Find and repair them.
@hint Run shellcheck first. It finds three of them.
@hint 08 is the fourth, the same trap as in Start. $((total + 10#$price))
@check
o="$(st 'bash ~/work/debug/invoice.sh ~/work/debug/"march invoice.csv" 2>&1')"; [ "$o" = "$(printf 'large invoice\ntotal: 115')" ] || no "It prints: $o"
printf 'a,1\nb,2\n' > /tmp/i2; [ "$(st 'bash ~/work/debug/invoice.sh /tmp/i2 2>&1')" = "total: 3" ] || no "For a small invoice of 1 and 2, it doesn't print only: total: 3"
@solve
cat > ~/work/debug/invoice.sh <<'X'
#!/bin/bash
# invoice.sh FILE: adds up "name,price" lines and prints the total
file="$1"
total=0
while IFS=, read -r _ price; do
  total=$((total + 10#$price))
done < "$file"
if [ "$total" -gt 100 ]; then
  echo "large invoice"
fi
echo "total: $total"
X
@task Make it clean
`~/work/debug/clean.sh FOLDER` removes `.tmp` files, but it's dangerous: with a wrong folder it cleans the one you're in. Repair it, until `shellcheck` has nothing to say, names with spaces work, and a wrong folder removes nothing and ends with a code other than 0.
@hint cd -- "$1" || exit 1, and a loop over ./*.tmp
@check
shellcheck $W/debug/clean.sh >/dev/null 2>&1 || no "shellcheck still finds something."
T=/tmp/cl; rm -rf $T; mk $T/a $T/here; touch "$T/a/one two.tmp" $T/a/x.tmp $T/a/keep.txt $T/here/precious.tmp; own $T
( cd $T/here && su student -c 'bash ~/work/debug/clean.sh /tmp/cl/wrong' ) >/dev/null 2>&1 && no "With a wrong folder it says success."
[ -e $T/here/precious.tmp ] || no "With a wrong folder, it removed files in the current one!"
st 'bash ~/work/debug/clean.sh /tmp/cl/a' >/dev/null 2>&1 || no "It fails on a good folder."
[ "$(ls -A $T/a)" = keep.txt ] || no "In my test folder only keep.txt should be left: $(ls -A $T/a | xargs)"
st 'bash ~/work/debug/clean.sh /tmp/cl/a' >/dev/null 2>&1 || no "It fails when there's nothing to remove."
@solve
cat > ~/work/debug/clean.sh <<'X'
#!/bin/bash
cd -- "$1" || exit 1
for f in ./*.tmp; do
  if [ -e "$f" ]; then rm -- "$f"; fi
done
echo "removed the temporary files"
X

@quiz
@q What's the first step with a bug that "sometimes" happens?
* Find a way to make it happen each time
- Rewrite the script
- Add more memory
- Ask for sudo
= Without that, you can't tell whether your repair works.

@q Type the command that shows each line of job.sh with its real values while it runs.
~ (ba)?sh -x (\./)?job\.sh
! bash -x job.sh
= Or put set -x and set +x around the part you suspect.

@q `x = 5` gives "x: command not found". Why?
* With spaces, bash takes x as a command
- x is reserved
- 5 needs quotes
- It must be a capital X
= No spaces around = when you set a variable.

@q What does shellcheck NOT tell you?
* Whether your script does what you wanted
- Missing quotes
- cd without a check
- Unused variables
= It knows bash, but not your intention. That's what tests are for.

@q $((08 + 1)) fails. What helps?
* $((10#08 + 1))
- $((08.0 + 1))
- "08" + 1
- sudo
= A leading zero means octal. 10# says: count normally.

@remember
- Reproduce, read, make it smaller, one guess at a time, then a test.
- `bash -n`, `shellcheck`, `bash -x`.
- More than 100 lines, or nested data: use Python.

@solo A disk watcher
Write `~/work/solo/diskwatch.sh LIMIT < table`. It reads lines like `/srv/data 91%` from standard input (path, a space, percent) and prints `WARN PATH PERCENT` for each at or above LIMIT, in the given order. It ends with 0 if there was none, with 1 if there was at least one, and with 2 (usage message to stream 2) if LIMIT is missing or isn't a whole number. Paths may have spaces. `shellcheck` must be satisfied.
@setup mk $W/solo
@check
f $W/solo/diskwatch.sh; shellcheck $W/solo/diskwatch.sh >/dev/null 2>&1 || no "shellcheck finds something."
l=$(( ${SEED:-5} % 20 + 60 )); printf '/ 12%%\n/srv/my data %s%%\n/var 100%%\n/home %s%%\n' $l $((l-1)) > /tmp/dw
o="$(st "bash ~/work/solo/diskwatch.sh $l < /tmp/dw")"; c=$?; [ "$o" = "$(printf 'WARN /srv/my data %s\nWARN /var 100' $l)" ] || [ "$o" = "$(printf 'WARN /srv/my data %s%%\nWARN /var 100%%' $l)" ] || no "With the limit $l and the file /tmp/dw, I got: $o"
[ $c = 1 ] || no "With warnings, the code should be 1. It was $c."
o="$(printf '/ 5%%\n' | su student -c 'bash ~/work/solo/diskwatch.sh 80')"; c=$?; [ "$c$o" = 0 ] || no "Without warnings: no output and code 0."
for a in "" abc 5.5; do st "bash ~/work/solo/diskwatch.sh $a < /dev/null" >/dev/null 2>&1; [ $? = 2 ] || no "With the limit '$a' the code should be 2."; done
@solve
cat > ~/work/solo/diskwatch.sh <<'X'
#!/bin/bash
limit="${1:-}"
if ! [[ "$limit" =~ ^[0-9]+$ ]]; then
  echo "usage: diskwatch.sh LIMIT < table" >&2
  exit 2
fi
code=0
while IFS= read -r line; do
  pct="${line##* }"; pct="${pct%\%}"
  if (( 10#$pct >= limit )); then
    echo "WARN ${line% *} $pct"
    code=1
  fi
done
exit "$code"
X

@exam
@q A script has `local out=$(false)` in a function, with set -e. Does it stop?
* No, because the exit code of local counts, and that's 0
- Yes, always
- Only in sh
- Only as root
= Write local out; out=$(false).

@q What does `printf '%q\n' "$x"` help with?
* Seeing hidden characters in a variable
- Printing in quotes for the user
- Calculating
- Asking a question
= It shows a \r or a space at the end that you'd never notice otherwise.

@q A deployment script is stopped in the middle and started again. What property do you want it to have?
* Idempotent
- Interactive
- Recursive
- Compressed
= A second run brings it to the same end, wherever the first one stopped.

@q Type the bash line that switches on strict mode with all three protections.
~ set -(euo|ueo) pipefail
~ set -o errexit -o nounset -o pipefail
! set -euo pipefail
= Stop at errors, at unset variables, and at failures inside pipelines.

@q A script reads `for h in $(cat hosts)`. hosts has the line `web 1`. What does the loop get?
* Two rounds: web and 1
- One round: web 1
- An error
- One round per file
= The unquoted output is split at spaces. Use while IFS= read -r.
