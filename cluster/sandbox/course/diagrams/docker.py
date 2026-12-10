"""Diagrams for the Docker and Containers topics (modules/05-docker.yaml, 06-images.yaml)."""
from svg import Diagram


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
