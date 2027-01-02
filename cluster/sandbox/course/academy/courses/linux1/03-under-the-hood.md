@module inside :: Under the hood of files
What a file really is, why it can have two names, why even a disk is a file, and how to pack files up.
@goals
- Explain inodes, hard links and symbolic links, and predict what happens when a name is removed
- Use the special files in /dev and /proc
- Pack, compress and verify archives

@lesson inodes :: What a file really is :: 50
@goals
- Explain the difference between a name, an inode and the data
- Predict what happens to an open file that's removed
@big A name in a folder is only a label. It points to an inode, and the inode knows everything about the file, except its name.
@like A coat check. The ticket (the name) has a number. The number leads to the hook (the inode), and there hangs the coat (the data).
@words
inode :: the record the system keeps for each file: owner, size, times, and where the data is
inode number :: the number of that record
block :: a small piece of disk, usually 4 KB. Files are stored in blocks
filesystem :: the way a disk is organised into files. A common one is ext4

@step See the number
Every file has an inode number. `-i` shows it.
@run ls -li /srv/class/text
-i :: show the inode number, in front of the line
@see
A long number in front of each file. The name on the right is a label for that number.

@step Ask for the whole record
`stat` prints what's in the inode.
@run stat /srv/class/text/poem.txt
Inode :: its number
Links :: how many names point to it
Blocks :: how much of the disk it uses
@see
Size, owner, permissions and times. The name you see is the one **you** typed. It isn't stored in the inode.

@step Small file, whole block
A file of 3 bytes still takes a full block on the disk. First make such a tiny file, in a folder for this lesson.
@run mkdir -p ~/work/inodes && cd ~/work/inodes
mkdir -p ~/work/inodes :: make the folder
cd ~/work/inodes :: and go into it
@see
Your prompt ends in `~/work/inodes$`.
@then A file of 3 bytes
Two letters, and the line break at the end. That's 3 bytes.
@run echo hi > tiny
echo hi > tiny :: put the word hi into the file tiny
@see
Nothing. The file is made.
@then How big is it?
`ls -l` tells you the size of the **contents**.
@run ls -l tiny
ls -l :: the size of the contents: 3 bytes
@see
The size is `3`.
@then How much disk does it take?
`du` tells you something else: the space the file **takes** on the disk.
@run du -h tiny
du -h :: the space it takes on the disk
@see
`4.0K`, so 4096 bytes for a text of 3. That's one full block. A million tiny files waste a lot of space this way.
@ask A folder has 100,000 files of 100 bytes each. About how much disk do they take?
* About 400 MB, one 4 KB block each
- About 10 MB
- Nothing, they're too small
= 100,000 times 4 KB. That's why many tiny files are a bad idea.

@step Remove a file that's in use
What happens if you remove a file while a program is using it? Try it in four small moves. First a file with a line of text.
@run cd ~/work/inodes && echo "still here" > held
cd ~/work/inodes :: go to your practice folder
echo "still here" > held :: make a file called held
@see
Nothing. The file is made.
@then A program that holds it open
`sleep 60` is a program that does nothing for 60 seconds. With `< held` it gets your file as its input, so it holds the file open. The `&` at the end runs it in the background, so you can go on typing.
@run sleep 60 < held &
sleep 60 :: a program that does nothing for 60 seconds
< held :: it gets this file as its input, so it holds it open
& :: run it in the background, so you can go on typing
@see
A line such as `[1] 812`. The second number is the program's number, its **PID**. (You have a minute for the next three parts. If it runs out, start again here.)
@then Remove the file
Take away its name while the program is still running.
@run rm held
rm held :: remove the name
@see
Nothing, so it worked.
@then Is it gone?
Ask `ls`.
@run ls held
ls held :: is there still a file with this name?
@flags fails
@see
`No such file or directory`. So the name is gone.
@then But what about the contents?
The shell keeps the number of the last program you put in the background in `$!`. And `/proc` has a folder for each running program, which shows what it has open. Read the file through that.
@run cat /proc/$!/fd/0
cat :: print
/proc/ :: the folder about running programs
$! :: the number of the program you just put in the background. Each running program has one, its PID
fd/0 :: the first thing that program has open: its input
@flags fails
@see
`still here`! The name is gone and the file isn't, because a program is still using it. Its space on the disk only comes back when that program ends.

@step Find removed files that are still open
At work you'll look for such files when a disk is full and you can't see why. Make one again, so there's something to find.
@run cd ~/work/inodes && echo x > gone
cd ~/work/inodes :: go to your practice folder
echo x > gone :: make a small file
@see
Nothing. The file is made.
@then Hold it open
The same trick as before: a program in the background that has the file as its input.
@run sleep 60 < gone &
sleep 60 < gone & :: do nothing for 60 seconds, and keep the file gone open
@see
A program number, such as `[1] 830`.
@then Remove its name
Now the file is removed, but still in use.
@run rm gone
rm gone :: remove the name
@see
Nothing, so it worked.
@then Find it
`lsof` lists open files. With `+L1` it only shows files with fewer than 1 name, so removed ones. To see those of all programs, you need the administrator's rights: put `sudo` in front.
@run sudo lsof +L1
sudo :: run this one command as root, the administrator
lsof +L1 :: open files with fewer than 1 name, so removed ones
@see
A heading, then a line for `sleep`: the program's name, its PID, and at the end the file with `(deleted)` behind it. There may be a few other lines too.
@then Only the lines you want
On a real server this list is long. `grep` keeps only the lines with a certain word. With `-e` you can give it two words.
@run sudo lsof +L1 | grep -e PID -e gone
| :: hand the list on
grep -e A -e B :: lines with A or with B
@see
Only two lines: the heading, because it has the word PID in it, and the one about your file `gone`.

@step All names of one file
Which other names lead to the same inode? `find` walks through a folder and tests every file.
@run find /usr/bin -samefile /usr/bin/unzip
find /usr/bin :: go through this folder and everything below it
-samefile FILE :: only print names that have the same inode as FILE
@see
Two names: `unzip` and `zipinfo`. It's one program with two names, and it's stored only once.

@step A size without contents
`truncate` sets the size of a file. No data is written, so it takes no space.

@run cd ~/work/inodes && truncate -s 5M empty
cd ~/work/inodes :: go to your practice folder
truncate :: set the size of a file
-s 5M :: make it exactly 5 MB, whatever is in it
empty :: the file's name
@see
Nothing, so it worked.
@then What does the list say?
Ask for the size of its contents.
@run ls -lh empty
ls -lh :: the long list, with sizes that are easy to read
@see
`5.0M`.
@then And the disk?
Now ask how much space it really takes.
@run du -h empty
du -h :: the space it takes on the disk
@see
`0`. The file claims to be 5 MB, but nothing was ever written. So these two sizes can be very different, in both directions.

@watch ScDv02ff8oc :: What is an inode? :: You Suck at Programming :: 1:26-13:53
Two engineers build up the idea step by step, with drawings.
- What is a folder, really?
- Where is the file's name stored?
@watch ScDv02ff8oc :: The same talk: a diagram of names, inodes and data :: You Suck at Programming :: 13:53-24:56
Draw this diagram yourself while you watch. It's worth the paper.
- What changes in the diagram when a file is removed?
@watch a_h0AWNOqWU :: CS 162 lecture 20: filesystems :: UC Berkeley, John Kubiatowicz :: extra
A real operating systems lecture. It's hard, and that's fine. Try 20 minutes and see how much you can follow already.
- How does a small file find its blocks? How does a huge one?

@read
## Three layers
A file on disk has three parts, kept in three places:

1. **The name,** in a folder. A folder is a simple list: name, inode number.
2. **The inode,** a small record with all the facts: kind, owner, group, permissions, size, times, the number of names, and where the data is.
3. **The data,** in blocks spread over the disk.

When a program opens `/srv/class/text/poem.txt`, the kernel starts at the top. It looks up `srv` in the list of `/`, finds an inode, reads that folder's list, looks up `class`, and so on. For five levels it does five lookups. The kernel remembers recent answers, so it's fast the second time.

## What follows from this
Many things you've already seen now make sense:

- **Renaming is instant.** It changes a line in a list.
- **To remove or rename a file, you need write permission on the folder,** not on the file. You're changing the folder's list. This surprises nearly everyone.
- **A file can have two names.** Two lines in a list may hold the same inode number. That's a hard link, in the next lesson.

## Removing means unlinking
The system call behind `rm` is called `unlink`. It takes a name away and lowers the inode's count of names. The data is freed when **two** things are true: no names are left, and no program has the file open.

This causes a classic problem at work. The disk is full, so someone removes a 50 GB log. `df` still says full. Why? The web server still has the file open, and goes on writing to a file without a name. The space comes back when the program closes it, or restarts.

You find such files with `lsof +L1`, which lists open files with fewer than one name.

## Running out of inodes
A filesystem such as ext4 gets a fixed number of inodes when it's made. If something creates millions of tiny files, you can run out of inodes while there's plenty of space. The error is the same confusing sentence: *No space left on device*.

So when a disk is "full" and `df -h` says it isn't, check `df -i`.

## Sparse files
Size and used space can differ in the other direction as well. A file may have holes that were never written. `truncate -s 1G big` makes a file with a size of 1 GB that uses 0 blocks. Disks of virtual machines often work like this. `ls -l` shows the size, and `du` shows what's really used.

@lab
@setup mk $W/inodes
@task Same or not?
Find out whether `/usr/bin/perl` and any other file in `/usr/bin` share one inode. Save the other file's name (only the name, no folder) in `~/work/inodes/twin.txt`.
@hint ls -li /usr/bin/perl shows the number. The column after the permissions shows how many names it has.
@hint find /usr/bin -samefile /usr/bin/perl lists every name of that inode.
@check
f $W/inodes/twin.txt; n="$(tr -d '[:space:]' < $W/inodes/twin.txt)"
[ "$n" != perl ] && [ "/usr/bin/$n" -ef /usr/bin/perl ] && [ ! -L "/usr/bin/$n" ] || no "That file isn't another name for the same inode."
@solve find /usr/bin -samefile /usr/bin/perl ! -name perl -printf '%f\n' | head -1 > ~/work/inodes/twin.txt
@task A big file that uses nothing
Make a file `~/work/inodes/hole` with a size of exactly 100 MB (104857600 bytes) that uses almost no disk.
@hint You used the command in the last step of Start, with 5M.
@hint truncate -s 100M ~/work/inodes/hole
@check
f $W/inodes/hole
[ "$(stat -c %s $W/inodes/hole)" = 104857600 ] || no "The size isn't 104857600 bytes."
[ "$(stat -c %b $W/inodes/hole)" -lt 100 ] || no "It really uses the disk. It should be a file with a hole."
@solve truncate -s 100M ~/work/inodes/hole
@task Find the ghost
A program on this server holds a removed file open. Find it as in Start, and save the program's number (PID) in `~/work/inodes/ghost.txt`. Don't stop the program.
@setup
if ! pgrep -f ghost-writer >/dev/null; then
  cp /bin/sleep /usr/local/bin/ghost-writer; echo x > /var/tmp/ghost.log
  setsid bash -c 'exec 7>>/var/tmp/ghost.log; exec /usr/local/bin/ghost-writer 1000000' >/dev/null 2>&1 < /dev/null &
  sleep 0.5; rm -f /var/tmp/ghost.log
fi
@hint sudo lsof +L1. The columns are the command's name, then its PID. Look for the file ghost.log (deleted).
@check is $W/inodes/ghost.txt "$(pgrep -f ghost-writer | head -1)"
@solve sudo lsof +L1 | awk '/ghost.log/{print $2; exit}' > ~/work/inodes/ghost.txt

@quiz
@q Where is a file's name stored?
* In the folder that holds it
- In the inode
- At the start of the data
- In the kernel's memory only
= The inode has every fact except the name.

@q You removed a 40 GB log, but `df` shows no change. What's the most likely reason?
* A program still has the file open
- rm needs an hour to finish
- The file was only hidden
- df is out of date until a restart
= The data is freed when no names and no open handles are left. Restart or signal the program.

@q "No space left on device", but `df -h` shows 60% free. What do you check next? Type the command.
~ df -(i|ih|hi)( .*)?
! df -i
= The filesystem may be out of inodes, often because of millions of tiny files.

@q To remove a file from a folder, you need write permission on...
* the folder
- the file
- both
- the disk
= Removing a name changes the folder's list.

@q `ls -l` shows a size of 1 GB, and `du` shows 0. What is this?
* A sparse file, with holes that were never written
- A damaged file
- A hidden file
- A compressed file
= Size and used blocks are two different facts in the inode.

@remember
- Name in the folder, facts in the inode, contents in blocks.
- Data is freed when there are no names **and** no program has it open.
- "Disk full" can mean out of blocks (`df -h`) or out of inodes (`df -i`).

@lesson links :: Hard links and symbolic links :: 45
@goals
- Make both kinds of link and tell them apart in a listing
- Choose the right kind
- Switch between versions of something with a link
@big A hard link is a second name for the same file. A symbolic link is a small file that says "look over there".
@like A hard link is a person with two names. A symbolic link is a note on the door: "moved to number 12". If number 12 is torn down, the note leads nowhere.
@words
hard link :: another name for the same inode
symbolic link (symlink) :: a tiny file that holds a path to something else
target :: what a symlink points to
dangling link :: a symlink whose target doesn't exist
inode :: the record behind a file's number: size, owner, times, and where the contents are

@step One file, two names
In the last module you learned that a folder is like the index of a book: a list of names, and for each name, where the file is. Let's look at that more closely.

Each file on a disk has a **number**. Behind that number the system keeps everything about the file: its size, its owner, and where its contents are. The name isn't there. The name is only in the folder, next to the number. So a name is a label that points to a number. (The record behind the number is called an **inode**. You'll see that word in manuals.)

First a folder to work in.
@run mkdir -p ~/work/links && cd ~/work/links
mkdir -p ~/work/links :: make a folder to work in
cd ~/work/links :: go there
@see
Your prompt ends in `~/work/links$`.
@then Make a file
One file, with one line in it.
@run echo first > a.txt
echo first > a.txt :: make a file with one line
@see
Nothing. The file is made.
@then Give it a second name
If a name is only a label, then a file can have **two** labels. That's called a **hard link**. You make one with `ln`, short for *link*.
@run ln -f a.txt b.txt
ln :: make a link
-f :: also if b.txt is there already. So you can run this twice
a.txt :: the file that exists
b.txt :: its second name
@see
Nothing, so it worked.
@then Look at the numbers
`ls -l` is the long list. Add `-i`, and it shows each file's number in front.
@run ls -li a.txt b.txt
ls -li a.txt b.txt :: a long list, with each file's number in front
@see
Two lines. The long number in front is **the same** in both. So these aren't two files. It's one file with two names.

After the letters with the dashes there's a `2`. You've seen that column before, and now you know what it is: how many names the file has.

@step What happens when one name is removed
This is easier to believe when you see it. Add a line, using the name `a.txt`.
@run cd ~/work/links && echo second >> a.txt
cd ~/work/links :: go to your practice folder
echo second >> a.txt :: add a line at the end, using the first name
@see
Nothing. The line is added.
@then Read it under the other name
You didn't touch `b.txt`. Guess before you press Run: is the new line in there?
@run cat b.txt
cat b.txt :: read it, using the second name
@see
`first` and `second`. The new line is there, because it's the same file.
@then Remove one name
Now take away the first name.
@run rm a.txt
rm a.txt :: remove the first name
@see
Nothing, so it worked.
@then What's left?
Guess again: what's in `b.txt` now?
@run cat b.txt
cat b.txt :: read it again
@see
Still `first` and `second`. `rm a.txt` didn't destroy anything. It only took away one label. The contents are only given up when the **last** name is gone.

@step A signpost to another place
Hard links are good to understand, but you won't make them often. The kind you'll use all the time is the **symbolic link**, or **symlink**. It's like a shortcut on a desktop: a tiny file of its own that only says "the real thing is over there".

It has two parts. The **target** is where it points to. The **name** is what the link itself is called. In the command the target comes first: `ln -s TARGET NAME`. Many people mix that up. It helps to remember that it's the same order as `cp`: first what exists, then what's new.

@run cd ~/work/links && ln -sfn /srv/class/logs logs
cd ~/work/links :: go to your practice folder
ln -s :: make a symbolic link
-f and -n :: if there's already a link with this name, replace it. So you can run this twice
/srv/class/logs :: the target: the folder that exists
logs :: the name of the new link
@see
Nothing, so it worked.
@then Look at the signpost
First look at the link itself.
@run ls -l logs
ls -l logs :: look at the link itself
@see
One line. It starts with an `l`, for link, and ends with `logs -> /srv/class/logs`. The arrow shows where it points.
@then Look through it
Now put a `/` behind the name. Then you don't see the link, but the folder at the other end.
@run ls logs/
ls logs/ :: look through it, into the folder it points to
@see
The files of the real folder. You can use the link as if it were the folder itself: list it, `cd` into it, and read files through it.

@step When the signpost leads nowhere
A symlink only holds a path, written down as text. Nobody checks whether there's anything at that place. The target may be removed later, or there may have been a typing mistake from the start. Such a link is called **broken**, or *dangling*.

Make one on purpose, so that you recognise it when it happens to you.

@run cd ~/work/links && ln -sfn /no/such/place lost
cd ~/work/links :: go to your practice folder
ln -sfn /no/such/place lost :: make a link called lost that points to a place that doesn't exist
@see
Nothing. `ln` doesn't warn you that there's no such place.
@then It looks fine
Look at the link in the list.
@run ls -l lost
ls -l lost :: look at the link
@see
The link with its arrow: `lost -> /no/such/place`. Nothing here says that it's broken.
@then Until you use it
Now try to read what it points to.
@run cat lost
cat lost :: try to read what it points to
@flags fails
@see
`No such file or directory`.

That message confuses people: "But I can see the file in the list!" What's missing isn't the link. It's the thing at the **other end**. So if a file is in the list and can't be opened, run `ls -l` and look for an arrow.
@ask `ls` shows config.yml, but `cat config.yml` says "No such file or directory". What's your first guess?
* config.yml is a symlink to something that's gone
- The file is empty
- You need sudo
= Check with ls -l, and see where the arrow points.

@step Follow links, and find broken ones
A link can point to another link, and that one to a third. `readlink -f` follows them all, and tells you where you end up.

@run cd ~/work/links && readlink -f logs
cd ~/work/links :: go to your practice folder
readlink -f logs :: follow the link logs to its end, and print the place
@see
`/srv/class/logs`, the end of the link.
@then Walk through a folder
If a big folder has many links, how do you find the broken ones? `find` walks through a folder and everything in it. You'll learn it properly in module 5. First just let it walk.
@run find .
find . :: go through this folder (the dot) and everything in it
@see
Every file and link in this folder, one on each line. The `./` in front means "in this folder".
@then Only the broken ones
`find` can test each thing it meets, and print only what fits. The test for "a link that leads nowhere" is `-xtype l`.
@run find . -xtype l
find . :: walk through this folder
-xtype l :: only show links whose target is missing
@see
Only `./lost`, the one you broke on purpose.

You'll need this command in the lab.

@step Switch a link to something new
Here's why engineers love symlinks. Imagine a website with two versions, each in a folder of its own. Visitors always get the one that `current` points to. To bring out the new version, you don't copy anything. You only turn the signpost.

Start with the two versions: two folders in a folder called `demo`.
@run mkdir -p ~/work/links/demo/v1 ~/work/links/demo/v2
mkdir -p ~/work/links/demo/v1 ~/work/links/demo/v2 :: make two folders, one for each version
@see
Nothing, so it worked.
@then Point to version 1
Go into `demo`, and make the signpost.
@run cd ~/work/links/demo && ln -sfn v1 current
cd ~/work/links/demo :: go into the folder with the two versions
ln -sfn v1 current :: make a link called current that points to v1
@see
Nothing. The link is made.
@then Where does it point?
`readlink` prints the target of a link.
@run readlink current
readlink current :: where does it point?
@see
`v1`. So visitors would get version 1.
@then Turn it to version 2
Here's the whole "release". The same command, with the other folder.
@run ln -sfn v2 current
ln -sfn v2 current :: turn it to v2. The -n matters here: without it, the new link would be made inside v1
@see
Nothing. But the signpost has turned.
@then Check
Ask again where it points.
@run readlink current
readlink current :: where does it point now?
@see
`v2`. Nothing was copied or removed. Only the signpost was turned. If the new version is bad, you turn it back. That takes a second, and nothing was lost.

Notice that the target is just `v1`, a relative path. It's read from the place where the **link** is. In the lab you'll do exactly this.

@watch zfSa-PEU3h4 :: Symbolic links :: Learn Linux TV :: 3:37-19:23
Inodes, both kinds of link, and what each does when a file is removed.
- Why can't a hard link cross to another disk?
- What happens to a symlink when you move its target?
@watch ScDv02ff8oc :: Hard links and symlinks, in depth :: You Suck at Programming :: 24:56-42:01 :: extra
The same talk as last lesson, going on to links and loops.
- Why aren't hard links to folders allowed?

@read
## Side by side
| | Hard link | Symbolic link |
| --- | --- | --- |
| What it is | another name for the inode | a small file with a path in it |
| Made with | `ln file name` | `ln -s target name` |
| Works for folders | no | yes |
| Works across disks | no | yes |
| If the original name is removed | nothing changes | it dangles |
| In `ls -l` | a normal file, count above 1 | `l`, with an arrow |

Why can't a hard link go to another disk? Because it points to a file's number, and each disk has numbers of its own. Number 4711 on one disk has nothing to do with number 4711 on another.

Why not for folders? You could put a folder inside itself. A program that walks through all folders would then go round and round, and never finish.

In daily work, nearly every link you make will be symbolic. You can see where it points, and it works everywhere.

## The path inside is read from the link's place
A relative target is worked out from the folder where the **link** is, not from where you are. This is the most common mistake:

```
$ cd ~ && ln -s notes.txt /tmp/n
```

You're at home, and your `notes.txt` is there. So you'd expect it to work. But the link is in `/tmp`, and it only says "notes.txt". Whoever follows it looks **next to the link**, for `/tmp/notes.txt`. There's no such file.

Use an absolute path when in doubt: `ln -s ~/notes.txt /tmp/n`. That means the same from everywhere.

## What links are used for
**Switching versions.** Putting a new version of a program into use is called **deploying**. Many companies do it the way you just did in Start:

```
releases/41/
releases/42/
current -> releases/42
```

The web server always reads `current`. A new version is put beside the old one, and then the link is switched. Going back is switching it again. It takes one moment, and there's never a half-copied website.


**Choosing a default.** Some programs want to open "the editor", and don't care which. They start `/usr/bin/editor`. That's a link, and it leads to the editor that was chosen on this system.

**Saving space.** Backup tools use hard links: a file that didn't change since yesterday gets one more name instead of a copy. Every day looks complete, and only changes take space.

## Tools and traps
- `readlink -f name` follows every link and prints where you end up.
- `rm link` removes only the link. What it points to is safe.
- But leave off the slash at the end. `link/` means "the folder that it points to", and with `rm -r link/` you'd be after the real files.
- `cp -a` copies a link as a link.

@lab
@setup
mk $W/links
[ -e $W/links/.ready ] || { cd $W/links; mk app/releases/1 app/releases/2; echo "version 1" > app/releases/1/page; echo "version 2" > app/releases/2/page; ln -sfn releases/1 app/current; ln -sfn ../releases/9 app/broken; echo keep > solid.txt; touch .ready; own $W/links; }
@task Release version 2
In `~/work/links/app`, `current` points to version 1. Point it to version 2, with a relative path. The folder `releases` stays as it is.
@hint Look first: ls -l ~/work/links/app
@hint Without -n, ln would put the new link inside the folder that current points to.
@hint cd ~/work/links/app && ln -sfn releases/2 current
@check
cd $W/links/app
[ -L current ] || no "current should be a symbolic link."
[ "$(cat current/page 2>/dev/null)" = "version 2" ] || no "current doesn't lead to version 2 yet."
case "$(readlink current)" in /*) no "It works, but the path is absolute. Use a relative one." ;; esac
[ "$(ls releases | xargs)" = "1 2" ] && [ "$(ls releases/1 | xargs)" = page ] || no "Something extra ended up in releases. Look at releases/1."
@solve cd ~/work/links/app && ln -sfn releases/2 current
@task A second name
Give `~/work/links/solid.txt` a second name, `~/work/links/safe.txt`, so the contents survive if someone removes solid.txt. It must not be a copy or a symlink.
@hint Which kind of link shares the inode?
@check
f $W/links/safe.txt; [ ! -L $W/links/safe.txt ] || no "That's a symlink. It would dangle when solid.txt is removed."
[ $W/links/safe.txt -ef $W/links/solid.txt ] || no "That's a separate copy, not the same file."
@solve ln ~/work/links/solid.txt ~/work/links/safe.txt
@task Find the broken one
One link in `~/work/links/app` leads nowhere. Save its name (only the name) in `~/work/links/broken.txt`, and don't fix it.
@hint find ~/work/links/app with the test from the last step of Start.
@check is $W/links/broken.txt broken; [ -L $W/links/app/broken ] || no "The broken link should still be there."
@solve find ~/work/links/app -xtype l -printf '%f\n' > ~/work/links/broken.txt

@quiz
@q a.txt and b.txt are hard links to one file. You remove a.txt. What happens to b.txt?
* Nothing, it still has all the contents
- It's empty now
- It points to nothing
- It's removed too
= The file had two names, and now it has one.

@q Which can point to a folder on another disk?
* Only a symbolic link
- Only a hard link
- Both
- Neither
= A hard link needs the same filesystem, and folders can't have extra hard links.

@q You're in /home/student and run `ln -s data.csv /tmp/d`. Where does the link lead?
* /tmp/data.csv
- /home/student/data.csv
- /data.csv
- Nowhere, links need full paths
= A relative target counts from the link's own folder.

@q Type the command that prints the final place a chain of links called current leads to.
~ readlink -(f|e|m) (\./)?current
~ realpath (\./)?current
! readlink -f current
= Both readlink -f and realpath follow every step.

@q Why do many deployments switch a symlink instead of copying files over the old version?
* The change happens in one moment, and going back is just as quick
- Links make the website faster
- Copying needs root
- It saves memory
= Visitors see the old version or the new one, never half of each.

@remember
- Hard link: same inode, second name. Symlink: a note with a path.
- A relative target counts from where the **link** is.
- `ln -sfn new current` switches versions. `readlink -f` shows where it leads.

@lesson devices :: Everything is a file :: 45
@goals
- Recognise the seven kinds of file
- Use /dev/null, /dev/zero and /dev/urandom
- Read facts about the kernel from /proc and /sys
@big Linux shows devices, running programs and kernel settings as files. So the tools you know for text also work on them.
@like One power socket for everything. The lamp, the kettle and the phone charger all fit, because the socket is always the same.
@words
device file :: a file in /dev that stands for hardware, or for something that acts like it
/dev/null :: the bin. Everything written there disappears
file descriptor :: the number a program uses for something it has open
sysfs :: the tree under /sys, where the kernel shows devices and settings

@step The first letter
The first character of `ls -l` tells the kind. Look at one of each.
@run ls -ld /etc /etc/hostname /bin /dev/null /run/systemd/notify
d :: a directory (folder)
- :: a normal file
l :: a symbolic link
c :: a character device, read and written as a stream
s :: a socket, for programs that talk to each other
@see
Five lines with five different first letters. The two missing kinds are `b` (a disk) and `p` (a named pipe).

@step The bin, and endless nothing
Three devices exist only as software, and you'll use them all the time. The first is a bin. Whatever you put in is gone.
@run echo "nobody reads this" > /dev/null
echo "nobody reads this" :: print a line
> /dev/null :: but into the bin. It takes everything, and keeps nothing
@see
Nothing. The text is gone, and it isn't in a file either.
@then Endless zeros
The second device gives zero bytes, forever. So take only the first 8. And because you can't see a zero byte on the screen, `xxd` shows each byte as a number.
@run head -c 8 /dev/zero | xxd
head -c 8 :: the first 8 bytes (without -c it would count lines)
/dev/zero :: gives zero bytes, forever
xxd :: show bytes as numbers
@see
A row of zeros.
@then Endless dice
The third device gives **random** bytes, forever. Programs use it to make passwords and keys.
@run head -c 8 /dev/urandom | xxd
/dev/urandom :: gives random bytes, forever
head -c 8 :: only take 8 of them
@see
Eight random bytes. Run it again and they change.

@step Ask a running program
Every process has a folder in `/proc`, with its number as the name. Your shell is a process too. Its number is in `$$`.
@run echo $$
echo :: print
$$ :: the number of your shell
@see
A number, such as `214`.
@then What does it have open?
In that folder there's another folder, `fd`, with everything the process has open right now.
@run ls -l /proc/$$/fd
/proc/$$ :: the folder about your shell
fd :: everything it has open right now
@see
Numbers 0, 1 and 2, all pointing to your terminal. Those three get their own lesson in the next module.
@then How was it started?
The file `cmdline` holds the command that started the process. Its words are separated by null bytes, which you can't see. `tr` replaces one character by another, so turn them into spaces.
@run tr '\0' ' ' < /proc/$$/cmdline
tr '\0' ' ' :: replace each null byte by a space, so you can read it
< /proc/$$/cmdline :: read from this file: how your shell was started
@see
Something with `bash` in it. That's your shell. Your prompt may be on the same line, because this file has no line break at the end.
@ask A program's number 1 points to /var/log/app.log. What does that tell you?
* Its normal output goes into that log
- It's reading that log
- The log is damaged
= Number 1 is normal output. You just found a program's log without reading any documentation.

@step Read a kernel setting
Kernel settings are files as well. This one says how keen the kernel is to use swap.
@run cat /proc/sys/vm/swappiness; sysctl vm.swappiness
/proc/sys :: kernel settings, one per file
sysctl :: the same setting, with a tidier command
@see
The same number twice. The dots in the name are the slashes of the path.

@step Look into another program
To look at a program you need one that runs. Start one in the background. `tail -f` keeps watching a file, so it doesn't end by itself. Its output goes into the bin.
@run tail -f /srv/class/logs/app.log > /dev/null &
tail -f /srv/class/logs/app.log :: keep watching this log
> /dev/null :: don't show anything
& :: in the background
@see
A line such as `[1] 912`.
@then Find its number
Imagine you didn't start it yourself. `pgrep -f` finds the number of a program by a word from its command line.
@run pgrep -f logs/app.log
pgrep -f :: the numbers (PIDs) of programs whose command has this in it
logs/app.log :: what to look for
@see
The same number as a moment ago.
@then What does it have open?
Now look into its folder in `/proc`. `$!` stands for the number of the program you last put in the background.
@run ls -l /proc/$!/fd
/proc/PID/fd :: what it has open. Here $! stands for the number
@see
The list of open files. One line ends in `-> /srv/class/logs/app.log`: that's the file it reads. For a program of another user, put `sudo` in front of `ls`.
@then End it
You're done with it, so stop the program.
@run kill $!
kill :: end a program
$! :: this one
@see
Nothing. The next time you press Enter, the shell says `Terminated`.

@step An exact number of bytes
`head -c` also makes files of any size. First a folder for it.
@run mkdir -p ~/work/devices && cd ~/work/devices
mkdir -p ~/work/devices :: make the folder
cd ~/work/devices :: and go into it
@see
Your prompt ends in `~/work/devices$`.
@then Exactly 2 K
`K` means 1024 bytes, and `M` means 1024 times 1024. So this takes 2048 zeros, and puts them into a file.
@run head -c 2K /dev/zero > zeros.bin
head -c 2K :: exactly 2048 bytes
/dev/zero :: of these endless zeros
> zeros.bin :: into this file
@see
Nothing. The file is made.
@then Check the size
Is it really 2048?
@run ls -l zeros.bin
ls -l zeros.bin :: the long list, with the size
@see
A size of `2048`.

@watch dDwXnB6XeiA :: "Everything is a file" in Unix :: Stevie Jay
The idea and its history in eleven minutes.
- What can you do with a device, because it looks like a file?
@watch Z56Jmr9Z34Q :: The Missing Semester, lecture 1 (2020): talking to the kernel through files :: MIT :: 35:17-44:46
Changing a laptop's screen brightness by writing a number to a file, and a famous sudo mistake on the way.
- Why does `sudo echo 500 > file` fail?
@watch o9iZucYSkQA :: Understanding file descriptors :: You Suck at Programming :: extra
An hour on the numbers 0, 1, 2 and up.
- What happens to open files when a program starts another?

@read
## Seven kinds
| Letter | Kind | Example |
| --- | --- | --- |
| `-` | normal file | `/etc/hostname` |
| `d` | directory | `/etc` |
| `l` | symbolic link | `/bin` |
| `c` | character device: a stream of bytes | a terminal, `/dev/null` |
| `b` | block device: storage, read in blocks | a disk, `/dev/sda` |
| `s` | socket: two programs talk both ways | Docker's `/run/docker.sock` |
| `p` | named pipe: one way, from one program to another | made with `mkfifo` |

## Why this idea is so strong
Every program knows how to open, read, write and close files. If a disk, a sound card and a running process look like files too, every program can use them without new code.

So you can save a whole disk with `cp /dev/sda disk.img`. You can test a program with endless input from `/dev/zero`. And you can hide messages by sending them to `/dev/null`.

"Everything is a file" isn't fully true. Network cards have no file in `/dev`, for example. "Nearly everything is a file **descriptor**" is closer: once open, a file, a pipe and a network connection are all just numbers that a program reads and writes.

> The same power makes mistakes expensive. `dd of=/dev/sda` writes straight over a disk, with its files and all. Your campus server has no real disks in `/dev`, so you can't do this here. On your Pi, read such a line three times.

## /proc: questions to the kernel
| Read | To find out |
| --- | --- |
| `/proc/cpuinfo` | the processor |
| `/proc/meminfo` | memory, in detail |
| `/proc/loadavg` | how busy it is |
| `/proc/mounts` | what's mounted where |
| `/proc/PID/fd/` | what a process has open |
| `/proc/PID/environ` | its environment variables |
| `/proc/PID/cwd` | the folder it's in |
| `/proc/PID/exe` | the program file it runs |

Tools such as `ps`, `top` and `free` have no secret source. They read these files and make them pretty. On a tiny container without those tools, you can still find out everything with `cat`.

## Changing the kernel by writing
Files under `/proc/sys` can be written to, by root. `sysctl -w name=value` does that. The change is gone after a restart. To keep it, put the line in a file in `/etc/sysctl.d/`.

This shows a pattern you'll see everywhere on Linux: the setting that's active **now**, and the setting that's saved for the **next start**. They're two different things. If you change only the first, your fix disappears at the next restart, often months later, when nobody remembers it.

@lab
@setup
mk $W/devices
pgrep -f campus-chatter >/dev/null || { mkdir -p /var/tmp/chatter; cat > /usr/local/bin/campus-chatter <<'X'
#!/bin/bash
cd /var/tmp/chatter; export CHAT_MOOD=cheerful
exec -a campus-chatter bash -c 'exec 5>>/var/tmp/chatter/diary.txt; while :; do sleep 60; done' campus-chatter
X
chmod +x /usr/local/bin/campus-chatter; setsid /usr/local/bin/campus-chatter >/dev/null 2>&1 < /dev/null & sleep 0.5; }
@task Interview a process
A program called `campus-chatter` is running, and nobody wrote down where it keeps its file. Use `/proc` to find the file it has open as number 5. Save the full path in `~/work/devices/file.txt`.
@hint pgrep -f campus-chatter gives you its number (PID).
@hint It belongs to root, so use sudo ls -l /proc/PID/fd
@check is $W/devices/file.txt /var/tmp/chatter/diary.txt
@solve p=$(pgrep -f campus-chatter | head -1); sudo readlink /proc/$p/fd/5 > ~/work/devices/file.txt
@task Exactly 1 MB of random
Make a file `~/work/devices/random.bin` with exactly 1048576 random bytes.
@hint You made a file with 2K zeros in Start. Now it's 1M, from the device that gives random bytes.
@hint head -c 1M /dev/urandom > ~/work/devices/random.bin
@check
f $W/devices/random.bin
[ "$(stat -c %s $W/devices/random.bin)" = 1048576 ] || no "It isn't exactly 1048576 bytes."
[ "$(gzip -c $W/devices/random.bin | wc -c)" -gt 1000000 ] || no "The size is right, but the bytes aren't random."
@solve head -c 1M /dev/urandom > ~/work/devices/random.bin

@quiz
@q What does `command > /dev/null` do?
* Runs the command and throws its normal output away
- Stops the command
- Saves the output in a hidden file
- Prints nothing because the command doesn't run
= /dev/null takes everything and keeps nothing. Errors would still show, because they're a separate stream.

@q A tiny container has no ps, top or free. How do you find out what a process is running?
* Read /proc/PID/cmdline and /proc/PID/exe
- You can't
- Read /etc/processes
- Restart the container
= Those tools only read /proc themselves.

@q You run `sudo sysctl -w net.ipv4.ip_forward=1` and it works. After the next restart it's off again. Why?
* You changed the running kernel, not the saved setting in /etc/sysctl.d
- sysctl needs to be run twice
- The kernel refused it
- Restarting removes sudo rights
= Running state and saved settings are two different things.

@q In `ls -l /dev`, a line starts with `b`. What is it?
* Storage, such as a disk
- A backup
- A broken link
- A program
= b is a block device. c is a character device, such as a terminal.

@q Type the path of the file where the kernel shows the load average.
~ /proc/loadavg
! /proc/loadavg
= uptime and top read the same file.

@remember
- First letter: `-` file, `d` folder, `l` link, `c` and `b` devices, `s` socket, `p` pipe.
- `/proc/PID/` answers almost any question about a running program.
- What's active now and what's saved for the next start are two different things.

@lesson archives :: Packing, compressing and checking :: 45
@goals
- Make, list and unpack tar archives, compressed or not
- Choose a compression tool
- Prove that a file arrived unchanged
@big `tar` packs many files into one. `gzip` and friends make a file smaller. A checksum proves that a copy is exactly the same.
@like Moving house. tar is the box, compression is squeezing the air out, and the checksum is the seal that shows nobody opened it.
@words
archive :: one file that holds many files, with their folders and facts
compress :: write the same thing in fewer bytes
checksum :: a short code worked out from a file. One changed byte gives a different code
tarball :: a tar archive, usually compressed, like site.tar.gz

@step Pack a folder into one file
You want to send a folder with a hundred files to another server. Sending a hundred things one by one is slow, and something gets lost. It's like moving house: you put things into a box first.

First a folder to work in.
@run mkdir -p ~/work/archives && cd ~/work/archives
mkdir -p ~/work/archives :: make a folder to work in
cd ~/work/archives :: and go into it
@see
Your prompt ends in `~/work/archives$`.
@then Pack the box
On Linux the box is made by `tar`. It packs many files into **one**, which is called an **archive**.

`tar` uses letters as options, and they look like a secret code. Read them as words: `-c` **c**reate, `-z` g**z**ip (the tool that compresses), `-f` **f**ile. After the `f` comes the name of the archive, and that's why `f` is always last.

@run tar -czf reports.tar.gz -C /srv/class reports
tar -c :: create an archive
-z :: compress it with gzip: write the same in less space
-f reports.tar.gz :: the name of the archive. People let it end in .tar.gz, so that others know how it was made
-C /srv/class :: go to this folder first. So the archive holds reports/..., and not the whole way to it
reports :: what to pack
@see
Nothing, so it worked.
@then Look at the result
How big is the box?
@run ls -lh reports.tar.gz
ls -lh reports.tar.gz :: look at the result, with a size that's easy to read
@see
One file of about 600 bytes. Three years of reports are in it. The originals are still where they were: `tar` only reads them.

@step Look inside first
Somebody sends you an archive. Don't open the box in the middle of the living room before you know what's in it. An archive can hold thousands of files, and they'd land in the folder where you are.

So list it first. Only one letter changes: in place of `-c` for create, write `-t`, for **t**able of contents.
@run cd ~/work/archives && tar -tzf reports.tar.gz | head -5
tar -t :: list what's in the archive, and unpack nothing
-z :: it was compressed with gzip
-f reports.tar.gz :: the archive to look at
| head -5 :: only the first 5 lines
@see
Lines such as `reports/` and `reports/2026/q3.txt`.

Look at how the lines **begin**. They all start with `reports/`. So if you unpack it, you get one tidy folder, and not a mess of loose files. That's what you want to know before you go on.
@ask You list an archive and see `../../etc/passwd` in it. What do you do?
* Don't unpack it. It tries to write outside your folder
- Unpack it with sudo
- Nothing, that's normal
= The .. means "one folder up". GNU tar, the one you have, refuses that by itself, but other tools don't. An archive like that isn't friendly.

@step Unpack
Now take the things out. First make a folder for them, so nothing lands between your other files. `tar` doesn't make it for you.
@run cd ~/work/archives && mkdir -p out
cd ~/work/archives :: go to your practice folder
mkdir -p out :: make a folder for the contents
@see
Nothing, so it worked.
@then Unpack
The letter for that is `-x`, for e**x**tract.

So for the three jobs, only one letter changes: `-c` create, `-t` look, `-x` unpack. The rest stays the same.

@run tar -xzf reports.tar.gz -C out
tar -x :: extract: take everything out of the archive
-zf reports.tar.gz :: it's compressed, and this is the file
-C out :: put it into the folder out
@see
Nothing. `tar` only speaks when there's a problem.
@then What came out?
Look into the folder.
@run ls out/reports
ls out/reports :: what came out?
@see
`2024`, `2025` and `2026`.

The archive is still there too. Unpacking doesn't empty the box. It makes copies.

@step Seal it
You send a file to another server. Did it arrive complete, without a single letter changed? You can't see that by looking.

For this there's the **checksum**. A program reads the whole file and works out a short code from it. The same file always gives the same code. If one letter is different, the code is completely different. So you work out the code **before** you send the file, and again **after**. If they're the same, the file is the same.

@run cd ~/work/archives && sha256sum reports.tar.gz
cd ~/work/archives :: go to your practice folder
sha256sum reports.tar.gz :: work out the code for this file
@see
A long row of 64 letters and digits, with the file's name behind it. You never have to read that code yourself.
@then Save the code
You need the code later, so put it into a small file.
@run sha256sum reports.tar.gz > reports.sha256
sha256sum reports.tar.gz :: work out the code again
> reports.sha256 :: and save it in this file
@see
Nothing. The code is in the file.
@then Show it and save it
With `>` you don't see anything. If you want both, on the screen **and** in a file, hand the text to `tee`. You'll meet it a lot.
@run sha256sum reports.tar.gz | tee reports.sha256
| tee reports.sha256 :: show it on the screen, and also save it in this file. It's like > but you still see the text
@see
The same long line, and it's also in the file.
@then Check the file
Now do what the other server would do. With `-c`, for *check*, it compares by itself.
@run sha256sum -c reports.sha256
sha256sum -c reports.sha256 :: read the saved code, work it out again from the real file, and compare
@see
`reports.tar.gz: OK`. That's all you need.

@step What a damaged file looks like
You've seen `OK`. Now see the other case, so that you'll know it when it happens.

Write a small bill.
@run cd ~/work/archives && echo "pay 10" > bill
cd ~/work/archives :: go to your practice folder
echo "pay 10" > bill :: the real bill
@see
Nothing. The file is made.
@then Save its code
While the bill is still right, work out its code and keep it.
@run sha256sum bill > bill.sha256
sha256sum bill > bill.sha256 :: save the code of the real one
@see
Nothing. The code is saved.
@then Somebody changes it
Now a single digit is different. Nobody would notice that just by looking, because the file has the same name and even the same size.
@run echo "pay 90" > bill
echo "pay 90" > bill :: now it's changed
@see
Nothing. No alarm goes off.
@then Will the checksum notice?
Compare the file with the saved code.
@run sha256sum -c bill.sha256
sha256sum -c bill.sha256 :: does the file still fit the saved code?
@flags fails
@see
`bill: FAILED`, and a warning that one checksum *did NOT match*.

It tells you **that** something is different, but not what. And it doesn't repair anything. In real life you'd now get the file again. In the lab, you'll use this to find out which of three files is damaged.

@step Leave something out
Often you don't want everything. A folder may hold a `cache`: copies that a program made to be quicker, and that it can make again. Packing those only makes the archive big.

`--exclude` leaves out everything with a certain name. Put it **in front of** the folder you pack.

@run cd ~/work/archives && tar -czf site.tar.gz -C /srv/class --exclude=css site
cd ~/work/archives :: go to your practice folder
tar -czf site.tar.gz :: create a compressed archive called site.tar.gz
-C /srv/class :: go to this folder first
--exclude=css :: leave out everything called css, and what's in it
site :: the folder to pack
@see
Nothing, so it worked.
@then Look what's in it
Did it really leave out `css`? Look into the box with `-t`.
@run tar -tzf site.tar.gz
tar -tzf site.tar.gz :: list what's in this archive, without unpacking it
@see
`site/` and `site/index.html`. The folder `css` isn't there, so it worked.

Always check with `-t`, like here. If the name after `--exclude` has a typing mistake, `tar` doesn't complain. It just packs everything.

@step Compare two folders
You've unpacked an archive. Is everything there, exactly as in the original? For a hundred files you can't check that by eye.

`diff` compares two files and prints what's different. With `-r` (*recursive*) it compares two whole folders, with everything in them.

@run cd ~/work/archives && diff -r /srv/class/reports out/reports
cd ~/work/archives :: go to your practice folder
diff -r :: compare two folders, file by file
/srv/class/reports :: the original
out/reports :: what you unpacked a moment ago
@see
Nothing. As so often on Linux, silence is good news: there's no difference.
@then Be sure
To be sure that it did something, look at the number it left behind.
@run echo "exit code: $?"
echo "exit code: $?" :: print the number that diff left behind. 0 means no difference
@see
Only `exit code: 0`. So the two folders are the same, down to the last letter.

**Try it yourself:** change one file with `echo oops >> out/reports/2025/q1.txt`, and run the `diff` again. Now it names the file, and shows the extra line with a `>` in front. That means the line is only in the second folder.

@watch 2iwumBcfd58 :: Archiving folders with tar and gzip :: Learn Linux TV :: 2:22-25:30
Makes, lists and unpacks archives, with every letter explained.
- What's the difference between a .tar and a .tar.gz?
- What does -v do, and when is it in the way?
@watch Vu6nAkdCBMc :: Creating and extracting compressed archives :: Bogdan Stashchuk :: extra
A shorter second explanation.
- Which order of the letters do they use?

@read
## Two jobs, two tools
On Windows a zip file does two jobs: it packs files together and makes them smaller. Unix keeps them apart. `tar` (from *tape archive*, 1979) only packs. `gzip`, `xz` and `zstd` only compress one file. Join them, and you have `.tar.gz`.

That split paid off. When better compression was invented, nobody had to change tar.

tar also keeps the facts about each file: its owner, its dates, and who may read it. That's why it's used for backups. You'll meet it again in a later stage, too: Docker, a tool for packing up whole programs, uses tar inside.

## The letters
| You want | Command |
| --- | --- |
| pack a folder | `tar -czf site.tar.gz site/` |
| list what's inside | `tar -tzf site.tar.gz` |
| unpack | `tar -xzf site.tar.gz` |
| unpack somewhere else | `tar -xzf site.tar.gz -C /srv` |
| unpack one file | `tar -xzf site.tar.gz site/index.html` |
| leave something out | `tar -czf site.tar.gz --exclude=cache site/` |

When you unpack or list, you can leave out the `z`. tar sees for itself how it's compressed. `tar -xf` works on all of them.

The name must come right after the `f`. If you write `tar -cfz site.tar.gz site`, then what comes right after the `f` is a `z`. So you get an archive that's called `z`. Everybody does this once.

## Which compression?
| Tool | Ending | Speed | Size | Use it for |
| --- | --- | --- | --- | --- |
| gzip | `.gz` | fast | good | anything, it's everywhere |
| xz | `.xz` | slow to make | small | things made once, downloaded often |
| zstd | `.zst` | very fast | good | modern backups and logs |

Text and logs shrink to a tenth or less. Photos, videos and files that are already compressed hardly shrink at all, so don't waste time on them.

You don't have to unpack a log to read it. You know `zcat`. There's also `zless` and `zgrep`, which do the same as `less` and `grep`, but on a `.gz` file.

## Proof
A **checksum** is a short code worked out from every byte of a file. Change one letter, and you get a completely different code. If two files have the same SHA-256, they're the same, for all practical purposes.

Download pages show a checksum so you can check the file. But think about who could change it: someone who can replace the file on a website can replace the checksum next to it too. A checksum protects you from **accidents**. Against attackers you need a **signature**. That's a code that only one person can make, because it needs a secret that only they have. Everybody else can check it, but nobody else can make it. You'll learn more about that in module 10.

There are several kinds of checksums. SHA-256 is a good one. If you see MD5 or SHA-1, those are older, and people have found ways to cheat them. They still show whether a copy arrived complete, but don't trust them against an attacker.

## A backup isn't done until you've restored it
An archive you've never unpacked is a hope, not a backup. The smallest honest test: unpack it in another folder and compare with `diff -r original copy`. No output means they're the same.

## A single file
`tar` packs a folder. For one single file, `gzip` is enough:

| Command | Does |
| --- | --- |
| `gzip notes.txt` | makes `notes.txt.gz`, and removes the original |
| `gzip -k notes.txt` | the same, but keeps the original |
| `gzip -d notes.txt.gz` | unpacks it again (`-dk` keeps the packed one too) |
| `gzip -t notes.txt.gz` | only tests whether it's intact. No output means it is |

If the archive isn't compressed (`.tar`), leave out the `z`: `tar -xf pack.tar`.

@lab
@setup
mk $W/archives
[ -e $W/archives/.ready ] || { cd $W/archives; mk box/keep box/cache; echo gold > box/keep/coin; head -c 200000 /dev/zero > box/cache/junk; for i in 1 2 3; do echo "part $i of the parcel" > parcel-$i; done; sha256sum parcel-* > parcel.sha256; echo "part 2 of the parcel." > parcel-2; touch .ready; own $W/archives; }
@task Pack, but leave out the junk
Pack the folder `~/work/archives/box` into `~/work/archives/box.tar.gz`. The paths inside must start with `box/`, and the folder `cache` must not be in it.
@hint --exclude goes before the folder's name.
@hint cd ~/work/archives && tar -czf box.tar.gz --exclude=cache box
@check
f $W/archives/box.tar.gz; l="$(tar -tzf $W/archives/box.tar.gz 2>/dev/null)" || no "That isn't a gzip-compressed tar archive."
grep -qx 'box/keep/coin' <<<"$l" || no "box/keep/coin should be inside, with exactly that path."
! grep -q cache <<<"$l" || no "The cache is still in it."
@solve cd ~/work/archives && tar -czf box.tar.gz --exclude=cache box
@task Which part is damaged?
Three parts of a parcel arrived: `parcel-1`, `parcel-2` and `parcel-3`, with the sender's list `parcel.sha256`. One part changed on the way. Save its name in `~/work/archives/damaged.txt`.
@hint cd ~/work/archives, then check the list with sha256sum -c.
@check is $W/archives/damaged.txt parcel-2
@solve cd ~/work/archives; sha256sum -c parcel.sha256 2>/dev/null | awk -F: '/FAILED/{print $1}' > damaged.txt
@task Test the restore
Unpack your `box.tar.gz` into a new folder `~/work/archives/restore`, and compare `restore/box/keep` with the original. Save the output of the comparison in `~/work/archives/diff.txt`. An empty file means they're the same.
@hint diff -r A B compares two folders.
@check
f $W/archives/restore/box/keep/coin $W/archives/diff.txt
[ ! -s $W/archives/diff.txt ] && diff -r $W/archives/box/keep $W/archives/restore/box/keep >/dev/null || no "The two folders differ, or diff.txt isn't empty."
@solve cd ~/work/archives; mkdir -p restore; tar -xzf box.tar.gz -C restore; diff -r box/keep restore/box/keep > diff.txt

@quiz
@q Type the command that lists the contents of site.tar.gz without unpacking it.
~ tar (-?t(z?v?|v?z?)f|-t -z -f|--list -f|-t -f|--list --file=?) ?site\.tar\.gz
! tar -tzf site.tar.gz
= t is for table of contents. The z is optional here.

@q What went wrong with `tar -cfz backup.tar.gz data`?
* -f took "z" as the file name
- data must come first
- tar can't use gzip
- Nothing
= The archive is now called z. Put f last: -czf.

@q Which file will hardly get smaller with gzip?
* A holiday video
- A server log
- A CSV with staff names
- An HTML page
= Video is compressed already.

@q A website shows a file and its SHA-256. An attacker took over the website. How much does the checksum help you?
* Not at all: they can change both
- It fully protects you
- It protects you if it's SHA-256 and not MD5
- It tells you who the attacker is
= A checksum finds accidents. A signature, made with a private key, finds attackers.

@q When is a backup finished?
* When you've restored it somewhere and compared it
- When the archive exists
- When it's compressed
- When it's on another disk
= Until then you only hope it works.

@remember
- `tar -czf` packs, `-tzf` lists, `-xzf` unpacks. `f` comes last.
- List before you unpack, and unpack into a folder of its own.
- Checksums find accidents, signatures find attackers.

@solo Release and rescue
In `~/work/solo/web` there's an archive `v3.tar.gz`. Unpack it so that you get the folder `releases/v3` (create what's needed), switch the symlink `current` to it with a relative path, and give the file `releases/v3/config` a second name `config.keep` in `web`, as a hard link.
@setup
rm -rf $W/solo/web; mk $W/solo/web/releases/v2; cd $W/solo/web; echo old > releases/v2/page; ln -s releases/v2 current
mkdir -p /tmp/s3/v3; echo new > /tmp/s3/v3/page; echo "port=80" > /tmp/s3/v3/config; tar -czf v3.tar.gz -C /tmp/s3 v3; rm -r /tmp/s3; own $W/solo
@check
cd $W/solo/web; f releases/v3/page; [ -L current ] && [ "$(cat current/page)" = new ] || no "current doesn't lead to v3."
[[ "$(readlink current)" =~ ^(\./)?releases/v3/?$ ]] || no "current should hold the relative path releases/v3."
[ config.keep -ef releases/v3/config ] && [ ! -L config.keep ] || no "config.keep should be a hard link to releases/v3/config."
[ -e releases/v2/page ] && [ ! -e releases/v2/v3 ] || no "v2 should be untouched."
@solve cd ~/work/solo/web; tar -xzf v3.tar.gz -C releases; ln -sfn releases/v3 current; ln releases/v3/config config.keep

@exam
@q Two names have the same inode number, but they're on two different disks. What do you conclude?
* They're two different files: numbers only mean something within one filesystem
- They're hard links
- One is a symlink
- The disk is damaged
= Compare the device number as well. stat shows both.

@q You can write to the folder /srv/shared, but not to the file report.txt in it, which belongs to root. Can you remove report.txt?
* Yes, because removing changes the folder, not the file
- No, never
- Only if the file is empty
- Only with the same group
= Unless the folder has the sticky bit, which you'll meet in module 7.

@q A deployment runs `rm current && ln -s releases/9 current` on a busy site. What's wrong with it?
* Between the two commands there's no current, so some visitors get an error
- ln can't link to a folder
- rm removes the release too
- Nothing
= Make the new link under another name and move it over the old one with mv -T.

@q Type the command that unpacks backup.tar.gz into the folder /restore.
~ (sudo )?tar -?x(z?v?|v?z?)f backup\.tar\.gz (-C|--directory) ?/restore/?
~ (sudo )?tar (-C|--directory) ?/restore/? -x(z?v?|v?z?)f backup\.tar\.gz
! tar -xzf backup.tar.gz -C /restore
= -C says where to go before unpacking.

@q Which command shows open files that were already removed?
* lsof +L1
- df -i
- find / -xtype l
- stat -L
= They have a link count below 1. find -xtype l finds broken symlinks.
