@module edit :: Finding files and editing them
How to find any file by any fact, act on thousands of files at once, and edit text on a server that has no desktop.
@goals
- Find files by name, age, size, owner and permissions
- Do something to every file found, safely, even with odd names
- Edit any file in Vim, and leave again

@lesson find :: Finding files :: 50
@goals
- Combine tests in find: name, type, size, time
- Act on what you found with -exec, -delete or xargs
- Handle file names with spaces
@big `find` walks through a tree and tests every file. You say which facts matter, and what to do with the files that fit.
@like A security guard who walks every corridor with your checklist, and stops at each door that fits.
@words
test :: a question find asks about each file, like -name or -size
action :: what find does with a file that passed, like -delete
xargs :: turns lines of input into arguments for a command
null byte :: a byte with the value 0. It can't be in a file name, so it separates names safely

@step By name and kind
"There's a log file somewhere on this server. Where?" With `ls` you could look into one folder after another, all day long. `find` does it for you. It starts in a folder, walks through everything below it, and checks each file against your questions. These questions are called **tests**.

You write it in this order: first **where** to start, then the **tests**.

Here are the first two. `-type f` means "is it a normal file?", and not a folder. `-name` means "does its name look like this?" It uses the star that you know from file names.

One thing is important: put the name in quotes. Otherwise the shell sees the star first, and replaces it with files from the folder you're in. `find` should get the star itself.
@run find /srv/class -type f -name '*.log'
find /srv/class :: start here, and go through everything below
-type f :: only normal files. (With d in place of f you get only folders, d for directory)
-name '*.log' :: only names that end in .log
@see
Three files with their whole path, such as `/srv/class/logs/app.log`. That's why it's handy: you see **where** each one is.

A file is only shown if it passes all your tests.

**Try it yourself:** list all the folders in `/srv/class`. (It's `find /srv/class -type d`.)

@step By size and age
Two questions come up at work all the time. The first: "The disk is full. What's so big?" `-size` asks for the size. The sign in front of the number is what matters:

- `+` means **more** than
- `-` means **less** than
- no sign means exactly, which you rarely want

@run find /usr/bin -type f -size +2M | head -5
find /usr/bin -type f :: go through the folder with the programs, and only look at files
-size +2M :: larger than 2 megabytes
| head -5 :: only the first five
@see
Some large programs.
@then By age
The second question: "It worked this morning. **What was changed?**" `-mmin` asks how many **min**utes ago a file was changed, and `-mtime` does the same with days. So `-mmin -600` is "changed less than 600 minutes ago".
@run sudo find /etc -type f -mmin -600 | head -5
sudo find /etc :: go through the system's settings. Some folders there are closed to you, so do it as root
-mmin -600 :: changed in the last 600 minutes
@see
Settings files that were changed in the last ten hours.

Remember this one. When something "suddenly" stops working, somebody usually changed something. This command shows you what. In the lab you'll hunt for such a file.
@ask What does `-mtime +30` mean?
* Changed more than 30 days ago
- Changed in the last 30 days
- Older than 30 minutes
= Plus is more than, minus is less than, and no sign is exactly.

@step Do something with each
Finding files is only half of it. Often you want to **do** something with them: look into them, copy them, or change them.

`-exec` runs a command on what was found (from *execute*, which means run). After it you write the command as usual. But where does the file's name go? You don't know it yet. So you write `{}` as a placeholder, and `find` puts the names there.

At the very end comes a `+`. It says "the command ends here", and it means: give it all the names at once.

Here every report for a first quarter is searched for its total.
@run find /srv/class/reports -name 'q1.txt' -exec grep -H total {} +
find /srv/class/reports -name 'q1.txt' :: find every file with this name
-exec ... + :: run a command on the files that were found
grep -H total :: the command: show the line with total. -H puts the file's name in front
{} :: this is where the names go
@see
One line for each year: first the file, then its line with the total.

If you forget the `+`, you get `missing argument to -exec`. It means that `find` is still waiting for the end of your command.

@step Names with spaces
First a folder to practise in.
@run mkdir -p ~/work/find/party && cd ~/work/find/party
mkdir -p ~/work/find/party && cd ~/work/find/party :: make a folder to practise in, and go there
@see
Your prompt ends in `~/work/find/party$`.
@then Make awkward files
Two of these names have a space in them.
@run touch "my song.mp3" "new list.txt" plain.txt
touch "my song.mp3" "new list.txt" plain.txt :: make three empty files. Two of them have a space in their name
@see
Nothing. The files are made.
@then Hand the names on
You can send the names that `find` found through a pipe. But commands like `ls` or `rm` don't look at what comes through a pipe. They want names **behind** the command. `xargs` is the translator: it reads names from the pipe, and writes them behind a command.
@run find . -name '*.txt' | xargs ls -l
find . -name '*.txt' :: start in this folder (the dot), and find the .txt files
xargs ls -l :: run ls -l, with the names behind it
@flags fails
@see
`plain.txt` is there. But `ls` complains that there's no `./new` and no `list.txt`. `xargs` splits at every space, so one name became two. With `ls` that's only annoying. With `rm` it could delete the wrong file.
@then The cure
End each name with a sign that can never be in a name. That's the **null byte**, an invisible character with the value 0. `-print0` writes it, and `xargs -0` expects it. Use them together, always.
@run find . -name '*.txt' -print0 | xargs -0 ls -l
-print0 :: end each name with a null byte
xargs -0 ls -l :: split only at null bytes, and run ls -l with the names
@see
Two files, and `new list.txt` is in one piece.

@step Look, then remove
`find` can also delete. There's no question, and no bin to get it back from. First make two files that we can throw away.
@run cd ~/work/find/party && touch "old one.tmp" b.tmp
cd ~/work/find/party :: go to your practice folder
touch "old one.tmp" b.tmp :: make two files that we can throw away
@see
Nothing. The files are made.
@then Look first
Write the command with `-print` at the end. It only shows the names. Read the list. Is there anything in it that you want to keep?
@run find . -type f -name '*.tmp' -print
find . -type f -name '*.tmp' :: find files in this folder whose names end in .tmp
-print :: only show them
@see
The two `.tmp` files, and nothing else.
@then Then delete
Press the Up arrow, and replace `-print` with `-delete`.

The order matters too. `find` works from left to right. If `-delete` comes before the tests, it deletes first and asks later.

@run find . -type f -name '*.tmp' -delete
find . -type f -name '*.tmp' :: the same files you just looked at
-delete :: remove them. It's always the last word
@see
Nothing. They're gone.
@then Check
Are the others still there?
@run ls
ls :: what's left?
@see
The folder without the `.tmp` files. The other three are still there.

Spaces in names are no problem here, because `find` deletes the files itself and no name has to travel through a pipe.

@step Newer than another file, with a word in it
"The last ten hours" isn't always exact enough. Sometimes you know one file that was made at just the right moment. Then you can ask: what's **newer than this file**? Make a file that marks the moment.
@run cd ~/work/find/party && touch start
cd ~/work/find/party :: go to your practice folder
touch start :: make the file that marks the moment
@see
Nothing. The moment is marked.
@then A file that came later
Now make a new one, with a word in it.
@run echo "port 80" > web.conf
echo "port 80" > web.conf :: a small settings file that mentions a port
@see
Nothing. The file is made.
@then And one more
This one doesn't mention a port.
@run echo "nothing" > notes.conf
echo "nothing" > notes.conf :: another new file
@see
Nothing again.
@then What's newer?
The test is called `-newer`.
@run find . -type f -newer start
find . -type f -newer start :: files that were changed after the file start
@see
`web.conf` and `notes.conf`.
@then Which one has the word?
Now put it together with what you learned two steps ago. From the new files, keep only those with a certain word in them. `grep -l` prints only the **names** of such files.
@run find . -type f -newer start -exec grep -l port {} +
-exec grep -l port {} + :: from those, show only the names of files that have port in them
@see
Only `./web.conf`.

So you went from "all files" to "the new ones" to "the new one that mentions a port". That's how you narrow a search down. The last lab task is exactly this, in `/etc`.

@step Choose what's printed
`find` prints paths. But you may want other facts too, such as the size, so that you can sort by it. With `-printf` you say what each line should look like. It's the same idea as `printf` in `awk`: a text with placeholders.

- `%s` is the size in bytes
- `%f` is the file's name without the folder
- `%p` is the whole path

And `-maxdepth 1` stops `find` from going deeper. It only looks at the folder itself.
@run find /srv/class/logs -maxdepth 1 -type f -printf '%s %f\n' | sort -rn
find /srv/class/logs :: start here
-maxdepth 1 :: only this folder, and not the ones inside it
-type f :: only files
-printf '%s %f\n' :: for each file, print its size, a space, its name, and then start a new line
sort -rn :: in order by number, the largest first
@see
The three logs, the largest at the top: `access.log` with more than 400,000 bytes.

Here's a last placeholder for later. `%T@` is the time of the last change, written as one long number. A larger number is newer. So with `sort -n` you find the oldest or the newest file in a whole tree.

@watch skTiK_6DdqU :: The find command :: Learn Linux TV :: 2:30-24:58
Tests, and then actions, including fixing permissions on a whole tree.
- What's the danger of -delete in the wrong place?
@watch FvEoGHFKsKA :: Demystifying find and find -exec :: Veronica Explains
A friendly eight minutes that clears up `{}`, `\;` and `+`.
- What's the difference between ending with `\;` and with `+`?
@watch kgII-YWo3Zw :: The Missing Semester, lecture 2: finding files :: MIT :: 30:52-41:14 :: extra
find, fd, locate, and searching code.
- When is locate wrong?

@read
## Tests
| Test | Fits files that |
| --- | --- |
| `-name '*.log'`, `-iname` | have this name (`-iname` ignores case) |
| `-path '*/cache/*'` | have this in their whole path |
| `-type f`, `d`, `l` | are files, folders, links |
| `-size +100M` | are larger than 100 MB |
| `-mtime -1`, `-mmin -30` | changed in the last day, last 30 minutes |
| `-newer other` | changed after that file did |
| `-user maria`, `-group web` | belong to them |
| `-perm -o+w` | can be written by everyone |
| `-empty` | are empty |
| `-maxdepth 2` | aren't deeper than this (put it first) |

You won't need all of these today. The first few are the ones you'll use every week. Some words in the table, such as the *group* of a file, come in module 7.

If you give several tests, a file must pass **all** of them. If one **or** the other is enough, write `-o` between them, with brackets around: `\( -name '*.jpg' -o -name '*.png' \)`. The backslashes are there because brackets mean something to the shell too. And a `!` in front of a test turns it around: `! -name '*.log'` is every file that's not a log.

## Order matters
find works from left to right and stops at the first test that fails. An action is also part of that line. So `find . -delete -name '*.tmp'` deletes **everything** first, and tests the names after that.

The rule: write the command with `-print`, read the list, and only then replace `-print` at the end with `-delete`.

## -exec or xargs?
| | |
| --- | --- |
| `-exec cmd {} \;` | one command for each file. Slow for thousands of files |
| `-exec cmd {} +` | as many files as possible for each command. Fast |
| `-print0 \| xargs -0 cmd` | the same, and it can do more: `-P 4` runs four at once, `-n 10` gives ten at a time |

`xargs -I{} mv {} {}.old` puts each name exactly where you want it.

One surprise: if nothing comes through the pipe, `xargs` still runs the command once, without any names. And `ls` without a name lists the folder you're in, which looks like a result. With `xargs -r` it does nothing in that case.

## Why names are dangerous
A file name on Linux may hold any character except `/` and the null byte. Spaces, quotes and even line breaks are allowed. You'd never make such a name. But on many servers, **visitors** can upload files, and they choose the names. With a clever name, somebody could make your cleanup script remove the wrong file.

So whenever names go from one command to another, use `-print0` together with `xargs -0`, or use `-exec`.

## locate
`locate name` answers at once, because it looks in a database that's built every night. So it doesn't know today's files, and may list files that are gone. It isn't installed on most servers. Use it on your own computer.

## Pack what find found
`tar` can take a list of names from a pipe. That's how you pack only certain files, wherever they are:

```
find photos -name '*.jpg' -print0 | tar -czf pictures.tar.gz --null -T -
```

`-T -` means: read the names from the pipe. `--null` says that each name ends with a null byte, to match `-print0`, so names with spaces are safe.

@lab
@setup
mk $W/find
[ -e $W/find/.ready ] || { cd $W/find; mk store/a/b store/c; head -c 3M /dev/zero > store/a/big.dat; head -c 2500K /dev/zero > "store/c/also big.dat"; echo x > store/a/b/small.dat; for i in 1 2 3; do echo t > "store/a/temp $i.tmp"; done; echo t > store/c/last.tmp; echo "tmp list" > store/tmp-notes.txt; touch -d '60 days ago' store/a/b/small.dat; touch .ready; own $W/find; }
@task The large ones
Save the paths of all files larger than 2 MB under `~/work/find/store` in `~/work/find/large.txt`. Start find from `~/work/find`, so each path begins with `store/`.
@hint cd ~/work/find first, then find store ...
@check
f $W/find/large.txt
[ "$(sort $W/find/large.txt)" = "$(printf 'store/a/big.dat\nstore/c/also big.dat')" ] || no "I expect exactly two paths, both starting with store/."
@solve cd ~/work/find; find store -type f -size +2M > large.txt
@task Clean up
Remove all files whose names **end in** `.tmp` under `~/work/find/store`. Some have spaces in their names. Leave everything else.
@hint List them first with -print. Then replace -print with -delete.
@check
[ -z "$(find $W/find/store -name '*.tmp')" ] || no "There are still .tmp files."
f $W/find/store/tmp-notes.txt $W/find/store/a/b/small.dat $W/find/store/a/big.dat
@solve find ~/work/find/store -type f -name '*.tmp' -delete
@task Who changed it?
A setting under `/etc` was changed by hand a moment ago, and the shop stopped working. Find the file (it's newer than `/etc/hostname`, and it has the word `campus-shop` in it). Save its path in `~/work/find/changed.txt`.
@setup [ -e /etc/default/shopd ] || { sleep 1; printf '# campus-shop\nPORT=80800\n' > /etc/default/shopd; }
@hint It's the same question as in Start, with /etc/hostname to compare with. Some folders in /etc need sudo.
@hint sudo find /etc -type f -newer /etc/hostname -exec grep -l campus-shop {} +
@check is $W/find/changed.txt /etc/default/shopd
@solve sudo find /etc -type f -newer /etc/hostname -exec grep -l campus-shop {} + > ~/work/find/changed.txt

@quiz
@q Type a find command that lists all folders named cache under /srv.
~ (sudo )?find /srv/? (-type d -name ["']?cache["']?|-name ["']?cache["']? -type d)( -print)?
! find /srv -type d -name cache
= -type d for folders, -name for the name.

@q What does `find /data -delete -name '*.old'` do?
* Deletes everything in /data
- Deletes the .old files
- Lists the .old files
- Nothing, it's an error
= It works from left to right, so -delete comes before the test.

@q Why `-print0 | xargs -0`?
* Names may hold spaces and line breaks, but never a null byte
- It's faster
- It compresses the names
- xargs needs numbers
= The null byte is the only safe separator.

@q `find . -name '*.jpg' -exec convert {} {}.png \;` is slow for 5000 pictures. What could help most?
* xargs -P, to run several at once
- sudo
- -maxdepth 1
- sorting the names
= Each picture needs its own command here, but they can run in parallel.

@q Something broke an hour ago. Which question to find is the most useful?
* Which files in /etc changed in the last 90 minutes?
- Which files are the largest?
- Which files are empty?
- Which files belong to root?
= Most problems start with a change. find /etc -mmin -90 shows it.

@remember
- `find PLACE TESTS ACTION`, from left to right.
- First `-print`, then `-delete`.
- Odd names: `-exec ... {} +`, or `-print0 | xargs -0`.

@lesson vim :: Editing with nano and Vim :: 50
@goals
- Edit and save a file in nano without thinking
- Use the modes of Vim, move, change, save and leave
- Explain why Vim keys work in many other tools
@big On a server you edit in the terminal. nano is simple. Vim is on every server and fast once your fingers know it.
@like nano is a bicycle: you get on and go. Vim is a manual gearbox: odd for a week, then you stop noticing it.
@words
mode :: what the keys do right now. In Vim, letters are commands until you start inserting
normal mode :: Vim's resting state, for moving and changing
insert mode :: the mode in which letters become text
buffer :: the copy of the file in memory. It isn't on disk until you save
editor :: a program for changing text files

@step nano, in one minute
On your own computer you open a file with a double click. On a server there are no windows, and no mouse. You need an editor that works inside the terminal.

The simplest is `nano`. You type, and the text appears, as you'd expect. The only new thing is how to save and leave, because there's no menu to click on. You use the **Ctrl** key: hold it down, and press a letter. On the screen that's written as `^O`, and it means Ctrl+O.

Press Run. Type two lines of text. Then press **Ctrl+O** to save. It asks for the file's name, so press **Enter** to agree. Then press **Ctrl+X** to leave.
@run mkdir -p ~/work/vim && nano ~/work/vim/first.txt
mkdir -p ~/work/vim :: make a folder for this lesson
nano ~/work/vim/first.txt :: open this file in nano. It doesn't exist yet, so you start with an empty page
Ctrl+O :: save. The letter O is for write Out
Ctrl+X :: leave (eXit)
Ctrl+W :: search for a word (Where is it?)
Ctrl+K :: cut out a whole line. Ctrl+U puts it back
@flags screen
@see
An empty page, with a short list of keys at the bottom. After Ctrl+X you're back at your prompt.

Is your text in the file? Look with `cat ~/work/vim/first.txt`. If you leave without saving, nano asks you first: press **Y** to save, or **N** to throw it away.

@step Vim: in and out
The other editor is **Vim**. It has been around since 1991, and its parent `vi` since the 1970s. You'll find one of them on nearly every server in the world, even when nano isn't there.

It's famous for one joke: people open it, and can't get out again. So you'll learn that first.

Here's why it's odd. When Vim opens, the letters on your keyboard **don't write text**. They're commands. This is called **normal mode**. So if you just start typing, strange things happen.

To leave, type a colon, `:`. Your cursor jumps to the bottom line. There you type `q!` and press Enter. `q` is quit, and the `!` means "really, and throw away my changes".
@run cp /srv/class/text/unix.txt ~/work/vim/ && vim ~/work/vim/unix.txt
cp /srv/class/text/unix.txt ~/work/vim/ :: make a copy, so that you can't break anything
vim ~/work/vim/unix.txt :: open the copy in Vim
Esc :: go back to normal mode, wherever you are. If you're lost, press it twice
:q! :: quit, and throw away what you changed
@flags screen
@see
The text fills the screen. After `:q!` and Enter you're back at the prompt.

Do it three times in a row, until your fingers know it: open, `:q!`, Enter. From now on you can never be trapped. If anything goes wrong in the next steps, press Esc twice, type `:q!`, and start the step again.

@step Vim: change something
Now you'll write something. For that you have to leave normal mode, and go to **insert mode**. There, letters are text, as in any other editor.

You get there with the key `i`, for *insert*. You get back with **Esc**. At the bottom left you can see where you are: in insert mode it says `-- INSERT --`.

So every change in Vim goes like this: press `i`, type, press **Esc**. Then save and leave with `:wq`. That's `w` for write, and `q` for quit.

Press Run. Press `i`, type a word and a space, press **Esc**. Then type `:wq` and press Enter.
@run vim ~/work/vim/unix.txt
vim ~/work/vim/unix.txt :: open your copy again
i :: start inserting, right where the cursor is
Esc :: stop inserting. Letters are commands again
:wq :: save and quit
@flags screen
@see
Your word is at the start of the text. Check it from the shell, with `head -1 ~/work/vim/unix.txt`.

That's already enough to edit any file on any server. Everything after this only makes you faster.
@ask You typed `:wq` and those letters appeared in your text. What happened?
* You were still in insert mode. Press Esc first
- Vim is broken
- The file is read-only
= Letters are text in insert mode. Esc makes them commands again.

@step Learn with the tutor
Nobody learns an editor by reading about it. Your fingers have to learn it. The people who made Vim knew that, so they built in a teacher. It's a long text that you open **in** Vim. Each part explains a key, and has some lines with mistakes that you repair right there.

Press Run, and do lesson 1. It takes about ten minutes. Then do one more lesson on each of the next days. It sounds slow, but it's the best way.

It works on a copy of the text, so you can't damage anything.
@run vimtutor
vimtutor :: open the practice text in Vim
j and k :: move down and up. The arrow keys work too
:q! :: leave, whenever you've had enough
@flags screen
@see
A page that begins with *Welcome to the VIM Tutor*. Read it from the top, and do what it says.

When you've finished lesson 1, leave with `:q!`. Next time it starts from the beginning again, so remember which lesson you were in.

@step Vim: words
Now you'll see why people like Vim. To change a word in another editor, you go to its start, delete letter by letter, and type the new one. In Vim you say "change word": `cw`. It removes the word, and puts you in insert mode at the same time.

`ci"` is even nicer. It means "change inside the quotes". It doesn't matter where exactly you are between them.

These keys work in normal mode. First make a small file to practise on. Then:

1. Move to the **b** of `blue` with the arrow keys. Type `cw`, then `green`, and press **Esc**.
2. Move into the text between the quotes. Type `ci"`, then a new title, and press **Esc**.
3. Save and leave with `:wq`.
@run printf 'color = blue\ntitle = "old title"\nDELETE ME\nME TOO\nlast = 1\n' > ~/work/vim/practice.txt; vim ~/work/vim/practice.txt
printf '...' > ~/work/vim/practice.txt :: make a practice file with five lines
vim ~/work/vim/practice.txt :: open it
cw :: change word: removes it from the cursor to its end, and starts inserting
ci" :: change inside the quotes: the same, for everything between them
u :: undo the last change. It works as often as you like, in normal mode
@flags screen
@see
Look at the result with `cat ~/work/vim/practice.txt`. Line 1 says `color = green`, and line 2 has your new title between the quotes.

Did something go wrong? Press **Esc**, and then `u` until it looks right again. Or run the step once more. It makes a fresh file each time.

@step Vim: whole lines
Settings files are made of lines. So the keys for whole lines are the ones you'll use most.

`dd` deletes the line you're on. Put a number in front, and it does that many: `2dd` deletes two lines. `yy` copies a line. (The y is for *yank*, an old word for pull.) And `p` **p**uts the copy below the line you're on.

Open the same file again. Then:

1. Move to the line `DELETE ME`, and type `2dd`. Two lines are gone.
2. Move to the last line. Type `yy`, and then `p`. Now it's there twice.
3. Save and leave with `:wq`.
@run vim ~/work/vim/practice.txt
vim ~/work/vim/practice.txt :: open the practice file again
dd :: delete this line
2dd :: delete this line and the next one
yy :: copy this line
p :: put the copy below
@flags screen
@see
Check it with `cat ~/work/vim/practice.txt`. There are four lines: `color`, `title`, and `last = 1` twice.

In the lab you'll repair a settings file with just these keys: `cw`, `ci"`, `2dd`, `yy` and `p`. So if you're not sure about them yet, run the last two steps once more.

@step Edit a file that belongs to root
Most settings of a server belong to root. With your own rights you can open them, but not save them.

You could write `sudo nano`. But then the whole editor runs as root. If you press a wrong key, it can save over any file on the system. There's a safer way: `sudoedit`. It gives you a **copy** of the file, and opens it in an editor that runs as **you**. When you save and leave, it puts the copy back in its place as root.

Press Run. Add a line, press **Ctrl+O** and Enter to save, and then **Ctrl+X** to leave.
@run echo "a note" | sudo tee /etc/campus-note > /dev/null; sudoedit /etc/campus-note
echo "a note" | sudo tee /etc/campus-note :: make a file that belongs to root. You know this from the streams lesson
> /dev/null :: and don't show what tee prints
sudoedit /etc/campus-note :: edit it in the safe way
@flags screen
@see
nano opens, because on this server it's set as your editor. Your change is only put in place when you leave.

Look with `cat /etc/campus-note`: there's your line. You'll do the same in the lab, with a real system file.

@watch ggSyF1SVFr4 :: Vim basics in 8 minutes :: tutoriaLinux
Everything you need to survive.
- How do you delete three lines? How do you undo?
@watch a6Q8Na575qc :: The Missing Semester, lecture 3: editors (Vim) :: MIT :: 4:49-37:24
Why Vim works the way it does. The commands are a small language: verb, then object.
- What do `d`, `w` and `dw` mean?
- What does `ci(` do?
@watch DLeATFgGM-A :: nano, the simple text editor :: Learn Linux TV :: 1:46-12:46 :: extra
If you prefer nano, learn it properly.
- How do you jump to a line number?

@read
## Which one should you learn?
Use nano whenever you like. It's a fine tool. But learn enough Vim to edit a file and leave, for three reasons:

- Small systems often have only `vi`.
- Some commands open an editor for you, and you didn't ask for it. You'll meet a few later in this course. If nothing else is set, it's often `vi`. Then you have to know how to get out.
- Many of its keys work in other places too. In `less` and in `man`, for example, `/` searches and `G` goes to the end.

## Modes, and why
Most of the time in a file you're reading, moving and changing small things. You're not writing new text. So Vim gives the whole keyboard to that, and makes *inserting* a special mode.

| From normal mode | You get |
| --- | --- |
| `i`, `a` | insert before, or after, the cursor |
| `o` | insert on a new line below |
| `v`, `V` | select characters, or lines |
| `:` | a command line at the bottom |
| `/` | search |
| Esc | takes you back to normal, from anywhere |

## Moving
| Keys | Go |
| --- | --- |
| `h j k l` | left, down, up, right (arrows work too) |
| `w`, `b` | next word, previous word |
| `0`, `$` | start, end of the line |
| `gg`, `G` | start, end of the file |
| `42G` or `:42` | line 42 |
| `/word`, then `n` | the next place with that word |

## The language
A command is a verb with an object. `d` is delete, `c` is change (delete and start inserting), and `y` is yank (copy). Put a movement after it:

- `dw` deletes to the next word. `d$` to the end of the line. `dd` the whole line.
- `cw` changes a word. `ci"` changes what's inside the quotes.
- `yy` copies a line, and `p` pastes it.
- A number repeats: `3dd` deletes three lines.
- `u` undoes. Ctrl+R redoes. `.` repeats the last change.

You don't learn 100 commands. You learn a few verbs and a few movements, and combine them.

## Editing settings safely
1. Copy the file first: `sudo cp -a file file.bak`. Then you can always go back.
2. Edit it with `sudoedit file`.
3. If the program can test its settings, do that.
4. Start the program again, or tell it to read its settings again. Then look whether it still runs. You'll learn how in module 10.

If Vim greets you with *swap file found*, then somebody else has the same file open right now, or an earlier Vim was cut off before it could finish. Read the message, and don't just press Enter. If you're not sure, press `q` to quit and ask your team.

@lab
@setup
mk $W/vim
[ -e $W/vim/shop.conf ] || { cat > $W/vim/shop.conf <<'X'
# shop
prot = 8080
name = "old shop"
DELETE THIS LINE
AND THIS ONE
workers = 2
X
own $W/vim; }
@task Repair a file in Vim
Open `~/work/vim/shop.conf` in Vim. Correct the typo `prot` to `port`, change the text inside the quotes to `campus shop`, delete the two lines in capitals, and copy the `workers` line so that it's there twice. Change the second one to `threads = 4`. Save.
@hint These are the same moves as in Start: cw on prot, ci" inside the quotes, 2dd on the first capital line, yy and p on the last.
@hint :wq saves and leaves.
@check is $W/vim/shop.conf '# shop port = 8080 name = "campus shop" workers = 2 threads = 4'
@solve cd ~/work/vim; vim -es -u NONE -c '%s/^prot/port/' -c '%s/old shop/campus shop/' -c '4,5d' -c '$t$' -c '$s/.*/threads = 4/' -c 'wq' shop.conf
@task Edit a system file the right way
With `sudoedit`, add the line `10.0.1.50 printer` to the end of `/etc/hosts`. (`EDITOR` is nano here. That's fine.)
@hint sudoedit /etc/hosts
@check grep -Eq '^10\.0\.1\.50[[:space:]]+printer[[:space:]]*$' /etc/hosts || no "The line isn't in /etc/hosts yet."
@solve echo '10.0.1.50 printer' | sudo tee -a /etc/hosts >/dev/null

@quiz
@q You're lost in Vim and want out without saving. What do you type after Esc?
~ :q!
~ :quit!
~ ZQ
! :q!
= The ! says: yes, throw my changes away.

@q What does `d3w` do in normal mode?
* Deletes three words
- Deletes line 3
- Goes to word 3
- Writes three times
= Verb, count, movement.

@q Why is `sudoedit file` better than `sudo vim file`?
* The editor runs as you, and only the saving is done as root
- It's faster
- It makes a backup in the cloud
- There's no difference
= An editor running as root can open a root shell and change anything.

@q In Vim, how do you jump to line 120?
~ :120
~ 120G
~ 120gg
! :120
= All three of :120, 120G and 120gg work.

@q You press keys and Vim does odd things instead of typing them. Why?
* You're in normal mode, where letters are commands
- The keyboard is broken
- The file is locked
- Vim is updating
= Press i to insert. If things look wrong, press Esc and then u to undo.

@remember
- nano: Ctrl+O saves, Ctrl+X leaves.
- Vim: `i` insert, Esc back, `:wq` save and quit, `:q!` get me out.
- `sudoedit` for system files, and copy them first.

@solo Collect and clean
In `~/work/solo/tree` there are many files. Make `~/work/solo/errors.txt` with the paths (starting with `tree/`, sorted) of all `.log` files that contain the word `FATAL`. Then remove all **empty** files in the tree. Some names have spaces.
@setup
rm -rf $W/solo/tree $W/solo/errors.txt; mk $W/solo/tree/{north,"south wing",east/deep}; cd $W/solo/tree
echo "all fine" > north/a.log; echo "FATAL disk" > "south wing/b one.log"; echo "x FATAL y" > east/deep/c.log; echo "FATAL but no log" > east/notes.txt; echo "NONFATALITY" > north/d.log
touch north/empty1 "south wing/empty two.log" east/deep/e3; own $W/solo
@check
f $W/solo/errors.txt; [ "$(cat $W/solo/errors.txt)" = "$(printf 'tree/east/deep/c.log\ntree/south wing/b one.log')" ] || no "errors.txt isn't right."
[ -z "$(find $W/solo/tree -type f -empty)" ] || no "There are still empty files."
[ "$(find $W/solo/tree -type f | wc -l)" = 5 ] || no "Files with contents must stay."
@solve cd ~/work/solo; find tree -name '*.log' -exec grep -lw FATAL {} + | sort > errors.txt; find tree -type f -empty -delete

@exam
@q Which find test finds files that everyone on the system can write to?
* -perm -o+w
- -user everyone
- -writable all
- -mode write
= o+w means others may write. The dash means: at least these bits.

@q `find logs -name '*.gz' -mtime +90 -delete` runs every night. What does it do?
* Removes compressed logs that were last changed more than 90 days ago
- Removes logs from the last 90 days
- Compresses old logs
- Removes the folder logs after 90 days
= Name, age, then the action, in that order.

@q `ls *.txt | xargs rm` misbehaves for one file. Which name is the likely cause?
* summer plans.txt
- notes.TXT
- a.txt
- 2026.txt
= xargs splits at the space, and gives rm two names that don't exist. Or worse, that do.

@q In Vim, type the command that replaces every "http:" in the file by "https:".
~ :%s/http:/https:/g
~ :1,\$s/http:/https:/g
! :%s/http:/https:/g
= % means all lines. The rest is the s order you know from sed.
