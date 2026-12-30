@module text :: Streams and text tools
The heart of Unix: small programs, joined by pipes, that answer questions about text.
@goals
- Send output, errors and input where you want them
- Write regular expressions that match what you mean and nothing else
- Answer real questions about logs and tables with grep, sort, uniq, cut, sed and awk

@lesson streams :: Three streams and redirection :: 50
@goals
- Name the three standard streams and their numbers
- Send output and errors to files, together or apart
- Explain why the order of redirections matters
@big Every program starts with one way in and two ways out: one for results, one for complaints. You decide where each of them leads.
@like A kitchen with one door for deliveries, one hatch for finished plates and another for complaints. The cook doesn't care where the hatches lead.
@words
standard input (0) :: where a program reads from. Normally your keyboard
standard output (1) :: where results go. Normally your screen
standard error (2) :: where messages about problems go. Also your screen, but a separate stream
redirect :: connect a stream to a file instead

@step Results into a file
`>` connects output to a file, and empties that file first. `>>` adds to the end.
@run mkdir -p ~/work/streams && cd ~/work/streams && date > log.txt && date >> log.txt && cat log.txt
> :: write into this file, starting fresh
>> :: add to the end of this file
@see
Two dates. With `>` both times you'd have only one.

@step Complaints are separate
Ask for one folder that exists and one that doesn't, and save the output.
@run cd ~/work/streams && ls /srv /nope > found.txt; echo "--- in the file:"; cat found.txt
/nope :: a folder that isn't there, so ls complains
@see
The error still shows on the screen. Only the result went into the file. They're two different streams.

@step Send each its own way
Put the number in front: `2>` is for errors.
@run cd ~/work/streams && ls /srv /nope > found.txt 2> problems.txt; cat problems.txt
2> :: connect stream 2 (errors) to this file
@see
The screen stays quiet until `cat` shows you the complaint from the file.
@ask A nightly job runs `backup.sh > /dev/null`. What happens to its error messages?
* They still come out, because only normal output is thrown away
- They're thrown away too
- They stop the job
= Errors are stream 2. That's useful: the job is quiet when all is well, and speaks when it isn't.

@step Both into one file
`2>&1` means: send 2 to wherever 1 goes **now**. So 1 must be set first.
@run cd ~/work/streams && ls /srv /nope > all.txt 2>&1; cat all.txt
2>&1 :: connect 2 to the same place as 1
@see
The error and the result, in one file.

@step Write where only root may
Some files belong to root. `sudo echo ... > file` doesn't help, because **your** shell opens the file. `tee` is a program that writes a file itself, so it can run with sudo.
@run echo "made by me" | sudo tee /etc/campus-note; cat /etc/campus-note
| sudo tee FILE :: write what comes through the pipe into this file, as root, and also show it
@see
`made by me` twice: once from `tee`, once from the file. `tee -a` adds to the end, like `>>`.

@step Write a longer text
A **here document** gives a command several lines of text. It ends at the word you choose.
@run
cat > ~/work/streams/letter.txt <<'END'
Dear reader,
it costs $5.
END
cat ~/work/streams/letter.txt
---
<<'END' :: read the following lines, up to a line that only has END in it
'END' in quotes :: leave the text exactly as it is, also the $
@see
Two lines, exactly as written. This is how you'll make small files and scripts from now on.

@watch zMKacHGuIHI :: Data streams: stdin, stdout and stderr :: Learn Linux TV :: 1:17-17:12
All three streams, one at a time, with clear examples.
- What do 1 and 2 mean in front of `>`?
- How do you throw away only the errors?
@watch ccBGsPedE9Q :: The Missing Semester, lecture 2: streams :: MIT :: 10:26-16:19
The same idea from MIT's newest course, with a look at how programs use it.
- Why is it good that errors have a stream of their own?

@read
## Three numbers
When a program starts, it already has three things open. The kernel only knows them by number:

| Number | Name | Normally | Used for |
| --- | --- | --- | --- |
| 0 | stdin | keyboard | what it reads |
| 1 | stdout | screen | results |
| 2 | stderr | screen | errors, warnings, progress |

You saw these in `/proc/PID/fd`. If a program opens a file, that gets the next free number, 3.

Because results and errors both land on your screen, it's easy to think they're the same. They aren't, and the difference pays off when you join programs: only results travel on, and errors still reach you.

## The signs
| Write | It means |
| --- | --- |
| `> file` | results into the file, replacing it |
| `>> file` | results added to the end |
| `2> file` | errors into the file |
| `> file 2>&1` | both into the file |
| `&> file` | the same, shorter (only in bash) |
| `< file` | read input from the file |
| `<<< "text"` | read this text as input (only in bash) |

The shell sets this up **before** the program starts. The program doesn't know. It writes to number 1 as always.

## Two classic traps
**Order.** The shell reads redirections from left to right. `> file 2>&1` first connects 1 to the file, then 2 to the same place. Turned around, `2>&1 > file` first connects 2 to where 1 goes at that moment, the screen, and only then moves 1. The errors stay on the screen.

Think of `2>&1` as "copy the arrow", not "tie them together".

**Reading and writing one file.** `sort names.txt > names.txt` leaves you with an empty file. The shell empties the file before `sort` gets to read it. Use another name and then `mv`, or `sort -o names.txt names.txt`.

You can ask bash to protect you: after `set -o noclobber`, `>` refuses to replace a file that exists.

## Here documents
To give a program several lines, use a **here document**:

```
cat > app.conf <<'END'
port=8080
name=shop
END
```

Everything up to the word `END` becomes the input. With quotes around the first `'END'`, the text is taken exactly as it is. Without them, the shell fills in variables. This is the usual way to write a settings file from a script.

## Writing a file as root
`sudo echo hi > /etc/motd` fails with *Permission denied*. Your shell opens the file, as you, before `sudo` even starts. The fix is a program that does the writing as root: `echo hi | sudo tee /etc/motd > /dev/null`.

@lab
@setup
mk $W/streams
cat > /usr/local/bin/noisy <<'X'
#!/bin/bash
echo "result one"; echo "warning: low paper" >&2; echo "result two"; echo "warning: door open" >&2
X
chmod 755 /usr/local/bin/noisy
@task Split the streams
The program `noisy` prints results and warnings mixed together. Run it **once**, so that results go to `~/work/streams/good.txt` and warnings to `~/work/streams/bad.txt`.
@hint noisy > one-file 2> other-file
@check is $W/streams/good.txt "result one result two"; is $W/streams/bad.txt "warning: low paper warning: door open"
@solve cd ~/work/streams; noisy > good.txt 2> bad.txt
@task Together, and added
Run `noisy` twice, so that everything from both runs is in `~/work/streams/full.txt` (8 lines).
@hint Use >> so the second run doesn't replace the first, and mind the order.
@hint noisy >> full.txt 2>&1
@check
f $W/streams/full.txt; [ "$(wc -l < $W/streams/full.txt)" = 8 ] && [ "$(grep -c warning $W/streams/full.txt)" = 4 ] || no "I expect 8 lines, 4 of them warnings. If you have more, remove the file and try again."
@solve cd ~/work/streams; rm -f full.txt; noisy >> full.txt 2>&1; noisy >> full.txt 2>&1
@task Write as root
Put the line `Welcome to campus` into `/etc/motd`. Your user may not write there.
@hint sudo in front of echo doesn't help. Who opens the file?
@hint echo "Welcome to campus" | sudo tee /etc/motd
@check is /etc/motd "Welcome to campus"
@solve echo "Welcome to campus" | sudo tee /etc/motd >/dev/null

@quiz
@q What ends up in the file after `ls /srv /nope 2>&1 > out.txt`?
* Only the result. The error goes to the screen
- Both
- Only the error
- Nothing
= 2 was copied to where 1 went at that moment, the screen. After that, 1 moved.

@q Type the part you add to a command to throw away only its error messages.
~ 2> ?/dev/null
! 2>/dev/null
= Stream 2, into the bin.

@q `sort list.txt > list.txt` leaves an empty file. Why?
* The shell empties the file before sort starts reading
- sort can't handle that file
- The disk is full
- sort needs sudo
= Redirections are set up first. Use sort -o, or another file name.

@q Why do well-made programs send warnings to stream 2?
* So results stay clean when they're saved or passed to another program
- Because it's faster
- So that only root can see them
- To make them red
= The next program gets only results, and a person still sees the warning.

@q What does `cat > notes.txt <<'END'` do?
* Writes the lines that follow into notes.txt, until a line that says END
- Shows notes.txt up to the word END
- Adds the word END to notes.txt
- Compares two files
= That's a here document. The quotes keep the shell from changing the text.

@remember
- 0 in, 1 results, 2 errors.
- `> file 2>&1` in that order. `>>` adds.
- The shell opens the files, before the program and before sudo.

@lesson pipes :: Pipes: joining programs :: 45
@goals
- Build a pipeline one step at a time
- Explain what runs when, and what happens when one part stops early
- Notice when a pipeline hides a failure
@big A pipe `|` connects the results of one program to the input of the next. Ten small tools can answer thousands of questions.
@like A factory line. Each worker does one small thing and passes it on. You can put the workers in any order you like.
@words
pipe :: the sign |, and the connection it makes
pipeline :: several programs joined by pipes
filter :: a program that reads text, changes or chooses, and writes text
tee :: saves what passes by in a file, and passes it on too

@step One connection
How many files are in `/etc`? One program lists, the other counts.
@run ls /etc | wc -l
| :: the output of the left becomes the input of the right
wc -l :: count lines
@see
One number, more than a hundred. Neither program knows about the other.

@step Build it up slowly
Never write a long pipeline at once. Add one part, look, add the next. What are the kinds of messages in the app's log?
@run cut -d' ' -f3 /srv/class/logs/app.log | head -3; echo ...; cut -d' ' -f3 /srv/class/logs/app.log | sort | uniq -c
cut -d' ' -f3 :: split at spaces and keep column 3
sort :: put equal lines next to each other
uniq -c :: count equal lines that are next to each other
@see
First a look at the raw column, then the finished table: how many DEBUG, ERROR, INFO and WARN.

@step All parts run at once
The left side doesn't finish before the right side starts. `yes` prints forever, yet this ends at once.
@run yes | head -3
yes :: prints y, without end
head -3 :: takes three lines, and leaves
@see
Three times `y`. When `head` left, the kernel stopped `yes`, because nobody was listening.
@ask Why does `less` open a pipeline from a 10 GB log right away?
* Both programs run at the same time, and less only takes what it shows
- The log is put in memory first
- less guesses
= Data flows in small pieces, and the kernel makes the left side wait when the right side is slow.

@step A hidden failure
The exit code of a pipeline is that of its **last** part.
@run cat /nope 2>/dev/null | wc -l; echo "exit code: $?"; bash -c 'set -o pipefail; cat /nope 2>/dev/null | wc -l; echo "exit code: $?"'
cat /nope :: fails, there's no such file
wc -l :: works fine, on nothing
set -o pipefail :: count a failure in any part, not only in the last
bash -c '...' :: run this line in a new shell, so your own shell isn't changed
@see
`0` and `exit code: 0`: the first part failed, and nothing told you. Then the same with `pipefail`, and now it's `exit code: 1`.

@step How many different ones?
`uniq` keeps one line of each group of equal neighbours. So sort first, and then count what's left.
@run cut -d' ' -f3 /srv/class/logs/app.log | sort | uniq | wc -l
sort | uniq :: every value once. `sort -u` does both in one
wc -l :: how many lines are left
@see
`4`: DEBUG, ERROR, INFO and WARN.

@step What's missing on the other side?
`comm` compares two sorted lists. It prints three columns: only in the first, only in the second, in both. You switch off the columns you don't want.
@run cd ~/work && printf 'ada\nken\nlinus\n' > here.txt && printf 'ada\nlinus\nrob\n' > list.txt && comm here.txt list.txt; echo ---; comm -23 here.txt list.txt
comm A B :: compare two lists. Both must be sorted
-23 :: leave out columns 2 and 3. What stays is only in A
@see
First all three columns. Then only `ken`, who is in the first list and not in the second.

@step Compare without making files
`<( )` runs a command, and lets another command read its output as if it were a file.
@run comm -23 <(ls /srv/class/text) <(echo poem.txt)
<(ls ...) :: the output of ls, in place of a file name
@see
`unix.txt`, the file that's in the folder and not in the "list".

@watch bKzonnwoR2I :: Unix pipeline :: Brian Kernighan (Computerphile)
Kernighan was there when pipes were added. Five minutes on why they changed everything.
- What did people do before there were pipes?
@watch tc4ROCJYbm0 :: The UNIX system: pipes and small tools :: Bell Labs :: 4:35-10:51
The makers build a spelling checker from small tools, live, in 1982.
- Which tools do they join, and what does each add?
@watch L2BFDyYknIg :: Filtering log files with cat, grep, cut, sort and uniq :: Hackpens :: 2:58-13:00
Exactly the kind of question you'll get at work: who's trying to break in?
- Where could you save a step?

@read
## What the kernel does
A pipe is a small piece of memory inside the kernel, usually 64 KB. The left program writes into it, and the right one reads from it. If it's full, the kernel puts the writer to sleep. If it's empty, the reader sleeps. The two always keep the same speed, and a file of any size flows through using almost no memory.

If the reader leaves, the writer gets a signal (SIGPIPE) at its next write, and stops. That's what ended `yes`.

Every part of a pipeline is its own process, and they really run at the same time, on different cores if there are any free. So a pipeline is a simple kind of parallel program.

## How to build one
1. Look at a few lines of the raw data with `head`.
2. Add one filter. Look again.
3. When it's right, take away the `head`.

Ask at each step: what does one line look like now? If you can't say, look.

`tee` helps in the middle: `... | tee step2.txt | ...` saves a copy of what passes, without disturbing it.

## Pipes carry only results
Stream 2 doesn't go through a pipe. Errors stay on the screen, which is what you want. If you do need to search through error messages, join them first: `command 2>&1 | grep refused`, or in bash `command |& grep refused`.

## When a command doesn't read input
Some commands, such as `rm`, `cp` and `echo`, ignore their input. They only look at their arguments. So `cat list.txt | rm` doesn't work. `xargs` is the translator: it reads input and turns it into arguments. It's in module 5.

You can also put a command's output into another command's line with `$( )`:

```
echo "Today is $(date +%A)"
```

And `<( )` gives you a command's output as if it were a file. This compares two folders on the fly:

```
diff <(ls /srv/class/reports/2024) <(ls /srv/class/reports/2025)
```

## Failures inside a pipeline
Only the last exit code counts, unless you say otherwise. In a script that makes a backup, this is dangerous:

```
pg_dump shop | gzip > shop.sql.gz
```

If the database refuses, `gzip` happily compresses nothing, and the script reports success. People find out on the day they need the backup. `set -o pipefail` makes the pipeline fail when any part fails. In bash, `${PIPESTATUS[@]}` shows the code of each part.

> A small point of style: `cat file | grep x` can be `grep x file`. It's not wrong, only one process more. While you're exploring, `cat` at the front is easy to change. In a script, leave it out.

@lab
@setup mk $W/pipes
@task Count the visitors
In `/srv/class/logs/access.log`, the first word of each line is a visitor's address. How many **different** addresses are there? Save the number in `~/work/pipes/visitors.txt`.
@hint Take column 1, sort it, keep each line once, count.
@hint cut -d' ' -f1 FILE | sort | uniq | wc -l
@check is $W/pipes/visitors.txt "$(cut -d' ' -f1 /srv/class/logs/access.log | sort -u | wc -l)"
@solve cut -d' ' -f1 /srv/class/logs/access.log | sort | uniq | wc -l > ~/work/pipes/visitors.txt
@task Compare on the fly
Which file names exist in `/srv/class/photos` but not in the list `~/work/pipes/expected.txt`? Save them in `~/work/pipes/extra.txt`, one per line, sorted.
@setup [ -e $W/pipes/expected.txt ] || { ls /srv/class/photos | grep -v -e 0004 -e 0011 | shuf --random-source=/srv/class/text/unix.txt > $W/pipes/expected.txt; own $W/pipes; }
@hint comm -23, as in Start. The first list comes from ls. The second is the file, and it must be sorted first.
@hint comm -23 <(ls /srv/class/photos) <(sort expected.txt)
@check is $W/pipes/extra.txt "IMG_0004.jpg IMG_0011.jpg"
@solve comm -23 <(ls /srv/class/photos) <(sort ~/work/pipes/expected.txt) > ~/work/pipes/extra.txt

@quiz
@q A backup script runs `pg_dump shop | gzip > shop.gz`, and the database is down. Without pipefail, what does the script see?
* Success, because gzip worked
- The error of pg_dump
- Nothing, it hangs
- gzip refuses empty input
= The exit code of a pipeline is the one of its last part.

@q Which command makes any failure in a pipeline count? Type it.
~ set -(e?u?o|euo) pipefail
~ shopt -so pipefail
! set -o pipefail
= Then the pipeline's code is that of the last part that failed.

@q Why can a 50 GB file go through a pipeline on a machine with 1 GB of memory?
* Data moves in small pieces, and writers wait when the pipe is full
- Linux compresses it
- Each part gets its own disk space
- It can't
= A pipe holds about 64 KB at a time. (sort is an exception: it must see everything, and uses files in /tmp.)

@q `make 2>&1 | grep error`. Why the `2>&1`?
* Compilers complain on stream 2, and a pipe only carries stream 1
- To make grep faster
- To hide the errors
- To run make twice
= Join them first, and then grep sees both.

@q `cat list.txt | rm` doesn't remove the files in the list. Why?
* rm reads its arguments, not its input
- rm needs sudo
- The list is empty
- cat adds line numbers
= xargs turns input into arguments: xargs rm < list.txt.

@remember
- Build pipelines one part at a time, and look at each stage.
- All parts run together. Only results go through, errors don't.
- The last part decides the exit code, unless `set -o pipefail`.

@lesson grep :: Searching text with grep :: 45
@goals
- Find lines in files and folders with the right options
- Show the lines around a match
- Use the exit code of grep in a decision
@big `grep` prints the lines that contain what you're looking for. It's the tool you'll use most on a server.
@like Holding a red filter over a page. Only the lines written in red stay visible.
@words
match :: a line (or part of it) that fits what you search for
pattern :: what you search for
context :: the lines around a match
case :: capital or small letters. For grep, Error and error are different

@step Find lines
Show the lines about a lost order.
@run grep "order lost" /srv/class/logs/app.log | head -3
"order lost" :: the pattern. Quotes, because it has a space in it
@see
Three lines, each with the words `order lost`.

@step Count, and turn it around
`-c` counts the lines. `-v` shows the lines that do **not** match.
@run cd /srv/class/logs && grep -c ERROR app.log && grep -v -e INFO -e DEBUG app.log | head -3
-c :: count matching lines
-v :: the lines that don't match
-e :: one pattern. Use it more than once to search for several
@see
A number, then only WARN and ERROR lines.

@step See what happened around it
An error alone says little. What came before it?
@run grep -n -B2 -A1 "database refused" /srv/class/logs/app.log | head -8
-n :: show line numbers
-B2 :: two lines before each match
-A1 :: one line after
@see
Matches have `:` after the line number, and the lines around them have `-`. `--` separates the groups.

@step Search a whole tree
You don't know which file has a setting. Search them all.
@run grep -rn "port" /srv/class/config
-r :: go through all files in this folder and below
@see
File name, line number and line, for each match. This finds "where is this set?" in seconds.
@ask You want only the names of the files that contain "password" under /etc. What do you add to `sudo grep -r password /etc`?
* -l
- -n
- -v
= -l lists the files with a match, and nothing else.

@step Exactly this word
In a pattern, a dot means "any character". And `web1` is also found in `web10`. Two options make grep strict.
@run printf 'web.1\nweb-1\nweb.10\n' > ~/work/names.txt; grep 'web.1' ~/work/names.txt; echo ---; grep -F -w 'web.1' ~/work/names.txt
-F :: take the pattern as plain text. A dot is only a dot
-w :: whole words only, so web.1 doesn't fit web.10
@see
First all three lines. Then only `web.1`. You can join the options: `grep -Fw`.

@step Only the first one, or only the names
Sometimes you don't want all matches.
@run grep -m 1 ERROR /srv/class/logs/app.log; grep -rl ERROR /srv/class
-m 1 :: stop after the first match. It works together with -B and -A
-r :: through all files and folders
-l :: print only the names of the files, not the lines
@see
The first error of the log. Then the path of each file that has the word in it.

@watch VGgTmxXp7xQ :: The grep command: search files for patterns :: Corey Schafer
The best single video about grep. It ends with patterns, which are the next lesson.
- What do -w, -i and -l each do?
- How do you search a folder, but only in .txt files?
@watch NTfOnGZUZDk :: Where grep came from :: Brian Kernighan (Computerphile)
How Ken Thompson made grep, more or less overnight.
- What does the name stand for?

@read
## The options that matter
| Option | Does |
| --- | --- |
| `-i` | ignore capital and small letters |
| `-v` | lines that don't match |
| `-c` | count lines |
| `-n` | line numbers |
| `-l`, `-L` | names of files with, or without, a match |
| `-r` | a whole folder |
| `-w` | whole words only: `cat` doesn't match `category` |
| `-o` | print only the part that matched |
| `-A 3`, `-B 3`, `-C 3` | lines after, before, or both |
| `-F` | take the pattern as plain text, without special signs |
| `-E` | extended patterns (next lesson) |
| `-q` | print nothing, only set the exit code |

`--include='*.conf'` limits `-r` to some files. `--exclude-dir=.git` skips folders.

## Counting lines, not matches
`grep -c` counts **lines**. If a word is on a line three times, that's one. To count every match, print each on a line of its own and count those: `grep -o word file | wc -l`.

## The dot trap
In a pattern, a dot means "any character". So `grep 10.0.1.1 file` also finds `10.0.151`. When you search for an address, a file name or anything with odd signs, use `-F` for plain text, and add `-w` if it must stand alone.

This is a real cause of wrong conclusions: someone counts the visits from `10.0.1.1` and gets the visits from `10.0.1.10` to `10.0.1.19` too.

## grep in decisions
grep's exit code is 0 when it found something, 1 when it didn't, and 2 when there was a problem. Scripts use that:

```
if grep -q '^maria:' /etc/passwd; then
  echo "maria has an account"
fi
```

`-q` stops at the first match, so it's quick even on large files.

## Speed and habits
grep reads the whole file, but it does so extremely fast. Still, put the filter that removes the most lines first. `grep ERROR huge.log | sort` is much quicker than sorting first.

On compressed logs, use `zgrep`. In a Git project, `git grep` only looks at files that belong to the project. Developers often install `ripgrep` (`rg`), which searches folders in parallel and skips what Git ignores. The options are nearly the same, so learning grep first costs you nothing.

> When you look for a problem in a log, start wide: `grep -i -e error -e fail -e denied -e timeout`. Then narrow it down by removing the harmless ones with `-v`. Don't search only for the word you expect.

@lab
@setup mk $W/grep
@task Failed logins
In `/srv/class/logs/auth.log`, how many lines say `Failed password`? Save the number in `~/work/grep/failed.txt`.
@hint -c counts.
@check is $W/grep/failed.txt "$(grep -c 'Failed password' /srv/class/logs/auth.log)"
@solve grep -c "Failed password" /srv/class/logs/auth.log > ~/work/grep/failed.txt
@task One exact address
Save all lines of `/srv/class/logs/access.log` from the visitor `198.51.100.3` in `~/work/grep/visitor.txt`. Take care: there are other addresses that look like it.
@hint A dot matches any character. And what about addresses that only begin like this one?
@hint grep -Fw treats the pattern as plain text, as a whole word.
@check
f $W/grep/visitor.txt; diff -q <(awk '$1=="198.51.100.3"' /srv/class/logs/access.log) $W/grep/visitor.txt >/dev/null || no "Those aren't exactly the lines from 198.51.100.3."
@solve grep -Fw 198.51.100.3 /srv/class/logs/access.log > ~/work/grep/visitor.txt
@task Before the crash
In `/srv/class/logs/app.log`, find the **first** line with `database refused connection`. Save that line and the 5 lines before it (6 lines) in `~/work/grep/before.txt`.
@hint -m 1 stops after the first match, and -B gives you lines before it.
@hint grep -m1 -B5 "database refused connection" FILE
@check is $W/grep/before.txt "$(grep -m1 -B5 'database refused connection' /srv/class/logs/app.log)"
@solve grep -m1 -B5 "database refused connection" /srv/class/logs/app.log > ~/work/grep/before.txt

@quiz
@q `grep -c error app.log` prints 12. What does that mean exactly?
* 12 lines contain the word at least once
- The word appears 12 times
- There are 12 kinds of errors
- The error is on line 12
= -c counts lines. Use -o and wc -l to count every match.

@q You search for `10.0.0.5` and also get `10.0.045`. Why?
* A dot in a pattern stands for any one character
- The log is damaged
- grep ignores numbers
- grep always searches loosely
= Use grep -F for plain text.

@q Type the command that searches for "timeout" in all files under /etc/nginx, ignoring case.
~ (sudo )?grep (-(ri|ir|Ri|iR|rin|rni|irn|nri|inr|nir)|-r -i|-i -r) ["']?timeout["']? /etc/nginx/?
! grep -ri timeout /etc/nginx
= -r goes through the folder, -i ignores case.

@q In a script, how do you test whether a file contains a word, without printing anything?
* grep -q, and look at the exit code
- grep -v
- grep -n
- grep > file
= 0 means found, 1 means not found.

@q You want lines that contain ERROR or WARN. Which one is right?
* grep -e ERROR -e WARN app.log
- grep ERROR WARN app.log
- grep ERROR app.log | grep WARN
- grep -v ERROR WARN app.log
= The second would look in a file called WARN. The third finds lines with both.

@remember
- `-i` case, `-v` turn around, `-r` folders, `-n` line numbers, `-C 3` context.
- Dots are wild. Use `-F` for plain text and `-w` for whole words.
- Exit code: 0 found, 1 not found.

@lesson regex :: Regular expressions :: 55
@goals
- Read and write patterns with anchors, classes, repeats and groups
- Match exactly what you mean, and test that you don't match more
@big A regular expression describes the shape of a piece of text: "three digits, a dash, then letters".
@like A cookie cutter. You don't list the cookies. You describe the shape, and everything with that shape comes out.
@words
regular expression (regex) :: a pattern that describes text
anchor :: ties the pattern to the start or end of a line
character class :: a set of characters, any one of which fits, like [0-9]
quantifier :: says how many times the thing before it may appear
greedy :: takes as much text as it can

@step Tie it to the start or the end
`^` is the start of the line, `$` is the end.
@run cd /srv/class/config && grep '^port' app.conf; echo ---; grep -v -e '^#' -e '^$' app.conf
'^port' :: lines that start with port
'^#' :: lines that start with #, the comments
'^$' :: the start and then right away the end: an empty line
@see
First one line. Then the settings without comments and empty lines. You'll use that second trick on every settings file you ever read.

@step Describe the characters
`[0-9]` is one digit. `{3}` means exactly three of them. `-E` turns on the modern way of writing.
@run grep -Eo '[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}' /srv/class/logs/auth.log | sort | uniq -c
[0-9] :: one digit
{1,3} :: one to three times
\. :: a real dot. The backslash takes away its special meaning
-o :: print only the matching part
@see
Every address in the log, counted. You didn't need to know which column they're in.

@step Choices and groups
`|` means or. Brackets keep things together.
@run grep -E 'Failed password for (root|maria) from' /srv/class/logs/auth.log | head -3
(root|maria) :: either of the two
@see
Failed logins of those two users only.
@ask Which text does `^(cat|dog)s?$` match?
* dogs
- cat dog
- hotdog
= The whole line must be cat or dog, with an optional s at the end.

@step Greedy
A repeat takes as much as it can. See the difference.
@run echo '<b>one</b> and <b>two</b>' | grep -o '<b>.*</b>'; echo '<b>one</b> and <b>two</b>' | grep -oE '<b>[^<]*</b>'
.* :: any characters, as many as possible
[^<]* :: any characters except <, as many as possible
@see
The first takes everything from the first `<b>` to the **last** `</b>`. The second stops in time, and gives two matches.

@step At least so many
`{5,}` with a comma and nothing after it means: five or more. `\b` is the edge of a word.
@run echo '12 1234 123456' | grep -oE '[0-9]{4,}'; echo ---; echo '12 1234 123456' | grep -oE '\b[0-9]{4}\b'
{4,} :: four or more
\b[0-9]{4}\b :: exactly four: right before and right after them, the word ends
@see
`1234` and `123456`, then only `1234`. Without the edges, a part of the longer number would fit too.

@step One sign from a set
Square brackets hold any set you like. Here it's `#` or `;`, the two signs that start a comment in this file.
@run grep -E '^[#;]' /srv/class/config/app.conf; echo ---; grep -E '^(port|host) ' /srv/class/config/app.conf
^[#;] :: at the start of the line, one of these two signs
^(port|host) :: at the start, one of these two words
@see
The three comments, then two settings. The brackets `( | )` can hold any patterns, also `$` for "nothing more on this line".

@watch 528Jc3q86F8 :: Regular expressions :: Computerphile
Where they come from: a piece of mathematics from the 1950s that turned out to be useful.
- What are the three basic operations everything else is built from?
@watch sz_dsktIjt4 :: The Missing Semester, lecture 4: regular expressions on a real log :: MIT :: 8:55-23:29
The lecturer cleans up a real SSH log, makes mistakes on the way, and fixes them.
- Where does greedy matching bite?
- Why do they use a website to test the pattern?
@watch VGgTmxXp7xQ :: The grep command: patterns :: Corey Schafer :: 12:10-20:16
Phone numbers and other shapes, step by step.
- How is a pattern built up from left to right?

@read
## The signs
| Sign | Means | Example |
| --- | --- | --- |
| `.` | any one character | `c.t` fits cat, cut, c9t |
| `^` `$` | start and end of the line | `^root` |
| `[abc]` | one of these | `[aeiou]` |
| `[^abc]` | one that's not these | `[^0-9]` |
| `*` | the thing before it, 0 or more times | `ab*` fits a, ab, abbb |
| `+` | 1 or more | `[0-9]+` |
| `?` | 0 or 1 | `https?` |
| `{2,4}` | 2 to 4 times | `[a-z]{2,4}` |
| `(a|b)` | a or b | `(jpg|png)` |
| `\b` | edge of a word | `\bcat\b` |
| `\` | take the next sign as plain text | `\.` |

Named classes also exist, and handle letters of every language: `[[:digit:]]`, `[[:alpha:]]`, `[[:space:]]`. In many tools you can write `\s` for a space or tab and `\w` for a letter, digit or underscore. `\d` for a digit only works with `grep -P`.

## Three dialects
This confuses everybody at first:

- **Basic** (`grep`, `sed`): `+ ? { } ( ) |` are plain characters. With a backslash in front they become special.
- **Extended** (`grep -E`, `sed -E`, `awk`): they're special right away. Use this one.
- **Perl** (`grep -P`, Python, JavaScript): extended plus much more, such as `\d` and the lazy `.*?`.

Always write `-E` in this course, and you have one thing less to think about.

## Always put a pattern in single quotes
`$`, `*`, `|` and `\` also mean something to the shell. Single quotes keep the shell away.

## How to write a good one
1. Take a real line, and copy the part you want to match.
2. Replace the parts that change by classes: digits, not-spaces.
3. Add anchors or neighbours, so it fits in the right place only.
4. Test two things: does it match what it should, **and does it leave out what it shouldn't?** People forget the second.

`[0-9]{1,3}(\.[0-9]{1,3}){3}` finds addresses, and it also accepts 999.999.999.999. For finding addresses in a log that's fine. For checking what a user typed, it isn't. How strict you need to be depends on what happens when you're wrong.

## When not to use one
Regular expressions are for flat text. HTML, JSON and programming languages have parts inside parts, and a regular expression can't count how deep it is. Use a tool that understands the format: `jq` for JSON, a parser for HTML.

And be kind to the next reader. A pattern of 200 characters that nobody can read is a problem waiting to happen. Two simple steps are better than one clever one.

@lab
@setup
mk $W/regex
[ -e $W/regex/contacts.txt ] || { cat > $W/regex/contacts.txt <<'X'
Ada 502-555-0142 ada@example.com
Brian 5025550199 brian@example
Chen 615-555-017 chen@mail.example.org
Dora 615-555-0170 dora@example.org
Emil 312-555-01999 emil.k@example.net
Fay 312-555-0111 fay@@example.com
Gus (859) 555-0123 gus_1@example.io
X
own $W/regex; }
@task Real phone numbers
From `~/work/regex/contacts.txt`, save the lines with a phone number in **exactly** the form 000-000-0000 in `~/work/regex/phones.txt`. A number that has too many digits doesn't count.
@hint Three digits, dash, three digits, dash, four digits. What must come after the last digit?
@hint grep -E ' [0-9]{3}-[0-9]{3}-[0-9]{4} ' uses the spaces around it. \b works too.
@check
f $W/regex/phones.txt; is $W/regex/phones.txt "$(grep -E '^(Ada|Dora|Fay)' $W/regex/contacts.txt)"
@solve cd ~/work/regex; grep -E ' [0-9]{3}-[0-9]{3}-[0-9]{4} ' contacts.txt > phones.txt
@task Slow requests
In `/srv/class/logs/app.log`, each line ends in a time like `(2481 ms)`. Save the lines that took **1000 ms or more** in `~/work/regex/slow.txt`, using only grep.
@hint 1000 or more means: at least four digits.
@hint grep -E '\([0-9]{4,} ms\)$'
@check
f $W/regex/slow.txt; diff -q <(awk -F'[( ]' '$(NF-1)>=1000' /srv/class/logs/app.log) $W/regex/slow.txt >/dev/null || no "Those aren't exactly the lines with 1000 ms or more."
@solve grep -E '\([0-9]{4,} ms\)$' /srv/class/logs/app.log > ~/work/regex/slow.txt
@task Settings only
Save `/srv/class/config/app.conf` without empty lines and without comments in `~/work/regex/clean.conf`. In this file, both `#` and `;` start a comment.
@hint You want everything except comments and empty lines, so you need -v. The comments you found in Start.
@hint grep -Ev '^([#;]|$)'
@check is $W/regex/clean.conf "$(grep -Ev '^([#;]|$)' /srv/class/config/app.conf)"
@solve grep -Ev '^([#;]|$)' /srv/class/config/app.conf > ~/work/regex/clean.conf

@quiz
@q What does `^$` match?
* Empty lines
- Every line
- Lines with a dollar sign
- Nothing
= The start of the line, directly followed by the end.

@q Which line does `grep -E '^[A-Z][a-z]+$'` print?
* Linux
- linux
- LINUX
- Linux 1
= One capital, then one or more small letters, and nothing else on the line.

@q `ab*c` matches which of these?
* ac
- abab
- a*c
- bc
= b* means b, zero or more times. So a and c alone are enough.

@q You want a real dot in your pattern. What do you type?
~ \\\.
~ \[\.\]
! \.
= A plain dot fits any character. A backslash, or [.], makes it a real dot.

@q `<.*>` on the text `<a> and <b>` matches...
* <a> and <b>, all of it
- only <a>
- only <b>
- a and b
= Repeats are greedy. <[^>]*> would stop at the first >.

@remember
- `^` start, `$` end, `[...]` one of, `+` one or more, `?` maybe, `( | )` choice.
- Always `-E`, always single quotes.
- Test what it should match **and** what it shouldn't.

@lesson tables :: Sorting, counting and cutting :: 45
@goals
- Take columns from text with cut and tr
- Sort by any column, as text or as numbers
- Make a "top 10" of anything
@big Most text on a server is a table in disguise. With cut, sort and uniq you can take it apart and count it.
@like A stack of receipts. Tear off the shop names, put the same ones together, count each pile, biggest pile on top.
@words
field :: one column of a line
delimiter :: the sign between the fields, such as a comma or a colon
key :: the field that a sort looks at
stable :: equal lines keep the order they had

@step Take a column
`/etc/passwd` has fields with colons between them. Take the first and the last.
@run cut -d: -f1,7 /etc/passwd | head -4
-d: :: the fields are separated by colons
-f1,7 :: keep fields 1 and 7
@see
User names with their shells, such as `root:/bin/bash`.

@step Numbers are not text
Sort the same numbers in two ways.
@run printf '10\n9\n100\n' | sort | xargs; printf '10\n9\n100\n' | sort -n | xargs
sort :: as text, letter by letter
sort -n :: as numbers
xargs :: here only used to put the result on one line
@see
`10 100 9`, then `9 10 100`. As text, 1 comes before 9, whatever follows it.

@step Why sort comes before uniq
`uniq` only compares a line with the one directly above it.
@run cd /srv/class/data && uniq -c fruit.txt | head -4; echo ---; sort fruit.txt | uniq -c
uniq -c :: count equal lines that are neighbours
@see
Without sorting, apple shows up several times with a 1. After sorting, each fruit has one line. `Apple` with a capital is counted on its own.

@step The most useful line in Linux
Count, then sort by the count, largest first. Learn this ending by heart.
@run cut -d' ' -f1 /srv/class/logs/access.log | sort | uniq -c | sort -rn | head -5
sort -rn :: as numbers, reversed: largest first
head -5 :: the top five
@see
The five busiest visitors. Change the first part, and you have the top five of anything.
@ask You want the most common error messages in a log. What changes?
* Only the first part, which picks what to count
- The order of sort and uniq
- You need another tool
= Pick, sort, count, sort, cut off. The rest stays the same.

@step Skip the header
A table often has a first line with names. `tail -n +2` starts at line 2.
@run cd /srv/class/data && head -2 staff.csv; echo ---; tail -n +2 staff.csv | head -1
tail -n +2 :: with a plus: everything from line 2 on
@see
The header and the first person, then only the first person.

@step Sort by one column
Say what separates the columns (`-t`) and which column counts (`-k`).
@run cd /srv/class/data && tail -n +2 staff.csv | sort -t, -k3,3 -k5,5n | head -4
-t, :: the columns are separated by commas
-k3,3 :: first by column 3, and only that one: the department
-k5,5n :: if that's equal, by column 5, as a number. An r after it turns the order around: -k5,5nr
@see
Four people from the department `data`, the lowest salary first.

@step Take out a character
Files from Windows have an invisible `\r` at the end of each line. `cat -A` makes it visible, and `tr -d` removes it.
@run printf 'one\r\ntwo\r\n' > ~/work/dos.txt; cat -A ~/work/dos.txt; tr -d '\r' < ~/work/dos.txt | cat -A
cat -A :: show invisible characters. $ marks the end of a line, ^M is \r
tr -d '\r' :: delete each \r. tr has no file argument, so give it the file with <
@see
`one^M$` and `two^M$`, then `one$` and `two$`.

@watch sz_dsktIjt4 :: The Missing Semester, lecture 4: sort, uniq and columns :: MIT :: 28:33-36:50
From a messy log to a top ten.
- What does `sort -nk1,1` say, sign by sign?
@watch L2BFDyYknIg :: Filtering log files: failed logins :: Hackpens :: 7:45-15:36 :: extra
A longer example with an authentication log.
- Could you do it with fewer steps?

@read
## The tools
| Tool | Does | Good to know |
| --- | --- | --- |
| `cut` | keeps some columns | `-d` sign, `-f` fields, `-c1-8` by position |
| `sort` | puts lines in order | `-n` numbers, `-h` sizes like 2K, `-r` reverse, `-u` each line once |
| `uniq` | joins equal neighbours | `-c` count, `-d` only repeated ones, `-u` only single ones |
| `tr` | swaps or removes characters | `tr a-z A-Z`, `tr -d '\r'`, `tr -s ' '` |
| `wc` | counts | `-l` lines, `-w` words, `-c` bytes |
| `paste` | puts files side by side | `paste -sd+` joins lines with a + |
| `join` | joins two tables on a shared column | both must be sorted |
| `column -t` | lines up columns for reading | use it last |

## Sorting by a column
`sort -t, -k5,5nr staff.csv` reads as: fields are separated by commas, sort by field 5 only, as numbers, reversed.

Write `-k5,5` and not `-k5`. The short one means "from field 5 **to the end of the line**", which gives odd results when fields are equal.

You can give more than one key. `-k3,3 -k5,5nr` sorts by department, and inside each department by salary from high to low.

## Two limits of cut
**It takes every single delimiter.** Many tools line up their columns with several spaces, and `cut -d' '` sees an empty field between each two. Squeeze them first with `tr -s ' '`, or use awk, which handles this by itself.

**It doesn't understand quotes.** In a CSV, a field can be `"Smith, Ada"`, with a comma inside. cut splits there. For real CSV files, use a tool that knows the format, such as Python's csv module.

## The order depends on the language
Is `a` before `B`? It depends on your system's language setting. In English, `sort` ignores case at first and gives a, B, c. In plain byte order (`LC_ALL=C sort`), all capitals come first.

This causes strange errors: `comm` and `join` say *input is not in sorted order*, although you sorted it, because the two files were sorted under different settings. In scripts, put `LC_ALL=C` in front, so the result is the same on every machine. It's also quicker.

## Windows line endings
A file from Windows has an invisible `\r` at the end of every line. The last column then never matches anything, and scripts fail with `\r: command not found`. `file` tells you (*with CRLF line terminators*), and `tr -d '\r' < in > out` cures it.

@lab
@setup
mk $W/tables
[ -e $W/tables/win.txt ] || { printf 'alpha\r\nbeta\r\ngamma\r\n' > $W/tables/win.txt; own $W/tables; }
@task Who earns the most?
`/srv/class/data/staff.csv` has the columns id, name, department, city, salary and start. Save the **names** of the five people with the highest salary in `~/work/tables/top5.txt`, highest first. If two salaries are equal, the smaller id comes first.
@hint Leave out the header, sort by column 5, take the first five, then cut out the name.
@hint sort -t, -k5,5nr -k1,1n sorts by salary, then id.
@check
f $W/tables/top5.txt; is $W/tables/top5.txt "$(tail -n +2 /srv/class/data/staff.csv | sort -t, -k5,5nr -k1,1n | head -5 | cut -d, -f2)"
@solve tail -n +2 /srv/class/data/staff.csv | sort -t, -k5,5nr -k1,1n | head -5 | cut -d, -f2 > ~/work/tables/top5.txt
@task People per city
How many people work in each city? Save lines like `     31 Austin` (as `uniq -c` prints them) in `~/work/tables/cities.txt`, the largest city first.
@hint Take column 4, without the header, then the most useful line in Linux.
@check
f $W/tables/cities.txt; [ "$(awk '{print $1}' $W/tables/cities.txt | paste -sd+ | bc)" = 120 ] || no "The numbers should add up to 120. Is the header still in there?"
diff -q <(tail -n +2 /srv/class/data/staff.csv | cut -d, -f4 | sort | uniq -c | awk '{print $1,$2}' | sort) <(awk '{print $1,$2}' $W/tables/cities.txt | sort) >/dev/null || no "The counts per city aren't right."
awk '{print $1}' $W/tables/cities.txt | sort -rnc 2>/dev/null || no "The largest should come first."
@solve tail -n +2 /srv/class/data/staff.csv | cut -d, -f4 | sort | uniq -c | sort -rn > ~/work/tables/cities.txt
@task Cure the Windows file
Save `~/work/tables/win.txt` without its `\r` characters in `~/work/tables/unix.txt`.
@hint tr -d deletes characters.
@check f $W/tables/unix.txt; cmp -s $W/tables/unix.txt <(printf 'alpha\nbeta\ngamma\n') || no "Not the same text without \\r yet. Check with: file ~/work/tables/unix.txt"
@solve cd ~/work/tables; tr -d '\r' < win.txt > unix.txt

@quiz
@q `uniq -c` shows the same word on three different lines. What did you forget?
* To sort first
- The option -i
- To use cut
- Nothing, that's normal
= uniq only joins lines that are next to each other.

@q Type the command that sorts the file sizes.txt as numbers, largest first.
~ sort (-(nr|rn)|-n -r|-r -n) (\./)?sizes\.txt
! sort -rn sizes.txt
= -n for numbers, -r for reversed.

@q What does `sort -t: -k3,3n /etc/passwd` do?
* Sorts by field 3 as a number, with colons between fields
- Sorts by the first 3 letters
- Shows the first three lines
- Sorts by the third line
= Field 3 is the user's number, so you get users in order of their id.

@q A script from a Windows computer fails with `$'\r': command not found`. What's the cure?
* Remove the \r characters with tr -d '\r'
- Install Windows
- Run it with sudo
- Rename it to .sh
= Windows ends lines with two characters. Linux takes the extra one as part of the line.

@q `ps aux | cut -d' ' -f2` gives mostly empty lines. Why?
* The columns are lined up with many spaces, and cut counts each one
- ps has no second column
- cut only works on files
- You need sudo
= Squeeze them with tr -s ' ' first, or use awk '{print $2}'.

@remember
- Pick, `sort | uniq -c | sort -rn | head`. That's a top ten of anything.
- `sort -n` for numbers, `-h` for sizes, `-t` and `-k5,5` for a column.
- `uniq` only sees neighbours. `cut` counts every space.

@lesson sed :: Changing text with sed :: 45
@goals
- Replace text in a stream or in a file
- Work on chosen lines only
- Change a settings file with a command, safely
@big `sed` changes text as it flows by. You give it a small instruction, and it applies it to every line.
@like A stamp at the post office. Every letter that passes gets the same treatment, and nobody opens them one by one.
@words
stream editor :: an editor that you give orders in advance. It never opens a window
substitute :: replace one text by another
address :: says which lines an order is for
in place :: change the file itself, and not only the output

@step Replace
The order `s/old/new/` replaces the first match on each line. `g` at the end replaces them all.
@run echo "tea, tea and tea" | sed 's/tea/coffee/'; echo "tea, tea and tea" | sed 's/tea/coffee/g'
s :: substitute
/tea/coffee/ :: what to look for, and what to put there
g :: every match on the line (global)
@see
One coffee the first time, three the second time.

@step Only some lines
Put an address in front of the order: a line number, a range, or a pattern.
@run sed -n '1,3p' /srv/class/text/unix.txt; echo ---; sed '/^#/d; /^$/d' /srv/class/config/app.conf
-n :: don't print every line by itself
1,3p :: print lines 1 to 3
/^#/d :: delete lines that start with #
@see
The first three lines of the text. Then the settings without comments and empty lines. The files didn't change.

@step Change a file
First look at the result. Then do it with `-i`, and keep a copy.
@run mkdir -p ~/work/sed && cd ~/work/sed && cp /srv/class/config/app.conf . && sed -i.bak 's/^debug = true$/debug = false/' app.conf && diff app.conf.bak app.conf
-i.bak :: change the file in place, and keep the old one as app.conf.bak
^debug = true$ :: the whole line, so nothing else can match
diff :: show what's different
@see
One line changed: `< debug = true`, `> debug = false`. If diff shows more than you expected, you have the copy.
@ask Why write `^debug = true$` and not only `true`?
* Other settings may be true as well, and they'd change too
- sed needs long patterns
- It's faster
= Match as much as you need to be sure it's the right line.

@step When the text has slashes
Paths are full of `/`. Then use another sign between the parts.
@run echo "root /var/www;" | sed 's|/var/www|/srv/shop|'
s|old|new| :: the same order, with | between the parts
@see
`root /srv/shop;`. Any sign will do, as long as it's not in your text.

@step A sign that may be there
With `-E` you can use the patterns from the last lessons. `#?` means: a `#`, or none.
@run sed -E 's/^#?Port .*/Port 2222/; s/^#?MaxAuthTries .*/MaxAuthTries 3/' /srv/class/config/sshd_sample
-E :: the modern way of writing patterns
^#?Port .* :: the whole line for Port, whether it's a comment or not
; :: the next order
@see
`Port 2222` and `MaxAuthTries 3` without the `#` in front. The other lines are as they were.

@step Keep a part, and move it
What a pair of brackets matched, you can use again: `\1` is the first pair, `\2` the second.
@run echo "2026-10-14" | sed -E 's/(.*)-(.*)-(.*)/\3.\2.\1/'
(.*)-(.*)-(.*) :: three parts with dashes between them
\3.\2.\1 :: the third, the second, the first, with dots between them
@see
`14.10.2026`

@watch nXLnx8ncZyE :: The sed command :: Learn Linux TV :: 1:23-15:25
Replacing, other separators, and changing files, all on one screen.
- Why should you run it without -i first?
@watch sz_dsktIjt4 :: The Missing Semester, lecture 4: introduction to sed :: MIT :: 6:51-13:36
sed on a real log, and why the first pattern wasn't good enough.
- What do the brackets and `\2` do?

@read
## How sed works
sed reads a line, applies all your orders to it, prints it, and goes on to the next. It never holds the whole file, so it can handle files of any size.

An order is: *address, command*. Without an address, it goes for every line.

| Address | Lines |
| --- | --- |
| `5` | line 5 |
| `2,4` | lines 2 to 4 |
| `$` | the last line |
| `/ERROR/` | lines that match |
| `/BEGIN/,/END/` | from a match to the next match |
| `/x/!` | lines that do **not** match |

| Command | Does |
| --- | --- |
| `s/a/b/` | replace |
| `d` | delete the line |
| `p` | print it (use with `-n`) |
| `a text` | add a line after it |
| `i text` | put a line before it |
| `c text` | replace the whole line |

## Keeping parts of what you matched
Brackets remember a piece, and `\1`, `\2` put it back. `&` stands for the whole match.

```
$ echo "Thompson, Ken" | sed -E 's/([A-Za-z]+), ([A-Za-z]+)/\2 \1/'
```

This prints `Ken Thompson`. Use `-E`, as with grep, so that brackets are special without backslashes.

## Changing settings safely
Automation changes settings files all the time. Three rules make it safe:

1. **Match the whole line,** from `^` to `$`, and allow for spaces: `^#?Port[[:space:]].*`. The `#?` also catches the line if it's still a comment.
2. **Make it repeatable.** Running it twice should give the same file as running it once. `s/^#?Port .*/Port 2222/` is repeatable. `a Port 2222` adds another line each time. Engineers call this **idempotent**, and you'll hear that word for the rest of your career.
3. **Test before you restart.** Most services can check their settings: `sshd -t`, `nginx -t`.

What if the line isn't there at all? sed does nothing and says nothing. So check afterwards with `grep`.

## -i isn't quite "in place"
`sed -i` writes a new file and gives it the old name. So the inode changes. Hard links keep the old contents, and if the file was a symlink, it may be replaced by a normal file. (`--follow-symlinks` prevents that.) You learned enough in module 3 to see why.

On a Mac, `sed -i` needs an argument: `sed -i ''`. This is why some scripts work on Linux and fail on a Mac.

## When to use something else
For changing one word on many lines, sed is perfect. For columns, awk is better. For JSON or YAML, use `jq` or `yq`. And for one change in one file, open an editor.

@lab
@setup
mk $W/sed
[ -e $W/sed/sshd.conf ] || { cp /srv/class/config/sshd_sample $W/sed/sshd.conf; own $W/sed; }
[ -e $W/sed/names.txt ] || { printf 'Thompson, Ken\nRitchie, Dennis\nPerlman, Radia\n' > $W/sed/names.txt; own $W/sed; }
@task Harden a settings file
In `~/work/sed/sshd.conf`, change three things **with sed**: the port to 2222, `PermitRootLogin` to `no`, and `PasswordAuthentication` to `no`. The line for the port is a comment now, and must become active. The file keeps its 5 lines.
@hint It's the same as in Start. First without -i, look at the result, and then with -i.
@hint sed -i -E 's/^#?Port .*/Port 2222/; s/^PermitRootLogin .*/PermitRootLogin no/; ...' sshd.conf
@check
f $W/sed/sshd.conf; g(){ grep -qx "$1" $W/sed/sshd.conf || no "I can't find the exact line: $1"; }
g "Port 2222"; g "PermitRootLogin no"; g "PasswordAuthentication no"; g "X11Forwarding yes"
[ "$(wc -l < $W/sed/sshd.conf)" = 5 ] || no "The file should still have 5 lines."
@solve cd ~/work/sed; sed -i -E 's/^#?Port .*/Port 2222/; s/^#?PermitRootLogin .*/PermitRootLogin no/; s/^#?PasswordAuthentication .*/PasswordAuthentication no/' sshd.conf
@task Turn the names around
Turn each line of `~/work/sed/names.txt` from `Thompson, Ken` into `Ken Thompson`, and save the result in `~/work/sed/turned.txt`.
@hint Two pairs of brackets, then \2 \1.
@check is $W/sed/turned.txt "Ken Thompson Dennis Ritchie Radia Perlman"
@solve cd ~/work/sed; sed -E 's/(.*), (.*)/\2 \1/' names.txt > turned.txt

@quiz
@q What does `sed 's/a/b/'` do to the line `banana`?
* bbnana
- bbnbnb
- banana
- bnn
= Without g, only the first match on each line changes.

@q Type a sed command that prints only line 7 of app.log.
~ sed -n ['"]?7p['"]? (\./)?app\.log
~ sed ['"]7!d['"] (\./)?app\.log
! sed -n '7p' app.log
= -n keeps the other lines quiet, and p prints the one you want.

@q A script runs `echo "Port 2222" >> sshd_config` at each deployment. What's wrong?
* It adds another line every time. It isn't repeatable
- echo can't write settings
- The port is too high
- Nothing
= Replace the line instead, so that a second run changes nothing.

@q Why use `s|/var/www|/srv|` in place of `s/...`?
* The text itself has slashes in it
- It's quicker
- | means "or"
- It changes all matches
= Any sign may separate the parts. Otherwise each slash needs a backslash.

@q You ran `sed -i` with a pattern that matches nothing. What do you see?
* Nothing at all, and the file is the same
- An error
- An empty file
- The whole file on the screen
= That's why you check with diff or grep afterwards.

@remember
- `s/old/new/g` replaces. `/pattern/d` deletes. `-n '5p'` prints.
- Look first, then `-i.bak`, then `diff`.
- Changes should be repeatable: running twice gives the same file.

@lesson awk :: Working with columns in awk :: 55
@goals
- Print, choose and calculate with columns
- Add up and group with an awk array
- Decide between awk, a pipeline and a real program
@big `awk` reads a line, splits it into columns, and runs your small program on it. It can add, compare and count.
@like A clerk with a calculator who goes through a table, row by row, with your instructions on a note.
@words
record :: one line, for awk
$1, $2, $NF :: the first, the second and the last column
NR :: the number of the line awk is on
associative array :: a list where the places have names instead of numbers, like count["web"]

@step Print columns
`$1` is column 1. awk splits at spaces and tabs, however many there are.
@run awk '{print $1, $4}' /srv/class/data/servers.txt | head -4
'{ ... }' :: the program, run for each line
print $1, $4 :: print these columns with a space between them
@see
Server names and how full they are.

@step Choose lines
Put a condition in front of the braces.
@run awk '$3 == "down" {print $1 " is down"}' /srv/class/data/servers.txt
$3 == "down" :: only for lines where column 3 is exactly down
@see
The servers that are down. With grep you'd also find a server that's **named** down.

@step Add up
`BEGIN` runs before the first line, `END` after the last.
@run awk '{sum += $10; n++} END {print n " requests, " sum/1024/1024 " MB"}' /srv/class/logs/access.log
sum += $10 :: add column 10 (the size) to sum
n++ :: add one to n
END {...} :: after the last line, print the totals
@see
4000 requests and the total number of megabytes.

@step Group
An array with names as places counts per group, in one pass and without sorting.
@run awk -F, 'NR > 1 {n[$3]++; pay[$3] += $5} END {for (d in n) print d, n[d], int(pay[d] / n[d])}' /srv/class/data/staff.csv
-F, :: columns are separated by commas
NR > 1 :: skip line 1, the header
n[$3]++ :: count, per department
for (d in n) :: go through all departments
@see
Each department with its number of people and its average salary. That would take a spreadsheet a few minutes.
@ask What does `awk 'NR % 2 == 0' file` print?
* Every second line
- Lines with an even number in them
- The first two lines
= NR is the line number. A condition without braces means: print the line.

@step Two conditions, and a number with a sign
Column 4 is text such as `97%`. `+0` turns it into the number 97. `&&` means that both must be true.
@run awk '$3 == "up" && $4+0 < 20 {print $1, $4}' /srv/class/data/servers.txt
$4+0 :: use the number at the start of column 4
&& :: and. `||` would be or
@see
The servers that are up and less than 20% full.

@step Round a number
`printf` in awk lets you say how a number looks.
@run awk '{s += $10} END {printf "%.1f KB on average\n", s / NR / 1024}' /srv/class/logs/access.log
NR in END :: how many lines there were in all
%.1f :: a number goes here, with one digit after the dot
\n :: a new line. printf doesn't add one by itself
@see
Something like `25.1 KB on average`.

@watch 9YOZmI-zWok :: Learning awk is essential for Linux users :: DistroTube
Columns, conditions and small programs, at an easy pace.
- What does -F change?
@watch sz_dsktIjt4 :: The Missing Semester, lecture 4: awk :: MIT :: 32:32-41:51
awk as part of a longer pipeline, and when it can replace the rest of it.
- How do they count users with a condition on two columns?
@watch jJ02kEETw70 :: Everyone needs to learn a little bit of awk :: Gary Explains :: extra
Goes as far as functions and loops.
- Which of these programs would you rather write in Python?

@read
## The shape of a program
```
awk 'BEGIN { before }  condition { for each line }  END { after }' file
```

Every part can be left out. A condition alone prints the line. Braces alone run for every line.

| Name | Holds |
| --- | --- |
| `$0` | the whole line |
| `$1`, `$2` | columns |
| `NF` | the number of columns, so `$NF` is the last one |
| `NR` | the line number |
| `FS`, `OFS` | the separator for reading, and for printing |

Conditions can compare (`$5 > 100`), match a pattern (`$1 ~ /^web/`), and be joined with `&&` and `||`.

## Useful lines
| Question | Program |
| --- | --- |
| last column | `awk '{print $NF}'` |
| lines longer than 80 | `awk 'length > 80'` |
| from line 10 to 20 | `awk 'NR >= 10 && NR <= 20'` |
| sum of column 3 | `awk '{s += $3} END {print s}'` |
| largest value | `awk '$2 > max {max = $2; line = $0} END {print line}'` |
| each line once, order kept | `awk '!seen[$0]++'` |

The last one is famous. `seen[$0]` starts at 0, so `!seen` is true the first time. Then it's raised, and the same line doesn't get through again. No sorting needed.

## Nice output
`printf` gives you control over width and decimals:

```
awk '{printf "%-10s %6.1f%%\n", $1, $2}'
```

`%-10s` is text in 10 places, to the left. `%6.1f` is a number in 6 places with one decimal. `%%` is a real percent sign.

## Values from the shell
The program is in single quotes, so shell variables don't work inside it. Pass them in with `-v`:

```
limit=80; awk -v max="$limit" '$4+0 > max' servers.txt
```

`$4+0` makes a number of `97%`: awk reads the digits from the start and stops at the sign.

Don't build the program by pasting variables into it. A strange value could then become part of the program. You'll meet this idea again as *injection*, in the security courses.

## Awk, pipeline or program?
- One simple question: a pipeline.
- Columns with calculations or groups: awk.
- More than about ten lines, or something others must maintain: Python.

There are several versions of awk. Your server has `mawk`, which is small and fast. Many systems have `gawk`, which can do more. If a program from the web fails, that's often why.

@lab
@setup mk $W/awk
@task The heavy visitors
In `/srv/class/logs/access.log`, column 1 is the visitor and column 10 the number of bytes sent. Which visitor received the most bytes in total? Save only the address in `~/work/awk/heaviest.txt`.
@hint Add up per visitor in an array, then print all totals, and sort.
@hint awk '{b[$1] += $10} END {for (i in b) print b[i], i}' FILE | sort -rn | head -1
@check is $W/awk/heaviest.txt "$(awk '{b[$1]+=$10} END{for(i in b) printf "%d %s\n", b[i], i}' /srv/class/logs/access.log | sort -rn | awk 'NR==1{print $2}')"
@solve awk '{b[$1]+=$10} END{for(i in b) printf "%d %s\n", b[i], i}' /srv/class/logs/access.log | sort -rn | awk 'NR==1{print $2}' > ~/work/awk/heaviest.txt
@task Nearly full
From `/srv/class/data/servers.txt`, save the names of all servers that are `up` **and** more than 70% full in `~/work/awk/full.txt`, in the order of the file.
@hint Column 3 is the state, and column 4 something like 97%.
@hint $4+0 makes a number of it, as in Start.
@check is $W/awk/full.txt "$(awk '$3=="up" && $4+0>70 {print $1}' /srv/class/data/servers.txt)"
@solve awk '$3=="up" && $4+0>70 {print $1}' /srv/class/data/servers.txt > ~/work/awk/full.txt
@task Error rate
What percentage of the requests in `/srv/class/logs/access.log` failed on the server's side (column 9 is 500 or higher)? Save it with **one decimal**, such as `7.3`, in `~/work/awk/rate.txt`.
@hint Count the bad ones, and use NR in END for the total.
@hint printf "%.1f\n", 100 * bad / NR
@check is $W/awk/rate.txt "$(awk '$9>=500{b++} END{printf "%.1f", 100*b/NR}' /srv/class/logs/access.log)"
@solve awk '$9>=500{b++} END{printf "%.1f\n", 100*b/NR}' /srv/class/logs/access.log > ~/work/awk/rate.txt

@quiz
@q Type an awk program (the whole command) that prints the last column of data.txt.
~ awk ['"]\{ ?print \$NF ?;? ?\}['"] (\./)?data\.txt
! awk '{print $NF}' data.txt
= NF is the number of columns, so $NF is the last one.

@q What does `awk '$3 > 100' file` do?
* Prints lines whose third column is more than 100
- Prints the third column
- Writes to a file called 100
- Prints 100 lines
= A condition without braces prints the whole line.

@q Why does awk handle the output of `ps` better than `cut -d' '`?
* It treats any number of spaces as one separator
- It knows ps
- It's newer
- cut can't read pipes
= That's awk's default way of splitting.

@q What does `awk '!seen[$0]++'` print?
* Each different line once, in the original order
- Only lines that appear twice
- The sorted lines
- The number of lines
= The first time, the count is 0, so the condition is true.

@q You need the average of column 2. What goes in END?
* print sum / NR
- print $2 / 2
- print NR / sum
- print avg($2)
= Add up with sum += $2 for each line, and divide by the number of lines at the end.

@remember
- `awk 'condition {action}'`. `$1` first, `$NF` last, `NR` line number.
- Arrays group: `n[$1]++`, then print them in `END`.
- Pass shell values with `-v`. Above ten lines, use Python.

@solo One question, your own tools
`~/work/solo/shop.log` has lines such as `2026-10-14 12:03 order=118 user=sam total=42.50 status=paid`. The fields can be in a different order on each line. Save the **sum of `total` for all orders with status=paid** in `~/work/solo/sum.txt`, with two decimals.
@setup
mk $W/solo; rm -f $W/solo/sum.txt
python3 - "${SEED:-1}" > $W/solo/shop.log <<'X'
import random, sys
r = random.Random(int(sys.argv[1]))
for i in range(80):
    f = [f"order={100+i}", f"user={r.choice(['sam','ada','kim'])}", f"total={r.randint(300, 9000)/100:.2f}", f"status={r.choice(['paid','paid','open','unpaid'])}"]
    r.shuffle(f); print(f"2026-10-14 12:{i%60:02d}", *f)
X
own $W/solo
@check is $W/solo/sum.txt "$(python3 -c "
import re
print('%.2f' % sum(float(re.search(r'total=(\S+)', l)[1]) for l in open('$W/solo/shop.log') if re.search(r'status=paid(\s|$)', l)))")"
@solve grep -w 'status=paid' ~/work/solo/shop.log | grep -o 'total=[0-9.]*' | cut -d= -f2 | awk '{s+=$1} END{printf "%.2f\n", s}' > ~/work/solo/sum.txt

@exam
@q Which command puts both results and errors of `job` at the end of job.log?
~ job ?>> ?job\.log 2>&1
~ job ?&>> ?job\.log
! job >> job.log 2>&1
= Set 1 first, then copy it to 2. In bash, &>> does both.

@q `grep ERROR app.log | wc -l > /etc/count` fails with "Permission denied", and you add sudo in front. What happens?
* It still fails: your own shell opens /etc/count
- It works
- grep fails now
- It counts root's errors
= sudo only covers grep here. Use ... | sudo tee /etc/count.

@q Which pattern (with grep -E) matches lines that are exactly a time such as 09:45?
* ^[0-9]{2}:[0-9]{2}$
- [0-9]{2}:[0-9]{2}
- ^[0-9]*:[0-9]*
- ^..:..
= The anchors make it the whole line, and the counts fix the number of digits.

@q A pipeline ends in `| sort | uniq -c | sort -rn | head`. What does the second sort work on?
* The counts in front of each line
- The original lines
- The line numbers
- The file names
= uniq -c writes the count at the start of the line, and sort -rn puts the largest on top.

@q You must replace the value of `workers` in a settings file on 200 servers, and the job may run more than once. Which is best?
* sed -i -E 's/^workers *=.*/workers = 8/' app.conf
- echo "workers = 8" >> app.conf
- sed -i 's/4/8/' app.conf
- sed -i '3c workers = 8' app.conf
= It finds the line by its name, matches the whole value, and gives the same file however often it runs.

@q `awk -F: '$3 >= 1000 {print $1}' /etc/passwd` prints...
* user names whose number is 1000 or higher
- the first 1000 users
- users with 1000 files
- the third column
= Field 3 is the user's number. Ordinary people start at 1000.
