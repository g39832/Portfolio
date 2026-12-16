"""Diagrams for the Bash topic's in-depth chapters (modules/02-bash.yaml)."""
from svg import Diagram, TONES, flow, stack, compare, cycle, table


def fig_script_run():
    d = Diagram(760, 300, "What happens when you run ./hello.sh")
    f = d.box(20, 40, 200, 110, "hello.sh", "#!/bin/bash\n# say hi\necho \"Hello\"\ndate", tone="amber", mono=True)
    k = d.box(296, 40, 168, 110, "The kernel", "reads line 1: #!/bin/bash\n\"start bash and hand\nit this file\"", tone="purple")
    b = d.box(540, 40, 200, 110, "bash", "runs the lines\ntop to bottom,\none at a time", tone="blue")
    o = d.box(540, 200, 200, 70, "Your terminal", "Hello\nWed Dec  9 22:51:00", tone="green", mono=True)
    d.arrow(f, k, "run")
    d.arrow(k, b, "#!")
    d.arrow(b, o, "output")
    d.text(250, 210, "Needs the execute bit:  chmod +x hello.sh", size=13.5, mono=True, tone="amber")
    d.text(250, 236, "Or run it without x:  bash hello.sh", size=13.5, mono=True, tone="grey")
    return d


def fig_quoting():
    d = Diagram(760, 330, "Quotes decide what bash does to your text")
    d.text(380, 30, "file=\"my notes.txt\"     (one variable holding one name with a space)", size=13.5, mono=True)
    d.box(20, 60, 230, 120, "rm $file", "no quotes: bash splits it\nat the space into\n2 words: my  notes.txt\n→ deletes the wrong files", tone="red", mono=True)
    d.box(265, 60, 230, 120, "rm \"$file\"", "double quotes: $file is\nreplaced, but kept as\nONE word\n→ correct", tone="green", mono=True)
    d.box(510, 60, 230, 120, "echo '$file'", "single quotes: nothing\nis replaced at all\n→ prints  $file\nliterally", tone="blue", mono=True)
    d.text(380, 220, "Rule of thumb: put every \"$variable\" in double quotes.", size=15, weight=600, tone="green")
    d.text(380, 250, "Use single quotes when you want the text exactly as typed (grep patterns, awk programs).", size=13)
    d.text(380, 290, "$(command) inside double quotes is replaced by the command's output:  \"today is $(date +%A)\"", size=13, mono=True, tone="purple")
    return d


def fig_if_flow():
    d = Diagram(760, 310, "if runs a command and looks at its exit code")
    c = d.box(250, 20, 260, 64, "if grep -q pihole servers.txt", "run the command, keep its exit code", tone="blue", mono=True)
    ok = d.box(40, 150, 280, 64, "exit code 0  →  then …", "0 means success / true", tone="green", mono=True)
    bad = d.box(440, 150, 280, 64, "anything else  →  else …", "1, 2, 127… mean failure / false", tone="red", mono=True)
    d.arrow(c, ok, "found", tone="green")
    d.arrow(c, bad, "not found", tone="red")
    d.text(380, 254, "[ -f file ]  is a command too (called test). It just sets an exit code.", size=13.5, mono=True)
    d.text(380, 280, "echo $?  shows the exit code of the last command.", size=13.5, mono=True, tone="purple")
    return d


def fig_loop_flow():
    d = Diagram(760, 300, "A for loop runs the same lines once per item")
    items = ["web", "blog", "ledger", "jellyfin"]
    d.text(140, 30, "for s in web blog ledger jellyfin", size=13.5, mono=True, tone="blue", weight=600)
    for i, it in enumerate(items):
        b = d.box(30 + i * 180, 60, 150, 50, f"s = {it}", tone="blue", mono=True)
        r = d.box(30 + i * 180, 170, 150, 60, "echo checking $s", f"→ checking {it}", tone="green", mono=True)
        d.arrow(b, r, f"round {i + 1}", tone="grey")
    d.text(380, 270, "while read -r line; do … done < file   does the same for every line of a file", size=13.5, mono=True, tone="purple")
    return d


def fig_strict_mode():
    from svg import compare
    return compare("Strict mode: set -euo pipefail turns silent mistakes into loud stops",
                   ("Without it", "red", ["cd /does/not/exist   fails…", "…but the script keeps going", "rm -rf $DIR/*  with DIR empty", "  → rm -rf /*   (disaster)", "a | b: a fails, nobody notices"]),
                   ("With set -euo pipefail", "green", ["-e: any failing command stops it", "-u: an unset variable is an error", "-o pipefail: a failed part of a", "  pipe fails the whole pipe", "you find out at the broken line"]),
                   note="Add it as line 2 of every script, right under #!/bin/bash.")


def fig_script_inputs():
    d = Diagram(760, 300, "Where a script gets its inputs")
    s = d.box(290, 110, 180, 80, "backup.sh", "your script", tone="blue", mono=True)
    a = d.box(20, 30, 230, 64, "Arguments", "./backup.sh /data  →  $1, $@", tone="teal")
    e = d.box(20, 200, 230, 64, "Environment", "DEST=/mnt ./backup.sh  →  $DEST", tone="purple")
    f = d.box(510, 30, 230, 64, "A file, line by line", "while read -r line; do … done < list", tone="amber")
    o = d.box(510, 200, 230, 64, "Exit code", "exit 0 = OK, anything else = failed", tone="green")
    d.arrow(a, s)
    d.arrow(e, s)
    d.arrow(f, s)
    d.arrow(s, o, "out", tone="green")
    d.text(380, 290, "trap 'cleanup' EXIT runs cleanup when the script ends, even after an error.", size=13, mono=True)
    return d
