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
First the place to start, then the tests.
@run find /srv/class -type f -name '*.log'
/srv/class :: where to start
-type f :: only normal files (d is for folders)
-name '*.log' :: this pattern. In quotes, so find gets it and not the shell
@see
Three log files with their full paths.

@step By size and age
Tests can be combined. All of them must be true.
@run find /usr/bin -type f -size +2M | head -5; echo ---; sudo find /etc -type f -mmin -600 | head -5
-size +2M :: larger than 2 MB
-mmin -600 :: changed less than 600 minutes ago (-mtime uses days)
@see
Some large programs. Then settings files that changed in the last ten hours. That second question is worth gold when something "suddenly" broke.
@ask What does `-mtime +30` mean?
* Changed more than 30 days ago
- Changed in the last 30 days
- Older than 30 minutes
= Plus is more than, minus is less than, and no sign is exactly.

@step Do something with each
`-exec` runs a command. `{}` is replaced by the file, and `+` gives many files to one command.
@run find /srv/class/reports -name 'q1.txt' -exec grep -H total {} +
-exec ... + :: run this command on the files found
{} :: here come the names
grep -H :: show the file name with each match
@see
The totals of all first quarters, with their paths.

@step Names with spaces
Give each name a clear end with a null byte, and tell xargs to expect that.
@run mkdir -p ~/work/find/party && cd ~/work/find/party && touch "my song.mp3" "new list.txt" plain.txt && find . -name '*.txt' -print0 | xargs -0 ls -l
-print0 :: end each name with a null byte
xargs -0 :: split only at null bytes
@see
Both text files, correctly. Without `-print0` and `-0`, `new list.txt` would become two names.

@step Look, then remove
`-delete` removes what was found. So run it with `-print` first, and read the list. It's the same habit as `ls` before `rm`.
@run cd ~/work/find/party && touch "old one.tmp" b.tmp && find . -type f -name '*.tmp' -print; echo ---; find . -type f -name '*.tmp' -delete; ls
-print :: only show the paths
-delete :: remove them. It must come last, after all tests
@see
The two `.tmp` files, then the folder without them. Another useful test is `-empty`: files with nothing in them.

@step Newer than another file, with a word in it
What has changed since a certain moment, and which of those files mention something?
@run cd ~/work/find/party && touch start && sleep 1 && echo "port 80" > web.conf && echo "nothing" > notes.conf && find . -type f -newer start; echo ---; find . -type f -newer start -exec grep -l port {} +
-newer start :: changed later than the file start
grep -l port {} + :: of the files found, print the names of those that have the word port in them
@see
Two files, then only `./web.conf`.

@step Choose what's printed
`-printf` prints the facts you ask for. Then you can sort them.
@run find /srv/class/logs -maxdepth 1 -type f -printf '%s %f\n' | sort -rn
-maxdepth 1 :: only this folder, and none below it
%s %f :: the size in bytes, and the name without its folder. `%p` is the full path, and `%T@` the time of the last change as a number (larger is newer)
\n :: a new line after each file
@see
The three logs with their sizes, the largest first.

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

Tests are joined with *and*. For *or*, use `-o` with brackets: `\( -name '*.jpg' -o -name '*.png' \)`. `!` turns a test around.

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

Note that plain `xargs` runs the command once even with no input. `xargs -r` doesn't. That matters for a command such as `ls` or `rm`, which act differently without arguments.

## Why names are dangerous
A Linux file name may hold any character except `/` and the null byte. Spaces, quotes, even line breaks are allowed. A loop such as `for f in $(ls)` breaks on the first name with a space. That's not only ugly. Someone who can choose file names, such as a visitor who uploads a file, could make your cleanup script remove the wrong thing.

So in scripts always: quotes around `"$file"`, and `-print0` with `-0`, or `-exec`.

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

@step nano, in one minute
Open a new file, type two lines, then press **Ctrl+O**, Enter to save, and **Ctrl+X** to leave.
@run mkdir -p ~/work/vim && nano ~/work/vim/first.txt
nano FILE :: open this file in nano, a simple text editor
Ctrl+O :: save (write out). Hold Ctrl and press O
Ctrl+X :: leave
Ctrl+W :: search
Ctrl+K :: cut a line. Ctrl+U puts it back
@flags screen
@see
An empty editor with help at the bottom. `^O` on the screen means Ctrl+O.

@step Vim: in and out
Do this first, so you're never stuck. Open a file, then type `:q!` and Enter.
@run cp /srv/class/text/unix.txt ~/work/vim/ && vim ~/work/vim/unix.txt
vim FILE :: open this file in Vim, the editor you'll find on every server
:q! :: quit, and throw changes away
Esc :: go back to normal mode. When in doubt, press it twice
@flags screen
@see
The text in Vim. After `:q!` you're back at the prompt. Now you know more than most people who ever opened it.

@step Vim: change something
Open it again. Press `i`, type a word, press **Esc**. Then type `:wq` and Enter.
@run vim ~/work/vim/unix.txt
i :: insert text here
Esc :: stop inserting
:wq :: save and quit
@flags screen
@see
Your word is in the file now. Look with `head -1 ~/work/vim/unix.txt`.
@ask You typed `:wq` and those letters appeared in your text. What happened?
* You were still in insert mode. Press Esc first
- Vim is broken
- The file is read-only
= Letters are text in insert mode. Esc makes them commands again.

@step Learn with the tutor
Vim has its own teacher. Do lesson 1 now, and one more lesson a day this week.
@run vimtutor
vimtutor :: opens a practice text that explains itself
@flags screen
@see
A text that says *Welcome to the VIM Tutor*. Leave with `:q!` whenever you like.

@step Vim: words
First make a small file to practise on. Open it, and stay in normal mode. Move with the arrow keys. Put the cursor on `blue`, type `cw`, type `green`, press **Esc**. Then put it between the quotes, type `ci"`, type a new title, and press **Esc**. Save with `:wq`.
@run printf 'color = blue\ntitle = "old title"\nDELETE ME\nME TOO\nlast = 1\n' > ~/work/vim/practice.txt; vim ~/work/vim/practice.txt
cw :: change this word, from the cursor to its end
ci" :: change everything inside the quotes
u :: undo. Press it in normal mode, as often as you need
@flags screen
@see
Line 1 says `green`, and line 2 has your title. Look with `cat ~/work/vim/practice.txt`.

@step Vim: whole lines
Open it again. Go to `DELETE ME` and type `2dd`. Two lines are gone. Go to the last line, type `yy` and then `p`, and there are two of them. Save with `:wq`.
@run vim ~/work/vim/practice.txt
dd :: delete this line. 2dd deletes two
yy :: copy this line
p :: put it below the cursor
@flags screen
@see
Four lines: `color`, `title`, and `last = 1` twice.

@step Edit a file that belongs to root
`sudoedit` gives you a copy to edit, and puts it back as root when you've saved it.
@run echo "a note" | sudo tee /etc/campus-note > /dev/null; sudoedit /etc/campus-note
sudoedit FILE :: edit a system file safely
@flags screen
@see
nano opens. Add a line, press **Ctrl+O** and Enter to save, and **Ctrl+X** to leave. Then `cat /etc/campus-note` shows your line.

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

- Small systems and rescue disks often have only `vi`.
- Some commands drop you into it: `git commit`, `crontab -e` and `visudo` open the editor in the variable `EDITOR`. If it isn't set, that's often vi.
- Its keys work in `less`, in `man`, in many websites, and in VS Code with a plugin.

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
1. Copy the file first: `sudo cp -a file file.bak`.
2. Edit it with `sudoedit file`. That opens a copy as **you**, and only the saving is done as root. An editor that runs as root can do anything, and it could even start a root shell.
3. Test, if the program can test its settings.
4. Reload the service, and look whether it still runs.

If Vim says *swap file found*, someone has the file open, or an earlier session broke off. Read the message, and don't just press Enter.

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
