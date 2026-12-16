"""Diagrams for the Docker and Containers topics (modules/05-docker.yaml, 06-images.yaml)."""
from svg import Diagram, TONES, flow, stack, compare, cycle, table


def fig_docker_flow():
    d = Diagram(760, 300, "From a Dockerfile to a running container")
    df = d.box(20, 40, 150, 76, "Dockerfile", "the recipe", tone="amber", mono=True)
    img = d.box(230, 40, 150, 76, "Image", "a frozen, read-only\nfilesystem + settings", tone="purple")
    reg = d.box(440, 40, 150, 76, "Registry", "Docker Hub, GHCR:\nshelves of images", tone="grey")
    c1 = d.box(230, 190, 150, 76, "Container", "a running copy\n(its own process)", tone="green")
    c2 = d.box(440, 190, 150, 76, "Container", "another copy on\nanother machine", tone="green")
    d.arrow(df, img, "docker build")
    d.arrow(img, reg, "docker push")
    d.arrow(img, c1, "docker run", tone="green")
    d.arrow(reg, c2, "docker pull + run", tone="green")
    d.text(680, 90, "One image,", size=13, weight=600)
    d.text(680, 110, "any number of", size=13)
    d.text(680, 130, "containers, on any", size=13)
    d.text(680, 150, "machine with Docker", size=13)
    return d


def fig_container_states():
    d = Diagram(760, 300, "A container's life")
    cr = d.box(20, 110, 130, 60, "created", "docker create", tone="grey")
    ru = d.box(230, 110, 140, 60, "running", "docker run / start", tone="green")
    ex = d.box(490, 110, 130, 60, "exited", "stopped, files kept", tone="amber")
    gone = d.box(650, 110, 95, 60, "removed", "docker rm", tone="red")
    d.arrow(cr, ru, "start")
    d.arrow(ru, ex, "stop / crash", side=-1.4)
    d.arrow(ex, ru, "start again", side=-1.4, label_dy=22)
    d.arrow(ex, gone, "rm")
    d.text(380, 230, "docker ps shows running containers.  docker ps -a shows exited ones too.", size=13, mono=True)
    d.text(380, 256, "--rm removes the container as soon as it exits.  --restart unless-stopped brings it back after a crash or reboot.", size=12)
    return d


def fig_container_limits():
    d = Diagram(760, 290, "Limits: one machine's CPU and memory, shared out")
    d.group(20, 30, 720, 170, "the host: 4 CPU cores, 8 GB of memory", tone="grey", dashed=False)
    d.box(40, 70, 210, 110, "web", "--cpus 1\n--memory 256m\nGREETING=hello", tone="blue", mono=True)
    d.box(275, 70, 210, 110, "database", "--cpus 2\n--memory 1g\nPOSTGRES_PASSWORD=…", tone="purple", mono=True)
    d.box(510, 70, 210, 110, "no limits", "may take every core and\nall the memory, and starve\nthe others", tone="red")
    d.text(380, 236, "Above its memory limit a container is killed (exit code 137). Above its CPU limit it's slowed down.", size=13)
    d.text(380, 260, "Settings come in as environment variables (-e NAME=value), never baked into the image.", size=13)
    return d


def fig_tag_digest():
    d = Diagram(760, 300, "Tags move; digests don't")
    t = d.box(30, 40, 200, 60, "nginx:1.29-alpine", "a tag: a name you can move", tone="blue", mono=True)
    l = d.box(30, 140, 200, 60, "nginx:latest", "just another tag, not \"newest\"", tone="amber", mono=True)
    a = d.box(420, 30, 320, 60, "sha256:5a1b…  (March build)", "the image itself, by content", tone="grey", mono=True)
    b = d.box(420, 120, 320, 60, "sha256:9c7e…  (April rebuild)", "same tag, new content", tone="green", mono=True)
    d.arrow(t, a, "used to point here", tone="grey", dashed=True)
    d.arrow(t, b, "points here now", tone="blue")
    d.arrow(l, b, tone="amber")
    d.text(380, 246, "image@sha256:9c7e…  always means exactly the same bytes.", size=13.5, mono=True, tone="green")
    d.text(380, 274, "Pin a version tag (or a digest) in production. \"latest\" can change under you.", size=13)
    return d


def fig_docker_run_flags():
    d = Diagram(760, 260, "docker run, one flag at a time")
    parts = [("docker run", "start a new\ncontainer", "grey"), ("-d", "in the\nbackground", "blue"), ("--name web", "call it\n\"web\"", "teal"),
             ("-p 8090:80", "this machine's 8090\n→ the container's 80", "amber"), ("-e KEY=val", "a setting\n(env var)", "purple"), ("nginx:1.29", "which image\n(name:tag)", "green")]
    x = 20
    for t, s, tone in parts:
        w = max(96, len(t) * 9 + 20)
        d.parts.append(f'<rect x="{x}" y="40" width="{w}" height="40" rx="7" fill="#11141a" stroke="{TONES[tone]}" stroke-width="1.4"/>')
        d.text(x + w / 2, 66, t, size=14, mono=True, tone=tone, weight=600)
        for j, ln in enumerate(s.split("\n")):
            d.text(x + w / 2, 110 + j * 17, ln, size=12.5)
        x += w + 8
    d.text(380, 190, "docker ps shows what's running · docker logs web shows its output · docker exec -it web sh opens a shell inside", size=12.5)
    d.text(380, 220, "docker stop web, then docker rm web, cleans it up (or add --rm to remove it when it stops)", size=12.5)
    return d


def fig_docker_networks():
    d = Diagram(760, 320, "Containers on your own network find each other by name")
    d.group(20, 20, 470, 220, "docker network create app-net", tone="blue")
    a = d.box(50, 70, 170, 70, "web", "curl http://api:5000", tone="teal")
    b = d.box(290, 70, 170, 70, "api", "listens on 5000", tone="green")
    dns = d.box(170, 165, 170, 56, "Docker DNS", "127.0.0.11: api → 172.18.0.3", tone="purple")
    d.arrow(a, b, "by name", tone="teal")
    d.arrow(a, dns, tone="purple", dashed=True)
    host = d.box(560, 70, 180, 70, "your machine", "curl localhost:8080", tone="amber")
    d.arrow(host, (462, 105), "-p 8080:80", tone="amber")
    d.text(380, 275, "The default bridge has no DNS by name: make your own network (Compose does this for you).", size=13)
    d.text(380, 297, "-p is only for reaching a container from OUTSIDE Docker. Containers on one network talk directly.", size=13)
    return d


def fig_volumes():
    d = Diagram(760, 300, "Containers are disposable. Keep data outside them.")
    c1 = d.box(40, 50, 190, 70, "container v1", "deleted on upgrade", tone="grey")
    c2 = d.box(40, 170, 190, 70, "container v2", "new image, same data", tone="green")
    v = d.box(330, 110, 170, 70, "volume: dbdata", "lives on the host", tone="amber")
    d.arrow(c1, v, "/var/lib/db", tone="grey", dashed=True)
    d.arrow(c2, v, "/var/lib/db", tone="green")
    d.box(560, 40, 180, 64, "named volume", "-v dbdata:/var/lib/db\nDocker picks the place", tone="amber")
    d.box(560, 120, 180, 64, "bind mount", "-v ./site:/usr/share/…\na folder you choose", tone="blue")
    d.box(560, 200, 180, 64, "compose.yaml", "writes these for you", tone="purple")
    d.text(380, 285, "Anything written inside the container itself is gone when it's removed.", size=13)
    return d
