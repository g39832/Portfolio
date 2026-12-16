"""Diagrams for the Images topic (modules/06-images.yaml)."""
from svg import Diagram, TONES, flow, stack, compare, table


def fig_image_layers():
    return stack("An image is a stack of read-only layers; a container adds one thin writable layer", [
        ("container layer (writable)", "your changes while it runs: gone when the container is removed", "amber"),
        ("COPY app.py /app/", "layer 3: a few KB", "blue"),
        ("RUN pip install flask", "layer 2: the libraries", "blue"),
        ("FROM python:3.13-slim", "layer 1: a small Debian + Python", "purple"),
    ], side=None, note="Layers are shared: ten images built FROM the same base store that base once.")


def fig_build_cache():
    return compare("Order a Dockerfile for the cache: things that change least go first", (
        "Slow: cache broken every time", "red", ["COPY . /app", "RUN pip install -r requirements.txt", "", "you edit app.py →", "COPY changes → pip runs again (minutes)"]),
        ("Fast: cache kept", "green", ["COPY requirements.txt /app/", "RUN pip install -r requirements.txt", "COPY . /app", "you edit app.py →", "only the last COPY reruns (seconds)"]),
        note="Docker reuses a layer until one line's input changes; every line after it rebuilds.")


def fig_multistage():
    d, b = flow("Multi-stage build: build with the big tools, ship only the result", [
        ("stage 1: build", "FROM golang:1.25\ncompiler, ~800 MB", "amber"), ("the app", "one binary\nfile", "teal"), ("stage 2: run", "FROM distroless\n~20 MB, no shell", "green")],
        labels=["go build", "COPY --from=build"], note="Smaller image = faster pulls on the Pis and fewer things for an attacker to use.")
    return d


def fig_exit_codes():
    return table("Exit codes: the number a container leaves behind tells you what happened", ["Code", "Means", "Look at"], [
        ["0", "finished on purpose", "was it meant to keep running?"],
        ["1", "the app crashed (its own error)", "docker logs: the last lines"],
        ["126 / 127", "can't run / command not found", "the CMD or ENTRYPOINT path"],
        ["137", "killed (128 + 9 = SIGKILL): often out of memory", "docker inspect: OOMKilled"],
        ["143", "stopped politely (128 + 15 = SIGTERM)", "normal for docker stop"]],
        widths=[120, 360, 240], tones=["green", "red", "amber", "red", "grey"])


def fig_ship_path():
    d, b = flow("From your Dockerfile to a pod on the Pis", [
        ("Dockerfile", "in Git", "grey"), ("docker build", "→ image", "blue"), ("push", "ghcr.io/you/app:sha", "purple"),
        ("k3s pulls it", "on each node\nthat needs it", "amber"), ("pod runs", "same image,\nsame result", "green")],
        note="Tag with the commit (not just :latest) so you always know which code is running.")
    return d
