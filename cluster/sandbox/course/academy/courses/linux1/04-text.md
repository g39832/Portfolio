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
You've used `>` many times. In this lesson you'll learn what really happens there, because logs, scripts and nightly jobs all depend on it.

First a folder for this lesson.
@run mkdir -p ~/work/streams && cd ~/work/streams
mkdir -p ~/work/streams && cd ~/work/streams :: make a folder for this lesson and go there
@see
Your prompt ends in `~/work/streams$`.
@then Send the output somewhere else
When a program prints something, it doesn't know where that goes. It just puts text into a kind of pipe that leads out of it. Normally the other end is your screen. With `>` you connect the other end to a file. This is called **redirecting**: you send the output in another direction.

@run date > log.txt
date > log.txt :: write the date into the file, starting fresh
@see
Nothing on the screen. The date went into the file.
@then Add to it
Remember the two arrows. `>` starts the file fresh, so what was in it is gone. `>>` adds to the end.
@run date >> log.txt
date >> log.txt :: write the date again, at the end of the same file
@see
Nothing again.
@then Look
How many lines do you expect?
@run cat log.txt
cat log.txt :: look at the file
@see
The date, twice. With `>` both times, there would be only one line, because the second would have replaced the first.

@step Complaints are separate
Here's something that surprises everybody. A program doesn't have one way out. It has **two**. One is for results. The other is for complaints, such as error messages. Normally both lead to your screen, so you can't tell them apart.

Make them visible. Ask `ls` for two folders at once: `/srv`, which exists, and `/nope`, which doesn't.
@run cd ~/work/streams && ls /srv /nope
cd ~/work/streams :: go to your practice folder
ls /srv /nope :: list two folders. The second isn't there, so ls complains about it
@flags fails
@see
Two kinds of lines: a complaint about `/nope`, and the contents of `/srv`.
@then Redirect, and watch
Now send the output to a file. `>` only redirects the first way out. Which lines will still show up?
@run ls /srv /nope > found.txt
ls /srv /nope :: the same two folders
> found.txt :: put the results into this file
@flags fails
@see
The complaint about `/nope` is still on your screen, although you redirected the output.
@then What's in the file?
So where did the rest go?
@run cat found.txt
cat found.txt :: what ended up in the file?
@see
Only the result, without the complaint.

So the two really are separate. That's on purpose. If errors went into the file too, you wouldn't notice that something was wrong.

@step Send each its own way
The system gives these ways in and out a number. Number **1** is for results, and it's called *standard output*. Number **2** is for errors, and it's called *standard error*. (There's also number 0, the way **in**, which is normally your keyboard.)

To redirect the errors, put their number in front of the arrow: `2>`. No space between the 2 and the arrow.

@run cd ~/work/streams && ls /srv /nope 2> problems.txt
cd ~/work/streams :: go to your practice folder
ls /srv /nope :: a result and a complaint
2> problems.txt :: errors go into this one
@flags fails
@see
Only the contents of `/srv`. This time the complaint is missing from your screen.
@then Where's the complaint?
It should be in the file now.
@run cat problems.txt
cat problems.txt :: read the errors
@see
`ls: cannot access '/nope': No such file or directory`.
@then Each to its own file
You can use both arrows in one command. (`>` alone is short for `1>`.)
@run ls /srv /nope > found.txt 2> problems.txt
> found.txt :: results go into this file
2> problems.txt :: errors go into this one
@flags fails
@see
Nothing at all on your screen. Both went into a file.

You've also seen `2>/dev/null` before. Now you can read it: send the errors to `/dev/null`. That's a special file that forgets everything you put into it, like a bin without a bottom.
@ask A nightly job runs `backup.sh > /dev/null`. What happens to its error messages?
* They still come out, because only normal output is thrown away
- They're thrown away too
- They stop the job
= Errors are number 2. That's useful: the job is quiet when all is well, and speaks when it isn't.

@step Both into one file
Sometimes you want everything in one file, in the order in which it happened. A log, for example, should have the errors right between the other lines.

For that you write `2>&1`. Read it as: "send 2 to the same place as 1". The `&` only says that the 1 is a number of a way out. Without it, you'd get a file that's called `1`.

The order matters. First you say where 1 goes, and then you say that 2 goes to the same place. So `2>&1` comes **after** the file.

@run cd ~/work/streams && ls /srv /nope > all.txt 2>&1
cd ~/work/streams :: go to your practice folder
> all.txt :: results go into this file
2>&1 :: and errors go to the same place as the results
@flags fails
@see
Nothing on the screen. Everything went into the file.
@then Look at the file
Both should be in there.
@run cat all.txt
cat all.txt :: look at the file
@see
The complaint and the result, together.

You'll see `2>&1` in nearly every script that somebody else wrote. It looks like a secret code, but now you can read it.

@step Write where only root may
Some files belong to the administrator, who's called **root**. Your own user may read them, but not change them. `sudo` in front of a command runs it as root.

So you'd think that `sudo echo hello > /etc/note` works. It doesn't. Why? Who writes the file? Not `echo`. **Your shell** sees the `>` and opens the file, before `sudo` even starts. And your shell is you, not root.

The way out is a program that writes the file by itself: `tee`. It takes what comes through the pipe, writes it into a file, and also shows it. Now `sudo` helps, because `tee` is the one who writes.
@run echo "made by me" | sudo tee /etc/campus-note; cat /etc/campus-note
echo "made by me" :: make the text
| :: hand it to the next command
sudo tee /etc/campus-note :: as root: write it into this file, and show it
cat /etc/campus-note :: reading is allowed for everyone
@see
`made by me`, twice. The first is from `tee`, which always shows what it writes. The second is from the file.

`tee` replaces the file, like `>`. To add to the end, use `tee -a`, which is like `>>`.

@step Write a longer text
How do you write a file with several lines? You know `printf` and its `\n`, but for a long text that gets ugly. There's a nicer way, called a **here document**. You tell the shell: "take all the following lines, until you see my end word".

You start it with `<<` and a word of your choice. People often use `END`. Then you type your lines. When you write the word alone on a line, the text is complete.

Here the text goes to `cat`, and `cat` passes it on into a file.
@run
cat > ~/work/streams/letter.txt <<'END'
Dear reader,
it costs $5.
END
cat ~/work/streams/letter.txt
---
cat > ~/work/streams/letter.txt :: whatever cat gets, goes into this file
<<'END' :: take the lines below this one, up to a line with only END on it
the quotes around 'END' :: take the text exactly as it is. Without them, the shell would try to replace the $5 with something
@see
Two lines, exactly as you wrote them. The word `END` isn't in the file.

If you type it by hand, the prompt changes to `>` after the first line. That only means "go on, I'm listening". If you get stuck there, type `END` and Enter, or press Ctrl+C.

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

The names are short forms. *stdin* is "standard input", *stdout* is "standard output", and *stderr* is "standard error". You'll hear people say "standard out".

If the program opens a file, that gets the next number, 3, and so on.

Results and errors both land on your screen, so it's easy to think that they're the same. But when you join programs with a pipe, the difference matters. Only the results travel on through the pipe. The errors still come to you.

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

So `2>&1` means "point 2 to where 1 points **at this moment**". It doesn't tie the two together for good.

**Reading and writing one file.** `sort names.txt > names.txt` leaves you with an empty file. The shell empties the file before `sort` gets to read it. Use another name and then `mv`, or `sort -o names.txt names.txt`.


## Here documents
To give a program several lines, use a **here document**:

```
cat > app.conf <<'END'
port=8080
name=shop
END
```

Everything up to the word `END` becomes the input.

What about the quotes? A `$` has a special meaning for the shell: it replaces `$NAME` with a value that it has stored under that name. (Such a stored value is a **variable**. Module 6 is about them.) With quotes around the first `'END'`, the shell leaves every `$` alone. If in doubt, use the quotes.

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
field :: one piece of a line, such as the third word

@step One connection
How many files are in `/etc`? No program does exactly that. But there's one that lists files, and another that counts lines. Together they have your answer.

You've used the pipe `|` a few times. Now look at it properly. It connects the way **out** of the left program with the way **in** of the right one. So the right program reads what the left one prints, as if you had typed it in.

`wc` counts (*word count*), and with `-l` it only counts **l**ines.
@run ls /etc | wc -l
ls /etc :: print the names, one on each line
| :: don't show them, but give them to the next program
wc -l :: count the lines that come in
@see
One number, more than a hundred.

Think about what you didn't need: a file for the list, and a program that was made for this question. `ls` knows nothing about counting, and `wc` knows nothing about folders. This is the "garden hose" idea from your first lesson.

@step Build it up slowly
The question: what kinds of messages are in the app's log, and how many of each? A line looks like this:

```
2026-10-14 00:05:25 [WARN] shop: slow query (485 ms)
```

The kind is the third word. Don't type a long line all at once. Do one move, look, and then add the next.

First move: take the third word out of each line.
@run cut -d' ' -f3 /srv/class/logs/app.log | head -3
cut :: take a piece out of each line
-d' ' :: the pieces are separated by a space (d for delimiter)
-f3 :: take piece number 3 (f for field)
| head -3 :: for now, only look at the first 3
@see
Three words, such as `[INFO]`. So the first move is right.
@then Put equal words together
Add `sort`. It puts the lines in order, so equal ones end up next to each other.
@run cut -d' ' -f3 /srv/class/logs/app.log | sort | head -3
cut -d' ' -f3 :: the same as before: the third word
sort :: put the lines in order. So equal ones end up next to each other
head -3 :: still only a look
@see
Three times `[DEBUG]`. They're all together at the top now.
@then Count them
Now take the `head` away, and count.
@run cut -d' ' -f3 /srv/class/logs/app.log | sort | uniq -c
uniq -c :: make one line out of equal neighbours, and count them
@see
The finished table: about 129 DEBUG, 59 ERROR, 330 INFO and 82 WARN.

**Why `sort` first?** `uniq` only compares a line with the one just above it. If equal lines aren't next to each other, it doesn't notice. So these two nearly always come together: `sort | uniq -c`.

@step All parts run at once
You might think that the left program finishes first, and then the right one starts. But no: they all run **at the same time**, and the text flows through.

Here's the proof. `yes` is an odd little program that prints the letter `y` forever. If the right side had to wait for it to finish, you'd wait forever too.
@run yes | head -3
yes :: print y again and again, without end
| head -3 :: take 3 lines, and then stop
@see
Three times `y`, and your prompt is back at once.

When `head` had its three lines, it left. Then nobody was listening to `yes` any more, and the system stopped it. That's why you can look at the start of a huge file without waiting for the rest.
@ask Why does `less` open a pipeline from a 10 GB log right away?
* Both programs run at the same time, and less only takes what it shows
- The log is put in memory first
- less guesses
= Text flows in small pieces, and the kernel makes the left side wait when the right side is slow.

@step A hidden failure
Remember the exit code: every command leaves a number behind, and 0 means that it worked. But what's the exit code of **several** commands in a pipe? It's only that of the **last** one.

Here the first part fails, because there's no such file. But the last part, `wc`, works fine: it counts nothing, and that's 0 lines.
@run cat /nope 2>/dev/null | wc -l
cat /nope :: this fails. There's no such file
2>/dev/null :: throw the error message away, so that you don't see it
wc -l :: counts 0 lines, and is happy with that
@see
`0`. It looks like a normal answer.
@then Did it work?
Ask for the exit code.
@run echo "exit code: $?"
echo "exit code: $?" :: print the number the last command left behind
@see
`exit code: 0`. Something failed, and nobody told you. Imagine that the left part was your backup.
@then Start a second shell
There's a switch that fixes this. To try it without changing your own shell, start a second one with `bash -c '...'`. It runs what's between the quotes, and is gone again. First see that this works.
@run bash -c 'echo hello'
bash -c '...' :: run this in a new shell, only for a moment
echo hello :: what the new shell should do
@see
`hello`.
@then Turn on the switch
The switch is called `pipefail`. With it, the pipeline fails as soon as **any** part fails.
@run bash -c 'set -o pipefail; cat /nope 2>/dev/null | wc -l'
set -o pipefail :: from now on, a failure in any part counts
cat /nope 2>/dev/null | wc -l :: the same failing pipe as before
@flags fails
@see
`0` again. It looks the same, so ask for the number.
@then Now it's reported
The exit code again.
@run echo "exit code: $?"
echo "exit code: $?" :: print the number that shell left behind
@see
`exit code: 1`. It's the same failure, and now you're told.

You'll use `pipefail` in every script you write.

@step How many different ones?
Another question that comes up all the time: not "how many?" but "how many **different** ones?" How many different visitors were there, and how many different errors?

Start as before: the third word of each line, in order. This time use `uniq` without `-c`. It keeps one line of each kind.
@run cut -d' ' -f3 /srv/class/logs/app.log | sort | uniq
cut -d' ' -f3 :: the third word of each line
sort :: equal ones next to each other
uniq :: keep only one of each
@see
Four lines: DEBUG, ERROR, INFO and WARN.
@then Count what's left
Four is easy to see. With 300 you'd want a number. `wc -l` counts the lines. To keep the command short, use `sort -u`, which does `sort | uniq` in one go (u for *unique*).
@run cut -d' ' -f3 /srv/class/logs/app.log | sort -u | wc -l
sort -u :: in order, and only one of each
wc -l :: how many lines are left?
@see
`4`.

In the lab you'll count different visitors in this way. Build it up slowly, and look after each part.

@step What's missing on the other side?
You have two lists: who works here, and who has an account. Who's missing? Make the first list.
@run cd ~/work && printf 'ada\nken\nlinus\n' > here.txt
cd ~/work :: go to your work folder
printf 'ada\nken\nlinus\n' > here.txt :: make the first list, with three names
@see
Nothing. The list is made.
@then The second list
Another three names. Two of them are the same.
@run printf 'ada\nlinus\nrob\n' > list.txt
printf 'ada\nlinus\nrob\n' > list.txt :: make the second list
@see
Nothing again.
@then Compare them
`comm` compares two lists and shows what they have in **comm**on, and what they don't. Both lists must be sorted. It prints three columns:

1. lines that are only in the first list
2. lines that are only in the second
3. lines that are in both

@run comm here.txt list.txt
comm here.txt list.txt :: compare them, all three columns
@see
First the three columns. They're shown by how far a name is moved to the right: `ken` at the left is only in the first list, `rob` is only in the second, and `ada` and `linus` are in both.

@then Only one column
To see only one column, switch off the others. `-23` means "without columns 2 and 3".
@run comm -23 here.txt list.txt
comm -23 here.txt list.txt :: only column 1: in the first, and not in the second
@see
Only `ken`. He's in the first list and not in the second. That's the answer.

@step Compare without making files
In the last step you made two files only to compare them. Often the lists come from commands, and you don't want to leave files lying around.

Then write `<( )` around a command. The shell runs it, and hands its output to the other program as if it were a file. Read `<(ls /srv/class/text)` as "a file with the output of this ls".
@run comm -23 <(ls /srv/class/text) <(echo poem.txt)
comm -23 :: show what's only in the first list
<(ls /srv/class/text) :: the first list: the names in this folder
<(echo poem.txt) :: the second list: just one name
@see
`unix.txt`. It's in the folder, and not in the second list.

There's no space between `<` and `(`. With a space you get a `syntax error`, which means that the shell can't make sense of your line.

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
A pipe is a small piece of memory that the kernel sets aside, big enough for a few pages of text. The left program puts text in, and the right one takes it out.

What if one is faster than the other? If the pipe is full, the kernel lets the left program wait. If it's empty, the right one waits. So they always keep the same speed. That's why a file of any size can flow through: only a small piece of it is in memory at any moment.

And if the right program leaves, the kernel tells the left one to stop. That's what ended `yes`.

## How to build one
1. Look at a few lines of the raw data with `head`.
2. Add one filter. Look again.
3. When it's right, take away the `head`.

Ask at each step: what does one line look like now? If you can't say, look.

`tee` helps in the middle: `... | tee step2.txt | ...` saves a copy of what passes, without disturbing it.

## Pipes carry only results
Stream 2 doesn't go through a pipe. Errors stay on the screen, which is what you want. If you do need to search through error messages, join them first: `command 2>&1 | grep refused`, or in bash `command |& grep refused`.

## When a command doesn't read input
There are two ways to give something to a program: as **input**, through a pipe, or as **arguments**, the words after its name. Some commands, such as `rm`, `cp` and `echo`, only look at their arguments. So `cat list.txt | rm` doesn't work: `rm` never looks at what comes through the pipe. For that there's a translator called `xargs`, which you'll learn in module 5.

You can also put a command's output right into the line of another command, with `$( )`. The shell runs what's in the brackets first, and writes its output in that place:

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

The left part reads all the data out of a database called *shop*, and the right part compresses it. Now suppose that the database isn't running. The left part fails. But `gzip` happily compresses nothing, and the script reports success. People find out on the day they need the backup.

That's why `set -o pipefail` is so important. With it, the script would have failed, and somebody would have looked.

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
You've used `grep` a little. Now you'll learn it well, because it's probably the tool you'll use most on a server. Something is wrong, there's a log with ten thousand lines, and you need the twenty that matter.

`grep` reads a text line by line. If your word is in the line, it prints the whole line. If not, it skips it. What you search for is called the **pattern**, and a line that has it is a **match**.

The order is always: pattern first, then the file. If the pattern has a space in it, put it in quotes.
@run grep "order lost" /srv/class/logs/app.log | head -3
grep :: print the lines that have this in them
"order lost" :: the pattern. In quotes, because there's a space in it
/srv/class/logs/app.log :: the file to search
| head -3 :: only the first three
@see
Three lines, each with `order lost` in it. At the start of each line you see when it happened.

**Try it yourself:** leave out the quotes. `grep` then searches for `order` in two files, one called `lost` and the other the log. And it complains that there's no file `lost`. When an error names a part of your pattern as a file, the quotes are missing.

@step Count, and turn it around
Options change what you get back. `-c` counts. You don't see the lines, only how many there were. That's the first thing you want to know: is it 3 errors, or 3000?
@run cd /srv/class/logs && grep -c ERROR app.log
cd /srv/class/logs :: go to the folder with the logs
grep -c ERROR app.log :: how many lines have ERROR in them?
@see
A number, 59 or so.

`-c` counts **lines**. If a line has the word three times, it still counts as one.

@then Turn it around
`-v` shows the lines that do **not** match. That's very useful in a log that's full of harmless lines. You say what you don't want to see, and the interesting part is left.
@run grep -v INFO app.log | head -3
grep -v :: show the lines that don't match
INFO :: this word
| head -3 :: only the first three
@see
Three lines, and none of them has INFO in it.
@then Two words at once
If you have more than one pattern, put `-e` in front of each.
@run grep -v -e INFO -e DEBUG app.log | head -3
-e INFO -e DEBUG :: two patterns. A line with either of them is left out
@see
Three lines with WARN or ERROR. The harmless INFO and DEBUG lines are gone.

@step See what happened around it
An error alone often says little: "the database refused the connection". Why? The answer is usually in the lines **before** it.

`-B2` also shows 2 lines **b**efore each match. `-A1` shows 1 line **a**fter it. And `-n` puts the line number in front, so that you can find the place again.
@run grep -n -B2 -A1 "database refused" /srv/class/logs/app.log | head -8
grep :: search for a pattern, with these options:
-n :: show the number of each line
-B2 :: and 2 lines before the match (before)
-A1 :: and 1 line after it (after)
"database refused" :: the pattern
| head -8 :: only the first 8 lines
@see
Look at the sign after the line number. Line `15:` has a colon, so it's the match itself. Lines `13-`, `14-` and `16-` have a dash, so they're only the neighbours.

`--` on a line of its own separates one group from the next.

Here you can see that the shop was already "retrying payment" just before. So the trouble started earlier than the error.

@step Search a whole folder
Often you know **what** you're looking for, but not in which file. "Somewhere a port is set. Where?" (A *port* is a number that a program listens on. More about that in module 12.)

With `-r` you give `grep` a folder, and it goes through every file in it, and in all the folders below.
@run grep -rn "port" /srv/class/config
grep :: search for a pattern, with these options:
-r :: go through all files in this folder, and in the folders inside it
-n :: with line numbers
"port" :: the pattern
/srv/class/config :: the folder
@see
Lines such as `/srv/class/config/app.conf:2:port = 8080`. Read it in three parts, with colons between them: the file, the line number, and the line.

`db_port` was found too, because it has the letters `port` in it. `grep` looks for letters and not for meaning. The next step shows how to be stricter.
@ask You want only the names of the files that contain "password" under /etc. What do you add to `sudo grep -r password /etc`?
* -l
- -n
- -v
= -l lists the files with a match, and nothing else.

@step Exactly this word
Two things about `grep` lead to wrong answers, and both look harmless. To see them, make a small file with three names.
@run printf 'web.1\nweb-1\nweb.10\n' > ~/work/names.txt
printf '...' > ~/work/names.txt :: make a small file with three names
@see
Nothing. The file is made.
@then Ask for one name
You only want `web.1`. How many lines will you get?
@run grep 'web.1' ~/work/names.txt
grep 'web.1' :: the usual way. The dot fits any character
@see
All three! In a pattern, a **dot means "any character"**. So `web.1` also fits `web-1`. And `grep` is happy with a **part** of a word, so it finds `web.1` in `web.10` too.
@then A dot is only a dot
`-F` takes the pattern as plain text.
@run grep -F 'web.1' ~/work/names.txt
-F :: take the pattern as plain text (fixed)
@see
Two lines. `web-1` is gone. `web.10` is still there.
@then Only whole words
`-w` only accepts whole words. Use both together.
@run grep -F -w 'web.1' ~/work/names.txt
-F :: plain text
-w :: only whole words
@see
Only `web.1`.

People have blamed the wrong computer because of this. They searched a log for `10.0.1.1`, and got the lines of `10.0.1.10` to `10.0.1.19` as well. You'll need this in the lab.

@step Only the first one, or only the names
Sometimes you don't want all the matches. When did the trouble **start**? For that you only need the first error. `-m 1` stops after one match.

And when you search a whole folder, you may not care about the lines. You only want to know **which files** have the word. `-l` prints only their names. You can write it together with `-r`, as `-rl`.
@run grep -m 1 ERROR /srv/class/logs/app.log; grep -rl ERROR /srv/class
grep -F -w :: search, but strictly:
-m 1 :: stop after the first match (m for maximum)
-r :: go through the whole folder
-l :: only the names of the files that have it (list)
@see
The first error of the day, from about a quarter past midnight. Then one or more file names.

You can combine them all. `-m 1` together with `-B 5` gives you the first error and the five lines before it: "what happened just before it all went wrong?" That's a task in the lab.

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

You don't have to learn these by heart. You'll use `-i`, `-v`, `-c`, `-n` and `-r` all the time, and you can look up the others with `man grep`.

When you search a folder with `-r`, `--include='*.conf'` only looks in files that end in .conf.

## Counting lines, not matches
`grep -c` counts **lines**. If a word is on a line three times, that's one. To count every match, print each on a line of its own and count those: `grep -o word file | wc -l`.

## The dot trap
In a pattern, a dot means "any character". So `grep 10.0.1.1 file` also finds `10.0.151`. When you search for an address, a file name or anything with odd signs, use `-F` for plain text, and add `-w` if it must stand alone.

This is a real cause of wrong conclusions: someone counts the visits from `10.0.1.1` and gets the visits from `10.0.1.10` to `10.0.1.19` too.

## grep in decisions
`grep` also answers a question with yes or no. Its exit code is 0 when it found something, and 1 when it didn't. (2 means that there was a problem, such as a missing file.) So a script can use it to decide. You'll learn to write scripts in module 11. But you can nearly read this one already: if the line is found, then print the sentence. `fi` is the end of the *if*.

```
if grep -q '^maria:' /etc/passwd; then
  echo "maria has an account"
fi
```

`-q` stops at the first match, so it's quick even on large files.

## Speed and habits
`grep` reads the whole file, but it's extremely fast. In a pipeline, put it at the front. `grep ERROR huge.log | sort` only has to sort the few lines that are left. The other way round, you'd sort everything first, and then throw most of it away.

For compressed logs there's `zgrep`. It works the same, and unpacks while it reads.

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

@step Any character, and how often
`grep "ERROR"` looks for exact letters. But often you only know what something **looks like**: a date, a phone number, a name with a number behind it.

A **regular expression**, or **regex**, describes what a text looks like. Most characters in it simply mean themselves. A few signs have a special meaning, and you'll learn them one by one.

You know the first: a **dot** is any one character. And `-o` shows only the **part** that matched, and not the whole line.
@run echo 'cat cut coat caat' | grep -o 'c.t'
echo '...' :: a small text to practise on
grep -o :: print only what matched
'c.t' :: a c, then any one character, then a t
@see
`cat` and `cut`. `coat` isn't there, because there are **two** characters between the c and the t, and the dot stands for only one.
@then Once or more
A **plus** after a character means "once or more". For the plus and a few others, `grep` needs the option `-E` (*extended*). In this course, always write it.
@run echo 'cat cut coat caat' | grep -oE 'ca+t'
-oE :: -o prints only what matched. -E switches on all the signs
'ca+t' :: a c, then one a or more, then a t
@see
`cat` and `caat`: one a, or more.

**Careful:** this isn't the star from file names. In module 2, `*` meant "anything". In a regex, `*` means "the thing in front of me, as often as you like, even zero times". So "anything" is written `.*`: any character, as often as you like.

@step Tie it to the start or the end
By default a pattern may fit anywhere in the line. Two signs tie it down: `^` is the **start** of the line, and `$` is the **end**. They don't stand for a character. They stand for a place.

Look for the line that starts with `port`.
@run cd /srv/class/config && grep '^port' app.conf
cd /srv/class/config :: go to the folder with the settings
'^port' :: lines that start with port. So db_port isn't found
@see
`port = 8080`, and not `db_port`, because of the `^`.
@then Hide the comments
Here's why you need them. A settings file is full of comments: lines that start with `#`, which are notes for people and are ignored by the program. Often there are so many that you can't see the real settings. You want to hide the comments, and the empty lines too.

You know `-v`: show what does **not** match.
@run grep -v '^#' app.conf
grep -v :: show the lines that do not match
'^#' :: that start with #
@see
The file without the lines that start with `#`. The empty lines are still there.
@then Hide the empty lines too
What's an empty line, as a pattern? The start, and then at once the end: `^$`.
@run grep -v -e '^#' -e '^$' app.conf
-e '^#' :: first pattern: lines that start with #
-e '^$' :: second pattern: the start and right away the end, which is an empty line
@see
Only the real settings are left.

Remember this command. On a server you'll use it for nearly every settings file you open.

@step Describe the characters
Square brackets describe **one** character, by saying which ones are allowed. `[0-9]` is any digit. `[a-z]` is any small letter. You know this from file names.

Curly braces say how often: `{3}` is exactly three times, and `{1,3}` is one to three times.

Now describe the address of a computer, such as `192.0.2.10`. It's four numbers with dots between them, and each number has one to three digits. One problem: a dot means "any character". You want a real dot. So you put a backslash in front, `\.`, which takes away its special meaning.
@run grep -Eo '[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}' /srv/class/logs/auth.log | sort | uniq -c
grep -Eo :: find what fits this pattern, with all the signs switched on
[0-9]{1,3} :: one to three digits
\. :: a real dot
'[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}' :: number, dot, number, dot, number, dot, number
-o :: print only the address, and not the whole line
sort | uniq -c :: count how often each one comes
@see
Each address in the log, with a count in front.

The pattern looks frightening, but it's the same piece four times. Read such things from left to right, one piece at a time. And notice what you didn't have to know: where in the line the address is.

@step Choices and groups
The sign `|` means **or** in a pattern. (Inside quotes it isn't a pipe. The shell doesn't look there.)

But "or" between what? `password for root|maria from` would mean "either *password for root*, or *maria from*". So you put round brackets around the part that has the choice, as you would in arithmetic.
@run grep -E 'Failed password for (root|maria) from' /srv/class/logs/auth.log | head -3
grep -E :: find lines that fit this pattern
Failed password for :: these letters, exactly as they are
(root|maria) :: then either root or maria
from :: and then from
| head -3 :: only the first three
@see
Three lines, about `root` or `maria`, and nobody else.

This is a real question from work: is somebody trying to guess the passwords of our most important users?
@ask Which text does `^(cat|dog)s?$` match?
* dogs
- cat dog
- hotdog
= The ? means that the thing before it may be there once or not at all. So the whole line must be cat or dog, with or without an s.

@step It takes as much as it can
Here's a trap that everybody falls into once. You have a text with marks around some words, `<b>one</b>`, and you want to pull out each marked part. So you write `<b>.*</b>`: the start mark, anything, the end mark.

@run echo '<b>one</b> and <b>two</b>' | grep -o '<b>.*</b>'
<b> and </b> :: the marks, as plain letters
.* :: anything
grep -o :: show only the part that fits
@see
One long piece, from the first `<b>` to the very last `</b>`. That's not what you wanted.

The reason: `.*` is **greedy**. It takes as much as it possibly can. So it runs on to the last end mark in the line.
@then The cure
The cure: don't say "anything". Say "anything **except** the sign where it should stop". A `^` **inside** square brackets means "not", so `[^<]` is any character that isn't a `<`.

@run echo '<b>one</b> and <b>two</b>' | grep -oE '<b>[^<]*</b>'
[^<]* :: any characters except <, as many as possible
@see
Two pieces, as you wanted: `<b>one</b>` and `<b>two</b>`.

So the sign `^` has two meanings. At the start of a pattern it's the start of the line. Right after a `[`, it means "not these".

@step At least so many
`{4}` is exactly four. With a comma and nothing after it, `{4,}`, it means **four or more**.

@run echo '12 1234 123456' | grep -oE '[0-9]{4,}'
grep -oE :: show only the parts that fit the pattern
[0-9]{4,} :: four digits or more
@see
`1234` and `123456`. Not `12`, because it's too short.
@then Exactly four goes wrong
Now ask for exactly four.
@run echo '12 1234 123456' | grep -oE '[0-9]{4}'
[0-9]{4} :: four digits
@see
`1234`, twice! The second one is the first part of `123456`. `grep` also finds four digits **inside** a longer number, just as it finds `cat` in `category`.
@then Say where it ends
You have to say that the number must end there. `\b` stands for the edge of a word: the place where a word begins or ends. (b for *boundary*.)
@run echo '12 1234 123456' | grep -oE '\b[0-9]{4}\b'
\b[0-9]{4}\b :: the edge of a word, exactly four digits, and the edge again
@see
`1234`, once. In the lab you'll look for phone numbers, and this is where people go wrong.

@step One sign from a set
Not every settings file uses `#` for comments. Some use `;`, and some use both. A pair of square brackets with both signs in it solves that: `[#;]` is one character, either a `#` or a `;`.

Put the `^` in front of the brackets, outside, and it's "at the start of the line, one of these two".

@run grep -E '^[#;]' /srv/class/config/app.conf
grep -E :: find lines that fit this pattern
^[#;] :: at the start of the line, a # or a ;
@see
Three comments, of both kinds.
@then One word from a set
To choose between whole **words**, use round brackets, with a `|` between the words.
@run grep -E '^(port|host) ' /srv/class/config/app.conf
^(port|host) :: at the start of the line, the word port or the word host, and then a space
@see
Two settings.

When do you use which brackets? `[ ]` choose between single **characters**. `( )` choose between whole **words**, with a `|` between them.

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

Don't learn this table by heart. Come back to it whenever you write a pattern. After a week or two you'll know most of it.

In patterns that other people wrote, you'll also see `\s`, which is a space or a tab, and `\w`, which is a letter, a digit or an underscore. And `[[:space:]]` is only a longer way to say "a space or a tab".

## Three dialects
Regular expressions are older than most programs that use them, and each program changed them a little. That's why a pattern from the internet may not work in your tool. There are three main kinds:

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
Regular expressions are good for plain lines of text. Some files have parts **inside** other parts, like boxes in boxes. Web pages are like that, and so is JSON, a format that programs use to exchange data. A pattern can't keep track of how deep inside it is. For those there are tools that understand the format. You'll learn `jq`, the one for JSON, in a later stage.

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
Much of the text on a server is really a table: each line is a row, and some sign separates the columns. That sign is called the **delimiter**. It may be a space, a comma, or something else.

A good example is `/etc/passwd`. It lists all users of the system, one on each line, with colons between the columns. (In spite of its name there are no passwords in it.) The first column is the user's name, and the seventh is the program that starts when they log in.

`cut` takes out the columns you want.
@run cut -d: -f1,7 /etc/passwd | head -4
cut :: take out columns
-d: :: the columns are separated by a colon (delimiter)
-f1,7 :: keep columns 1 and 7 (fields)
/etc/passwd :: the list of all users on this system
| head -4 :: only the first four lines
@see
Lines such as `root:/bin/bash`. So root gets bash, the same shell as you.

The others end in `nologin`. Those "users" aren't people. Programs run under their names, and nobody can log in as them. You'll meet them again in module 7.

@step Numbers are not text
`sort` puts lines in order, letter by letter, as in a dictionary. For words that's right. For numbers it isn't. In a dictionary, `100` comes before `9`, because the first character 1 comes before 9.

@run printf '10\n9\n100\n' | sort
printf '10\n9\n100\n' :: print three numbers, one on each line
sort :: in order as text, character by character
@see
`10`, `100`, `9`. As numbers, that's wrong.
@then Say that they're numbers
If you mean numbers, say so with `-n`.
@run printf '10\n9\n100\n' | sort -n
sort -n :: in order as numbers
@see
`9`, `10`, `100`.

If a list ever looks strangely mixed up, such as 1, 10, 11, 2, then somebody sorted numbers as text. Add `-n`.

@step Why sort comes before uniq
You've used `sort | uniq -c` to count things. Here you see what goes wrong if you forget the `sort`.

@run cd /srv/class/data && uniq -c fruit.txt | head -4
cd /srv/class/data :: go to the folder with the data
uniq -c fruit.txt :: count equal neighbours, without sorting
| head -4 :: only the first four lines
@see
`apple` appears twice, each time with a 1.

`uniq` has a very short memory. It only compares each line with the one directly above it. If there's an apple, then a fig, and then another apple, it has already forgotten the first apple.

@then Now sort first
Put equal lines next to each other, and then count.
@run sort fruit.txt | uniq -c
sort fruit.txt | uniq -c :: put equal lines next to each other first, and then count
@see
One line for each fruit, with the right number.

`Apple` with a capital has a line of its own, because for the computer it's another word. If you want to ignore that, use `sort -f | uniq -ci`.

@step The most useful line in Linux
Who visits our website most? Which error is the most common? Which page is the slowest? They're all the same question: **count, and show the biggest first**.

Build it up. First, who visited? The address is the first word of each line.
@run cut -d' ' -f1 /srv/class/logs/access.log | head -3
cut -d' ' -f1 :: pick what to count: the first column, the visitor's address
head -3 :: only a look
@see
Three addresses, such as `10.0.0.12`. So that's the right column.
@then Count each one
You know these two: equal ones together, and count.
@run cut -d' ' -f1 /srv/class/logs/access.log | sort | uniq -c
sort | uniq -c :: count how often each one comes
@see
Each address with a number in front. But they're in no useful order.
@then The biggest first
Sort the result **by the count**. `-n` for numbers, and `-r` for **r**everse, so that the largest is on top. It's one pipe more than you're used to, but only the end is new.
@run cut -d' ' -f1 /srv/class/logs/access.log | sort | uniq -c | sort -rn
sort -rn :: by number, the largest first
@see
The same list, and now the busiest visitor is on top, with nearly a thousand visits.

Often you only want the top five. Then add `| head -5`. Learn this ending by heart: `sort | uniq -c | sort -rn | head`. Only the beginning changes, where you pick **what** to count.

Why two times `sort`? They do different jobs. The first puts equal lines together, so that `uniq` can count. The second puts the finished counts in order.
@ask You want the most common error messages in a log. What changes?
* Only the first part, which picks what to count
- The order of sort and uniq
- You need another tool
= Pick, sort, count, sort, cut off. The rest stays the same.

@step Skip the header
Many tables come as a **CSV** file. That stands for *comma-separated values*: a comma between the columns. You can save one from any spreadsheet.

The first line is usually not data. It holds the names of the columns, and it's called the **header**. If you count or sort, you have to leave it out, or it ends up somewhere in the middle of your result.

@run cd /srv/class/data && head -2 staff.csv
cd /srv/class/data :: go to the folder with the data
head -2 staff.csv :: the first two lines: the header and the first person
@see
`id,name,department,city,salary,start`, and then a person. So the salary is column 5.
@then Start at line 2
`tail -n 2` gives the last two lines. But with a **plus**, `tail -n +2` means something else: "everything, starting **at** line 2".

@run tail -n +2 staff.csv | head -1
tail -n +2 :: everything from line 2 on, so without the header
| head -1 :: only the first of those, to check
@see
Only the person. The header is gone.

Always look at the header before you work with a table. It tells you that the salary is column 5, and then you don't have to guess.

@step Sort by one column
Until now, `sort` looked at the whole line. In a table you want to sort **by a column**. You need to tell it two things: what separates the columns, with `-t`, and which column counts, with `-k` (for *key*).

Write the number twice: `-k3,3` means "from column 3 to column 3", so only that one. If you write only `-k3`, it means "from column 3 to the end of the line".

You can give more than one. Here it sorts by department first. People in the same department are then sorted by salary. The `n` after the 5 says: this column is a number.
@run cd /srv/class/data && tail -n +2 staff.csv | sort -t, -k3,3 -k5,5n | head -4
sort :: put the lines in order, with these options:
tail -n +2 staff.csv :: the table without its header
-t, :: the columns are separated by commas
-k3,3 :: first by column 3, the department
-k5,5n :: if that's the same, by column 5, as a number
| head -4 :: only the first four people
@see
Four people, all from `data`, the lowest salary first.

For the highest first, add an `r` for that column: `-k5,5nr`. You'll need that in the lab.

@step Take out a character
Here's a problem that has cost people many hours. Somebody writes a file on Windows and copies it to the server. It looks fine, but nothing works with it.

Make such a file yourself.

The reason is how a line ends. Linux marks the end of a line with one invisible character, `\n`. Windows uses two: `\r` and `\n`. So on Linux there's an extra `\r` at the end of each line, and you can't see it.

@run printf 'one\r\ntwo\r\n' > ~/work/dos.txt
printf 'one\r\ntwo\r\n' > ~/work/dos.txt :: make a file as Windows would
@see
Nothing. The file is made.
@then Make the invisible visible
With a normal `cat` you wouldn't see anything odd. `cat -A` shows the invisible characters too.
@run cat -A ~/work/dos.txt
cat -A :: print it, and show what's invisible. $ is the end of a line, and ^M is the \r
@see
`one^M$` and `two^M$`. There's the `\r`, written as `^M`.
@then Take it out
`tr -d` **d**eletes a character wherever it appears. `tr` can't open a file by itself, so you feed it with `<`.
@run tr -d '\r' < ~/work/dos.txt | cat -A
tr -d '\r' :: delete every \r
< ~/work/dos.txt :: give tr the contents of this file
cat -A :: and show the result with its invisible signs
@see
`one$` and `two$`. Clean.

When something "should work but doesn't", and the file came from a Windows computer, think of `cat -A`. The `file` command also tells you: *with CRLF line terminators*. CRLF is the name for the two characters together.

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
**It takes every single space seriously.** Many programs line up their columns with several spaces. Between two spaces, `cut -d' '` sees an empty column. So column 2 is suddenly empty. You can squeeze many spaces into one with `tr -s ' '`. Or you use `awk`, which you'll learn soon, and which doesn't have this problem.

**It doesn't understand quotes.** In a CSV file, a name may be written as `"Smith, Ada"`, with a comma inside. `cut` splits there, in the middle of the name. For such files you need a tool that knows the rules of CSV. In the next stage you'll learn Python, and it has one.

## The order depends on the language
Is `a` before `B`? That depends on the language your system is set to. In English you get a, B, c, as in a dictionary. With the simplest setting, which is called `C`, all the capitals come first: B, a, c.

It matters when two lists were sorted on different computers. Then `comm` says *file 1 is not in sorted order*, although you did sort it. The cure is to write `LC_ALL=C` in front of `sort`, in both places. It sets the language for just this one command, and the order is the same everywhere.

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
In an editor you'd open a file, search for a word, and replace it. That's fine for one file. But what about fifty files on ten servers? Or a change that a script should make at night, when nobody is there?

`sed` is an editor without a window. The name means *stream editor*: text flows through it, and it changes the text on the way. You say in advance what it should do.

Its most important order is `s`, for **s**ubstitute, which means replace. It's written with slashes: `s/old/new/`. By default it replaces only the **first** one on each line. A `g` at the end (*global*) replaces them all.
@run echo "tea, tea and tea" | sed 's/tea/coffee/'; echo "tea, tea and tea" | sed 's/tea/coffee/g'
sed :: change text while it flows through
's/tea/coffee/' :: replace tea with coffee, once on each line
's/tea/coffee/g' :: the same, but every time it comes
@see
`coffee, tea and tea`, and then `coffee, coffee and coffee`.

Put the order in single quotes, so that the shell doesn't touch it. And don't forget the last slash. Without it you get `unterminated 's' command`, which means "your order has no end".

@step Only some lines
An order is carried out on every line, unless you say for which lines it is. You write that in front of the order, and it's called an **address**.

Here the order is `p`, for **p**rint, and the address is `1,3`: lines 1 to 3. Normally `sed` prints every line anyway. So you add `-n`, which means "print nothing unless I say so".
@run sed -n '1,3p' /srv/class/text/unix.txt
sed -n :: don't print the lines by yourself
1,3p :: print lines 1 to 3
@see
The first three lines of the text.
@then An address that's a pattern
An address can also be a pattern between slashes. `/^#/` is every line that starts with `#`. And the order `d` **d**eletes a line.
@run sed '/^#/d' /srv/class/config/app.conf
/^#/d :: delete each line that starts with #
@see
The settings, without the lines that start with `#`.
@then Two orders
Put a `;` between two orders. The second one here takes out the empty lines.
@run sed '/^#/d; /^$/d' /srv/class/config/app.conf
/^#/d :: delete each line that starts with #
; :: the next order
/^$/d :: delete each empty line
@see
Now the empty lines are gone too.

Were the files changed? No. `sed` reads a file and prints the result on your screen. The file stays as it is. So you can try things out without any risk.

@step Change a file
Now for real. First a folder for this lesson.
@run mkdir -p ~/work/sed && cd ~/work/sed
mkdir -p ~/work/sed && cd ~/work/sed :: make a folder for this lesson, and go there
@see
Your prompt ends in `~/work/sed$`.
@then A copy to practise on
Never try something new on the real file.
@run cp /srv/class/config/app.conf .
cp /srv/class/config/app.conf . :: copy a settings file to this folder (the dot), to practise on
@see
Nothing, so it worked.
@then First only look
You want to switch `debug` from true to false. Run it **without** changing anything, and only print the lines that are different.

The pattern here is `^debug = true$`: the whole line, from the start to the end. That's on purpose, and the question below is about why.

@run sed 's/^debug = true$/debug = false/' app.conf | grep debug
's/^debug = true$/debug = false/' :: the whole line debug = true becomes debug = false
grep debug :: only show that line
@see
`debug = false`. That's what you want. The file itself is still the old one.
@then Now change the file
With `-i`, for *in place*, `sed` changes the file itself. That can't be undone. So write `-i.bak`: it keeps the old file too, with `.bak` at the end of its name.
@run sed -i.bak 's/^debug = true$/debug = false/' app.conf
sed -i.bak :: change the file itself, and keep the old one as app.conf.bak
's/.../.../' :: the same order as before
@see
Nothing. This time the result went into the file.
@then Compare old and new
Did you change what you meant to, and nothing else?
@run diff app.conf.bak app.conf
diff app.conf.bak app.conf :: compare the old one and the new one
@flags fails
@see
`4c4` means that line 4 was changed. Then the old line with a `<` in front, and the new one with a `>`.

Exactly one line, as planned. If `diff` shows more than you wanted, you still have the copy: `mv app.conf.bak app.conf`, and all is as before.
@ask Why write `^debug = true$` and not only `true`?
* Other settings may be true as well, and they'd change too
- sed needs long patterns
- It's faster
= Match as much as you need to be sure it's the right line.

@step When the text has slashes
Paths are full of slashes. But `sed` uses the slash to separate its parts. So with `s//var/www//srv/shop/` it couldn't tell what's what.

The solution is simple: take another sign. Whatever comes right after the `s` is the separator. People often use `|`. So you write the same order as before, only with other signs between its parts: first what to look for, then what to put there.
@run echo "root /var/www;" | sed 's|/var/www|/srv/shop|'
sed :: change text while it flows through
echo "root /var/www;" :: a line to practise on
s|old|new| :: replace, as before, but with | between the parts
/var/www :: the old path
/srv/shop :: the new one
@see
`root /srv/shop;`

Any sign will do, as long as it isn't in your text. In quotes, `|` isn't a pipe.

@step A sign that may be there
This is a job you'll really do. A server has a settings file for remote logins. (That's `sshd`, in module 12.) You want to change the **port**, the number that it listens on. In the file, the line is `#Port 22`. The `#` in front makes it a comment: it's only shown as an example, and isn't active.

You want `Port 2222`, without the `#`. But on another server the `#` may be gone already, and your order should work there too. So you say "a `#`, or none": `#?`. The `?` comes from the last lessons, and it needs `-E`.

After `Port ` comes `.*`, which is whatever else is on the line.
@run sed -E 's/^#?Port .*/Port 2222/; s/^#?MaxAuthTries .*/MaxAuthTries 3/' /srv/class/config/sshd_sample
sed -E :: use the modern way of writing patterns, as with grep -E
^#?Port .* :: from the start of the line: a # or none, then Port, then anything
Port 2222 :: what the whole line becomes
; :: then the second order, which does the same for another setting
@see
`Port 2222` and `MaxAuthTries 3`, both without a `#`. The other lines are as they were.

The file itself didn't change, because there's no `-i`. In the lab you'll do this with a copy, and then you'll add it.

@step Keep a part, and move it
Until now you threw the old text away. But sometimes you want to keep a part of it. For example, to write a date in another order: `2026-10-14` should become `14.10.2026`.

Put round brackets around each part you want to keep. `sed` remembers what was in them, and numbers them from left to right. In the new text, `\1` stands for what was in the first pair, `\2` for the second, and so on.
@run echo "2026-10-14" | sed -E 's/(.*)-(.*)-(.*)/\3.\2.\1/'
sed -E :: change text, with the modern way of writing patterns
(.*)-(.*)-(.*) :: three parts with dashes between them. Each part is remembered
\3.\2.\1 :: the third, a dot, the second, a dot, and the first
@see
`14.10.2026`

Go through it once by hand: the first pair got `2026`, the second `10`, and the third `14`.

**Try it yourself:** turn `Lovelace, Ada` into `Ada Lovelace`. You need two pairs of brackets, with `, ` between them. (`echo "Lovelace, Ada" | sed -E 's/(.*), (.*)/\2 \1/'`) The lab has a whole list like that.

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

1. **Match the whole line,** from `^` to the end. So nothing else can be changed by accident. The `#?` also catches the line if it's still a comment.
2. **Make it repeatable.** A script may run twice. The second time, nothing bad should happen. `s/^#?Port .*/Port 2222/` is fine: run it ten times, and the line is still `Port 2222`. But the order `a Port 2222`, which adds a line, adds another one each time. Engineers have a word for "running it twice is the same as running it once": **idempotent**. You'll hear it often.
3. **Test before you restart.** A program reads its settings when it starts. If you made a mistake, it may not come back. Most programs can check their settings first, for example with `sshd -t`.

What if the line isn't there at all? sed does nothing and says nothing. So check afterwards with `grep`.

## -i isn't quite "in place"
`sed -i` doesn't really change the file. It writes a **new** file, and gives it the old name. Usually you don't notice. But think of the links from module 3. If the file had a second name, a hard link, then that one still has the old contents. And if the name was a symlink, it's now an ordinary file. So look with `ls -l` first.

On a Mac, `sed -i` works a little differently. That's why some scripts run on Linux and fail on a Mac.

## When to use something else
For changing one word on many lines, sed is perfect. For columns, `awk` is better, and that's the next lesson. And for one change in one file, just open an editor.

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
variable :: a name that holds a value, such as sum
condition :: something that's true or false, such as $3 == "down"

@step Look at the table first
`cut` takes out columns, and that's all it can do. `awk` can also **think**: compare numbers, add them up, and count per group. It's a small programming language, made for tables. (The name is the first letters of the three people who made it.) If you've never programmed, don't worry. You'll start with one word.

Before you work with any table, look at it. Which columns are there, and what separates them? Here's a list of servers.
@run head -5 /srv/class/data/servers.txt
head -5 :: the first five lines
/srv/class/data/servers.txt :: a table with one server on each line
@see
Each line is a server. The first column is its name, the third says whether it's `up` or `down`, and the fourth is how full its disk is, such as `22%`.

The columns have several spaces between them, to line them up. `cut` would stumble over that. `awk` doesn't: for `awk`, any number of spaces is one gap.

@step Print columns
An awk program is written between single quotes and curly braces: `'{ ... }'`. What's in the braces is done **for each line**, from the first to the last.

`$1` is column 1 of that line, `$2` is column 2, and so on. `print` prints. So `{print $1, $4}` means "for each line, print the first and the fourth column". The comma puts a space between them.

(In the shell, `$` has another meaning. That's why the program is in single quotes: then the shell leaves it alone, and only `awk` sees it.)
@run awk '{print $1, $4}' /srv/class/data/servers.txt | head -4
awk '...' :: run this small program on each line
{ } :: what's to be done for a line
print $1, $4 :: print column 1 and column 4, with a space between them
| head -4 :: only the first four lines
@see
Names with how full they are, such as `web01 22%`.

**Try it yourself:** print the columns the other way round, `{print $4, $1}`. That's something `cut` can't do. There's also `$NF`, which is always the **last** column, however many there are.

@step Choose lines
In front of the braces you can write a **condition**. Then the braces are only done for lines where it's true.

`$3 == "down"` asks: is column 3 exactly the word `down`? It's **two** equals signs, because one sign would mean something else: "make it so". The word is in double quotes, because it's a text and not a number or a name.

You can also print words of your own. Put them in double quotes, next to the column.
@run awk '$3 == "down" {print $1 " is down"}' /srv/class/data/servers.txt
awk '...' :: run this small program on each line
$3 == "down" :: only for lines where column 3 is exactly down
{print $1 " is down"} :: then print the name, followed by these words
@see
`web01 is down`, and perhaps others.

You could do that with `grep down`. But `grep` looks at the whole line. A server that's **called** `down01` would be found too, although it's running. `awk` looks only at the column you mean.

@step Add up
How much did our website send out today? In its log, column 10 is the size of each answer, in bytes. You have to add up 4000 numbers.

For that you need a place to remember the sum so far. Such a place has a name and holds a value. It's called a **variable**. You don't have to prepare it. In `awk`, it starts at 0.

- `sum += $10` means "add column 10 to sum"
- `n++` means "add 1 to n", so it counts the lines
- `END { ... }` is done once, **after** the last line. That's where you print the result
@run awk '{sum += $10; n++} END {print n " requests, " sum/1024/1024 " MB"}' /srv/class/logs/access.log
awk '...' :: run this small program on each line
{sum += $10; n++} :: for each line: add the size to sum, and add one to n
; :: between two instructions
END { } :: after the last line, do this once
sum/1024/1024 :: bytes, divided by 1024 is kilobytes, and again by 1024 is megabytes
@see
`4000 requests` and about 94 `MB`.

Without `END` it would print a line for each of the 4000 requests. **Try it yourself** if you like, and stop it with Ctrl+C, or add `| head`.

@step Count for each group
How many servers are up, and how many are down? You need one counter for `up`, and another for `down`. And what if there's a third word that you didn't think of?

For this there's a list whose places have **names**. It's called an array. Think of a shelf with labelled jars. `count[$3]++` means: take the jar that's labelled with the word in column 3, and put one in. If there's no such jar yet, it's made.

At the end you go through all the jars. `for (s in count)` means "for each label, call it `s`, and do the following".
@run awk '{count[$3]++} END {for (s in count) print s, count[s]}' /srv/class/data/servers.txt
awk '...' :: run this small program on each line
count[$3]++ :: for each line: add one to the counter that has the name from column 3
END { } :: after the last line
for (s in count) :: go through all the names, one after the other
print s, count[s] :: print the name and its number
@see
A line for `up` and one for `down`, each with a number.

You know another way to do this: `sort | uniq -c`. For simple counting that's just as good. But with `awk` you can do more than count, and that's the next step.

@step Group and calculate
Now a question you'd normally need a spreadsheet for: what's the average salary in each department?

You need two shelves. One counts the people for each department, and the other adds up their salaries. At the end, divide one by the other.

There are two new things. The file has commas between the columns, so you say `-F,`. And the first line is the header, which you have to skip. `NR` is the number of the line that `awk` is at, so `NR > 1` means "not for line 1".

It's a long line. Read it in pieces.
@run awk -F, 'NR > 1 {n[$3]++; pay[$3] += $5} END {for (d in n) print d, n[d], int(pay[d] / n[d])}' /srv/class/data/staff.csv
awk '...' :: run this small program on each line
-F, :: the columns are separated by commas
NR > 1 :: only from line 2 on, because line 1 is the header
n[$3]++ :: one more person in this department
pay[$3] += $5 :: add the salary to this department's sum
for (d in n) :: at the end: for each department, call it d
int(pay[d] / n[d]) :: the sum divided by the number of people, without the digits after the dot
@see
Each department with its number of people and the average salary. The order may look random, because the jars on that shelf aren't sorted. Add `| sort` if you want them in order.

You'll use the same idea in the lab, to add up bytes for each visitor.
@ask What does `awk 'NR % 2 == 0' file` print?
* Every second line
- Lines with an even number in them
- The first two lines
= NR is the line number, and % is what's left over after dividing. So it's true for lines 2, 4, 6 and so on. A condition without braces means: print the line.

@step Two conditions, and a number with a sign
Which servers are up, **and** have a disk that's nearly empty? Those are two conditions. Join them with `&&`, which means "and". (`||` means "or".)

There's one catch. Column 4 is `19%`. That's a text, because of the percent sign, and with a text you can't ask "is it less than 20?" in the way you'd expect. Add zero: `$4+0`. To add, `awk` has to make a number of it. So it reads the digits, and stops at the `%`.
@run awk '$3 == "up" && $4+0 < 20 {print $1, $4}' /srv/class/data/servers.txt
awk '...' :: run this small program on each line
$3 == "up" :: column 3 is exactly up
&& :: and, at the same time
$4+0 < 20 :: column 4 as a number is less than 20
{print $1, $4} :: then print the name and how full it is
@see
The servers that are up and less than 20% full, such as `web03 19%`.

In the lab it's the other way round: which ones are nearly full? That's a list that somebody on a team really looks at every morning.

@step Round a number
`print` shows numbers as they come, often with many digits. With `printf` you decide how they look. You know it from the shell, and it's the same idea here.

In the text you put a placeholder where the number goes. `%.1f` means "a number, with **one** digit after the dot". The number itself comes after the text, behind a comma.

`printf` doesn't start a new line by itself, so end with `\n`.
@run awk '{s += $10} END {printf "%.1f KB on average\n", s / NR / 1024}' /srv/class/logs/access.log
awk '...' :: run this small program on each line
{s += $10} :: add up column 10
NR :: at the end, this is the number of the last line. So it's how many lines there were
s / NR / 1024 :: the average, in kilobytes
"%.1f KB on average\n" :: the text. The number goes where %.1f is
@see
Something like `24.2 KB on average`.

With `%.2f` you get two digits, and with `%d` none at all. For a percentage, you multiply by 100 first: `100 * part / whole`. You'll need that in the lab.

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

Read it like this: do the *before* part once. Then, for each line, if the condition is true, do what's in the braces. And at the end do the *after* part once.

You can leave out any part. A condition alone prints the line. Braces alone are done for every line.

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

The last one is famous, and it's fun to work out. `$0` is the whole line, so there's a counter for each different line. It starts at 0. `!` means "not", and "not 0" is true. So the first time, the line is printed. Then `++` raises the counter to 1. When the same line comes again, "not 1" is false, and it's skipped.

## Nice output
`printf` gives you control over width and decimals:

```
awk '{printf "%-10s %6.1f%%\n", $1, $2}'
```

`%-10s` is text in 10 places, to the left. `%6.1f` is a number in 6 places with one decimal. `%%` is a real percent sign.

## Values from the shell
The shell has variables too. You'll learn about them in module 6. In the line below, `limit=80` makes one. But the awk program is in single quotes, so the shell can't put its value in there. You hand it over with `-v`:

```
limit=80; awk -v max="$limit" '$4+0 > max' servers.txt
```

`$4+0` makes a number of `97%`: awk reads the digits from the start and stops at the sign.


## Awk, pipeline or program?
- One simple question: a pipeline.
- Columns with calculations or groups: awk.
- More than about ten lines, or something that other people will have to change later: Python. You'll learn that in the next stage.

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
