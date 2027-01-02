@module scripting :: Bash scripting and automation
From one line you typed to a program others can rely on, which runs by itself at night.
@goals
- Write scripts with arguments, tests, loops and functions
- Make them fail loudly and early, and safe to run twice
- Debug a script with a method, and check it with shellcheck
- Let the server run it on a schedule, with cron and timers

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

First a folder for this lesson.
@run mkdir -p ~/work/first && cd ~/work/first
mkdir -p ~/work/first && cd ~/work/first :: make a folder for this lesson, and go there
@see
Your prompt ends in `~/work/first$`.
@then The smallest script
Two lines: which program should read it, and one command.
@run
cat > greet.sh <<'X'
#!/bin/bash
echo "Hello."
X
---
cat > greet.sh <<'X' :: write the lines up to the X into the file greet.sh
#!/bin/bash :: always the first line: run this file with bash
echo "Hello." :: the only command in it
@see
Nothing. The script is written.
@then Allow it to run
A new file is only text until you say that it may be run.
@run chmod +x greet.sh
chmod +x greet.sh :: allow the file to be run as a program
@see
Nothing, so it worked.
@then Run it
Say where it is. The `./` means: here, in this folder.
@run ./greet.sh
./greet.sh :: run the file greet.sh in this folder
@see
`Hello.`
@then Put a blank in it
What makes a script really useful is a **blank** in it, like in a recipe: "take ___ eggs". You fill in the blank when you run it. What you write behind the script's name is called an **argument**. Inside the script, `$1` stands for the first one.
@run
cat > greet.sh <<'X'
#!/bin/bash
name="$1"
echo "Hello, $name. You are in $(pwd)."
X
---
name="$1" :: take the first argument, and give it a better name
$(pwd) :: the output of pwd, so the folder you're in
@see
Nothing. The new version has replaced the old one. It may still be run.
@then Fill in the blank
Say whom it should greet.
@run ./greet.sh Ada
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

Start without the check. This script shows how big a folder is.
@run
cat > ~/work/first/size.sh <<'X'
#!/bin/bash
du -sh -- "$1"
X
---
du -sh -- "$1" :: the size of this folder: only the sum (-s), easy to read (-h)
the -- :: after this there are no more options. So a folder whose name begins with a dash works too
@see
Nothing. The script is written.
@then Call it the wrong way
Forget the argument, as your colleague will.
@run bash ~/work/first/size.sh
bash ~/work/first/size.sh :: run it, and give it nothing
@flags fails
@see
A strange complaint from `du` about an empty name. Nobody can tell from that what the script wants.
@then Check first
Such a line is called a **usage message**: it says how the script should be used. It goes to the way out for errors, `>&2`. And the script ends with the code **2**, which means "you called me in the wrong way".

`$#` is the number of arguments. To compare numbers in square brackets, you use letters: `-eq` is equal, `-ne` is not equal, `-gt` is greater than, and `-lt` is less than.
@run
cat > ~/work/first/size.sh <<'X'
#!/bin/bash
if [ $# -ne 1 ]; then
  echo "usage: size.sh FOLDER" >&2
  exit 2
fi
du -sh -- "$1"
X
---
if [ $# -ne 1 ]; then ... fi :: if the number of arguments isn't 1, then do this
echo "usage: size.sh FOLDER" >&2 :: say how it should be called, as an error message
exit 2 :: stop here, with the code 2
@see
Nothing. The better version is written.

The lines inside the `if` are moved in by two spaces. bash doesn't care, but people do. You can see at once what belongs together.

@then The wrong way again
What does it say now?
@run bash ~/work/first/size.sh; echo "code $?"
bash ~/work/first/size.sh :: run it without an argument
@see
`usage: size.sh FOLDER` and `code 2`. Now everybody knows what to do.
@then And the right way
Give it a folder.
@run bash ~/work/first/size.sh /srv/class
/srv/class :: the one argument it wants
@see
The size of `/srv/class`.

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

Look at just that, in a tiny script.
@run bash -c 'n="${1:-3}"; echo "n is $n"'
bash -c '...' :: run this as a small script
n="${1:-3}" :: the first argument, or 3 if there's none
@see
`n is 3`. Nobody gave it a number, so it took the default.
@then In a real script
This script shows the people with the highest salaries. The first argument is the file, and the second is how many.
@run
cat > ~/work/first/longest.sh <<'X'
#!/bin/bash
file="$1"
n="${2:-3}"
sort -t, -k5,5nr "$file" | head -n "$n" | cut -d, -f2,5
X
---
file="$1" :: the first argument: which file
n="${2:-3}" :: the second argument, or 3 if there's none
sort -t, -k5,5nr "$file" :: sort by column 5, the salary, the highest first
head -n "$n" :: as many lines as n says
cut -d, -f2,5 :: only the name and the salary
@see
Nothing. The script is written.
@then Without a number
Only say which file.
@run bash ~/work/first/longest.sh /srv/class/data/staff.csv
bash ~/work/first/longest.sh :: run the script
/srv/class/data/staff.csv :: the first argument. There's no second one
@see
Three people with their salaries.
@then With a number
Now ask for only one.
@run bash ~/work/first/longest.sh /srv/class/data/staff.csv 1
1 :: the second argument: how many
@see
One person.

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

Make two variables to compare.
@run a=10; b=9
a=10; b=9 :: two variables
@see
Nothing. The shell remembers them.
@then Compare them as text
In `[[ ]]`, the signs `<` and `>` compare **as text**. The answer is in the exit code, so 0 is yes.
@run [[ $a > $b ]]; echo $?
[[ $a > $b ]] :: compare them as text, letter by letter
echo $? :: 0 is yes, and 1 is no
@see
`1`. No: as text, 10 doesn't come after 9.
@then Compare them as numbers
For numbers, there are two round brackets: `(( ))`. In there, everything is a number, and you don't even need the `$`.
@run (( a > b )); echo $?
(( a > b )) :: compare them as numbers
@see
`0`. Yes: as a number, 10 is larger.

So the two don't agree. If you mix them up, there's no error. You only get the wrong answer now and then, and that's the worst kind of mistake.
@then Say it in words
With `&&` you can do something if the answer is yes.
@run (( a > b )) && echo "10 is larger"
&& echo "..." :: if yes, print this
@see
`10 is larger`.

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

Make a very small one first. It only says hello.
@run hello() { echo "hello, $1"; }
hello() { ... } :: make a function with this name. What's in the braces is done when you use it
$1 :: the first word you give it, just like in a script
@see
Nothing. You made it, but you haven't used it yet.
@then Use it
Type its name, like any command.
@run hello Ada
hello Ada :: use the function. Ada becomes $1
@see
`hello, Ada`.
@then Is anybody listening?
Now something useful: does a program listen at a port? bash has a small trick for that. If you read from `/dev/tcp/ADDRESS/PORT`, it tries to make a connection. That isn't a real file. bash does it by itself. And `127.0.0.1` always means "this machine".
@run timeout 1 bash -c "</dev/tcp/127.0.0.1/22"; echo "code was $?"
timeout 1 :: give up after one second
bash -c "</dev/tcp/127.0.0.1/22" :: try to connect to port 22 on this machine
echo "code was $?" :: print the exit code
@see
`code was 0`. The connection worked, so somebody is listening there. Port 22 belongs to SSH.
@then Put it in a function
That line is hard to remember. So give it a name.

`local` makes a variable that only exists inside the function. Without it, the function could change a variable of the same name somewhere else in your script.

A function answers with an exit code, just like a script. In a script you write `exit`, and in a function `return`. Here you write neither: then it answers with the code of its last command.
@run
check_port() {
  local port="$1"
  timeout 1 bash -c "</dev/tcp/127.0.0.1/$port" 2>/dev/null
}
---
check_port() { ... } :: make a function called check_port
local port="$1" :: its first word, with a name that only counts in here
2>/dev/null :: throw the error message away. You only want the code
@see
Nothing. It's ready to use.
@then Use it on port 22
Together with `if`, which you know already.
@run if check_port 22; then echo "ssh: up"; else echo "ssh: down"; fi
if check_port 22 :: did the function answer with 0?
@see
`ssh: up`.
@then And on another port
The same function, with another number.
@run if check_port 9999; then echo "shop: up"; else echo "shop: down"; fi
check_port 9999 :: nobody is listening there
@see
`shop: down`.

You wrote the work once, and used it twice. And if you find a mistake in it, you only have to repair it in one place.

@step Go through a folder
Here's a pattern that you'll use in many scripts: go through all the files in a folder, and do something with some of them. First a folder to practise in.
@run mkdir -p ~/work/decisions/mix && cd ~/work/decisions/mix
mkdir -p ~/work/decisions/mix && cd ~/work/decisions/mix :: make a folder to practise in, and go there
@see
Your prompt ends in `~/work/decisions/mix$`.
@then Awkward files
One name is in capitals, and one has a space in it.
@run touch A.JPG "b c.jpg" d.txt
touch A.JPG "b c.jpg" d.txt :: three empty files. One is in capitals, and one has a space in it
@see
Nothing. The files are made.
@then Go through all of them
`for f in ./*` gives you one name after the other. First only print each one. Names may have spaces, so there are quotes around `"$f"`, everywhere.
@run
for f in ./*; do
  echo "found: $f"
done
---
for f in ./* :: for each thing in this folder, call it f
echo "found: $f" :: do this for each one
@see
Three lines. `./b c.jpg` is in one piece.
@then Only some of them
Now pick out the pictures, with `case`. But one picture ends in `.JPG`, in capitals. `${f,,}` is the name in small letters, so you only need one pattern.
@run
for f in ./*; do
  case "${f,,}" in
    *.jpg) echo "picture: $f" ;;
  esac
done
---
"${f,,}" :: the name in small letters. The file itself isn't renamed
*.jpg) echo "picture: $f" :: if it ends in .jpg, print it
@see
`picture: ./A.JPG` and `picture: ./b c.jpg`. The text file fitted no pattern, so nothing happened.
@then Skip the folders
There may be folders among them. So check whether it's a normal file, and if not, `continue` skips to the next one.
@run
for f in ./*; do
  [[ -f "$f" ]] || continue
  case "${f,,}" in
    *.jpg) echo "picture: $f" ;;
  esac
done
---
[[ -f "$f" ]] || continue :: if it isn't a normal file, go on with the next
@see
The same two lines, because there's no folder here yet.

This is almost the whole solution of the first lab task. There you don't print the name, but move the file into a folder.

@step Wait, with an end
A script often has to **wait** for something: until a file appears, or until a service answers. So you look, and if it isn't there yet, you wait a moment and look again. That's a loop.

First the three pieces, one at a time. bash counts the seconds since it was started, in the variable `SECONDS`.
@run echo $SECONDS
echo $SECONDS :: how long has this shell been running?
@see
A number. Run it again, and it's higher.
@then When to stop
A loop that waits always needs an **end**. Otherwise a nightly job may still be standing there in the morning. So work out when to stop: now, plus two seconds.
@run end=$((SECONDS + 2)); echo $end
end=$((SECONDS + 2)) :: the time to stop: two seconds from now
echo $end :: show it
@see
A number that's a little higher than the last one.
@then The loop
As long as that time isn't reached, look for the file, and wait a moment. `break` leaves the loop earlier, if the file is there. (The first line works out the end again, because the old one is over by now.)
@run
end=$((SECONDS + 2))
while (( SECONDS < end )); do
  [[ -e /tmp/never ]] && break
  sleep 0.5
done
---
while (( SECONDS < end )); do ...; done :: as long as that time isn't reached, repeat
[[ -e /tmp/never ]] && break :: is the file there? Then leave the loop
sleep 0.5 :: wait half a second before you look again
@see
Nothing for two seconds, and then your prompt.

Don't forget the `sleep` in such a loop. Without it, the script would look a million times a second, and keep a whole core busy with waiting.

@then Did it come?
The loop ends in two ways: the file came, or the time was up. So ask once more.
@run [[ -e /tmp/never ]] || echo "it didn't come"
[[ -e /tmp/never ]] || echo "it didn't come" :: afterwards: if it still isn't there, say so
@see
`it didn't come`.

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

See it happen. This script wants to go into a folder, and then clean up there. But the folder doesn't exist.
@run
cat > ~/work/bad.sh <<'X'
#!/bin/bash
cd /nope
echo "now cleaning $(pwd)"
X
---
cat > ~/work/bad.sh <<'X' :: write a script with three lines
cd /nope :: its second line: go into a folder that doesn't exist
echo "now cleaning $(pwd)" :: its third line: say where we are
@see
Nothing. The script is written.
@then Run it
The `cd` will fail. And what does the next line do?
@run cd; bash ~/work/bad.sh
cd; :: go to your home folder first
bash ~/work/bad.sh :: run the script
@see
An error from `cd`. Then `now cleaning /home/student`. That's **your home folder**!

Here it's only an `echo`. Now imagine `rm -rf *` in its place.

@then Did it notice?
Ask for the exit code.
@run bash ~/work/bad.sh; echo "code: $?"
bash ~/work/bad.sh; echo "code: $?" :: run it, and look at its exit code
@see
`code: 0`. It even says that all went well.
@flags fails

@step Strict mode
One line at the top of the script changes all that. Many people write it into every script they make, and you should too:

`set -euo pipefail`

It's three switches in one. Start with the first, `-e` (*error*): stop as soon as a command fails.
@run
cat > ~/work/good.sh <<'X'
#!/bin/bash
set -e
cd /nope
echo "now cleaning"
X
---
set -e :: stop at the first failure
cd /nope :: this fails
@see
Nothing. The script is written.
@then Run it
It's the same script as before, with one more line.
@run bash ~/work/good.sh; echo "code: $?"
bash ~/work/good.sh; echo "code: $?" :: run it, and look at its exit code
@see
This time there's only the error, and `code: 1`. It never got to the cleaning.
@then Typing mistakes
The second switch is `-u` (*unset*): stop if a variable is used that was never set. See it in a tiny script.
@run bash -c 'set -u; echo "hello $nmae"'
bash -c 'set -u; echo "hello $nmae"' :: a tiny script with a typing mistake: nmae, and not name
@flags fails
@see
Then `nmae: unbound variable`. Unbound means: nobody ever gave it a value. Without `-u`, it would have said `hello ` with nothing behind it, and you'd have searched for an hour.

@then All three
The third is `-o pipefail`: if any part of a pipeline fails, the whole pipeline fails. You know this one from module 4. Now put all three in your script.
@run sed -i 's/^set -e$/set -euo pipefail/' ~/work/good.sh
sed -i 's/.../.../' :: change the line in the file
set -euo pipefail :: all three switches: -e, -u and -o pipefail
@see
Nothing. Look with `cat ~/work/good.sh`. From now on, this is always your second line.

@step Never half a file
Your script writes a report, and that takes ten seconds. What if somebody reads the file after five? They get half of it. And what if the script crashes in the middle? Then the good report from yesterday is gone, and there's only half of a new one.

The trick is to write into a **temporary** file first. When it's finished, you move it into place. A move within one folder happens in a single step: either it's done, or it isn't. So everybody sees the old report or the new one, and never half. The word for that is **atomic**.

`mktemp` makes an empty file with a random name. The `X`s are replaced by random characters.
@run cd ~/work && tmp=$(mktemp ./report.XXXXXX)
cd ~/work :: go to your work folder
tmp=$(mktemp ./report.XXXXXX) :: make a temporary file, right here in this folder, and keep its name in tmp
@see
Nothing. The name is in the variable. (`echo $tmp` shows it.)
@then Write the report
Two commands belong to this report. Curly braces hold them together, so one arrow is enough for both.
@run { date; df -h /; } > "$tmp"
{ date; df -h /; } > "$tmp" :: run two commands, and write the output of both into that file
@see
Nothing. It's in the temporary file. If this had failed, the old report would still be untouched.
@then Put it in place
Now that it's finished, move it. That happens in one step.
@run mv "$tmp" report.txt
mv "$tmp" report.txt :: only when it's finished: put it in place, in one step
@see
Nothing, so it worked.
@then Look at it
Is everything in there?
@run head -2 report.txt
head -2 report.txt :: look at the first two lines
@see
The date, and the first line of the table from `df`.

In a script, join the parts with `&&`. Then the `mv` never happens if anything fails on the way, and the old report stays.
@ask Why is the temporary file in the same folder, and not in /tmp?
* /tmp may be another disk, and then mv is a copy, not one step
- /tmp is too small
- It's easier to find
= Within one disk, mv only changes the name. To another disk, it has to copy all the contents first.

@step Safe to run twice
A script stops in the middle, because the network was gone. You repair that, and run it again. What happens with the things it had already done the first time? `mkdir` fails, because the folder is there. And `echo ... >> file` adds the same line a second time.

A good script doesn't mind. You can run it as often as you like, and the result is always the same. You've met the word for that: **idempotent**.

First see the problem. Add a line to a file, twice.
@run cd ~/work && rm -f conf
cd ~/work :: go to your work folder
rm -f conf :: start without the file
@see
Nothing. You start fresh.
@then The same line, twice
This is what happens if a script runs two times.
@run echo 'port=80' >> conf; echo 'port=80' >> conf
echo 'port=80' >> conf :: add this line at the end of the file
@see
Nothing. But look with `cat conf`: the line is there twice.
@then Ask first
The trick is to think in another way. Don't say what should be **done**. Say how it should **be**. So not "add this line", but "this line should be in there". If it's there already, there's nothing to do.

So ask whether it's there. `grep -q` prints nothing, and only answers with its exit code.
@run grep -qxF 'port=80' conf; echo $?
grep -qxF 'port=80' conf 2>/dev/null :: is there a line that's exactly this? -x is the whole line, and -F is plain text
echo $? :: 0 is yes
@see
`0`. Yes, it's there.
@then Only add it if it's missing
Now put the question in front of the `echo`, with `||` for "or else". Start fresh again to try it.
@run rm -f conf
rm -f conf :: remove the file
@see
Nothing.
@then Run it as often as you like
This loop does it three times.
@run
for i in 1 2 3; do
  grep -qxF 'port=80' conf 2>/dev/null || echo 'port=80' >> conf
done
---
for i in 1 2 3; do ...; done :: do this three times
|| echo 'port=80' >> conf :: or else: add it
2>/dev/null :: the first time there's no file yet. Don't complain about it
@see
Nothing.
@then How many lines?
Three times. So three lines?
@run cat conf
cat conf :: print the file
@see
`port=80`, only once.

`grep -qxF LINE FILE || echo LINE >> FILE` is worth remembering. You'll need it in the second lab task.

@then Folders
Other commands have an option for this. You've used `-p` all along. Now you know why.
@run mkdir -p data; mkdir -p data
mkdir -p data; mkdir -p data :: make a folder, twice. With -p that's no error
@see
Nothing. No complaint.
@then Links
And a link is simply replaced.
@run ln -sfn data current; ln -sfn data current
ln -sfn data current; ln -sfn data current :: make a link, twice. With -sfn it's simply replaced
@see
Nothing again. All of this can run twice without any harm.

@step Take a path apart
Scripts often get a whole path, and need only a **part** of it: just the name at the end, or just the folder before it. Here's a path, with a space in it.
@run p="/srv/class/reports/2026 final"
p="/srv/class/reports/2026 final" :: a path with a space in it
@see
Nothing. The shell remembers it.
@then The folder
Which folder is it in?
@run dirname "$p"
dirname "$p" :: the folder it's in
@see
`/srv/class/reports`.
@then The name
And what's it called?
@run basename "$p"
basename "$p" :: the last part
@see
`2026 final`.

Here's what you need these two for. In module 3 you packed a folder with `tar -C`, which goes to the folder **above** it first. In a script you only have the whole path. So you write: `tar -czf out.tar.gz -C "$(dirname "$p")" "$(basename "$p")"`. The lab begins with just that.
@then bash can cut too
bash can cut something off a variable by itself. `##` cuts from the **front**. `*/` says what: everything up to the last slash.
@run echo "${p##*/}"
"${p##*/}" :: cut off everything up to the last slash. It's the same as basename
@see
`2026 final`, the same as with `basename`.
@then Cut up to a space
It works with any sign, and not only with a slash.
@run echo "${p##* }"
"${p##* }" :: cut off everything up to the last space
@see
`final`.
@then Cut off the end
`%` cuts something off the **end**. That's handy for numbers from `df`, which come with a percent sign.
@run x="91%"; echo "${x%\%}"
x="91%" :: a number with a percent sign
"${x%\%}" :: cut off one percent sign at the end. The backslash says that it's a real one
@see
`91`.

To remember which is which: on an English keyboard, `#` is to the left of `$`, and `%` is to the right of it. So `#` cuts on the left, and `%` on the right.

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
Bash reads a script one piece at a time, while it runs. So with a typing mistake in line 40, the first 39 lines are done before bash notices it. Then half the work is done, and that's often worse than none.

So check the grammar first, without running anything. For that you need a script with a mistake. In this one, the `if` is never closed: the `fi` at the end is missing.
@run
cat > ~/work/half.sh <<'X'
#!/bin/bash
if [ -f x ]; then
  echo yes
X
---
cat > ~/work/half.sh <<'X' :: write the lines up to the X into the file half.sh
if [ -f x ]; then :: if there's a file called x
echo yes :: then print yes. After this line there should be a fi
@see
Nothing. The script is written.
@then Check it
Now let bash read it, and only read it.
@run bash -n ~/work/half.sh
bash -n :: read the script and check its grammar, but don't run it
~/work/half.sh :: this script
@flags fails
@see
A message with *unexpected end of file*. Bash came to the end, and it was still waiting for the `fi`.

Look at the line number. It's the place where bash **noticed** the mistake, and that's often below the place where you **made** it. So read upward from there, and ask: which `if`, `do` or quote did I never close?

**Try it yourself:** add the missing line with `echo fi >> ~/work/half.sh`, and check again. (Now it says nothing. That means the grammar is fine. It doesn't mean that the script does what you want.)

@step Let someone read it
A script can have perfect grammar, and still be dangerous. `bash -n` doesn't see that. But there's a program that does: `shellcheck`. It knows hundreds of mistakes that people often make, and it explains each one. Engineers run it on every script before they share it.

First a script with a few of those mistakes. Read it, and guess what could go wrong.
@run
cat > ~/work/risky.sh <<'X'
#!/bin/bash
cd $1
rm -rf old
X
---
cat > ~/work/risky.sh <<'X' :: write the script. You don't run it!
cd $1 :: go into the folder that's given
rm -rf old :: and remove the folder "old" there
@see
Nothing. The script is written. Don't run this one.
@then Ask for a second opinion
`shellcheck` only reads the file. It doesn't run it, so this is safe.
@run shellcheck ~/work/risky.sh
shellcheck :: read a script, and point out the places that are likely to go wrong
~/work/risky.sh :: this script
@flags fails
@see
Two warnings, both about the line `cd $1`. Each has a number, and under the line you see the exact place:

- `SC2086`: there are no quotes around `$1`. A folder with a space in its name would fall apart into two words.
- `SC2164`: nobody checks whether `cd` worked. If the folder doesn't exist, the script stays where it is, and removes `old` **there**.

It also shows how to repair them: `cd "$1" || exit`. That means: go there, or else stop.

**Try it yourself:** repair the line with `nano ~/work/risky.sh`, and run `shellcheck` again until it says nothing.

@step Watch it run
The grammar is fine, `shellcheck` says nothing, and the result is still wrong. Now you want to see what the script really does, line by line, with the real values.

This script adds up three numbers. 5, 8 and 3 make 16. Someone wrote the 8 as `08`, as in a date.
@run
cat > ~/work/sum.sh <<'X'
#!/bin/bash
total=0
for n in 5 08 3; do
  total=$((total + n))
done
echo "total: $total"
X
---
cat > ~/work/sum.sh <<'X' :: write the script
for n in 5 08 3; do :: go through the three numbers. Each time, n is the next one
total=$((total + n)) :: add it to the total
@see
Nothing. The script is written.
@then Run it with the lights on
With `-x`, bash prints each command just before it runs it, with the values filled in.
@run bash -x ~/work/sum.sh
bash -x :: run the script, and print each command first
~/work/sum.sh :: this script
@flags fails
@see
The lines with a `+` in front are the commands. Follow them from the top: `total=0`, then `n=5`, then `total=5`. Then `n=08`, and there it breaks: *value too great for base*.

And look at the last line: `total: 5`. Bash gave up on the loop, went on after it, and printed a wrong total as if all was well.

That's a trap. For bash, a number with a 0 in front isn't a normal number. It's counted in eights (that's called **octal**), and in eights there's no digit 8. Without `-x`, you'd have looked at all three numbers. Now you know which one it is.
@then Repair it
Write `10#` in front of a number, and bash counts normally, in tens. Try it on its own first, before you change the script.
@run echo $((10#08 + 1))
$(( ... )) :: calculate this
10#08 :: 08, counted in tens, so a normal 8
@see
`9`.

**Try it yourself:** repair the line in `sum.sh`. It becomes `total=$((total + 10#$n))`. Then run it, and it prints `total: 16`.
@ask Your script works from the 1st to the 7th, and fails on the 8th and 9th of a month. What do you suspect now?
* A date with a leading zero in a calculation
- cron
- The weather
= Write $((10#$day)) to force the normal counting.

@step Write a test
You've repaired a mistake. How do you know that it's gone, and that it stays gone when someone changes the script next month? You could try it by hand each time. But nobody does that for long.

A **test** does it for you. It's a few lines that prove that something works, and keep proving it. At its heart is a comparison: what came out, and what should have come out?

Here you test the command `basename`, which takes the folders off a path.
@run [[ "$(basename /a/b.txt)" == "b.txt" ]] && echo ok
"$(basename /a/b.txt)" :: what came out
== "b.txt" :: is it the same as this?
&& echo ok :: if so, say ok
@see
`ok`. If the two weren't the same, you'd see nothing at all. That's not very helpful, so the next part does it better.
@then Put it into a function
You'll want to do that many times. So make a function for it. It gets three things: a name, the result, and what you expected.
@run
cat > ~/work/test.sh <<'X'
#!/bin/bash
ok() {
  if [[ "$2" == "$3" ]]; then
    echo "ok   $1"
  else
    echo "FAIL $1: wanted [$3], got [$2]"
    fail=1
  fi
}
ok "basename" "$(basename /a/b.txt)" "b.txt"
ok "upper case" "$(echo abc | tr a-z A-Z)" "ABC"
ok "a wrong one" "$((2 + 2))" "5"
exit "${fail:-0}"
X
---
ok NAME RESULT EXPECTED :: a function: compare, and say which one failed
fail=1 :: remember that something went wrong
"${fail:-0}" :: the value of fail, or 0 if it was never set
@see
Nothing. The test is written.
@then Run the tests
One of the three is wrong on purpose.
@run bash ~/work/test.sh; echo "code $?"
bash ~/work/test.sh :: run all the tests
echo "code $?" :: 0 would mean: all fine
@see
Two *ok*, one *FAIL* with what was expected and what came out, and `code 1`. That's all a test is.
@flags fails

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

`shellcheck` and your tests belong in your CI pipeline, so nobody can forget them. You'll build that in Stage 4.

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

- `stamp.service` says **what** is done. It's a **unit file**: a small settings file that describes one job for systemd. It lives in `/etc/systemd/system`, and it has parts with a name in square brackets. `[Unit]` holds a description, and `[Service]` says which program to run. `Type=oneshot` means that it does its work once and ends, and doesn't keep running.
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
--no-pager :: print it, and don't open it in a viewer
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

You used `start`, and that's only for now. After a restart of the server, the timer would be gone. For a real job you want both, now and after each restart: `sudo systemctl enable --now stamp.timer`. `enable` is for each restart, and `--now` starts it at once too.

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
