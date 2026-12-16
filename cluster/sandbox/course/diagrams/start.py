"""Diagrams for the "Start here" unit (modules/00a-start.yaml)."""
from svg import Diagram, TONES, flow, stack, compare, cycle, table


def fig_computer_parts():
    d = Diagram(760, 340, "The four parts of every computer")
    cpu = d.box(300, 40, 160, 76, "CPU", "does the work\n(billions of steps a second)", tone="blue")
    ram = d.box(30, 170, 200, 76, "Memory (RAM)", "fast, small, forgets\nwhen the power goes off", tone="purple")
    disk = d.box(530, 170, 200, 76, "Storage (SSD / disk)", "slow, big, keeps\nfiles when powered off", tone="amber")
    net = d.box(280, 240, 200, 76, "Network card", "Wi-Fi or Ethernet:\ntalks to other computers", tone="green")
    d.arrow(cpu, ram, "reads + writes", both=True)
    d.arrow(cpu, disk, "loads files", both=True)
    d.arrow(cpu, net, "sends + receives", both=True)
    d.text(380, 24, "A phone, a laptop, a Raspberry Pi and a data-centre server all have these four parts", size=13)
    return d


def fig_speed_ladder():
    d = Diagram(760, 330, "How long things take, from the CPU's point of view")
    rows = [("CPU cache", "1 ns", "1 second", 1, "blue"), ("Memory (RAM)", "100 ns", "1.7 minutes", 2, "purple"),
            ("SSD read", "100 µs", "1.2 days", 5, "amber"), ("Network, same building", "0.5 ms", "6 days", 5.7, "green"),
            ("Network, across the country", "40 ms", "1.3 years", 7.6, "red")]
    d.text(30, 34, "Real time", size=12.5, anchor="start", weight=600)
    d.text(490, 34, "If one CPU step (1 ns) took one second…", size=12.5, anchor="start", weight=600)
    for i, (name, real, human, mag, tone) in enumerate(rows):
        y = 58 + i * 52
        d.text(30, y + 17, name, size=14, anchor="start", weight=600, tone=None)
        d.text(30, y + 36, real, size=12.5, anchor="start", mono=True, tone=tone)
        w = 18 + mag * 27
        d.parts.append(f'<rect x="230" y="{y + 8}" width="{w}" height="22" rx="5" fill="{TONES[tone]}" opacity=".85"/>')
        d.text(490, y + 24, human, size=14, anchor="start", tone=tone, weight=600)
    d.text(380, 318, "Bars use a log scale: each step right is about 10 times slower. This is why programs keep what they need in RAM.", size=12)
    return d


def fig_os_layers():
    d = Diagram(760, 330, "Layers: you, programs, the kernel, hardware")
    d.box(60, 20, 640, 50, "You", "typing commands, clicking, or another computer asking over the network", tone="teal")
    d.box(60, 92, 640, 58, "Programs (user space)", "bash · ls · python · nginx · your browser. They can't touch hardware directly.", tone="blue")
    d.box(60, 172, 640, 58, "The kernel (Linux)", "shares the CPU, hands out memory, owns files, devices and the network", tone="purple")
    d.box(60, 252, 640, 58, "Hardware", "CPU · RAM · storage · network card", tone="amber")
    for y in (70, 150, 230):
        d.line(380, y + 2, 380, y + 20, tone="grey")
    d.text(395, 166, "system calls: \"open this file\", \"send these bytes\"", size=12, anchor="start", tone="purple")
    return d


def fig_program_process():
    d = Diagram(760, 300, "A program is a file; a process is a running copy of it")
    prog = d.box(40, 110, 190, 80, "/usr/bin/python3", "a program: a file on disk\n(just sitting there)", tone="amber", mono=True)
    p1 = d.box(470, 30, 250, 76, "Process 4182", "python3 app.py · owner: grayson\nusing 30 MB of RAM", tone="blue")
    p2 = d.box(470, 194, 250, 76, "Process 4377", "python3 backup.py · owner: root\nusing 12 MB of RAM", tone="blue")
    d.arrow(prog, p1, "run it")
    d.arrow(prog, p2, "run it again")
    d.text(595, 146, "Each process gets its own PID (process ID),", size=12.5)
    d.text(595, 164, "its own memory and its own owner", size=12.5)
    return d


def fig_client_server():
    d = Diagram(760, 260, "Client and server: one asks, one answers")
    c = d.box(40, 80, 200, 90, "Client", "your browser, curl, an app\n(starts the conversation)", tone="blue")
    s = d.box(520, 80, 200, 90, "Server", "a program that waits for\nrequests: nginx, a database", tone="green")
    d.arrow(c, s, "1. request: GET /index.html", side=-1.6, tone="blue")
    d.arrow(s, c, "2. response: 200 OK + the page", side=-1.6, tone="green", label_dy=20)
    d.text(380, 228, "\"Server\" means the program (and, loosely, the computer it runs on). Any computer can be one: a Pi is.", size=12.5)
    return d


def fig_homelab_map():
    d = Diagram(760, 340, "Your own homelab, as clients and servers")
    you = d.box(30, 40, 170, 66, "Your laptop / phone", "clients", tone="blue")
    vis = d.box(30, 230, 170, 66, "A visitor", "a client somewhere", tone="blue")
    cf = d.box(250, 230, 170, 66, "Cloudflare", "front door on the internet", tone="amber")
    g = d.group(470, 20, 270, 300, "your cluster", tone="green")
    m = d.box(490, 50, 230, 66, "Mini PC", "website · blog · D&D app", tone="green")
    p5 = d.box(490, 140, 230, 66, "Raspberry Pi 5", "this course · Pi-hole", tone="green")
    p4 = d.box(490, 230, 230, 66, "Raspberry Pi 4", "Pi-hole · monitoring", tone="green")
    d.arrow(vis, cf, "https")
    d.arrow(cf, m, "tunnel", tone="amber")
    d.arrow(you, p5, "Tailscale (private)", tone="teal")
    return d


def fig_vm_container():
    d = Diagram(760, 330, "Three ways to run programs on one machine")
    cols = [(30, "Bare metal"), (275, "Virtual machines"), (520, "Containers")]
    for x, title in cols:
        d.text(x + 105, 28, title, size=14, weight=600, tone="teal")
        d.box(x, 270, 210, 40, "Hardware", tone="amber")
    # bare metal
    d.box(30, 222, 210, 40, "One OS (kernel)", tone="purple")
    d.box(30, 160, 210, 54, "Programs", "share everything", tone="blue")
    # VMs
    d.box(275, 222, 210, 40, "Hypervisor", tone="grey")
    for i, x in enumerate((275, 383)):
        d.box(x, 162, 102, 52, "Guest OS", tone="purple")
        d.box(x, 98, 102, 56, f"App {'AB'[i]}", tone="blue")
    # containers
    d.box(520, 222, 210, 40, "One OS (kernel)", tone="purple")
    d.box(520, 174, 210, 40, "Container runtime", tone="grey")
    for i, x in enumerate((520, 592, 664)):
        d.box(x, 110, 66, 56, f"App {'ABC'[i]}", "+ its files", tone="blue")
    d.text(380, 320, "VMs each carry a whole OS (heavy, strong walls). Containers share one kernel (light, start in a second).", size=12.5)
    return d


def fig_command_anatomy():
    d = Diagram(760, 230, "The parts of a command")
    d.text(60, 60, "$", size=26, mono=True, tone="grey", anchor="start")
    x = 92
    for s, tone in (("ls", "blue"), ("-l -a", "purple"), ("/etc", "green")):
        d.text(x, 60, s, size=26, mono=True, tone=tone, anchor="start", weight=600)
        x += len(s) * 16 + 26
    d.arrow((105, 82), (110, 150), tone="blue")
    d.arrow((180, 82), (300, 150), tone="purple")
    d.arrow((292, 82), (540, 150), tone="green")
    d.box(30, 150, 180, 64, "command", "which program to run", tone="blue")
    d.box(240, 150, 200, 64, "flags (options)", "how to run it; start with -", tone="purple")
    d.box(470, 150, 260, 64, "arguments", "what to run it on: files, names…", tone="green")
    d.text(560, 52, "The prompt ($) is printed by the shell.", size=12.5)
    d.text(560, 70, "You type everything after it.", size=12.5)
    return d


def fig_terminal_shell():
    d = Diagram(760, 250, "Terminal, shell, program, kernel")
    t = d.box(20, 80, 160, 84, "Terminal", "the window: shows text,\nsends your keys", tone="teal")
    s = d.box(215, 80, 160, 84, "Shell (bash)", "reads your line,\nfinds the program", tone="blue")
    p = d.box(410, 80, 150, 84, "Program (ls)", "does one job,\nprints its answer", tone="green")
    k = d.box(595, 80, 145, 84, "Kernel", "reads the folder\nfrom storage", tone="purple")
    d.arrow(t, s, "keys", side=-1.3)
    d.arrow(s, t, "text", side=-1.3, label_dy=20)
    d.arrow(s, p, "start it")
    d.arrow(p, k, "system call")
    d.text(380, 212, "On the job you'll say \"terminal\" and \"shell\" as if they were the same thing. They are different layers.", size=12.5)
    return d


def fig_file_tree():
    d = Diagram(760, 340, "The Linux file system is one tree, starting at /")
    root = d.box(330, 20, 100, 40, "/", tone="amber", mono=True)
    etc = d.box(40, 110, 130, 40, "etc", "settings", tone="grey", mono=True)
    home = d.box(250, 110, 130, 40, "home", tone="blue", mono=True)
    var = d.box(460, 110, 130, 40, "var", tone="grey", mono=True)
    proc = d.box(630, 110, 110, 40, "proc", "live kernel", tone="grey", mono=True)
    gr = d.box(250, 190, 130, 40, "grayson", "your home: ~", tone="blue", mono=True)
    log = d.box(460, 190, 130, 40, "log", "logs", tone="grey", mono=True)
    notes = d.box(250, 270, 130, 40, "notes", tone="blue", mono=True)
    f = d.box(440, 270, 170, 40, "today.txt", tone="green", mono=True)
    for a, b in ((root, etc), (root, home), (root, var), (root, proc), (home, gr), (var, log), (gr, notes), (notes, f)):
        d.arrow(a, b, tone="grey")
    d.text(30, 320, "Full path of the green file:", size=13, anchor="start")
    d.text(210, 320, "/home/grayson/notes/today.txt", size=14, anchor="start", mono=True, tone="green")
    return d


def fig_paths():
    d = Diagram(760, 250, "Absolute and relative paths to the same file")
    d.box(30, 30, 700, 56, "You are standing in  /home/grayson", "(that's what pwd prints)", tone="blue")
    d.box(30, 110, 340, 110, "Absolute path", "/home/grayson/notes/today.txt\n\nstarts with /\nworks from anywhere", tone="green")
    d.box(390, 110, 340, 110, "Relative path", "notes/today.txt\n\nno / at the start: begins where\nyou are standing (pwd)", tone="purple")
    return d


def fig_ip_port():
    d = Diagram(760, 300, "An IP address finds the computer; a port finds the program")
    d.group(30, 30, 400, 240, "computer 192.168.1.35", tone="green", dashed=False)
    d.box(55, 70, 165, 56, "port 22", "SSH (remote login)", tone="blue", mono=True)
    d.box(240, 70, 165, 56, "port 443", "HTTPS (websites)", tone="blue", mono=True)
    d.box(55, 150, 165, 56, "port 53", "DNS (Pi-hole)", tone="blue", mono=True)
    d.box(240, 150, 165, 56, "port 30410", "this course", tone="blue", mono=True)
    d.text(230, 245, "one IP address, up to 65,535 ports", size=12.5)
    d.text(600, 80, "Like a letter's address:", size=14, weight=600)
    d.text(600, 112, "IP address = the building", size=13.5, tone="green")
    d.text(600, 138, "port = the apartment number", size=13.5, tone="blue")
    d.text(600, 186, "Written together:", size=13)
    d.text(600, 212, "192.168.1.35:30410", size=15, mono=True, tone="amber", weight=600)
    return d


def fig_dns_lookup():
    d = Diagram(760, 320, "DNS: turning a name into an IP address")
    you = d.box(20, 120, 170, 70, "Your computer", "\"where is\ngraysoncodes.org?\"", tone="blue")
    res = d.box(330, 120, 170, 70, "DNS resolver", "Pi-hole, your router,\nor 1.1.1.1", tone="purple")
    root = d.box(560, 20, 170, 56, "Root servers", "\"ask the .org servers\"", tone="grey")
    tld = d.box(560, 128, 170, 56, ".org servers", "\"ask Cloudflare's\"", tone="grey")
    auth = d.box(560, 236, 170, 56, "Cloudflare DNS", "\"it's 172.67.210.186\"", tone="green")
    d.arrow(you, res, "1. ask", side=-1)
    d.arrow(res, you, "5. answer (cached for next time)", side=-1, label_dy=24, tone="green")
    d.arrow(res, root, "2", tone="grey")
    d.arrow(res, tld, "3", tone="grey")
    d.arrow(res, auth, "4", tone="grey")
    d.text(380, 300, "Only after this can your computer connect to the IP. When DNS breaks, \"the internet is down\".", size=12.5)
    return d


def fig_internet_path():
    d = Diagram(760, 230, "The path a request takes across the internet")
    steps = [("Laptop", "192.168.1.20", "blue"), ("Home router", "NAT + Wi-Fi", "teal"), ("Your ISP", "e.g. Spectrum", "purple"),
             ("Internet", "many networks", "grey"), ("Data centre", "the server", "green")]
    boxes = []
    for i, (t, s, tone) in enumerate(steps):
        boxes.append(d.box(20 + i * 148, 70, 128, 70, t, s, tone=tone))
    for a, b in zip(boxes, boxes[1:]):
        d.arrow(a, b)
    d.text(380, 182, "Every arrow is a hop. traceroute lists them; each one adds a few milliseconds.", size=12.5)
    d.text(380, 202, "Your router swaps your private address for your one public address (NAT) on the way out.", size=12.5)
    return d
