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

@step Write one
Make a script that greets.
@run
mkdir -p ~/work/first && cd ~/work/first
cat > greet.sh <<'X'
#!/bin/bash
name="$1"
echo "Hello, $name. You are in $(pwd)."
X
chmod +x greet.sh && ./greet.sh Ada
---
#!/bin/bash :: run this file with bash
$1 :: the first word after the script's name
@see
`Hello, Ada. You are in /home/student/work/first.`

@step What else comes in
There are names for all arguments, and for their number.
@run
cat > ~/work/first/args.sh <<'X'
#!/bin/bash
echo "script: $0"; echo "how many: $#"
for a in "$@"; do echo "got: [$a]"; done
X
bash ~/work/first/args.sh one "two words" three
---
$0 :: the script's own name
$# :: how many arguments
"$@" :: all of them, each kept whole
@see
Three arguments. `two words` stayed together, because of the quotes around `$@`.
@ask What happens without the quotes, with $@ alone?
* "two words" would be split into two
- Nothing changes
- The script stops
= "$@" is nearly always what you want.

@step Say how to use it
A script that's called wrongly should say so, and end with code 2.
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
$# -ne 1 :: the number of arguments is not equal to 1
>&2 :: a message about a problem goes to stream 2
-- :: from here on no more options. Safe for names with a dash
@see
The usage line and `code 2`. Then the size of the folder.

@step Read line by line
This is the correct way to go through a file.
@run while IFS=, read -r id name dept rest; do echo "$name works in $dept"; done < <(tail -n +2 /srv/class/data/staff.csv | head -3)
IFS=, :: split at commas, only for this read
read -r :: read one line into variables. -r keeps backslashes
rest :: takes everything that's left
@see
Three people with their departments.

@step A value if none is given
`${2:-3}` means: the second argument, or 3 if there's none. So the number can be left out.
@run
cat > ~/work/first/longest.sh <<'X'
#!/bin/bash
file="$1"
n="${2:-3}"
sort -t, -k5,5nr "$file" | head -n "$n" | cut -d, -f2,5
X
bash ~/work/first/longest.sh /srv/class/data/staff.csv; echo ---; bash ~/work/first/longest.sh /srv/class/data/staff.csv 1
---
"${2:-3}" :: argument 2, or 3 if it's missing
head -n "$n" :: as many lines as the variable says
@see
Three names with their salaries, then only one. Everything you know about pipes also works in a script.

@watch kgII-YWo3Zw :: The Missing Semester, lecture 2: shell scripts :: MIT :: 0:00-17:12
From a one-liner to a script with arguments.
- What do $0, $#, $? and $@ hold?
@watch uQE_4Q-HZZw :: Variables in bash :: Learn Linux TV :: 6:25-22:23
Slow and clear, with small scripts.
- What's the use of $( ) in a script?

@read
## The first line
`#!/bin/bash` tells the kernel which program reads this file. Without it, the result depends on who starts it. `#!/usr/bin/env bash` looks for bash in PATH, which is better if your script should also run on a Mac.

`/bin/sh` isn't bash. On Debian it's **dash**: smaller, quicker, and without arrays, `[[ ]]` and `<( )`. If you write `#!/bin/sh`, use only what `sh` knows. In small containers, that's often all there is.

## Arguments
| Write | It is |
| --- | --- |
| `$0` | the name of the script |
| `$1` ... `$9`, `${10}` | the arguments |
| `$#` | how many |
| `"$@"` | all, each kept whole |
| `$?` | the last exit code |
| `$$`, `$!` | own PID, PID of the last background job |

Give them names at the top: `src="$1"`. After ten lines nobody remembers what `$3` was.

Defaults: `port="${2:-8080}"`. Required: `src="${1:?usage: copy.sh SOURCE}"`.

For options such as `-v` and `-o file`, use the builtin `getopts`:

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

A trap: a pipe into `while` runs the loop in a **child** shell, so variables you change in there are gone afterwards. `done < <(command)` avoids that.

## Good manners
- A comment at the top: what it does, and how to call it.
- Results to stream 1, everything else to stream 2.
- 0 for success, something else for failure, and 2 for wrong use.
- Quiet when all is well.
- No colours or questions if nobody's watching. `[ -t 1 ]` tells you if the output is a terminal.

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

@step if looks at an exit code
Any command can be a condition.
@run if grep -q '^student:' /etc/passwd; then echo "exists"; else echo "no such user"; fi; if [[ -d /srv/class && ! -e /nope ]]; then echo "both true"; fi
grep -q :: quiet: only the exit code
-d :: is it a folder?
! -e :: it does not exist
@see
`exists`, `both true`. `[[` is also just a command, with 0 or 1 as its answer.

@step Compare numbers and text
They're compared in different ways.
@run a=10; b=9; [[ $a > $b ]] && echo "text: 10 is after 9" || echo "text: 10 comes before 9"; (( a > b )) && echo "number: 10 is larger"
[[ a > b ]] :: compares as **text**, letter by letter
(( a > b )) :: compares as numbers
@see
Two different answers for the same question. For numbers use `(( ))`, or `-gt` and `-lt`.

@step Choose between several
`case` is easier to read than five `if`s.
@run for f in a.tar.gz b.zip notes.txt; do case "$f" in *.tar.gz|*.tgz) echo "$f: tar";; *.zip) echo "$f: unzip";; *) echo "$f: leave it";; esac; done
*.tar.gz|*.tgz) :: one of these patterns
;; :: end of this choice
*) :: everything else
@see
Three files, three answers.
@ask In what order does case try the patterns?
* From top to bottom, and the first that fits wins
- The longest first
- All that fit are run
= That's why the * comes last.

@step A function
Give a piece of work a name, and use it again and again.
@run
check_port() {
  local name="$1" port="$2"
  if timeout 1 bash -c "</dev/tcp/127.0.0.1/$port" 2>/dev/null; then echo "$name: up"; else echo "$name: down"; return 1; fi
}
check_port ssh 22; check_port shop 9999 || echo "code was $?"
---
local :: only known inside this function
/dev/tcp/HOST/PORT :: bash can open a network connection by itself
return 1 :: the exit code of the function
@see
`ssh: up`, `shop: down`, `code was 1`. A function behaves like a small command.

@step Go through a folder
A loop over all files in a folder, whatever they're called.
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
for f in ./* :: once for each name here. f holds the name
[[ -f "$f" ]] || continue :: if it isn't a normal file, go on with the next one
"${f,,}" :: the name in small letters, so .JPG and .jpg are the same
continue :: skip the rest, and go on with the next one
@see
`picture: ./A.JPG` and `picture: ./b c.jpg`. The quotes kept the name with the space together.

@step Wait, with an end
bash counts the seconds in the variable `SECONDS`. Use it, so a loop can't wait forever.
@run end=$((SECONDS + 2)); while (( SECONDS < end )); do [[ -e /tmp/never ]] && break; sleep 0.5; done; [[ -e /tmp/never ]] || echo "it didn't come"
end=$((SECONDS + 2)) :: two seconds from now
while (( SECONDS < end )) :: as long as that time isn't reached
[[ -e FILE ]] && break :: if the file exists, leave the loop
@see
After two seconds: `it didn't come`. In a script, you'd use `exit 0` in place of `break`, and `exit 1` after the loop.

@step Is it a number?
`=~` compares a text with a regular expression from module 4.
@run for x in 42 4x2 ""; do if [[ "$x" =~ ^[0-9]+$ ]]; then echo "[$x] is a number"; else echo "[$x] isn't"; fi; done
=~ :: does it fit this pattern? Don't put the pattern in quotes
^[0-9]+$ :: from start to end only digits, and at least one
@see
Only `42` is a number. Check what people give to your script before you calculate with it.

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

The `-e` line handles the case that no file fits: then the loop runs once, with the pattern itself. `shopt -s nullglob` is another cure.

`continue` goes to the next round, `break` leaves the loop.

**A loop that waits needs an end.** Otherwise a deployment hangs all night:

```
for try in {1..30}; do
  curl -fs localhost:8080/health && break
  sleep 1
done || exit 1
```

Hmm, is that right? If the loop runs out, its last command was `sleep`, which succeeded. So `|| exit 1` never fires. It's an easy mistake, and an instructive one. Write a function that does `return 0` on success, and `return 1` after the loop.

## Functions
A function has its own `$1`, `$2` and `$#`. It gives back an exit code with `return`, and text by printing it: `now=$(timestamp)`.

Use `local` for all variables inside. Without it they're global, and two functions that both use `i` will disturb each other.

A good layout for anything longer than a screen: settings at the top, then functions, then a short `main "$@"` at the end that reads like a summary.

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
Without protection, a script just carries on.
@run printf '#!/bin/bash\ncd /nope\necho "now cleaning $(pwd)"\n' > ~/work/bad.sh; bash ~/work/bad.sh; echo "code: $?"
cd /nope :: fails, but the script goes on
@flags fails
@see
An error, then *now cleaning* some other folder, and `code: 0`. If the next line were `rm`, you'd have a very bad day.

@step Strict mode
One line at the top changes that.
@run printf '#!/bin/bash\nset -euo pipefail\ncd /nope\necho "now cleaning"\n' > ~/work/good.sh; bash ~/work/good.sh; echo "code: $?"; bash -c 'set -u; echo "hello $nmae"'
-e :: stop when a command fails
-u :: stop when a variable was never set. Finds typos
-o pipefail :: a pipeline fails if any part fails
@flags fails
@see
It stops at `cd`, with code 1. And the typo is found: *nmae: unbound variable*.

@step Never half a file
Write to a temporary file first, and then move it into place. A move within one folder is atomic.
@run cd ~/work && tmp=$(mktemp ./report.XXXXXX) && { date; df -h /; } > "$tmp" && mv "$tmp" report.txt && head -2 report.txt
mktemp ./report.XXXXXX :: make a new file with a random name, right here
mv :: put it in place, all at once
@see
The report. Anyone who reads `report.txt` sees the old one or the new one, never half.
@ask Why is the temporary file in the same folder, and not in /tmp?
* /tmp may be another disk, and then mv is a copy, not one step
- /tmp is too small
- It's easier to find
= You learned in module 2 when mv is instant.

@step Safe to run twice
Compare two ways to add a line.
@run cd ~/work && rm -f conf && for i in 1 2 3; do grep -qxF 'port=80' conf 2>/dev/null || echo 'port=80' >> conf; done; cat conf; mkdir -p data; mkdir -p data; ln -sfn data current; ln -sfn data current; echo "code: $?"
grep -qxF X || echo X >> :: only add the line if it isn't there. -x whole line, -F plain text
mkdir -p, ln -sfn :: these don't mind if it's done already
@see
One line after three rounds, and no errors.

@step Take a path apart
A script is often given a full path, and needs only a part of it.
@run p="/srv/class/reports/2026 final"; dirname "$p"; basename "$p"; echo "${p##*/}"; echo "${p##* }"; x="91%"; echo "${x%\%}"
dirname, basename :: the folder part, and the last part
${p##*/} :: cut everything up to the last / from the front
${p##* } :: cut everything up to the last space from the front
${x%\%} :: cut one percent sign from the end
@see
`/srv/class/reports`, `2026 final`, the same again, then `final`, and `91`. With these you can pack a folder from its parent: `tar -czf out.tar.gz -C "$(dirname "$p")" "$(basename "$p")"`.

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

And some failures are fine: `grep -c x file || true`.

## Tidy up
```
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
```

This comes right after making it. Then you can't forget it, wherever the script ends.

Never use a fixed name such as `/tmp/backup`. Two runs would disturb each other, and an attacker could put a symlink there before you.

## Idempotent
Scripts get run twice: after an error, by a colleague, by a tool that isn't sure. Describe the **state** you want, not the **action**:

| Action (bad twice) | State (safe twice) |
| --- | --- |
| `mkdir x` | `mkdir -p x` |
| `ln -s a b` | `ln -sfn a b` |
| `useradd shop` | `id shop &>/dev/null \|\| useradd shop` |
| `echo line >> f` | `grep -qxF line f \|\| echo line >> f` |

You'll meet this idea again in Ansible, Terraform and Kubernetes. They're built on nothing else. If you understand it here, you've understood the heart of those tools.

## Only one at a time
```
exec 9>/run/lock/backup.lock
flock -n 9 || { echo "already running" >&2; exit 1; }
```

The kernel releases the lock when the script ends, even after `kill -9`. A lock you make yourself with `touch` stays behind after a crash.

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
