"""Step-by-step gyms for the practice labs other than docker (that one lives in gym.py).

Same shape as the Docker gym: each lab has topics, each topic a chain of tiny steps that build up.
  show  a few words and the exact command      try  "your turn", a small change, answer hidden
Checks: typed (a regex one of your commands since the step opened must match) and/or sh (a shell
check run in the lab's home folder that must exit 0). Everything a gym makes lives in ~/gym (your
work) and ~/gym-files (sample files the gym puts there), so the lab's own files are never touched.
"""


def X(cmd):
    """A command at the start of a line, or after ; && | (so pipes and chains count too)."""
    return r"(?:^|[;&|(]\s*)" + cmd


def S(id, kind, say, cmd, typed=None, sh=None, hint=None, file=None):
    return {"id": id, "kind": kind, "say": say, "cmd": cmd, "typed": typed, "sh": sh, "hint": hint, "file": file}


def T(id, title, steps):
    return {"id": id, "title": title, "steps": steps}


GYMS = {}

# ======================================================================= Linux
GYMS["linux"] = {"title": "Linux gym", "setup": r"""
mkdir -p gym-files
[ -f gym-files/access.log ] || cat > gym-files/access.log <<'L'
203.0.113.4 GET / 200
203.0.113.9 GET /blog 200
198.51.100.3 GET /wp-login.php 404
203.0.113.4 GET /about 200
203.0.113.15 GET /.env 404
203.0.113.4 GET /blog/pi-cluster 200
198.51.100.8 GET /admin 404
203.0.113.23 GET /projects 200
203.0.113.9 GET / 200
198.51.100.3 GET /wp-login.php 404
203.0.113.42 GET /static/app.js 200
203.0.113.4 GET / 200
L
[ -f gym-files/fruits.txt ] || printf 'banana\napple\ncherry\napple\nbanana\napple\n' > gym-files/fruits.txt
[ -f gym-files/.hidden ] || echo 'you found the hidden file' > gym-files/.hidden
""", "clean": "rm -rf gym gym-files; pkill -u \"$(id -u)\" -x sleep 2>/dev/null; true", "topics": [
  T("around", "Finding your way", [
    S("pwd", "show", "`pwd` prints the folder you're in right now (your *working directory*).", "pwd", typed=X(r"pwd\b")),
    S("ls", "show", "`ls` lists what's in this folder.", "ls", typed=X(r"ls\b")),
    S("ll", "show", "`-l` is the long list: permissions, owner, size and date for each thing.", "ls -l", typed=X(r"ls\b.*\s-\w*l")),
    S("cd", "show", "`cd` moves you into a folder.", "cd gym-files", typed=X(r"cd\s+(~/)?gym-files")),
    S("la", "show", "Names that start with a dot are hidden. `-a` shows them too.", "ls -a", typed=X(r"ls\b.*\s-\w*a")),
    S("up", "show", "`cd ..` goes up one folder.", "cd ..", typed=X(r"cd\s+\.\.")),
    S("both", "try", "**Your turn:** go back into gym-files and list everything, hidden files too, in the long format.",
      "cd ~/gym-files\nls -la", typed=X(r"ls\b(?=.*\s-\w*l)(?=.*\s-\w*a)"), hint="Flags can be joined: -l and -a together is -la."),
    S("home", "show", "`~` means your home folder. `cd ~` (or just `cd`) always takes you back there.", "cd ~", typed=X(r"cd(\s+~/?)?\s*$")),
  ]),
  T("files", "Files and folders", [
    S("mkdir", "show", "`mkdir` makes a folder.", "mkdir ~/gym", sh="test -d gym"),
    S("cd", "show", "Go into it.", "cd ~/gym", typed=X(r"cd\s+(~/)?gym/?\s*$")),
    S("touch", "show", "`touch` makes an empty file.", "touch notes.txt", sh="test -f gym/notes.txt"),
    S("write", "show", "`>` writes text into a file (it replaces what was there).", "echo hello > notes.txt", sh="grep -q hello gym/notes.txt"),
    S("cat", "show", "`cat` prints a file.", "cat notes.txt", typed=X(r"cat\b.*notes")),
    S("append", "try", "**Your turn:** `>>` adds to the end instead of replacing. Add a line that says `bye`, then cat the file.",
      "echo bye >> notes.txt\ncat notes.txt", sh="grep -q hello gym/notes.txt && grep -q bye gym/notes.txt", hint="Like the write step, with >> and bye."),
    S("cp", "show", "`cp` copies a file.", "cp notes.txt copy.txt", sh="test -f gym/copy.txt"),
    S("mv", "show", "`mv` moves or renames.", "mv copy.txt old.txt", sh="test -f gym/old.txt && ! test -e gym/copy.txt"),
    S("rm", "try", "**Your turn:** delete old.txt with `rm`. (No trash can: it's gone for good.)", "rm old.txt", sh="! test -e gym/old.txt", hint="rm, then the name."),
  ]),
  T("reading", "Reading files", [
    S("head", "show", "`head` shows the first 10 lines of a file. This one is a web server's log: who visited, which page, and the answer code.",
      "head ~/gym-files/access.log", typed=X(r"head\b.*access")),
    S("tail", "show", "`tail` shows the last lines. `-n 3` means just 3.", "tail -n 3 ~/gym-files/access.log", typed=X(r"tail\b.*access")),
    S("head2", "try", "**Your turn:** show only the first 2 lines.", "head -n 2 ~/gym-files/access.log",
      typed=X(r"head\b(?=.*(-n\s*2|-2)\b).*access"), hint="Same as tail -n 3, with head and 2."),
    S("wc", "show", "`wc -l` counts the lines.", "wc -l ~/gym-files/access.log", typed=X(r"wc\b.*-l.*access")),
    S("less", "show", "`less` lets you scroll through a long file with the arrow keys. Press `q` to quit.", "less ~/gym-files/access.log", typed=X(r"less\b.*access")),
  ]),
  T("search", "Search and pipes", [
    S("grep", "show", "`grep` shows only the lines that contain a word. 404 means \"page not found\".", "grep 404 ~/gym-files/access.log", typed=X(r"grep\b.*404.*access")),
    S("grep200", "try", "**Your turn:** show only the lines with 200 (\"OK\").", "grep 200 ~/gym-files/access.log", typed=X(r"grep\b.*200.*access"), hint="Swap the number."),
    S("pipe", "show", "`|` (a pipe) sends one command's output into the next. This counts the 404 lines.",
      "grep 404 ~/gym-files/access.log | wc -l", typed=X(r"grep\b.*404.*\|\s*wc\b")),
    S("sort", "show", "`sort` puts lines in order.", "sort ~/gym-files/fruits.txt", typed=X(r"sort\b.*fruits")),
    S("uniq", "show", "`uniq -c` counts repeats. It only sees repeats next to each other, so sort first.",
      "sort ~/gym-files/fruits.txt | uniq -c", typed=X(r"sort\b.*fruits.*\|\s*uniq\s+-c")),
    S("count200", "try", "**Your turn:** count how many lines contain 200, with a pipe.", "grep 200 ~/gym-files/access.log | wc -l",
      typed=X(r"grep\b.*200.*\|\s*wc\b"), hint="Like the pipe step, with 200."),
    S("save", "show", "Any output can go into a file with `>`.", "grep 404 ~/gym-files/access.log > ~/gym/errors.txt", sh="grep -q 404 gym/errors.txt"),
  ]),
  T("perms", "Permissions", [
    S("script", "show", "Make a tiny script: a file with a command in it.", "echo 'echo it works' > ~/gym/hi.sh", sh="test -f gym/hi.sh"),
    S("look", "show", "In `ls -l`, the start of the line (like `-rw-r--r--`) says who may **r**ead, **w**rite and e**x**ecute (run) it. There's no x yet.",
      "ls -l ~/gym/hi.sh", typed=X(r"ls\b.*-\w*l.*hi\.sh")),
    S("denied", "show", "Try to run it. You'll get *Permission denied*, because it isn't allowed to run yet.", "~/gym/hi.sh", typed=X(r"(~/gym/|\./|/work/\w+/gym/)hi\.sh")),
    S("chmod", "show", "`chmod +x` gives it permission to run. Look at ls -l again afterwards: the x is there now.", "chmod +x ~/gym/hi.sh", sh="test -x gym/hi.sh"),
    S("run", "try", "**Your turn:** run it again.", "~/gym/hi.sh", typed=X(r"(~/gym/|\./|/work/\w+/gym/)hi\.sh"), hint="Same as before."),
    S("600", "try", "**Your turn:** make notes.txt private: only you can read and write it. That's `chmod 600`.", "chmod 600 ~/gym/notes.txt",
      sh="[ \"$(stat -c %a gym/notes.txt)\" = 600 ]", hint="chmod 600, then the file."),
  ]),
  T("procs", "Running programs", [
    S("ps", "show", "`ps` lists running programs (*processes*). Each has a number, its PID.", "ps aux", typed=X(r"ps\b")),
    S("bg", "show", "`&` runs a command in the background, so you keep your prompt. This one just waits 5 minutes.", "sleep 300 &", typed=X(r"sleep\s+\d+\s*&")),
    S("jobs", "show", "`jobs` lists what you've started in the background.", "jobs", typed=X(r"jobs\b")),
    S("pgrep", "show", "`pgrep` finds a program's PID by name.", "pgrep sleep", typed=X(r"pgrep\b")),
    S("kill", "try", "**Your turn:** stop it with `kill` and that number, or with `pkill sleep`.", "pkill sleep", typed=X(r"(kill|pkill)\b"), hint="kill <PID>, or pkill sleep."),
    S("top", "show", "`top` is a live view of what's using the CPU. Press `q` to quit.", "top", typed=X(r"(h?top)\b")),
  ]),
]}

# ======================================================================= Bash
GYMS["bash"] = {"title": "Bash gym", "setup": r"""
mkdir -p gym-files
[ -f gym-files/servers.txt ] || printf 'web\nblog\nledger\njellyfin\npihole\n' > gym-files/servers.txt
""", "clean": "rm -rf gym gym-files", "topics": [
  T("vars", "Variables", [
    S("set", "show", "A **variable** stores a value. No spaces around the `=`.", "name=Grayson", typed=X(r"name=\S")),
    S("use", "show", "Put `$` in front to use it.", "echo $name", typed=X(r"echo\b.*\$\{?name")),
    S("pet", "try", "**Your turn:** make a variable called `pet` with any name in it, and echo it.", "pet=Rex\necho $pet", typed=X(r"echo\b.*\$\{?pet"), hint="pet=..., then echo $pet."),
    S("dq", "show", "Inside double quotes, variables are filled in.", "echo \"Hello $name\"", typed=X(r"echo\s+\"[^\"]*\$name")),
    S("sq", "show", "Inside single quotes, nothing is filled in: you get the text exactly.", "echo 'Hello $name'", typed=X(r"echo\s+'[^']*\$name")),
    S("sub", "show", "`$( )` runs a command and puts its output there. `date +%A` prints the day of the week.", "today=$(date +%A)", typed=X(r"\w+=\$\(date")),
    S("subuse", "try", "**Your turn:** print `Today is` and then the day, using your today variable.", "echo \"Today is $today\"", typed=X(r"echo\b.*\$\{?today"), hint="echo with double quotes and $today."),
  ]),
  T("script", "Your first script", [
    S("dir", "show", "Make a folder for your scripts and go into it.", "mkdir -p ~/gym && cd ~/gym", sh="test -d gym"),
    S("file", "show", "Open a new file, type the two lines below, then save with **Ctrl+O**, **Enter**, and leave with **Ctrl+X**. The first line says \"run this with bash\".",
      "nano hello.sh", sh="grep -q '^#!' gym/hello.sh && grep -q echo gym/hello.sh", file="#!/bin/bash\necho \"Hello from a script\""),
    S("chmod", "show", "Give it permission to run.", "chmod +x hello.sh", sh="test -x gym/hello.sh"),
    S("run", "show", "`./` means \"the one in this folder\".", "./hello.sh", typed=X(r"(\./|~/gym/)hello\.sh")),
    S("more", "try", "**Your turn:** add a third line, `echo \"Today is $(date +%A)\"`, and run it again.", "nano hello.sh\n./hello.sh",
      sh="grep -q 'date' gym/hello.sh && bash gym/hello.sh | grep -q Today", hint="Open it with nano hello.sh, add the line at the bottom, save, run."),
  ]),
  T("args", "Arguments", [
    S("file", "show", "`$1` is the first word you type after the script's name. Make this file (in ~/gym):",
      "nano greet.sh", sh="grep -q '\\$1' gym/greet.sh", file="#!/bin/bash\necho \"Hello $1\""),
    S("chmod", "show", "Let it run.", "chmod +x greet.sh", sh="test -x gym/greet.sh"),
    S("run", "show", "Run it with a name after it.", "./greet.sh Grayson", typed=X(r"(\./|~/gym/)greet\.sh\s+\S")),
    S("two", "try", "**Your turn:** `$2` is the second word. Change the line to `echo \"Hello $1, you are $2\"` and run `./greet.sh Grayson 20`.",
      "nano greet.sh\n./greet.sh Grayson 20", sh="bash gym/greet.sh A B42 | grep -q B42", hint="Add , you are $2 inside the quotes."),
    S("count", "show", "`$#` is how many words were given. Try it right in the terminal with `set`, which fills $1, $2...", "set -- a b c; echo $#", typed=X(r"echo\b.*\$#")),
  ]),
  T("if", "Making choices", [
    S("test", "show", "`[ -f name ]` asks \"is there a file called name?\". `&& echo yes` runs only if the answer is yes.", "[ -f ~/gym/hello.sh ] && echo yes", typed=r"\[\s+-f\b.*&&\s*echo"),
    S("code", "show", "Every command leaves an **exit code**: 0 means success, anything else is a failure. `$?` is the last one.", "ls nothing-here; echo $?", typed=X(r"echo\s+\$\?")),
    S("file", "show", "Now a script that decides. Make it in ~/gym, then `chmod +x check.sh`.",
      "nano check.sh", sh="grep -q '^if' gym/check.sh && grep -q '^fi' gym/check.sh",
      file="#!/bin/bash\nif [ -f \"$1\" ]; then\n  echo \"$1 is here\"\nelse\n  echo \"no $1\"\nfi"),
    S("yes", "show", "Ask about a file that's there.", "chmod +x check.sh && ./check.sh hello.sh", typed=X(r"(\./|~/gym/)check\.sh\s+\S")),
    S("no", "try", "**Your turn:** ask about a file that isn't there.", "./check.sh nothing.txt", typed=X(r"(\./|~/gym/)check\.sh\s+\S")),
    S("dir", "try", "**Your turn:** `-d` asks about a folder instead. Run `[ -d ~/gym ] && echo folder`.", "[ -d ~/gym ] && echo folder", typed=r"\[\s+-d\b.*&&\s*echo"),
  ]),
  T("loops", "Loops", [
    S("for", "show", "`for` repeats for each word in the list. Everything between `do` and `done` runs each time.", "for n in 1 2 3; do echo \"number $n\"; done", typed=X(r"for\s+\w+\s+in\b.*\bdo\b")),
    S("for2", "try", "**Your turn:** loop over the words red green blue and print each one.", "for c in red green blue; do echo $c; done",
      typed=X(r"for\s+\w+\s+in\b.*red.*\bdo\b"), hint="Same shape: for c in ...; do echo $c; done"),
    S("seq", "show", "`seq 1 5` makes the numbers for you.", "for n in $(seq 1 5); do echo $n; done", typed=X(r"for\b.*\$\(seq\b")),
    S("read", "show", "`while read` goes through a file one line at a time.", "while read s; do echo \"checking $s\"; done < ~/gym-files/servers.txt",
      typed=X(r"while\s+read\b.*servers")),
    S("files", "try", "**Your turn:** loop over every .sh file in ~/gym and print its name.", "for f in ~/gym/*.sh; do echo $f; done",
      typed=X(r"for\s+\w+\s+in\s+\S*\*\.sh"), hint="for f in ~/gym/*.sh; do ...; done"),
  ]),
  T("lint", "Checking scripts", [
    S("sc", "show", "`shellcheck` reads a script and points out mistakes and risky habits.", "shellcheck ~/gym/check.sh", typed=X(r"shellcheck\b")),
    S("bad", "show", "Make a script with a classic mistake: a variable without quotes.", "printf '#!/bin/bash\\nfile=$1\\nrm $file\\n' > ~/gym/bad.sh", sh="test -f gym/bad.sh"),
    S("see", "show", "shellcheck warns about it (SC2086: a name with spaces would break it apart).", "shellcheck ~/gym/bad.sh", typed=X(r"shellcheck\b.*bad")),
    S("fix", "try", "**Your turn:** fix it: put double quotes around `$file` (and `$1`), until shellcheck is quiet.", "nano ~/gym/bad.sh\nshellcheck ~/gym/bad.sh",
      sh="shellcheck gym/bad.sh", hint="rm \"$file\" and file=\"$1\"."),
  ]),
]}

# ======================================================================= Git
G = "git -C gym/site"
GYMS["git"] = {"title": "Git gym", "setup": "", "clean": "rm -rf gym", "topics": [
  T("start", "Start a repo", [
    S("dir", "show", "Make a folder for a small website and go into it.", "mkdir -p ~/gym/site && cd ~/gym/site", sh="test -d gym/site"),
    S("init", "show", "`git init` turns the folder into a **repository**: Git starts keeping history here.", "git init", sh="test -d gym/site/.git"),
    S("status", "show", "`git status` is the command you'll run most: what's changed, what's saved.", "git status", typed=X(r"git\s+status\b")),
    S("file", "show", "Make a first page.", "echo '<h1>My site</h1>' > index.html", sh="test -f gym/site/index.html"),
    S("status2", "show", "Git sees a new file it isn't tracking yet (red).", "git status", typed=X(r"git\s+status\b")),
    S("add", "show", "`git add` picks what goes into the next save (it turns green).", "git add index.html",
      sh=G + " diff --cached --name-only | grep -q index.html || " + G + " log --oneline 2>/dev/null | grep -q ."),
    S("commit", "show", "`git commit` saves a snapshot with a message saying what you did.", "git commit -m \"First page\"", sh=G + " log --oneline | grep -q ."),
    S("log", "show", "`git log --oneline` lists your snapshots (*commits*), newest first.", "git log --oneline", typed=X(r"git\s+log\b")),
  ]),
  T("changes", "Changes", [
    S("edit", "show", "Change the page.", "echo '<p>About me</p>' >> index.html", sh="grep -q About gym/site/index.html"),
    S("diff", "show", "`git diff` shows exactly what changed since the last commit (+ added, - removed).", "git diff", typed=X(r"git\s+diff\b")),
    S("save", "try", "**Your turn:** add and commit this change with the message `Add about`.", "git add index.html\ngit commit -m \"Add about\"",
      sh="[ \"$(" + G + " rev-list --count HEAD)\" -ge 2 ] && " + G + " diff --quiet HEAD", hint="Same two commands as last time, new message."),
    S("log", "show", "Two commits now.", "git log --oneline", typed=X(r"git\s+log\b")),
    S("show", "show", "`git show` shows what one commit changed. HEAD means \"the latest\".", "git show HEAD", typed=X(r"git\s+show\b")),
  ]),
  T("branches", "Branches", [
    S("branch", "show", "A **branch** is a separate line of work. `*` marks the one you're on.", "git branch", typed=X(r"git\s+branch\b")),
    S("new", "show", "`git switch -c` makes a new branch and moves onto it.", "git switch -c dark", sh=G + " rev-parse --verify -q dark >/dev/null"),
    S("work", "show", "Make a change on this branch.", "echo 'body { background: #111; }' > style.css", sh="test -f gym/site/style.css"),
    S("commit", "try", "**Your turn:** add and commit style.css on this branch.", "git add style.css\ngit commit -m \"Dark style\"",
      sh=G + " cat-file -e dark:style.css", hint="git add, then git commit -m with a message."),
    S("main", "show", "Go back to main. style.css disappears: it only exists on the dark branch so far.", "git switch main",
      sh="[ \"$(" + G + " branch --show-current)\" = main ] || [ \"$(" + G + " branch --show-current)\" = master ]"),
    S("ls", "show", "Look: no style.css here.", "ls", typed=X(r"ls\b")),
    S("merge", "show", "`git merge` brings the other branch's work into this one.", "git merge dark", sh=G + " cat-file -e HEAD:style.css"),
    S("delete", "try", "**Your turn:** the dark branch is merged, so delete it with `git branch -d`.", "git branch -d dark",
      sh="! " + G + " rev-parse --verify -q dark >/dev/null", hint="git branch -d and the name."),
  ]),
  T("undo", "Undo", [
    S("oops", "show", "Make a mistake in the page.", "echo 'oops' >> index.html", sh="grep -q oops gym/site/index.html"),
    S("restore", "show", "`git restore` throws away changes you haven't committed.", "git restore index.html", sh="! grep -q oops gym/site/index.html"),
    S("oops2", "try", "**Your turn:** add a bad line, `git add` it, then take it back out of the next commit with `git restore --staged index.html` (and `git restore index.html` to drop it).",
      "echo 'bad' >> index.html\ngit add index.html\ngit restore --staged index.html\ngit restore index.html",
      typed=X(r"git\s+restore\s+--staged\b"), sh="! grep -q bad gym/site/index.html", hint="Three commands: add it, restore --staged, restore."),
    S("revert", "show", "Already committed? `git revert` makes a new commit that undoes an old one, so history stays honest.", "git revert --no-edit HEAD",
      sh=G + " log -1 --format=%s | grep -qi revert"),
    S("log", "show", "The undo is in the history too.", "git log --oneline", typed=X(r"git\s+log\b")),
  ]),
]}

# ======================================================================= Containers (Dockerfiles)
GYMS["containers"] = {"title": "Containers gym", "setup": "", "clean": r"""
ids="$(docker ps -aq --filter ancestor=gym-py)"; [ -n "$ids" ] && docker rm -f $ids >/dev/null
docker images -q 'gym-py' | xargs -r docker rmi -f >/dev/null 2>&1; rm -rf gym; true""", "topics": [
  T("first", "Your first Dockerfile", [
    S("dir", "show", "Make a folder for a small Python app and go into it.", "mkdir -p ~/gym/app && cd ~/gym/app", sh="test -d gym/app"),
    S("app", "show", "The app: one line of Python.", "echo 'print(\"hello from python\")' > app.py", sh="grep -q print gym/app/app.py"),
    S("file", "show", "A **Dockerfile** is the recipe. `FROM` is the starting image (Python already installed), `COPY` puts your file in, `CMD` is what runs. Make it with nano:",
      "nano Dockerfile", sh="grep -q '^FROM' gym/app/Dockerfile && grep -q '^COPY' gym/app/Dockerfile && grep -q '^CMD' gym/app/Dockerfile",
      file="FROM python:3.13-alpine\nCOPY app.py .\nCMD [\"python\", \"app.py\"]"),
    S("build", "show", "Build it into an image called gym-py, version 1. The `.` means \"this folder\".", "docker build -t gym-py:1 .", sh="docker image inspect gym-py:1 >/dev/null 2>&1"),
    S("run", "show", "Run it.", "docker run --rm gym-py:1", typed=X(r"docker\s+run\b.*gym-py:1")),
    S("v2", "try", "**Your turn:** change the message in app.py, build it as **gym-py:2**, and run it.", "nano app.py\ndocker build -t gym-py:2 .\ndocker run --rm gym-py:2",
      sh="docker image inspect gym-py:2 >/dev/null 2>&1 && [ \"$(docker run --rm gym-py:2)\" != \"$(docker run --rm gym-py:1)\" ]", hint="Edit the words in the quotes, then build with :2."),
  ]),
  T("layers", "Layers and the cache", [
    S("history", "show", "An image is a stack of **layers**, one per step in the Dockerfile. `history` lists them.", "docker history gym-py:1", typed=X(r"docker\s+(image\s+)?history\b")),
    S("cached", "show", "Build again with nothing changed: every step says CACHED, so it's instant.", "docker build -t gym-py:1 .", typed=X(r"docker\s+build\b")),
    S("change", "try", "**Your turn:** change app.py and build gym-py:1 again. Watch which steps are CACHED and which run again.", "nano app.py\ndocker build -t gym-py:1 .",
      typed=X(r"docker\s+build\b"), hint="Only steps from the changed file down run again. That's why the order of lines matters."),
    S("size", "show", "How big is it?", "docker images gym-py", typed=X(r"docker\s+(images|image\s+ls)\b.*gym-py")),
  ]),
  T("inside", "Look inside an image", [
    S("ls", "show", "Run a different command instead of the CMD: put it after the image name.", "docker run --rm gym-py:1 ls /", typed=X(r"docker\s+run\b.*gym-py:\d\s+ls")),
    S("who", "show", "Who does it run as? root, by default.", "docker run --rm gym-py:1 whoami", typed=X(r"docker\s+run\b.*gym-py:\d\s+whoami")),
    S("sh", "show", "Open a shell inside it. Look around, then `exit`.", "docker run --rm -it gym-py:1 sh", typed=X(r"docker\s+run\b.*-\w*(it|ti)\w*\b.*gym-py:\d\s+sh")),
  ]),
  T("better", "Better Dockerfiles", [
    S("workdir", "show", "`WORKDIR /app` sets the folder inside the image, so files don't land in /. Add it as the second line:",
      "nano Dockerfile", sh="grep -q '^WORKDIR' gym/app/Dockerfile", file="FROM python:3.13-alpine\nWORKDIR /app\nCOPY app.py .\nCMD [\"python\", \"app.py\"]"),
    S("user", "show", "Running as root is risky. Add `USER nobody` just above CMD, then build gym-py:3.", "nano Dockerfile\ndocker build -t gym-py:3 .",
      sh="docker run --rm gym-py:3 whoami 2>/dev/null | grep -q nobody", file="FROM python:3.13-alpine\nWORKDIR /app\nCOPY app.py .\nUSER nobody\nCMD [\"python\", \"app.py\"]"),
    S("check", "try", "**Your turn:** prove it: run whoami in gym-py:3.", "docker run --rm gym-py:3 whoami", typed=X(r"docker\s+run\b.*gym-py:3\s+whoami")),
    S("lint", "show", "`hadolint` checks a Dockerfile for common mistakes.", "hadolint Dockerfile", typed=X(r"hadolint\b")),
  ]),
  T("tags", "Tags and cleanup", [
    S("tag", "show", "A **tag** is just a name for an image. One image can have many.", "docker tag gym-py:3 gym-py:latest", sh="docker image inspect gym-py:latest >/dev/null 2>&1"),
    S("list", "show", "Same image ID, two names.", "docker images gym-py", typed=X(r"docker\s+(images|image\s+ls)\b.*gym-py")),
    S("rmi", "try", "**Your turn:** delete gym-py:2 with `docker rmi`.", "docker rmi gym-py:2", sh="! docker image inspect gym-py:2 >/dev/null 2>&1", hint="docker rmi and the name."),
  ]),
]}

# ======================================================================= Networking
GYMS["net"] = {"title": "Networking gym", "setup": "mkdir -p gym", "clean": "pkill -u \"$(id -u)\" -f 'http.server 8099' 2>/dev/null; rm -rf gym; true", "topics": [
  T("you", "Your address", [
    S("ip", "show", "An **IP address** is a computer's address on a network. `ip -4 addr` shows this one's (look after `inet`).", "ip -4 addr", typed=X(r"ip\s+(-4\s+)?a(ddr)?\b")),
    S("route", "show", "The **default route** is where traffic for everywhere else goes: the gateway (router).", "ip route", typed=X(r"ip\s+r(oute)?\b")),
    S("ping", "show", "`ping` checks if another computer answers. `-c 3` stops after 3 tries. 1.1.1.1 is Cloudflare.", "ping -c 3 1.1.1.1", typed=X(r"ping\b.*-c")),
    S("ping2", "try", "**Your turn:** ping 8.8.8.8 (Google) twice.", "ping -c 2 8.8.8.8", typed=X(r"ping\b.*8\.8\.8\.8"), hint="Change the number after -c and the address."),
  ]),
  T("dns", "DNS: names to addresses", [
    S("dig", "show", "**DNS** turns names into IP addresses, like your phone's contacts. `dig` asks a DNS server.", "dig example.com", typed=X(r"dig\b.*example")),
    S("short", "show", "`+short` gives just the answer.", "dig +short example.com", typed=X(r"dig\b.*\+short")),
    S("github", "try", "**Your turn:** find github.com's address.", "dig +short github.com", typed=X(r"dig\b.*github\.com"), hint="Same command, new name."),
    S("resolv", "show", "Which DNS server does this computer ask? It's in /etc/resolv.conf (`nameserver`).", "cat /etc/resolv.conf", typed=X(r"cat\b.*resolv")),
    S("mx", "show", "DNS holds more than addresses. MX records say where a domain's email goes.", "dig +short MX gmail.com", typed=X(r"dig\b.*\bMX\b")),
  ]),
  T("http", "Web requests", [
    S("head", "show", "`curl -I` asks a website for just its headers. The first line has the status: 200 means OK.", "curl -I https://example.com", typed=X(r"curl\b.*\s-\w*I")),
    S("page", "show", "Without -I you get the page itself (HTML).", "curl -s https://example.com | head", typed=X(r"curl\b.*example\.com.*\|\s*head")),
    S("save", "show", "`-o` saves it to a file.", "curl -s -o ~/gym/page.html https://example.com", sh="grep -qi '<html' gym/page.html"),
    S("404", "try", "**Your turn:** ask for a page that doesn't exist, https://example.com/nope, with -I, and look at the status.", "curl -I https://example.com/nope",
      typed=X(r"curl\b.*-\w*I.*example\.com/\S")),
    S("verbose", "show", "`-v` shows the whole conversation: `>` lines you sent, `<` lines that came back.", "curl -v https://example.com -o /dev/null", typed=X(r"curl\b.*\s-\w*v")),
  ]),
  T("ports", "Ports", [
    S("serve", "show", "A **port** is a numbered door on a computer; one program listens on each. Start a tiny web server on port 8099 in the background:",
      "python3 -m http.server 8099 --directory ~/gym &", sh="curl -fs localhost:8099 >/dev/null"),
    S("ss", "show", "`ss -tln` lists ports that something is listening on. Find 8099.", "ss -tln", typed=X(r"ss\b.*-\w*l")),
    S("curl", "show", "Talk to it. It lists the files in ~/gym.", "curl localhost:8099", typed=X(r"curl\b.*:8099")),
    S("nc", "show", "`nc -zv` just checks if a port is open, without sending anything.", "nc -zv localhost 8099", typed=X(r"nc\b.*-\w*z")),
    S("closed", "try", "**Your turn:** check port 8100 the same way. Nothing listens there, so it's refused.", "nc -zv localhost 8100", typed=X(r"nc\b.*-\w*z.*8100")),
    S("stop", "show", "Stop the server (`%1` is the first background job).", "kill %1", sh="! curl -fs -m 2 localhost:8099 >/dev/null"),
  ]),
  T("tls", "HTTPS certificates", [
    S("connect", "show", "HTTPS proves a site is who it says with a **certificate**. This connects and prints it (lots of text).", "openssl s_client -connect example.com:443 </dev/null",
      typed=X(r"openssl\s+s_client\b")),
    S("dates", "show", "Pipe it to `openssl x509` to read just the dates it's valid between.", "echo | openssl s_client -connect example.com:443 2>/dev/null | openssl x509 -noout -dates",
      typed=X(r"openssl\s+x509\b.*-dates")),
    S("who", "try", "**Your turn:** same, but `-subject -issuer` instead of `-dates`, for github.com.", "echo | openssl s_client -connect github.com:443 2>/dev/null | openssl x509 -noout -subject -issuer",
      typed=X(r"openssl\s+x509\b.*-issuer"), hint="Change the site in both places, and the last flags."),
  ]),
]}

# ======================================================================= Kubernetes
K = "kubectl"
GYMS["k8s"] = {"title": "Kubernetes gym", "setup": "", "clean": "kubectl delete deployment,service,pod -l gym=1 --wait=false >/dev/null 2>&1; "
               "kubectl delete deployment gym-web gym-api --wait=false >/dev/null 2>&1; kubectl delete service gym-web --wait=false >/dev/null 2>&1; "
               "kubectl delete pod gym-pod --wait=false >/dev/null 2>&1; rm -rf gym; true", "topics": [
  T("look", "Look around", [
    S("nodes", "show", "Kubernetes runs your apps on a group of computers called **nodes**. These are your mini PC and Pis.", "kubectl get nodes", typed=X(r"kubectl\s+get\s+(nodes|no)\b")),
    S("all", "show", "A **pod** is one running app (one or more containers). `-A` means every namespace: all your homelab apps.", "kubectl get pods -A", typed=X(r"kubectl\s+get\s+(pods|po)\b.*(-A|--all-namespaces)")),
    S("ns", "show", "**Namespaces** are folders for apps. You can change things only in `playground`.", "kubectl get namespaces", typed=X(r"kubectl\s+get\s+(namespaces?|ns)\b")),
    S("mine", "try", "**Your turn:** list the pods in just the `library` namespace (Book Scout lives there) with `-n library`.", "kubectl get pods -n library",
      typed=X(r"kubectl\s+get\s+(pods|po)\b.*-n\s+library"), hint="kubectl get pods, then -n and the namespace."),
  ]),
  T("pod", "Your first pod", [
    S("run", "show", "Start one nginx pod in the playground.", "kubectl run gym-pod --image=nginx", sh=K + " get pod gym-pod >/dev/null 2>&1"),
    S("get", "show", "Watch it go from ContainerCreating to Running (run it again until it does).", "kubectl get pods", typed=X(r"kubectl\s+get\s+(pods|po)\b")),
    S("describe", "show", "`describe` tells the whole story: which node, which image, and the Events at the bottom.", "kubectl describe pod gym-pod", typed=X(r"kubectl\s+describe\b.*gym-pod")),
    S("logs", "show", "Its logs, like docker logs.", "kubectl logs gym-pod", typed=X(r"kubectl\s+logs\b.*gym-pod")),
    S("exec", "try", "**Your turn:** run `nginx -v` inside it. In kubectl, the command goes after `--`.", "kubectl exec gym-pod -- nginx -v", typed=X(r"kubectl\s+exec\b.*gym-pod.*--\s*nginx")),
    S("delete", "show", "Delete it. A lone pod doesn't come back.", "kubectl delete pod gym-pod", sh="! " + K + " get pod gym-pod >/dev/null 2>&1"),
  ]),
  T("deploy", "Deployments", [
    S("create", "show", "A **deployment** keeps pods running for you: if one dies, it makes a new one.", "kubectl create deployment gym-web --image=nginx", sh=K + " get deployment gym-web >/dev/null 2>&1"),
    S("get", "show", "One deployment, one pod (its name starts with gym-web-).", "kubectl get deployments,pods", typed=X(r"kubectl\s+get\b.*deploy")),
    S("scale", "show", "Ask for 3 copies.", "kubectl scale deployment gym-web --replicas=3", sh="[ \"$(" + K + " get deployment gym-web -o jsonpath='{.spec.replicas}')\" = 3 ]"),
    S("kill", "show", "Delete its pods. Then run `kubectl get pods`: new ones appear on their own.", "kubectl delete pods -l app=gym-web --wait=false", typed=X(r"kubectl\s+delete\s+(pods?|po)\b.*app=gym-web")),
    S("down", "try", "**Your turn:** scale it back to 1 copy.", "kubectl scale deployment gym-web --replicas=1",
      sh="[ \"$(" + K + " get deployment gym-web -o jsonpath='{.spec.replicas}')\" = 1 ]", hint="Same as the scale step, with 1."),
  ]),
  T("svc", "Services", [
    S("expose", "show", "Pods come and go, and their addresses change. A **service** is one steady name in front of them.", "kubectl expose deployment gym-web --port=80", sh=K + " get service gym-web >/dev/null 2>&1"),
    S("get", "show", "It has a fixed cluster address.", "kubectl get services", typed=X(r"kubectl\s+get\s+(services?|svc)\b")),
    S("reach", "show", "Fetch it by name from a throwaway pod. (`--rm -it` deletes the pod when done.)", "kubectl run gym-curl --rm -it --image=busybox --restart=Never -- wget -qO- http://gym-web",
      typed=X(r"kubectl\s+run\b.*wget\b.*gym-web")),
    S("ep", "try", "**Your turn:** see which pod addresses the service sends traffic to, with `kubectl get endpoints gym-web`.", "kubectl get endpoints gym-web",
      typed=X(r"kubectl\s+get\s+(endpoints|ep)\b")),
  ]),
  T("yaml", "YAML files", [
    S("see", "show", "Everything in Kubernetes is described in YAML. This is gym-web's.", "kubectl get deployment gym-web -o yaml", typed=X(r"kubectl\s+get\b.*gym-web.*-o\s*yaml")),
    S("make", "show", "`--dry-run=client -o yaml` writes the YAML for something without making it. Save it to a file:",
      "mkdir -p ~/gym && kubectl create deployment gym-api --image=nginx --dry-run=client -o yaml > ~/gym/api.yaml", sh="grep -q 'kind: Deployment' gym/api.yaml"),
    S("apply", "show", "`apply -f` makes the cluster match the file.", "kubectl apply -f ~/gym/api.yaml", sh=K + " get deployment gym-api >/dev/null 2>&1"),
    S("edit", "try", "**Your turn:** change `replicas: 1` to `replicas: 2` in the file (nano) and apply it again.", "nano ~/gym/api.yaml\nkubectl apply -f ~/gym/api.yaml",
      sh="[ \"$(" + K + " get deployment gym-api -o jsonpath='{.spec.replicas}')\" = 2 ]", hint="Only that one number changes."),
    S("clean", "try", "**Your turn:** delete both deployments and the service: `kubectl delete deployment gym-web gym-api` and `kubectl delete service gym-web`.",
      "kubectl delete deployment gym-web gym-api\nkubectl delete service gym-web",
      sh="! " + K + " get deployment gym-web >/dev/null 2>&1 && ! " + K + " get deployment gym-api >/dev/null 2>&1 && ! " + K + " get service gym-web >/dev/null 2>&1"),
  ]),
]}

# ======================================================================= Security
GYMS["security"] = {"title": "Security gym", "setup": "mkdir -p gym", "clean": "rm -rf gym", "topics": [
  T("hash", "Hashes", [
    S("sha", "show", "A **hash** is a fingerprint of some data: the same input always gives the same hash.", "echo hello | sha256sum", typed=X(r"echo\b.*\|\s*sha256sum")),
    S("change", "try", "**Your turn:** hash `Hello` (capital H). One letter changes the whole fingerprint.", "echo Hello | sha256sum", typed=X(r"echo\s+Hello\b.*\|\s*sha256sum")),
    S("file", "show", "Files have fingerprints too. Save one:", "echo 'my file' > ~/gym/file.txt && sha256sum ~/gym/file.txt > ~/gym/file.sha256", sh="test -s gym/file.sha256"),
    S("check", "show", "`-c` checks the file still matches: OK.", "sha256sum -c ~/gym/file.sha256", typed=X(r"sha256sum\s+-c\b")),
    S("tamper", "try", "**Your turn:** change file.txt (add a line with >>) and check again. It says FAILED: that's how you spot a changed download.",
      "echo changed >> ~/gym/file.txt\nsha256sum -c ~/gym/file.sha256", sh="! sha256sum -c --status gym/file.sha256", typed=X(r"sha256sum\s+-c\b")),
  ]),
  T("b64", "Base64 is not secret", [
    S("enc", "show", "**Base64** rewrites data as plain letters so it can travel in text. It is NOT encryption.", "echo -n secret123 | base64", typed=X(r"base64\s*$")),
    S("dec", "show", "Anyone can turn it back. Kubernetes Secrets are stored like this, so treat them as readable.", "echo c2VjcmV0MTIz | base64 -d", typed=X(r"base64\s+(-d|--decode)")),
    S("yours", "try", "**Your turn:** decode `aGVsbG8gZnJvbSBiYXNlNjQ=`.", "echo aGVsbG8gZnJvbSBiYXNlNjQ= | base64 -d", typed=X(r"echo\s+aGVsbG8.*base64\s+(-d|--decode)")),
  ]),
  T("random", "Random passwords", [
    S("rand", "show", "Good passwords and keys come from real randomness. `openssl rand` makes some.", "openssl rand -base64 24", typed=X(r"openssl\s+rand\b.*-base64")),
    S("hex", "try", "**Your turn:** make 16 random bytes shown as hex (`-hex`).", "openssl rand -hex 16", typed=X(r"openssl\s+rand\b.*-hex")),
  ]),
  T("ssh", "SSH keys", [
    S("gen", "show", "An **SSH key** is a pair: a private key you keep, and a public key you hand out. `-N \"\"` means no passphrase (fine for practice).",
      "ssh-keygen -t ed25519 -f ~/gym/key -N \"\"", sh="test -f gym/key && test -f gym/key.pub"),
    S("pub", "show", "The public half is one line. This is what goes on servers (in ~/.ssh/authorized_keys).", "cat ~/gym/key.pub", typed=X(r"cat\b.*key\.pub")),
    S("perm", "show", "The private half must be readable only by you: `-rw-------`.", "ls -l ~/gym/key*", typed=X(r"ls\b.*-\w*l.*key")),
    S("fp", "try", "**Your turn:** show the key's fingerprint with `ssh-keygen -lf` and the .pub file.", "ssh-keygen -lf ~/gym/key.pub", typed=X(r"ssh-keygen\s+-lf\b")),
  ]),
  T("perms", "Keeping secrets safe", [
    S("env", "show", "Passwords often live in a `.env` file.", "echo 'PASSWORD=hunter2' > ~/gym/.env", sh="test -f gym/.env"),
    S("look", "show", "Right now others could read it (the r in the middle and at the end).", "ls -l ~/gym/.env", typed=X(r"ls\b.*-\w*l.*\.env")),
    S("lock", "show", "`chmod 600`: only you can read and write it.", "chmod 600 ~/gym/.env", sh="[ \"$(stat -c %a gym/.env)\" = 600 ]"),
    S("find", "show", "Secrets leak when they're written into code. `grep -rn` searches a whole folder, with line numbers.", "grep -rn PASSWORD ~/gym", typed=X(r"grep\s+-\w*r.*PASSWORD")),
    S("leak", "try", "**Your turn:** search ~/project for `AKIA` (how AWS keys start). There's a leaked one in there.", "grep -rn AKIA ~/project", typed=X(r"grep\b.*AKIA")),
  ]),
]}

# ======================================================================= Backups
RP = "RESTIC_PASSWORD=practice restic -r gym/repo"
GYMS["backups"] = {"title": "Backups gym", "setup": r"""
mkdir -p gym-files/notes
for n in 1 2 3; do [ -f gym-files/notes/day$n.txt ] || echo "notes from day $n" > gym-files/notes/day$n.txt; done
[ -f gym-files/app.db ] || sqlite3 gym-files/app.db "CREATE TABLE notes(id INTEGER PRIMARY KEY, body TEXT); INSERT INTO notes(body) VALUES ('first'),('second'),('third');"
""", "clean": "rm -rf gym gym-files", "topics": [
  T("restic", "Your first backup", [
    S("pw", "show", "**restic** makes backups. Every backup is locked with a password. Set it for this terminal (you'd use a real one, kept safe):",
      "export RESTIC_PASSWORD=practice", typed=X(r"export\s+RESTIC_PASSWORD=")),
    S("init", "show", "Make a **repository**: the place backups go.", "restic init -r ~/gym/repo", sh="test -f gym/repo/config"),
    S("backup", "show", "Back up the notes folder. That's one **snapshot**.", "restic -r ~/gym/repo backup ~/gym-files/notes", sh=RP + " snapshots --json 2>/dev/null | grep -q '\"id\"'"),
    S("list", "show", "List the snapshots.", "restic -r ~/gym/repo snapshots", typed=X(r"restic\b.*\bsnapshots\b")),
    S("again", "try", "**Your turn:** change a note (`echo more >> ~/gym-files/notes/day1.txt`) and back up again. Now there are 2 snapshots.",
      "echo more >> ~/gym-files/notes/day1.txt\nrestic -r ~/gym/repo backup ~/gym-files/notes",
      sh="[ \"$(" + RP + " snapshots --json 2>/dev/null | grep -o '\"short_id\"' | wc -l)\" -ge 2 ]", hint="Same backup command as before."),
  ]),
  T("restore", "Getting files back", [
    S("lose", "show", "Oh no: delete a file.", "rm ~/gym-files/notes/day2.txt", sh="! test -e gym-files/notes/day2.txt"),
    S("ls", "show", "`ls latest` lists what's in the newest snapshot. day2.txt is still in there.", "restic -r ~/gym/repo ls latest", typed=X(r"restic\b.*\bls\b")),
    S("restore", "show", "Restore the snapshot into a separate folder (never straight over your files).", "restic -r ~/gym/repo restore latest --target ~/gym/restored",
      sh="find gym/restored -name day2.txt 2>/dev/null | grep -q ."),
    S("find", "show", "It keeps the full path inside. Find the file:", "find ~/gym/restored -name day2.txt", typed=X(r"find\b.*restored")),
    S("back", "try", "**Your turn:** copy day2.txt back into ~/gym-files/notes/.", "cp $(find ~/gym/restored -name day2.txt) ~/gym-files/notes/",
      sh="test -f gym-files/notes/day2.txt", hint="cp, the path find printed, then ~/gym-files/notes/"),
  ]),
  T("db", "Backing up a database", [
    S("look", "show", "A small **SQLite** database. Look at its data:", "sqlite3 ~/gym-files/app.db \"select * from notes\"", typed=X(r"sqlite3\b.*select")),
    S("backup", "show", "Never just `cp` a database that's in use: you can copy it half-written. Use its own backup command:",
      "sqlite3 ~/gym-files/app.db \".backup $HOME/gym/app-backup.db\"", sh="sqlite3 gym/app-backup.db 'select count(*) from notes' 2>/dev/null | grep -q '[1-9]'"),
    S("test", "show", "A backup only counts once you've tried it. Read from the copy:", "sqlite3 ~/gym/app-backup.db \"select count(*) from notes\"", typed=X(r"sqlite3\b.*app-backup")),
    S("dump", "try", "**Your turn:** `.dump` writes the whole database as SQL text. Save it to ~/gym/app.sql.", "sqlite3 ~/gym-files/app.db .dump > ~/gym/app.sql",
      sh="grep -q 'CREATE TABLE' gym/app.sql", hint="sqlite3, the database, .dump, then > and the file."),
  ]),
  T("keep", "Keeping it tidy", [
    S("check", "show", "`check` makes sure the repository isn't damaged.", "restic -r ~/gym/repo check", typed=X(r"restic\b.*\bcheck\b")),
    S("forget", "show", "Old snapshots pile up. `forget --keep-last 1 --prune` keeps only the newest and frees the space.", "restic -r ~/gym/repo forget --keep-last 1 --prune",
      sh="[ \"$(" + RP + " snapshots --json 2>/dev/null | grep -o '\"short_id\"' | wc -l)\" = 1 ]"),
    S("list", "try", "**Your turn:** list the snapshots again: just one left.", "restic -r ~/gym/repo snapshots", typed=X(r"restic\b.*\bsnapshots\b")),
  ]),
]}

# ======================================================================= CI/CD
GYMS["ci"] = {"title": "CI/CD gym", "setup": "mkdir -p gym", "clean": "rm -rf gym", "topics": [
  T("yaml", "YAML", [
    S("cd", "show", "Go to your gym folder.", "cd ~/gym", typed=X(r"cd\s+(~/)?gym/?\s*$")),
    S("file", "show", "**YAML** is how most DevOps config is written: `name: value`, and indents (2 spaces) for things inside things. `-` starts a list item. Make this file:",
      "nano pet.yaml", sh="yq '.name' gym/pet.yaml 2>/dev/null | grep -qv null", file="name: Rex\nage: 3\ntoys:\n  - ball\n  - rope"),
    S("name", "show", "`yq` reads YAML. `.name` picks one value.", "yq '.name' pet.yaml", typed=X(r"yq\b.*\.name")),
    S("toy", "show", "`[0]` is the first item of a list (counting starts at 0).", "yq '.toys[0]' pet.yaml", typed=X(r"yq\b.*\.toys\[")),
    S("age", "try", "**Your turn:** print the age.", "yq '.age' pet.yaml", typed=X(r"yq\b.*\.age")),
  ]),
  T("json", "JSON", [
    S("file", "show", "**JSON** is the same idea with braces and quotes. APIs talk in it.", "echo '{\"name\":\"Rex\",\"age\":3}' > ~/gym/pet.json", sh="jq -e .name gym/pet.json >/dev/null 2>&1"),
    S("pretty", "show", "`jq .` prints it neatly.", "jq . ~/gym/pet.json", typed=X(r"jq\s+'?\.'?\s")),
    S("pick", "show", "Pick one value, like with yq.", "jq '.name' ~/gym/pet.json", typed=X(r"jq\b.*\.name")),
    S("age", "try", "**Your turn:** print the age from the JSON file.", "jq '.age' ~/gym/pet.json", typed=X(r"jq\b.*\.age")),
    S("convert", "show", "yq can turn YAML into JSON.", "yq -o json ~/gym/pet.yaml", typed=X(r"yq\b.*-o\s*json")),
  ]),
  T("workflow", "A GitHub Actions workflow", [
    S("file", "show", "A **workflow** tells GitHub what to run on every push. `runs-on` picks the computer, `steps` are the commands. Make it in ~/gym:",
      "nano hello.yml", sh="grep -q 'runs-on' gym/hello.yml",
      file="name: Hello\non: push\njobs:\n  say-hi:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo \"hello from CI\""),
    S("lint", "show", "`actionlint` checks a workflow for mistakes. No output means none.", "actionlint hello.yml", typed=X(r"actionlint\b"), sh="actionlint gym/hello.yml"),
    S("step", "try", "**Your turn:** add a second step, `- run: date`, under the first one (same indent), and lint it again.", "nano hello.yml\nactionlint hello.yml",
      sh="grep -q 'run: date' gym/hello.yml && actionlint gym/hello.yml", hint="Line it up exactly under the first - run:"),
  ]),
  T("fix", "Fixing a broken workflow", [
    S("make", "show", "Here's a workflow with a mistake in it.", "printf 'on: push\\njobs:\\n  test:\\n    steps:\\n      - run: echo hi\\n' > ~/gym/broken.yml", sh="test -f gym/broken.yml"),
    S("see", "show", "actionlint says what's wrong and on which line.", "actionlint ~/gym/broken.yml", typed=X(r"actionlint\b.*broken")),
    S("repair", "try", "**Your turn:** fix it: add `runs-on: ubuntu-latest` under `test:` (4 spaces in, like `steps:`). Lint until it's quiet.", "nano ~/gym/broken.yml\nactionlint ~/gym/broken.yml",
      sh="actionlint gym/broken.yml", hint="It goes on its own line between test: and steps:"),
  ]),
  T("tests", "Tests", [
    S("file", "show", "CI's main job is running **tests**: code that checks your code. Make this test in ~/gym:",
      "nano test_math.py", sh="grep -q unittest gym/test_math.py",
      file="import unittest\n\nclass TestMath(unittest.TestCase):\n    def test_add(self):\n        self.assertEqual(1 + 1, 2)"),
    S("run", "show", "Run it. `OK` means it passed.", "cd ~/gym && python3 -m unittest test_math.py", typed=X(r"python3?\s+-m\s+unittest\b")),
    S("fail", "try", "**Your turn:** change the 2 to 3 and run it again to see a FAIL. Then change it back so it passes.", "nano test_math.py\npython3 -m unittest test_math.py",
      typed=X(r"python3?\s+-m\s+unittest\b"), sh="cd gym && python3 -m unittest test_math.py >/dev/null 2>&1"),
  ]),
]}

# ======================================================================= Ansible & OpenTofu
GYMS["iac"] = {"title": "Ansible & OpenTofu gym", "setup": "", "clean": "rm -rf gym", "topics": [
  T("adhoc", "Ansible: one command", [
    S("inv", "show", "**Ansible** runs tasks on many computers. The **inventory** lists them. Ours has one: this lab itself.",
      "mkdir -p ~/gym && printf '[lab]\\nlocalhost ansible_connection=local ansible_python_interpreter=/usr/bin/python3\\n' > ~/gym/inventory.ini",
      sh="grep -q localhost gym/inventory.ini"),
    S("ping", "show", "`-m ping` checks Ansible can reach each computer. You want `pong`.", "ansible -i ~/gym/inventory.ini lab -m ping", typed=X(r"ansible\s.*-m\s+ping")),
    S("cmd", "show", "`-m command -a` runs a command on every computer in the group.", "ansible -i ~/gym/inventory.ini lab -m command -a uptime", typed=X(r"ansible\s.*-m\s+command\b")),
    S("df", "try", "**Your turn:** run `df -h` the same way (put it in quotes because of the space).", "ansible -i ~/gym/inventory.ini lab -m command -a \"df -h\"",
      typed=X(r"ansible\s.*-a\s+[\"']df")),
  ]),
  T("play", "Ansible: a playbook", [
    S("file", "show", "A **playbook** is a list of tasks in a file, so you can run them again any time. `{{ playbook_dir }}` means \"the folder this playbook is in\" (~/gym). Make it:",
      "nano ~/gym/play.yml", sh="grep -q 'hosts:' gym/play.yml",
      file="- name: My first playbook\n  hosts: lab\n  tasks:\n    - name: Make a folder\n      ansible.builtin.file:\n        path: \"{{ playbook_dir }}/made-by-ansible\"\n        state: directory"),
    S("run", "show", "Run it. The task says **changed**: it made the folder.", "ansible-playbook -i ~/gym/inventory.ini ~/gym/play.yml", sh="test -d gym/made-by-ansible"),
    S("again", "show", "Run it again. Now it says **ok**, not changed: the folder is already there, so it does nothing. That's called *idempotent*.",
      "ansible-playbook -i ~/gym/inventory.ini ~/gym/play.yml", typed=X(r"ansible-playbook\b")),
    S("copy", "try", "**Your turn:** add a second task that writes a file (copy it in under the first task, same indent) and run the playbook again.",
      "nano ~/gym/play.yml\nansible-playbook -i ~/gym/inventory.ini ~/gym/play.yml", sh="test -f gym/made-by-ansible/hello.txt",
      file="    - name: Write a file\n      ansible.builtin.copy:\n        dest: \"{{ playbook_dir }}/made-by-ansible/hello.txt\"\n        content: \"hello from ansible\\n\""),
  ]),
  T("tofu", "OpenTofu", [
    S("dir", "show", "**OpenTofu** (like Terraform) describes things you want to exist, then makes them. Make a folder for it:", "mkdir -p ~/gym/tf && cd ~/gym/tf", sh="test -d gym/tf"),
    S("file", "show", "This says \"there should be a file called hello.txt\". Make main.tf:", "nano main.tf", sh="grep -q local_file gym/tf/main.tf",
      file="resource \"local_file\" \"hello\" {\n  filename = \"${path.module}/hello.txt\"\n  content  = \"made by tofu\\n\"\n}"),
    S("init", "show", "`init` downloads what it needs (the *provider* for local files).", "tofu init", sh="test -d gym/tf/.terraform"),
    S("plan", "show", "`plan` shows what it WOULD do, without doing it: `+ create`.", "tofu plan", typed=X(r"tofu\s+plan\b")),
    S("apply", "show", "`apply` does it. `-auto-approve` skips typing yes.", "tofu apply -auto-approve", sh="grep -q tofu gym/tf/hello.txt"),
    S("change", "try", "**Your turn:** change the content in main.tf, then plan and apply again. Plan shows it will replace the file.", "nano main.tf\ntofu apply -auto-approve",
      sh="test -f gym/tf/hello.txt && ! grep -qx 'made by tofu' gym/tf/hello.txt", hint="Edit the words in content, then tofu apply -auto-approve."),
    S("destroy", "show", "`destroy` removes everything it made.", "tofu destroy -auto-approve", sh="! test -e gym/tf/hello.txt"),
  ]),
]}
