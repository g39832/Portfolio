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


import notes_app  # the app the Docker and CI/CD gyms share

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

# ======================================================================= Python
_CHK = X(r"python3?\s+(~/gym/)?check\.py")
_API_UP = "curl -fs -m 5 localhost:8195/health >/dev/null"
_ASK = """import json
import urllib.request

BASE = "http://localhost:8195"


def is_up(url):
    try:
        with urllib.request.urlopen(url, timeout=2):
            return True
    except OSError:
        return False


with open("services.json") as f:
    services = json.load(f)

for s in services:
    print(s["name"], "up" if is_up(BASE + s["path"]) else "DOWN")"""
_EXIT = _ASK.replace("import json\n", "import json\nimport sys\n").rsplit("for s in", 1)[0] + """bad = 0
for s in services:
    if is_up(BASE + s["path"]):
        print(s["name"], "up")
    else:
        print(s["name"], "DOWN")
        bad += 1
sys.exit(1 if bad else 0)"""
_TOOL = """import argparse
import json
import sys
import urllib.request


def is_up(url):
    try:
        with urllib.request.urlopen(url, timeout=2):
            return True
    except OSError:
        return False


def main():
    parser = argparse.ArgumentParser(description="Check that every service answers.")
    parser.add_argument("file", nargs="?", default="services.json", help="the list of services")
    parser.add_argument("--base", default="http://localhost:8195", help="where they run")
    args = parser.parse_args()

    with open(args.file) as f:
        services = json.load(f)
    bad = 0
    for s in services:
        if is_up(args.base + s["path"]):
            print(s["name"], "up")
        else:
            print(s["name"], "DOWN")
            bad += 1
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())"""

GYMS["python"] = {"title": "Python gym", "tagline": "Build one real tool, a service checker, from its first line to a tested command.",
  "setup": "", "clean": "fuser -k 8195/tcp >/dev/null 2>&1; rm -rf gym; true", "topics": [
  T("start", "First lines", [
    S("version", "show", "Python is already on this machine. Ask for its version.", "python3 --version", typed=X(r"python3?\s+(--version|-V)")),
    S("sum", "show", "`-c` runs code right from the command line. `print` shows a result.", "python3 -c 'print(2 + 3)'", typed=X(r"python3?\s+-c\b.*print")),
    S("day", "try", "**Your turn:** let Python work out how many seconds are in a day: 60 times 60 times 24. Times is `*`.", "python3 -c 'print(60 * 60 * 24)'",
      typed=X(r"python3?\s+-c\b.*print.*\*"), hint="The same command, with the sum inside the brackets."),
    S("dir", "show", "Make a folder for your tool and go into it.", "mkdir -p ~/gym && cd ~/gym", sh="test -d gym"),
    S("file", "show", "Code lives in a file. Open one, paste the lines below, save with **Ctrl+O**, **Enter**, and leave with **Ctrl+X**. The `f` before the quotes fills in what's between the braces.",
      "nano check.py", sh="python3 gym/check.py | grep -q 'is on port'", file="name = \"web\"\nport = 8195\nprint(f\"{name} is on port {port}\")"),
    S("run", "show", "Run it.", "python3 check.py", typed=_CHK),
    S("change", "try", "**Your turn:** change the name to `api` and run it again.", "nano check.py\npython3 check.py",
      sh="python3 gym/check.py | grep -qx 'api is on port 8195'", hint="Only the text between the quotes on line 1 changes."),
  ]),
  T("list", "A list of services", [
    S("loop", "show", "One service isn't much. A **list** `[ ]` holds many, and each one is a **dictionary** `{ }`: values with labels. The indented line runs once for each. Replace everything in check.py (in nano, **Ctrl+K** cuts a line).",
      "nano check.py", sh="python3 gym/check.py | grep -qx 'web /health'",
      file="services = [\n    {\"name\": \"web\", \"path\": \"/health\"},\n    {\"name\": \"list\", \"path\": \"/services\"},\n]\n\nfor s in services:\n    print(s[\"name\"], s[\"path\"])"),
    S("run", "show", "Two services, two lines.", "python3 check.py", typed=_CHK),
    S("add", "try", "**Your turn:** add a third one to the list: name `broken`, path `/nope`.", "nano check.py\npython3 check.py",
      sh="python3 gym/check.py | grep -qx 'broken /nope'", hint="Copy a line inside the list and change both values. Keep the comma at the end."),
    S("count", "try", "**Your turn:** add a last line that prints how many there are, like `3 services`. `len(services)` counts them.", "echo 'print(len(services), \"services\")' >> check.py\npython3 check.py",
      sh="python3 gym/check.py | tail -1 | grep -qx '[0-9]* services'", hint="print(len(services), \"services\"), not indented, so it runs once after the loop."),
  ]),
  T("json", "Data in its own file", [
    S("file", "show", "Settings don't belong in code. Put the list in a JSON file. JSON is strict: double quotes only, and no comma after the last item.",
      "nano services.json", sh="python3 -m json.tool gym/services.json >/dev/null && grep -q nope gym/services.json",
      file="[\n  {\"name\": \"web\", \"path\": \"/health\"},\n  {\"name\": \"list\", \"path\": \"/services\"},\n  {\"name\": \"broken\", \"path\": \"/nope\"}\n]"),
    S("valid", "show", "Python can check a JSON file for you. If there's a mistake, it names the line.", "python3 -m json.tool services.json", typed=X(r"python3?\s+-m\s+json\.tool\b")),
    S("load", "show", "Now let check.py read it. `json.load` turns the file into the same list you had before.", "nano check.py",
      sh="grep -q 'json.load' gym/check.py && cd gym && python3 check.py | grep -qx 'web /health'",
      file="import json\n\nwith open(\"services.json\") as f:\n    services = json.load(f)\n\nfor s in services:\n    print(s[\"name\"], s[\"path\"])"),
    S("fourth", "try", "**Your turn:** add a fourth service to services.json, name `slow`, path `/slow`, and run check.py. You don't touch the code.", "nano services.json\npython3 check.py",
      sh="cd gym && python3 check.py | grep -q '^slow '", hint="The line before it now needs a comma at the end."),
  ]),
  T("http", "Is it really up?", [
    S("api", "show", "This lab has a small practice API. `&` keeps it running in the background. Press **Enter** if your prompt doesn't come back.", "python3 ~/api/fakeapi.py &", sh=_API_UP),
    S("curl", "show", "Ask it something by hand first.", "curl -s localhost:8195/services", typed=X(r"curl\b.*8195/")),
    S("ask", "show", "Now Python asks. `is_up` is a **function**: steps with a name. It tries the address, waits 2 seconds at most, and answers True or False.", "nano check.py",
      sh="cd gym && out=\"$(python3 check.py)\" && echo \"$out\" | grep -qx 'web up' && echo \"$out\" | grep -qx 'broken DOWN'", file=_ASK),
    S("run", "show", "`/nope` doesn't exist and `/slow` takes too long, so those two are DOWN.", "python3 check.py", typed=_CHK),
    S("stop", "try", "**Your turn:** cause an outage. Stop the API with `fuser -k 8195/tcp`, then run your check.", "fuser -k 8195/tcp\npython3 check.py", typed=_CHK, sh="! " + _API_UP,
      hint="Two commands. Everything should be DOWN, and your script should not crash."),
    S("back", "try", "**Your turn:** start the API again, in the background.", "python3 ~/api/fakeapi.py &", sh=_API_UP, hint="Same as the first step here. Don't forget the &."),
  ]),
  T("tool", "Make it a real tool", [
    S("lie", "show", "Two services are down. What does your script tell the program that started it?", "python3 check.py; echo \"exit code: $?\"", typed=X(r"python3?\s+(~/gym/)?check\.py\s*;\s*echo\b.*\$\?")),
    S("exit", "show", "0 means \"all fine\", so cron and CI would never notice. Count the bad ones, and exit with 1 if there are any.", "nano check.py",
      sh="cd gym && grep -q sys.exit check.py && { python3 check.py >/dev/null 2>&1; [ $? -eq 1 ]; }", file=_EXIT),
    S("truth", "try", "**Your turn:** run it and show the exit code again. It should be 1 now.", "python3 check.py; echo \"exit code: $?\"",
      typed=X(r"python3?\s+(~/gym/)?check\.py\s*;\s*echo\b.*\$\?"), hint="The same line as two steps ago."),
    S("args", "show", "`argparse` adds options and a `--help`. The last two lines mean \"only when this file is started, not when it's imported\", which the tests will need.", "nano check.py",
      sh="cd gym && python3 check.py --help | grep -q -- --base && grep -q __main__ check.py", file=_TOOL),
    S("help", "show", "You didn't write this text. argparse made it.", "python3 check.py --help", typed=X(r"python3?\s+(~/gym/)?check\.py\s+(--help|-h)\b")),
    S("base", "try", "**Your turn:** use your option: check the same services on `http://localhost:9`, where nothing runs.", "python3 check.py --base http://localhost:9",
      typed=X(r"python3?\s+(~/gym/)?check\.py\b.*--base[ =]\S"), hint="python3 check.py --base and the address."),
  ]),
  T("tests", "Test it", [
    S("write", "show", "A **test** calls your code and checks the answer. Nothing listens on port 1, so that has to be False.", "nano test_check.py",
      sh="grep -q '^def test_' gym/test_check.py", file="from check import is_up\n\n\ndef test_closed_port_is_down():\n    assert is_up(\"http://localhost:1/\") is False"),
    S("run", "show", "`pytest` finds files and functions whose names start with `test_`.", "pytest -q", typed=X(r"pytest\b"), sh="cd gym && pytest -q -p no:cacheprovider"),
    S("second", "try", "**Your turn:** add a second test: `http://localhost:8195/health` should be True. Run pytest again.",
      "printf '\\n\\ndef test_health_is_up():\\n    assert is_up(\"http://localhost:8195/health\") is True\\n' >> test_check.py\npytest -q",
      sh="[ \"$(grep -c '^def test_' gym/test_check.py)\" -ge 2 ] && grep -q True gym/test_check.py && cd gym && pytest -q -p no:cacheprovider", hint="Copy the first test. Change its name, the address, and False to True."),
    S("lint", "show", "`ruff` reads your code without running it and points out mistakes.", "ruff check .", typed=X(r"ruff\s+check\b")),
    S("slip", "show", "Make a slip on purpose: import something you never use. Then lint again.", "sed -i '1i import os' check.py; ruff check .", typed=X(r"ruff\s+check\b"), sh="! ruff check -q --no-cache gym/check.py"),
    S("fix", "try", "**Your turn:** let ruff fix it: add `--fix`.", "ruff check --fix .", sh="ruff check -q --no-cache gym/check.py", hint="ruff check --fix ."),
  ]),
  T("venv", "Packages in a box", [
    S("make", "show", "Other people's code goes in a **virtual environment**, a folder with its own Python, so it never touches the system's. This takes a few seconds.", "python3 -m venv .venv", sh="test -x gym/.venv/bin/pip"),
    S("install", "show", "Install a package that prints neat tables, using the pip in the box.", ".venv/bin/pip install tabulate", sh="gym/.venv/bin/python -c 'import tabulate'"),
    S("use", "show", "Try it with the Python in the box.", ".venv/bin/python -c 'from tabulate import tabulate; print(tabulate([[\"web\", \"up\"], [\"broken\", \"DOWN\"]]))'", typed=r"\.venv/bin/python3?\s+-c\b.*tabulate"),
    S("freeze", "try", "**Your turn:** write the exact versions into `requirements.txt`. The command that lists them is `.venv/bin/pip freeze`.", ".venv/bin/pip freeze > requirements.txt\ncat requirements.txt",
      sh="grep -q '^tabulate==' gym/requirements.txt", hint="Send its output to a file with >."),
    S("stop", "show", "Last one: stop the practice API. Your checker is done, and it's the same kind of tool that watches real services.", "fuser -k 8195/tcp", sh="! " + _API_UP),
  ]),
]}

# ======================================================================= SQL
_SQ = r"sqlite3\b.*checks\.db\b.*"


def _Q(sql, want):
    """A check: this query on the gym's database prints exactly this."""
    return f"test \"$(sqlite3 gym/checks.db \"{sql}\" 2>&1)\" = '{want}'"


GYMS["sql"] = {"title": "SQL gym", "tagline": "Build an uptime database from nothing, fill it, question it, make it fast, then move it to Postgres.",
  "setup": "", "clean": "docker rm -f gym-pg >/dev/null 2>&1; rm -rf gym; true", "topics": [
  T("start", "Your first table", [
    S("sum", "show", "A database answers questions. Start with an easy one. `:memory:` is a database that's gone when the command ends.", "sqlite3 :memory: \"SELECT 2 + 3\"", typed=X(r"sqlite3\s+:memory:.*(?i:select)")),
    S("dir", "show", "Make a folder for your own database and go into it.", "mkdir -p ~/gym && cd ~/gym", sh="test -d gym"),
    S("file", "show", "Tables are described in SQL. This makes one table for services and one for checks: was it up, and how long did it take? Paste it, save with **Ctrl+O**, **Enter**, and leave with **Ctrl+X**.",
      "nano tables.sql", sh="grep -qi 'create table checks' gym/tables.sql && grep -qi 'create table services' gym/tables.sql",
      file="CREATE TABLE services (\n  id   INTEGER PRIMARY KEY,\n  name TEXT NOT NULL UNIQUE,\n  url  TEXT NOT NULL\n);\n\nCREATE TABLE checks (\n  id         INTEGER PRIMARY KEY,\n  service_id INTEGER NOT NULL REFERENCES services(id),\n  up         INTEGER NOT NULL CHECK (up IN (0, 1)),\n  ms         INTEGER NOT NULL,\n  at         TEXT NOT NULL\n);"),
    S("load", "show", "Run the file. `<` feeds it to sqlite3, which creates checks.db.", "sqlite3 checks.db < tables.sql", sh=_Q("SELECT count(*) FROM sqlite_master WHERE type='table'", "2")),
    S("tables", "show", "Which tables are there now?", "sqlite3 checks.db \".tables\"", typed=X(r"sqlite3\s+checks\.db\s+['\"]?\.tables")),
    S("schema", "try", "**Your turn:** show how the table `checks` was made. The command is `.schema` and the table's name.", "sqlite3 checks.db \".schema checks\"", typed=X(r"sqlite3\s+checks\.db\s+['\"]\.schema\s+checks"), hint="Like .tables, but with .schema checks between the quotes."),
  ]),
  T("rows", "Putting data in", [
    S("one", "show", "Add one service. The `id` fills itself in.", "sqlite3 checks.db \"INSERT INTO services (name, url) VALUES ('web', 'http://web/')\"", sh=_Q("SELECT count(*) FROM services WHERE id=1 AND name='web'", "1")),
    S("two", "try", "**Your turn:** add a second one: name `blog`, url `http://blog/`.", "sqlite3 checks.db \"INSERT INTO services (name, url) VALUES ('blog', 'http://blog/')\"", sh=_Q("SELECT count(*) FROM services WHERE id=2 AND name='blog'", "1"), hint="Press the up arrow and change the two values."),
    S("twice", "try", "**Your turn:** run that same command again. The table should refuse, because of `UNIQUE`.", "sqlite3 checks.db \"INSERT INTO services (name, url) VALUES ('blog', 'http://blog/')\"", typed=X(_SQ + r"(?i:insert).*blog"), sh=_Q("SELECT count(*) FROM services WHERE name='blog'", "1"), hint="Up arrow, Enter."),
    S("fill", "show", "Now two more services, and 3,000 made-up checks. The odd-looking `WITH RECURSIVE` part counts from 1 to 3000.",
      "nano data.sql", sh="grep -qi recursive gym/data.sql",
      file="INSERT INTO services (name, url) VALUES ('ledger', 'http://ledger/'), ('old-wiki', 'http://wiki/');\n\nWITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n WHERE i < 3000)\nINSERT INTO checks (service_id, up, ms, at)\nSELECT 1 + i % 3, i % 90 <> 2, 20 + (i * 37) % 300, datetime('2026-10-01', '+' || i || ' minutes')\nFROM n;"),
    S("run", "show", "Load it.", "sqlite3 checks.db < data.sql", sh=_Q("SELECT count(*) FROM checks", "3000")),
  ]),
  T("ask", "Asking questions", [
    S("all", "show", "Everything in services. `-box` draws a neat table.", "sqlite3 -box checks.db \"SELECT * FROM services\"", typed=X(_SQ + r"(?i:select).*(?i:from)\s+services")),
    S("limit", "show", "3,000 rows is too many to read. Take the five slowest.", "sqlite3 -box checks.db \"SELECT * FROM checks ORDER BY ms DESC LIMIT 5\"", typed=X(_SQ + r"(?i:order\s+by\s+ms\s+desc\s+limit)")),
    S("down", "try", "**Your turn:** show only the checks where `up` is 0, ten at most.", "sqlite3 -box checks.db \"SELECT * FROM checks WHERE up = 0 LIMIT 10\"", typed=X(_SQ + r"(?i:where)\s+up\s*=\s*0"), hint="WHERE up = 0 goes after FROM checks, and LIMIT 10 at the end."),
    S("count", "try", "**Your turn:** how many checks failed in total? Use `COUNT(*)`.", "sqlite3 checks.db \"SELECT COUNT(*) FROM checks WHERE up = 0\"", typed=X(_SQ + r"(?i:count\(\*\).*where)\s+up\s*=\s*0"), hint="SELECT COUNT(*) FROM checks WHERE ..."),
    S("group", "show", "One line per service: how many checks, and the slowest.", "sqlite3 -box checks.db \"SELECT service_id, COUNT(*), MAX(ms) FROM checks GROUP BY service_id\"", typed=X(_SQ + r"(?i:group\s+by)\s+service_id")),
    S("uptime", "try", "**Your turn:** uptime in percent for each service. That's `100.0 * AVG(up)`, because `up` is 1 or 0.", "sqlite3 -box checks.db \"SELECT service_id, 100.0 * AVG(up) AS uptime FROM checks GROUP BY service_id\"", typed=X(_SQ + r"(?i:avg\(\s*up\s*\).*group\s+by)"), hint="The last command, with 100.0 * AVG(up) AS uptime where COUNT and MAX were."),
  ]),
  T("join", "Two tables at once", [
    S("join", "show", "Numbers don't say much. Join the services to get names.", "sqlite3 -box checks.db \"SELECT s.name, 100.0 * AVG(c.up) AS uptime FROM services s JOIN checks c ON c.service_id = s.id GROUP BY s.id\"", typed=X(_SQ + r"(?i:join\s+checks).*\b(?i:on)\b")),
    S("left", "try", "**Your turn:** `old-wiki` is missing, because it was never checked. Run it again with `LEFT JOIN`.", "sqlite3 -box checks.db \"SELECT s.name, 100.0 * AVG(c.up) AS uptime FROM services s LEFT JOIN checks c ON c.service_id = s.id GROUP BY s.id\"", typed=X(_SQ + r"(?i:left\s+join\s+checks)"), hint="Up arrow, and add the word LEFT before JOIN."),
    S("never", "try", "**Your turn:** show only the services that were never checked.", "sqlite3 checks.db \"SELECT s.name FROM services s LEFT JOIN checks c ON c.service_id = s.id WHERE c.id IS NULL\"", typed=X(_SQ + r"(?i:left\s+join\s+checks.*is\s+null)"), hint="SELECT s.name, the same LEFT JOIN, then WHERE c.id IS NULL. No GROUP BY needed."),
  ]),
  T("change", "Changing, with a safety net", [
    S("update", "show", "The blog moved. Change its address.", "sqlite3 checks.db \"UPDATE services SET url = 'https://blog/' WHERE name = 'blog'\"", sh=_Q("SELECT url FROM services WHERE name='blog'", "https://blog/")),
    S("rollback", "show", "Delete everything, look, and take it back. You see 0, then 3000.", "sqlite3 checks.db \"BEGIN; DELETE FROM checks; SELECT COUNT(*) FROM checks; ROLLBACK; SELECT COUNT(*) FROM checks\"", typed=X(_SQ + r"(?i:begin.*rollback)"), sh=_Q("SELECT count(*) FROM checks WHERE service_id < 4", "3000")),
    S("wiki", "try", "**Your turn:** nobody uses `old-wiki`. Delete that one service, and nothing else.", "sqlite3 checks.db \"DELETE FROM services WHERE name = 'old-wiki'\"", sh=_Q("SELECT group_concat(name) FROM (SELECT name FROM services ORDER BY id)", "web,blog,ledger"), hint="DELETE FROM services WHERE name = ..."),
    S("column", "try", "**Your turn:** add a column `owner` of type `TEXT` to services, with `ALTER TABLE services ADD COLUMN`.", "sqlite3 checks.db \"ALTER TABLE services ADD COLUMN owner TEXT\"", sh=_Q("SELECT count(*) FROM pragma_table_info('services') WHERE name='owner'", "1"), hint="ALTER TABLE services ADD COLUMN owner TEXT"),
  ]),
  T("speed", "Making it fast", [
    S("plan", "show", "How would the database find one service's checks? `SCAN` means it reads all of them.", "sqlite3 checks.db \"EXPLAIN QUERY PLAN SELECT * FROM checks WHERE service_id = 2\"", typed=X(_SQ + r"(?i:explain\s+query\s+plan)")),
    S("index", "show", "Give it a sorted list to look in: an index.", "sqlite3 checks.db \"CREATE INDEX checks_service_at ON checks (service_id, at)\"", sh="sqlite3 gym/checks.db \"EXPLAIN QUERY PLAN SELECT * FROM checks WHERE service_id = 2 AND at > 'x'\" | grep -q 'USING INDEX'"),
    S("again", "try", "**Your turn:** ask for the plan again. Now it should say `SEARCH ... USING INDEX`.", "sqlite3 checks.db \"EXPLAIN QUERY PLAN SELECT * FROM checks WHERE service_id = 2\"", typed=X(_SQ + r"(?i:explain\s+query\s+plan)"), sh="sqlite3 gym/checks.db \"EXPLAIN QUERY PLAN SELECT * FROM checks WHERE service_id = 2\" | grep -q 'USING INDEX'", hint="Press the up arrow twice."),
  ]),
  T("python", "From Python", [
    S("file", "show", "A small report script. The `?` is filled in by the database, so strange input can't change the question.", "nano uptime.py",
      sh="cd gym && python3 uptime.py web | grep -q 'web: .*%'",
      file="import sqlite3\nimport sys\n\nname = sys.argv[1]\ncon = sqlite3.connect(\"checks.db\")\nrow = con.execute(\n    \"SELECT 100.0 * AVG(c.up) FROM checks c JOIN services s ON s.id = c.service_id WHERE s.name = ?\",\n    (name,),\n).fetchone()\nif row[0] is None:\n    sys.exit(f\"no checks for {name}\")\nprint(f\"{name}: {row[0]:.2f}%\")"),
    S("run", "show", "Ask it about one service.", "python3 uptime.py ledger", typed=X(r"python3?\s+uptime\.py\s+\w+")),
    S("attack", "try", "**Your turn:** try to break in. Give it the name `x' OR '1'='1` (put double quotes around it).", "python3 uptime.py \"x' OR '1'='1\"", typed=X(r"python3?\s+uptime\.py\s+.*(?i:or).*="), hint="python3 uptime.py \"x' OR '1'='1\" and it should say there are no checks."),
  ]),
  T("postgres", "The same thing on a server", [
    S("start", "show", "Start Postgres in a container.", "docker run -d --name gym-pg -e POSTGRES_PASSWORD=practice -e POSTGRES_DB=checks postgres:17-alpine", sh="docker inspect -f '{{.State.Running}}' gym-pg 2>/dev/null | grep -q true"),
    S("ready", "show", "It needs a few seconds the first time. Repeat this until it says `accepting connections`.", "docker exec gym-pg pg_isready -h 127.0.0.1", typed=X(r"docker\s+exec\s+gym-pg\s+pg_isready"), sh="docker exec gym-pg pg_isready -q -h 127.0.0.1"),
    S("tables", "show", "Your tables.sql works here too: SQL is mostly the same everywhere. `-i` lets the file into the container.", "docker exec -i gym-pg psql -U postgres -d checks < tables.sql", sh="docker exec gym-pg psql -U postgres -d checks -tAc \"SELECT count(*) FROM information_schema.tables WHERE table_schema='public'\" | grep -qx 2"),
    S("dt", "show", "Look around with psql's own commands. `\\dt` lists tables.", "docker exec gym-pg psql -U postgres -d checks -c '\\dt'", typed=X(r"docker\s+exec\b.*gym-pg\s+psql\b.*\\dt")),
    S("insert", "try", "**Your turn:** add a service with id `1`, name `web` and url `http://web/` to the Postgres table. (`id INTEGER PRIMARY KEY` doesn't number itself in Postgres.)", "docker exec gym-pg psql -U postgres -d checks -c \"INSERT INTO services VALUES (1, 'web', 'http://web/')\"",
      sh="docker exec gym-pg psql -U postgres -d checks -tAc \"SELECT name FROM services WHERE id=1\" | grep -qx web", hint="docker exec gym-pg psql -U postgres -d checks -c \"INSERT INTO services VALUES (...)\""),
    S("dump", "show", "Make a backup of the whole database.", "docker exec gym-pg pg_dump -U postgres checks > backup.sql", sh="grep -q 'PostgreSQL database dump' gym/backup.sql"),
    S("restore", "try", "**Your turn:** make a new database `restored` with `createdb`, and load backup.sql into it.", "docker exec gym-pg createdb -U postgres restored\ndocker exec -i gym-pg psql -q -U postgres -d restored < backup.sql",
      sh="docker exec gym-pg psql -U postgres -d restored -tAc \"SELECT name FROM services WHERE id=1\" | grep -qx web", hint="First docker exec gym-pg createdb -U postgres restored, then the command that loaded tables.sql, with the other database and file."),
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
    S("bad", "try", "**Your turn:** add another bad line to the page.", "echo 'bad' >> index.html", sh="grep -q bad gym/site/index.html", hint="Like a moment ago: echo, two arrows, the file."),
    S("staged", "show", "This time you also picked it with `git add`. So it's ready for the next commit, and you don't want that.", "git add index.html",
      typed=X(r"git\s+add\b")),
    S("unstage", "show", "`--staged` takes it back out of the next commit. The line is still in your file.", "git restore --staged index.html",
      typed=X(r"git\s+restore\s+--staged\b")),
    S("oops2", "try", "**Your turn:** now drop the bad line from the file too.", "git restore index.html",
      sh="! grep -q bad gym/site/index.html", hint="The same command as before, without --staged."),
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
    S("edit2", "try", "**Your turn:** open app.py and change the message. Save with **Ctrl+O** and **Enter**, leave with **Ctrl+X**.", "nano app.py",
      typed=X(r"(nano|vim?)\b.*app\.py"), hint="Only change the words in the quotes."),
    S("build2", "try", "**Your turn:** build it again, and call this one **gym-py:2**.", "docker build -t gym-py:2 .",
      sh="docker image inspect gym-py:2 >/dev/null 2>&1", hint="The same build command as before, with :2. Don't forget the dot."),
    S("v2", "try", "**Your turn:** run the new one. You should see your new message.", "docker run --rm gym-py:2",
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
# ======================================================================= CI/CD
# The CI/CD gym builds a real pipeline for "notes", the same app the Docker gym ships
# (notes_app.py): tests, linters, a pipeline script, a git remote that runs it on every push and
# refuses red pushes, a GitHub Actions workflow, then build-once-promote through a registry.
CI_DOCKERFILE = """FROM python:3.13-slim AS build
RUN python -m venv /venv
COPY requirements.txt .
RUN /venv/bin/pip install --no-cache-dir -r requirements.txt

FROM build AS test
WORKDIR /app
COPY . .
RUN /venv/bin/python -m unittest -v

FROM python:3.13-slim
WORKDIR /app
COPY --from=build /venv /venv
COPY . .
USER 1000
EXPOSE 8000
CMD ["/venv/bin/python", "app.py"]
"""
CI_DEPLOY = """#!/bin/bash
# Runs one build of notes. Usage: bash ci/deploy.sh <tag>
TAG=$1
echo "deploying ci-notes:$TAG"
docker run -d --name cigym-notes -p 8120:8000 ci-notes:$TAG
"""
CI_PIPELINE = """#!/bin/bash
# The notes pipeline: lint, test, build. -e stops it at the first failure.
set -euo pipefail
SHA=${SHA:-$(git rev-parse --short HEAD)}
echo "== 1/3 lint"
hadolint Dockerfile
shellcheck ci/*.sh
echo "== 2/3 test"
python3 -m unittest -q
echo "== 3/3 build"
docker build -q -t "ci-notes:$SHA" .
echo "== green: ci-notes:$SHA\""""
CI_HOOK = """#!/bin/bash
# pre-receive: runs before the remote accepts a push. Here it runs the pipeline on the pushed
# commit, and a red pipeline rejects the push (like a required check on GitHub).
while read -r old new ref; do
  [ "$ref" = refs/heads/main ] || continue
  dir=$(mktemp -d)
  git archive "$new" | tar -x -C "$dir"
  echo "---- CI: running the pipeline for ${new:0:7}"
  if (cd "$dir" && SHA=${new:0:7} bash ci/pipeline.sh); then
    echo "---- CI: GREEN, push accepted"; rm -rf "$dir"
  else
    echo "---- CI: RED, push rejected"; rm -rf "$dir"; exit 1
  fi
done
"""
CI_WORKFLOW = """name: ci
on:
  push:
    branches: [main]
  pull_request:
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.13"
      - run: pip install -r requirements.txt
      - run: python -m unittest -v
      - run: docker run --rm -i hadolint/hadolint < Dockerfile
  image:
    needs: test
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    permissions:
      contents: read
      packages: write
    steps:
      - uses: actions/checkout@v4
      - uses: docker/login-action@v3
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}
      - run: |
          docker build -t "ghcr.io/${{ github.repository }}:${{ github.sha }}" .
          docker push "ghcr.io/${{ github.repository }}:${{ github.sha }}\""""
CI_BROKEN = """name: deploy
on: push
jobs:
  deploy:
    needs: tests
    steps:
      - run: echo deploying
"""
_CI_SETUP = notes_app.make({"Dockerfile": CI_DOCKERFILE, ".dockerignore": ".env\n.git\n__pycache__/\n", "ci/deploy.sh": CI_DEPLOY}) + \
    "mkdir -p gym-files\n" + \
    f"[ -f gym-files/pre-receive ] || cat > gym-files/pre-receive <<'GYMEOF'\n{CI_HOOK}GYMEOF\n" + \
    f"[ -f gym-files/broken.yml ] || cat > gym-files/broken.yml <<'GYMEOF'\n{CI_BROKEN}GYMEOF\ntrue\n"
_CI_SETUP = _CI_SETUP.replace("\ntrue\nmkdir -p gym-files", "\nmkdir -p gym-files").replace("[ -f gym/notes-app/app.py ] && exit 0", "if [ ! -f gym/notes-app/app.py ]; then (", 1)
_CI_SETUP = _CI_SETUP.replace("git add -A && git commit -qm 'notes: first version'", "git add -A && git commit -qm 'notes: first version'); fi", 1)
NA = "gym/notes-app"
GREEN = f"(cd {NA} && SHA=x bash ci/pipeline.sh >/dev/null 2>&1)"
TESTS_OK = f"(cd {NA} && python3 -m unittest -q >/dev/null 2>&1)"
PUSHED = f"[ \"$(git -C gym/origin.git rev-parse main 2>/dev/null)\" = \"$(git -C {NA} rev-parse HEAD)\" ]"
DK = r"(?:^|[;&|(]\s*)docker\s+"
REG_TAGS = "curl -fs -m 5 localhost:5001/v2/notes/tags/list"

GYMS["ci"] = {"title": "CI/CD gym", "tagline": "Build a real pipeline for the notes app: tests, linters, a CI server that blocks red pushes, GitHub Actions, then build once and promote.",
  "setup": _CI_SETUP,
  "clean": "docker rm -f $(docker ps -aq --filter name=^cigym-) >/dev/null 2>&1; "
           "imgs=\"$(docker images --format '{{.Repository}}:{{.Tag}}' | grep -E '^(ci-notes|localhost:5001/notes):')\"; [ -n \"$imgs\" ] && docker rmi -f $imgs >/dev/null 2>&1; "
           "rm -rf gym gym-files; true",
  "topics": [
  T("tests", "Tests: the first gate", [
    S("meet", "show", "This is **notes**, the app from the Docker gym, as a git repo. This gym builds the pipeline that checks every change to it. Go in and look at the files.",
      "cd ~/gym/notes-app && ls -a", typed=X(r"ls\b")),
    S("past", "show", "And this is its history: one line for each commit.", "git log --oneline", typed=X(r"git\s+log\b")),
    S("run", "show", "CI's first job: run the tests. `OK` means every test passed.", "python3 -m unittest -v", typed=X(r"python3?\s+-m\s+unittest\b")),
    S("break", "try", "**Your turn:** break the app. In app.py change `\"app\": \"notes\"` to `\"app\": \"oops\"`, then run the tests. You should see **FAILED**.",
      "sed -i 's/\"app\": \"notes\"/\"app\": \"oops\"/' app.py\npython3 -m unittest -v", typed=X(r"python3?\s+-m\s+unittest\b"), sh="! " + TESTS_OK,
      hint="nano app.py (or the sed in the answer), then the test command from the last step."),
    S("code", "show", "Every command ends with an **exit code**: 0 = success, anything else = failure. Pipelines only look at this number.", "echo $?", typed=X(r"echo\s+\$\?")),
    S("fix", "try", "**Your turn:** put `\"notes\"` back and run the tests until they pass.", "sed -i 's/\"app\": \"oops\"/\"app\": \"notes\"/' app.py\npython3 -m unittest -v",
      typed=X(r"python3?\s+-m\s+unittest\b"), sh=TESTS_OK, hint="Undo your change, then run the tests again."),
  ]),
  T("lint", "Linters", [
    S("hadolint", "show", "A **linter** reads code and flags mistakes without running it. `hadolint` checks Dockerfiles. It finds one problem here.",
      "hadolint Dockerfile", typed=X(r"hadolint\b")),
    S("fixdf", "try", "**Your turn:** fix it. In the first stage, add `WORKDIR /build` on the line after `FROM ... AS build`. Run hadolint until it prints nothing.",
      "nano Dockerfile\nhadolint Dockerfile", sh=f"hadolint {NA}/Dockerfile >/dev/null 2>&1", hint="The warning says COPY goes to a relative folder without a WORKDIR set."),
    S("shellcheck", "show", "`shellcheck` does the same for shell scripts. This deploy script has a classic bug: an unquoted variable.",
      "shellcheck ci/deploy.sh", typed=X(r"shellcheck\b")),
    S("fixsh", "try", "**Your turn:** put the variable in quotes, `ci-notes:\"$TAG\"`, and run shellcheck until it's quiet.",
      "sed -i 's/ci-notes:\\$TAG$/ci-notes:\"$TAG\"/' ci/deploy.sh\nshellcheck ci/deploy.sh", sh=f"shellcheck {NA}/ci/deploy.sh >/dev/null 2>&1",
      hint="Only the last line needs it: ci-notes:\"$TAG\""),
    S("commit", "show", "Commit the fixes. Small, clean commits are what CI checks best.", "git add -A && git commit -m 'Fix lint warnings'",
      sh=f"[ \"$(git -C {NA} rev-list --count HEAD)\" -ge 2 ] && [ -z \"$(git -C {NA} status --porcelain)\" ]"),
  ]),
  T("script", "Pipeline as a script", [
    S("file", "show", "Underneath, every pipeline is commands that must all succeed, in order: quick checks first, slow ones last. Make `ci/pipeline.sh`:",
      "nano ci/pipeline.sh", sh=f"grep -q 'set -e' {NA}/ci/pipeline.sh && grep -q unittest {NA}/ci/pipeline.sh", file=CI_PIPELINE),
    S("run", "show", "Run it. Three stages, then an image tagged with the commit.", "bash ci/pipeline.sh",
      sh=f"docker image inspect ci-notes:$(git -C {NA} rev-parse --short HEAD) >/dev/null 2>&1"),
    S("red", "try", "**Your turn:** see the line stop. Delete the `WORKDIR /build` line from the Dockerfile and run the pipeline. It fails at **lint**, and the slow build never starts.",
      "sed -i '/^WORKDIR \\/build$/d' Dockerfile\nbash ci/pipeline.sh", typed=X(r"bash\s+ci/pipeline\.sh"), sh="! " + GREEN,
      hint="nano Dockerfile, remove that one line, save, run the pipeline."),
    S("green", "try", "**Your turn:** put the line back and run the pipeline until it ends with **green**.",
      "sed -i 's/^\\(FROM python:3.13-slim AS build\\)$/\\1\\nWORKDIR \\/build/' Dockerfile\nbash ci/pipeline.sh", sh=GREEN,
      hint="Add WORKDIR /build back under the first FROM line."),
    S("commit", "show", "The pipeline lives in the repo, next to the code it checks.", "git add -A && git commit -m 'Add CI pipeline'",
      sh=f"git -C {NA} ls-files --error-unmatch ci/pipeline.sh >/dev/null 2>&1 && [ -z \"$(git -C {NA} status --porcelain)\" ]"),
  ]),
  T("server", "Push runs the pipeline", [
    S("remote", "show", "Make a **remote**: a repo that only receives pushes, like your repo on GitHub.", "git init -q --bare -b main ~/gym/origin.git",
      sh="test -f gym/origin.git/HEAD"),
    S("hook", "show", "A **hook** is a script git runs at a set moment. This one runs your pipeline on every push to main, and rejects the push if it's red. Read it:",
      "cat ~/gym-files/pre-receive", typed=X(r"(cat|less|nano)\b.*pre-receive")),
    S("install", "show", "Install it on the remote.", "cp ~/gym-files/pre-receive ~/gym/origin.git/hooks/ && chmod +x ~/gym/origin.git/hooks/pre-receive",
      sh="test -x gym/origin.git/hooks/pre-receive"),
    S("add", "show", "Point your repo at the remote, named `origin` (the usual name).", "git remote add origin ~/gym/origin.git",
      sh=f"git -C {NA} remote get-url origin >/dev/null 2>&1"),
    S("push", "show", "Push. Watch the lines starting `remote:`: that's your pipeline running on the server.", "git push -u origin main", sh=PUSHED),
    S("break", "try", "**Your turn:** break the app again. In app.py, change `\"app\": \"notes\"` to `\"app\": \"oops\"`.",
      "sed -i 's/\"app\": \"notes\"/\"app\": \"oops\"/' app.py", sh="! " + TESTS_OK, hint="nano app.py works too."),
    S("bad", "try", "**Your turn:** commit it.", "git commit -am 'oops'", typed=X(r"git\s+commit\b"), hint="git commit -am 'message'"),
    S("red", "try", "**Your turn:** push it. The server should say **RED, push rejected**.",
      "git push", typed=X(r"git\s+push\b"), sh="! " + PUSHED + " && ! " + TESTS_OK, hint="git push. It's supposed to fail."),
    S("repair", "try", "**Your turn:** put the right name back in app.py.",
      "sed -i 's/\"app\": \"oops\"/\"app\": \"notes\"/' app.py", sh=TESTS_OK, hint="Change oops back to notes."),
    S("fixed", "try", "**Your turn:** commit the fix.", "git commit -am 'Fix the app name'", typed=X(r"git\s+commit\b"), hint="The same as the last commit, with another message."),
    S("green", "try", "**Your turn:** push again. Now it's accepted. This is how protected branches keep main always working.",
      "git push", sh=PUSHED + " && " + TESTS_OK, hint="git push"),
  ]),
  T("actions", "GitHub Actions", [
    S("file", "show", "On GitHub the pipeline is a **workflow** file. Two jobs: `test` runs on every push and pull request; `image` builds and pushes to ghcr.io, only on main and only if test passed (`needs`). Make it:",
      "mkdir -p .github/workflows && nano .github/workflows/ci.yml", sh=f"yq -e '.jobs.image.needs' {NA}/.github/workflows/ci.yml >/dev/null 2>&1", file=CI_WORKFLOW),
    S("lint", "show", "`actionlint` checks workflows. No output means no problems.", "actionlint .github/workflows/ci.yml",
      typed=X(r"actionlint\b"), sh=f"cd {NA} && actionlint .github/workflows/ci.yml"),
    S("jobs", "show", "Workflows are YAML, so `yq` can read them. List the jobs:", "yq '.jobs | keys' .github/workflows/ci.yml", typed=X(r"yq\b.*\.jobs")),
    S("needs", "try", "**Your turn:** print what the `image` job needs, with yq.", "yq '.jobs.image.needs' .github/workflows/ci.yml",
      typed=X(r"yq\b.*\.jobs\.image\.needs"), hint="Follow the path: .jobs, then .image, then .needs"),
    S("broken", "show", "Someone wrote a deploy workflow. Copy it in and lint it: two mistakes.",
      "cp ~/gym-files/broken.yml .github/workflows/deploy.yml && actionlint .github/workflows/deploy.yml", typed=X(r"actionlint\b.*deploy\.yml")),
    S("repair", "try", "**Your turn:** fix deploy.yml. `needs:` can only name a job in the **same file**, and there's no `tests` job here, so delete that line. Then add `runs-on: ubuntu-latest` in its place (4 spaces in, like `steps:`). Lint until quiet.",
      "nano .github/workflows/deploy.yml\nactionlint .github/workflows/deploy.yml", sh=f"cd {NA} && actionlint .github/workflows/deploy.yml",
      hint="Swap the line `needs: tests` for `runs-on: ubuntu-latest`, same indent."),
    S("save", "show", "Commit the new files.", "git add -A && git commit -m 'Add GitHub Actions workflows'",
      sh=f"git -C {NA} ls-files --error-unmatch .github/workflows/ci.yml >/dev/null 2>&1"),
    S("commit", "show", "And push. Your server runs the pipeline once more.", "git push",
      sh=PUSHED + f" && git -C {NA} ls-files --error-unmatch .github/workflows/ci.yml >/dev/null 2>&1"),
  ]),
  T("promote", "Build once, promote", [
    S("registry", "show", "A registry for this lab, on port 5001.", "docker run -d --name cigym-registry -p 5001:5000 registry:2",
      sh="[ \"$(docker inspect -f '{{.State.Running}}' cigym-registry 2>/dev/null)\" = true ]"),
    S("sha", "show", "Every commit has a short code. Put it in a variable, so you don't have to type it.", "SHA=$(git rev-parse --short HEAD)",
      typed=X(r"SHA=\$\(git")),
    S("tag", "show", "Your server already built an image for that commit. Give it a second name, with the address of the registry in front.",
      "docker tag ci-notes:$SHA localhost:5001/notes:$SHA", typed=DK + r"tag\b.*localhost:5001/notes"),
    S("push", "show", "Now push it. That address tells Docker where it goes.",
      "docker push localhost:5001/notes:$SHA",
      sh=f"{REG_TAGS} | grep -q \"$(git -C {NA} rev-parse --short HEAD)\""),
    S("staging", "show", "**Promote** to staging: no rebuild, just a new tag on the very same image. What you tested is exactly what you ship.",
      "docker tag localhost:5001/notes:$SHA localhost:5001/notes:staging && docker push localhost:5001/notes:staging", sh=f"{REG_TAGS} | grep -q staging"),
    S("prod", "try", "**Your turn:** promote the same image to `prod`.", "docker tag localhost:5001/notes:$SHA localhost:5001/notes:prod && docker push localhost:5001/notes:prod",
      sh=f"{REG_TAGS} | grep -q prod", hint="Same as staging, with prod. (If $SHA is empty, set it again: SHA=$(git rev-parse --short HEAD))"),
    S("same", "show", "Prove it: staging and prod have the **same digest** (the image's fingerprint).",
      "docker buildx imagetools inspect localhost:5001/notes:staging | grep Digest\ndocker buildx imagetools inspect localhost:5001/notes:prod | grep Digest",
      typed=DK + r"buildx\s+imagetools\s+inspect\b"),
    S("clean", "try", "**Your turn:** stop the registry: `docker rm -f cigym-registry`.", "docker rm -f cigym-registry",
      sh="! docker inspect cigym-registry >/dev/null 2>&1", hint="docker rm -f and the name."),
  ]),
]}

for _t, _g in zip(GYMS["ci"]["topics"], [
        "Tests are the gate every change must pass. A pipeline only reads one thing: the exit code.",
        "Linters catch mistakes in seconds, before anything runs. They go first in a pipeline.",
        "A pipeline is commands that must all succeed, fastest first. One red step stops the line.",
        "Your own CI server: a git remote that runs the pipeline on every push and refuses red ones.",
        "The same pipeline as a GitHub Actions workflow, checked with actionlint before it ever runs.",
        "Build one image, test it, then move that exact image to staging and prod. Never rebuild for prod."]):
    _t["goal"] = _g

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
