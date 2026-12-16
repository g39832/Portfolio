"""Diagrams for the Linux topic's in-depth chapters (modules/01-linux.yaml)."""
from svg import Diagram, TONES, flow, stack, compare, cycle, table


def fig_users_root():
    d = Diagram(760, 320, "Users, groups and root")
    root = d.box(290, 24, 180, 70, "root (UID 0)", "may do anything:\nread, delete, install", tone="red")
    you = d.box(40, 150, 200, 70, "grayson (UID 1000)", "a normal user: owns\n/home/grayson", tone="blue")
    svc = d.box(520, 150, 200, 70, "www-data (UID 33)", "a service user: runs\nnginx, owns nothing else", tone="teal")
    grp = d.box(300, 150, 190, 70, "group: docker", "members may use\nthe Docker engine", tone="purple")
    d.arrow(you, root, tone="amber")
    d.text(120, 110, "sudo: \"run this one command as root\"", size=12.5, tone="amber")
    d.arrow(you, grp, tone="purple")
    d.text(270, 140, "member of", size=12, tone="purple")
    d.text(380, 262, "Every file has an owner (a user) and a group. Every process runs as some user.", size=13)
    d.text(380, 284, "The kernel checks that user before every open, write or delete.", size=13)
    return d


def fig_head_tail():
    d = Diagram(760, 300, "Which part of a file each command shows you")
    x, w = 250, 260
    for i in range(12):
        y = 30 + i * 20
        tone = "green" if i < 3 else ("amber" if i >= 9 else "grey")
        d.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="16" rx="3" fill="{TONES[tone]}" opacity="{.75 if tone != "grey" else .18}"/>')
        d.text(x - 10, y + 12, str(i + 1 if i < 6 else (i + 989 if i > 8 else "…" if i == 6 else "")), size=11, anchor="end", mono=True, tone="grey")
    d.text(x + w / 2, 285, "a 1,000-line log file", size=12.5)
    d.text(60, 58, "head -3", size=15, mono=True, tone="green", weight=600, anchor="start")
    d.text(60, 78, "the first lines", size=12.5, anchor="start")
    d.text(60, 228, "tail -3", size=15, mono=True, tone="amber", weight=600, anchor="start")
    d.text(60, 248, "the last lines", size=12.5, anchor="start")
    d.text(540, 58, "cat  prints all of it", size=13.5, anchor="start", mono=True)
    d.text(540, 98, "less lets you scroll it", size=13.5, anchor="start", mono=True)
    d.text(540, 138, "wc -l counts its lines", size=13.5, anchor="start", mono=True)
    d.text(540, 228, "tail -f keeps watching", size=13.5, anchor="start", mono=True, tone="amber")
    d.text(540, 248, "for new lines (live logs)", size=12.5, anchor="start")
    return d


def fig_grep_filter():
    d = Diagram(760, 290, "grep keeps only the lines that match")
    lines = [("GET / 200", False), ("GET /wp-login.php 404", True), ("GET /blog 200", False),
             ("GET /.env 404", True), ("GET /about 200", False)]
    d.text(140, 30, "access.log (every line)", size=13, weight=600)
    for i, (s, hit) in enumerate(lines):
        d.box(30, 44 + i * 46, 220, 36, s, tone="red" if hit else "grey", mono=True)
    g = d.box(320, 120, 140, 60, "grep 404", "a filter", tone="purple", mono=True)
    d.arrow((250, 150), g, tone="grey")
    d.text(620, 98, "output (only matches)", size=13, weight=600)
    for i, (s, hit) in enumerate([l for l in lines if l[1]]):
        d.box(520, 112 + i * 46, 220, 36, s, tone="red", mono=True)
    d.arrow(g, (520, 150), tone="red")
    d.text(380, 280, "-i ignores case · -v keeps lines that DON'T match · -c counts instead of printing · -n adds line numbers", size=12)
    return d


def fig_perm_string():
    d = Diagram(760, 330, "Reading a permission string:  -rwxr-x---")
    chars = [("-", "grey"), ("r", "blue"), ("w", "blue"), ("x", "blue"), ("r", "green"), ("-", "green"), ("x", "green"),
             ("-", "amber"), ("-", "amber"), ("-", "amber")]
    for i, (c, tone) in enumerate(chars):
        x = 150 + i * 46
        d.parts.append(f'<rect x="{x}" y="40" width="40" height="48" rx="7" fill="none" stroke="{TONES[tone]}" stroke-width="1.6"/>')
        d.text(x + 20, 73, c, size=24, mono=True, tone=tone, weight=600)
    d.text(170, 110, "type", size=12, tone="grey")
    d.text(170, 126, "- file, d dir", size=11.5, tone="grey")
    for x, who, tone, octal, digits in ((196, "owner (user)", "blue", "4+2+1 = 7", "rwx"), (334, "group", "green", "4+0+1 = 5", "r-x"),
                                         (472, "everyone else", "amber", "0+0+0 = 0", "---")):
        d.line(x, 98, x + 132, 98, tone=tone, width=2.4)
        d.text(x + 66, 118, who, size=13.5, tone=tone, weight=600)
        d.text(x + 66, 140, octal, size=13, mono=True, tone=tone)
    d.box(40, 180, 220, 86, "r = read = 4", "file: see what's inside\nfolder: list its names", tone="grey")
    d.box(270, 180, 220, 86, "w = write = 2", "file: change it\nfolder: add / delete names", tone="grey")
    d.box(500, 180, 220, 86, "x = execute = 1", "file: run it as a program\nfolder: cd into it", tone="grey")
    d.text(380, 300, "Add the numbers per group:  chmod 750 file  gives exactly -rwxr-x---", size=14, mono=True, tone="purple")
    return d


def fig_process_signals():
    d = Diagram(760, 320, "A process's life, and the signals that end it")
    start = d.box(30, 120, 150, 64, "you start it", "sleep 300 &", tone="blue", mono=True)
    run = d.box(260, 120, 170, 64, "running", "has a PID, uses CPU\nand memory", tone="green")
    stop = d.box(260, 232, 170, 64, "stopped", "Ctrl+Z (SIGTSTP)\npaused, not gone", tone="amber")
    clean = d.box(540, 40, 190, 70, "exits cleanly", "SIGTERM (15): \"please\nfinish up\"  kill PID", tone="teal")
    dead = d.box(540, 200, 190, 70, "killed at once", "SIGKILL (9): no cleanup\nkill -9 PID, last resort", tone="red")
    d.arrow(start, run)
    d.arrow(run, clean, "default kill", tone="teal")
    d.arrow(run, dead, "-9", tone="red")
    d.arrow(run, stop, side=-3, tone="amber")
    d.text(398, 214, "Ctrl+Z", size=12.5, tone="amber", anchor="start")
    d.arrow(stop, run, side=-3, tone="amber")
    d.text(308, 214, "fg / bg", size=12.5, tone="amber", anchor="end")
    d.text(380, 28, "Ctrl+C sends SIGINT (2): \"interrupt\". Most programs treat it like SIGTERM.", size=12.5)
    return d


def fig_packages_services():
    d = Diagram(760, 330, "Packages and services on a real Linux server")
    repo = d.box(20, 40, 170, 70, "Package repository", "Debian's servers on\nthe internet", tone="grey")
    apt = d.box(250, 40, 160, 70, "apt install nginx", "downloads + installs", tone="blue", mono=True)
    files = d.box(470, 40, 270, 70, "files on disk", "/usr/sbin/nginx · /etc/nginx/ ·\n/lib/systemd/system/nginx.service", tone="amber", mono=True)
    sysd = d.box(250, 200, 160, 70, "systemd (PID 1)", "starts services at boot,\nrestarts them if they die", tone="purple")
    svc = d.box(470, 200, 270, 70, "nginx process", "running in the background\nas a service (a \"daemon\")", tone="green")
    jrn = d.box(20, 200, 170, 70, "the journal", "every service's logs:\njournalctl -u nginx", tone="teal")
    d.arrow(repo, apt)
    d.arrow(apt, files)
    d.arrow(files, sysd, "unit file", tone="amber")
    d.arrow(sysd, svc, "starts", tone="purple")
    d.arrow(sysd, jrn, "logs", tone="teal")
    d.text(380, 312, "dpkg keeps the record of which package owns which file:  dpkg -S /usr/sbin/nginx", size=12.5, mono=True)
    return d


def fig_disk_layers():
    d = Diagram(760, 330, "From a physical disk to the folders you see")
    d.box(40, 250, 680, 50, "Disk: /dev/nvme0n1 (the SSD itself)", tone="amber", mono=True)
    d.box(40, 190, 180, 50, "partition 1 (…p1)", tone="grey")
    d.box(230, 190, 490, 50, "partition 2  /dev/nvme0n1p2", tone="grey")
    d.box(40, 130, 180, 50, "filesystem: vfat", tone="purple")
    d.box(230, 130, 490, 50, "filesystem: ext4 (names, folders, permissions)", tone="purple")
    a = d.box(40, 40, 180, 60, "mounted at /boot", "boot files", tone="green", mono=True)
    b = d.box(230, 40, 490, 60, "mounted at /", "everything else: /etc, /home, /var …", tone="green", mono=True)
    d.text(380, 320, "lsblk shows the disks and partitions · df -h shows each mount and how full it is · du -sh shows folder sizes", size=12)
    return d


def fig_links():
    d = Diagram(760, 320, "Hard links and symbolic links: two ways to give a file a second name")
    data = d.box(300, 120, 160, 64, "the file's data", "(an inode on disk)", tone="amber")
    a = d.box(40, 40, 190, 60, "notes.txt", "a name", tone="blue", mono=True)
    b = d.box(530, 40, 190, 60, "copy-name.txt", "ln notes.txt …\n(hard link)", tone="blue", mono=True)
    s = d.box(40, 200, 190, 60, "shortcut.txt", "ln -s notes.txt …\n(symlink)", tone="purple", mono=True)
    d.arrow(a, data, tone="blue")
    d.arrow(b, data, tone="blue")
    d.arrow(s, a, "points at the NAME", tone="purple", dashed=True)
    d.text(380, 300, "Delete notes.txt: the hard link still works (data stays), the symlink breaks (its name is gone).", size=13)
    return d


def fig_pipes():
    d = Diagram(760, 300, "Every program has three streams; | and > rewire them")
    p1 = d.box(150, 70, 150, 70, "grep 404", "program 1", tone="blue", mono=True)
    p2 = d.box(440, 70, 150, 70, "wc -l", "program 2", tone="blue", mono=True)
    d.arrow((20, 105), p1, "stdin (0)", tone="teal")
    d.arrow(p1, p2, "stdout (1) → | → stdin", tone="green")
    d.arrow(p2, (740, 105), "stdout", tone="green")
    d.arrow(p1, (225, 220), "stderr (2)", tone="red")
    d.text(225, 240, "errors go to the screen", size=12.5, tone="red")
    d.text(225, 258, "(or 2> errors.txt)", size=12.5, mono=True)
    d.text(560, 200, "> file   write stdout to a file (replace)", size=13, mono=True, anchor="middle")
    d.text(560, 222, ">> file  add to the end of a file", size=13, mono=True, anchor="middle")
    d.text(560, 244, "< file   read stdin from a file", size=13, mono=True, anchor="middle")
    return d


def fig_path_lookup():
    d = Diagram(800, 300, "You type a command name: bash looks through PATH, left to right")
    d.box(30, 40, 170, 56, "$ hello", "you type a name", tone="teal", mono=True)
    dirs = [("~/bin", "found: hello ✓", "green"), ("/usr/local/bin", "not checked", "grey"), ("/usr/bin", "not checked", "grey"), ("/bin", "not checked", "grey")]
    prev = None
    for i, (p, s, t) in enumerate(dirs):
        b = d.box(240 + i * 140, 40, 130, 56, p, s, tone=t, mono=True)
        if prev:
            d.arrow(prev, b, tone="grey", dashed=True)
        prev = b
    d.arrow((200, 68), (240, 68), tone="teal")
    d.text(400, 150, "PATH=~/bin:/usr/local/bin:/usr/bin:/bin   (echo $PATH shows yours)", size=13, mono=True)
    d.text(400, 190, "The first match wins. No match in any folder: \"command not found\".", size=13)
    d.text(400, 215, "A file in the current folder isn't on PATH: run it as ./hello", size=13)
    d.text(400, 240, "And it needs the x (execute) permission: chmod +x hello", size=13)
    return d
