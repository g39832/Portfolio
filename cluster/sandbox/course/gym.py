"""Docker gym: Docker the way developers and DevOps engineers use it, by shipping one real app.

The gym gives you "notes", a small Python web API in a git repo (~/gym/notes-app). Topic by
topic you take it from "code on my laptop" to "image in a registry that a server can pull":
dev tools without installing, a Dockerfile, fast and safe builds, config from the environment,
a live-code loop, a Compose stack with Redis, debugging, a production image, CI checks, and a
push to a private registry. Every step happens in the docker lab's real terminal.

Each topic is a short chain of steps that build on each other:
  show  a few words on what it is (and why it matters at work), and the exact command to type
  try   "your turn": a small change on what you just did, with a hint and the answer hidden
A step is checked one of two ways (or both), and the page polls so it moves on by itself:
  typed  a regex one of your commands must match, counting only commands typed since the step
         opened (read from the lab's ~/.bash_history, which its bash writes after every command)
  sh     a shell check that must exit 0, run in the lab's home folder against its Docker engine
Containers the gym makes are named gym-*, images are notes:*, so "Clean slate" removes just that.
"""
import os
import re

R = r"(?:^|[;&|]\s*)docker\s+"     # a docker command at the start of a line, or after ; && |
APP = "gym/notes-app"               # sh checks run in the lab's home; the steps run inside the app


def S(id, kind, say, cmd, typed=None, sh=None, hint=None, file=None):
    return {"id": id, "kind": kind, "say": say, "cmd": cmd, "typed": typed, "sh": sh, "hint": hint, "file": file}


def T(id, title, goal, steps):
    return {"id": id, "title": title, "goal": goal, "steps": steps}


def up(name):
    return f"[ \"$(docker inspect -f '{{{{.State.Running}}}}' {name} 2>/dev/null)\" = true ]"


def gone(*names):
    return " && ".join(f"! docker inspect {n} >/dev/null 2>&1" for n in names)


def web(port, path="/", want=None):
    c = f"curl -fs -m 5 localhost:{port}{path}"
    return c + (f" | grep -q '{want}'" if want else " >/dev/null")


# What the app says must match what app.py says right now (for the live-code steps).
SAYS_CODE = r"""m="$(sed -n 's/^MESSAGE = "\(.*\)"/\1/p' gym/notes-app/app.py)"; [ -n "$m" ] && curl -fs -m 5 localhost:PORT/ | grep -qF "\"$m\"" """

DOCKERFILE_1 = """FROM python:3.13-slim
WORKDIR /app
COPY . .
RUN pip install --no-cache-dir -r requirements.txt
CMD ["python", "app.py"]"""

DOCKERFILE_2 = """FROM python:3.13-slim
WORKDIR /app
# Dependencies first: this layer is reused until requirements.txt changes
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
# Your code last: it changes all the time, and only this layer rebuilds
COPY . .
EXPOSE 8000
CMD ["python", "app.py"]"""

DOCKERIGNORE = """.env
.git
scratch/
__pycache__/
*.log"""

COMPOSE = """services:
  app:
    build: .
    ports:
      - "8110:8000"
    environment:
      APP_VERSION: compose
      REDIS_HOST: redis
    depends_on:
      redis:
        condition: service_healthy
  redis:
    image: redis:7-alpine
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 2s
      retries: 10"""

DOCKERFILE_3 = """# ---- build: install dependencies into a virtual env ----
FROM python:3.13-slim AS build
RUN python -m venv /venv
COPY requirements.txt .
RUN /venv/bin/pip install --no-cache-dir -r requirements.txt

# ---- test: CI builds this stage; a failing test fails the build ----
FROM build AS test
WORKDIR /app
COPY . .
RUN /venv/bin/python -m unittest -v

# ---- final: a fresh image with only the venv and the code ----
FROM python:3.13-slim
WORKDIR /app
COPY --from=build /venv /venv
COPY . .
USER 1000
EXPOSE 8000
HEALTHCHECK --interval=5s --timeout=3s CMD ["/venv/bin/python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"]
CMD ["/venv/bin/python", "app.py"]"""

CI_SH = """#!/bin/bash
# A tiny pipeline. -e: stop at the first command that fails.
set -euo pipefail
SHA=$(git rev-parse --short HEAD)
echo "== 1. test"
docker build --target test -t notes:test .
echo "== 2. build"
docker build -t notes:$SHA .
echo "== done: notes:$SHA"
"""

TOPICS = [
  T("warmup", "Warm-up", "The five commands you'll type every day: run, curl, ps, logs, rm.", [
    S("run", "show", "Start a web server in the background (`-d`), name it, and connect port **8100** on this machine to port 80 inside it (`-p`).",
      "docker run -d --name gym-web -p 8100:80 nginx", sh=up("gym-web")),
    S("curl", "show", "`curl` is how you poke a web service from a terminal. You'll use it all day.",
      "curl -s localhost:8100 | head -5", typed=r"\bcurl\b.*:8100"),
    S("ps", "show", "`ps` lists running containers: name, image, ports, and how long it's been up.",
      "docker ps", typed=R + r"(ps|container\s+ls)\b"),
    S("logs", "show", "`logs` is the first place to look when anything is wrong. Your curl shows up as a line.",
      "docker logs gym-web", typed=R + r"(container\s+)?logs\b.*\bgym-web\b"),
    S("rm", "try", "**Your turn:** delete gym-web. It's still running, so force it.",
      "docker rm -f gym-web", sh=gone("gym-web"), hint="docker rm, plus the flag that forces it, plus the name."),
  ]),
  T("devtools", "Dev tools, no installs", "Run any language or tool in a throwaway container instead of installing it. Same version for everyone on the team.", [
    S("meet", "show", "Meet **notes**: a small Python web API you'll ship in this gym. It's a git repo, like real work. Go in and look around.",
      "cd ~/gym/notes-app && ls -a", typed=r"\bls\b"),
    S("code", "show", "The app reads its settings from **environment variables** (PORT, APP_VERSION, GREETING, REDIS_HOST). Remember that: it matters later.",
      "cat app.py", typed=r"\b(cat|less|head|nano|vim?)\b.*app\.py"),
    S("python", "show", "No Python install needed: borrow it from an image. `--rm` deletes the container when it exits.",
      "docker run --rm python:3.13-slim python --version", typed=R + r"run\b.*python:3\.13-slim\b.*python3?\s+(--version|-V)\b"),
    S("tests", "show", "Run the app's tests in that Python. `-v \"$PWD\":/src` mounts this folder into the container at /src, `-w /src` starts there.",
      "docker run --rm -v \"$PWD\":/src -w /src python:3.13-slim python -m unittest -v", typed=R + r"run\b.*-v\s+\S+:/src\b.*\bunittest\b"),
    S("older", "try", "**Your turn:** does it still work on Python **3.12**? Run the same tests with `python:3.12-slim`. (Teams do this in CI to test several versions.)",
      "docker run --rm -v \"$PWD\":/src -w /src python:3.12-slim python -m unittest -v", typed=R + r"run\b.*python:3\.12\b.*\bunittest\b",
      hint="Same command as the last step; only the image tag changes."),
    S("serve", "show", "Now run the app itself the same way, in the background, on port **8101**. The app listens on 8000 inside.",
      "docker run -d --name gym-dev -p 8101:8000 -v \"$PWD\":/src -w /src python:3.13-slim python app.py",
      sh=up("gym-dev") + " && sleep 1 && " + web(8101, "/health")),
    S("hit", "show", "Ask it something. It answers in JSON, like most APIs.",
      "curl -s localhost:8101/", typed=r"\bcurl\b.*:8101"),
    S("rm", "try", "**Your turn:** delete gym-dev.", "docker rm -f gym-dev", sh=gone("gym-dev"), hint="Same as the end of the warm-up, new name."),
  ]),
  T("dockerfile", "Containerize the app", "A Dockerfile turns your app into an image: anyone, or any server, can run it with one command.", [
    S("write", "show", "A **Dockerfile** is the recipe. Open a new one, type the lines below, then save with **Ctrl+O**, **Enter**, and leave with **Ctrl+X**. (First draft: it has two mistakes you'll fix soon.)",
      "nano Dockerfile", sh=f"grep -q '^FROM python' {APP}/Dockerfile && grep -q '^CMD' {APP}/Dockerfile", file=DOCKERFILE_1),
    S("build", "show", "`build` follows the recipe. `-t notes:dev` names the image (name:tag). The `.` is the **build context**: the folder Docker gets to see.",
      "docker build -t notes:dev .", sh="docker image inspect notes:dev >/dev/null 2>&1"),
    S("run", "show", "Run your image. No Python setup, no `pip install` on this machine: it's all inside.",
      "docker run -d --name gym-notes -p 8102:8000 notes:dev", sh=up("gym-notes")),
    S("hit", "show", "Same app, now shipped as an image.", "curl -s localhost:8102/", typed=r"\bcurl\b.*:8102/?(\s|$)"),
    S("health", "try", "**Your turn:** fetch the app's **/health** page. Load balancers and Kubernetes call it to ask \"are you OK?\".",
      "curl -s localhost:8102/health", typed=r"\bcurl\b.*:8102/health", hint="Same curl, with /health on the end."),
    S("logs", "show", "Apps in containers log to the screen (stdout), and Docker keeps it. Each request is a line.",
      "docker logs gym-notes", typed=R + r"(container\s+)?logs\b.*\bgym-notes\b"),
    S("leak", "show", "Now the bad news. `COPY . .` copied **everything** in the folder, including `.env` with a secret API key. Anyone who pulls this image can read it:",
      "docker run --rm notes:dev cat .env", typed=R + r"run\b.*\bnotes:dev\s+cat\s+\.env"),
    S("rm", "try", "**Your turn:** delete gym-notes. Next topic fixes the leak.", "docker rm -f gym-notes", sh=gone("gym-notes"), hint="docker rm -f, then the name."),
  ]),
  T("builds", "Safe, fast builds", "Keep secrets and junk out of the image, and order the Dockerfile so rebuilds take seconds, not minutes.", [
    S("size", "show", "How big is it? The folder has a 30 MB `scratch/` dump in it too, and that went in the image as well.",
      "docker images notes", typed=R + r"(images|image\s+ls)\b.*\bnotes\b"),
    S("context", "show", "`.gitignore` already skips `.env` and `scratch/`, but **Docker doesn't read .gitignore**. It reads `.dockerignore`. Make one with the lines below (Ctrl+O, Enter, Ctrl+X).",
      "nano .dockerignore", sh=f"grep -qx '.env' {APP}/.dockerignore && grep -q '^scratch' {APP}/.dockerignore", file=DOCKERIGNORE),
    S("rebuild", "show", "Build again. The context Docker sends is now tiny, and the secret is left out.",
      "docker build -t notes:dev .", sh="! docker run --rm notes:dev test -e .env && ! docker run --rm notes:dev test -e scratch"),
    S("check", "try", "**Your turn:** prove it: run the image with `ls -a` and check `.env` and `scratch` are gone.",
      "docker run --rm notes:dev ls -a", typed=R + r"run\b.*\bnotes:dev\s+ls\b", hint="Like the cat .env step, with ls -a instead."),
    S("slow", "show", "Change one line of code and rebuild. Watch the `RUN pip install` step: it runs **again**, though the dependencies didn't change. On a real app that's minutes of waiting, every build.",
      "sed -i 's/^MESSAGE = .*/MESSAGE = \"hello again\"/' app.py && docker build -t notes:dev .", typed=R + r"build\b.*-t\s+notes:dev\b"),
    S("order", "show", "Docker reuses a step (a **layer**) only if nothing before it changed. `COPY . .` comes before pip, so any code change breaks the cache. Fix the order: replace the Dockerfile with this.",
      "nano Dockerfile", sh=f"awk '/^COPY requirements/{{r=NR}} /^COPY \\. \\./{{c=NR}} /^RUN pip/{{p=NR}} END{{exit !(r && c && p && r<p && p<c)}}' {APP}/Dockerfile", file=DOCKERFILE_2),
    S("fast", "try", "**Your turn:** build it, change `MESSAGE` in app.py again (nano or sed), and build once more. The pip step should now say **CACHED**.",
      "docker build -t notes:dev .\nsed -i 's/^MESSAGE = .*/MESSAGE = \"cached build\"/' app.py\ndocker build -t notes:dev .",
      typed=R + r"build\b.*-t\s+notes:dev\b", sh=f"docker run --rm notes:dev grep -q '^MESSAGE' app.py && grep -q '^COPY requirements' {APP}/Dockerfile",
      hint="Two builds with a code change in between. The second build reuses the pip layer."),
    S("history", "show", "`history` lists the layers in an image and how big each one is: the first thing to check when an image is huge.",
      "docker history notes:dev", typed=R + r"(image\s+)?history\b.*\bnotes:dev\b"),
  ]),
  T("config", "Config from the environment", "One image for dev, staging and prod. Settings come from environment variables at run time, not from the code (the 12-factor rule).", [
    S("env", "show", "`-e` sets an environment variable. Same image, new version number and greeting:",
      "docker run -d --name gym-cfg -p 8103:8000 -e APP_VERSION=1.4.2 -e GREETING=hi notes:dev", sh=up("gym-cfg") + " && sleep 1 && " + web(8103, "/", "1.4.2")),
    S("hit", "show", "See the version and greeting it picked up.", "curl -s localhost:8103/", typed=r"\bcurl\b.*:8103"),
    S("second", "try", "**Your turn:** run a second copy named `gym-cfg2` on port **8104** with `APP_VERSION=2.0.0`. Two versions side by side, one image.",
      "docker run -d --name gym-cfg2 -p 8104:8000 -e APP_VERSION=2.0.0 notes:dev\ncurl -s localhost:8104/", sh="sleep 1; " + web(8104, "/", "2.0.0"),
      hint="Copy the first command of this topic; change the name, the first port number, and the version."),
    S("file", "show", "Many settings? Put them in an **env file**, one per line.",
      "printf 'APP_VERSION=3.0.0\\nGREETING=from a file\\n' > app.env && cat app.env", sh=f"grep -q APP_VERSION {APP}/app.env"),
    S("envfile", "show", "`--env-file` loads them all. This is how Compose and most deploy tools pass config.",
      "docker run -d --name gym-cfg3 -p 8105:8000 --env-file app.env notes:dev", sh="sleep 1; " + web(8105, "/", "3.0.0")),
    S("inspect", "show", "Anyone who can run `docker inspect` can read these. That's fine for settings, not for passwords: real secrets go in a secret store (Kubernetes Secrets, Vault, your CI's secrets).",
      "docker inspect -f '{{.Config.Env}}' gym-cfg3", typed=R + r"(container\s+)?inspect\b.*Env.*\bgym-cfg3\b"),
    S("clean", "try", "**Your turn:** delete all three: gym-cfg, gym-cfg2 and gym-cfg3, in one command.",
      "docker rm -f gym-cfg gym-cfg2 gym-cfg3", sh=gone("gym-cfg", "gym-cfg2", "gym-cfg3"), hint="rm -f takes several names."),
  ]),
  T("devloop", "Live code, no rebuilds", "While you're coding, mount your source into the container so edits show up without building an image.", [
    S("mount", "show", "Run the image, but mount this folder over /app. The container now runs **your files on disk**, not the copy baked into the image.",
      "docker run -d --name gym-live -p 8106:8000 -v \"$PWD\":/app notes:dev", sh=up("gym-live") + " && docker inspect -f '{{json .Mounts}}' gym-live | grep -q '/app'"),
    S("hit", "show", "Note the message.", "curl -s localhost:8106/", typed=r"\bcurl\b.*:8106"),
    S("edit", "show", "Edit the code, then restart the container (the app reads its code at start). No build.",
      "sed -i 's/^MESSAGE = .*/MESSAGE = \"edited live\"/' app.py && docker restart gym-live",
      typed=R + r"(container\s+)?restart\b.*\bgym-live\b", sh="sleep 1; " + SAYS_CODE.replace("PORT", "8106")),
    S("again", "try", "**Your turn:** open app.py with nano, set `MESSAGE` to anything you like, restart gym-live, and curl it.",
      "nano app.py\ndocker restart gym-live\ncurl -s localhost:8106/", typed=R + r"(container\s+)?restart\b.*\bgym-live\b", sh="sleep 1; " + SAYS_CODE.replace("PORT", "8106"),
      hint="Change the words in quotes on the MESSAGE line, save, then the restart and curl commands."),
    S("baked", "show", "The **image** still has the old code: the mount only covered it up. That's why you rebuild before you ship.",
      "docker run --rm notes:dev grep ^MESSAGE app.py", typed=R + r"run\b.*\bnotes:dev\b.*\bgrep\b"),
    S("rm", "try", "**Your turn:** delete gym-live.", "docker rm -f gym-live", sh=gone("gym-live"), hint="rm -f and the name."),
  ]),
  T("compose", "App + database with Compose", "One file describes the whole stack. `docker compose up` gives every developer, and every test server, the same setup.", [
    S("file", "show", "Your app plus **Redis** (a fast database). The app counts visits in it. Make `compose.yaml` with the lines below: 2 spaces per level, never tabs.",
      "nano compose.yaml", sh=f"cd {APP} && docker compose config 2>/dev/null | grep -q 8110 && docker compose config 2>/dev/null | grep -q redis", file=COMPOSE),
    S("up", "show", "`up -d --build` builds the app, starts Redis, waits until Redis is healthy (`depends_on` + `healthcheck`), then starts the app.",
      "docker compose up -d --build", sh="sleep 1; " + web(8110, "/health")),
    S("hits", "show", "Hit it a few times: `hits` goes up. The count lives in Redis.",
      "curl -s localhost:8110/; curl -s localhost:8110/", typed=r"\bcurl\b.*:8110"),
    S("ps", "show", "`compose ps` lists just this project's containers, with health.", "docker compose ps", typed=R + r"compose\b.*\bps\b"),
    S("logs", "show", "Logs for one service.", "docker compose logs app", typed=R + r"compose\b.*\blogs\b"),
    S("redis", "show", "`compose exec` runs a command in a service. Ask Redis for the count directly:",
      "docker compose exec redis redis-cli get hits", typed=R + r"compose\b.*\bexec\b.*\bredis\b"),
    S("restart", "try", "**Your turn:** restart only the app (`docker compose restart app`) and curl again. The count carries on, because the data isn't in the app.",
      "docker compose restart app\ncurl -s localhost:8110/", typed=R + r"compose\b.*\brestart\s+app\b", hint="Two commands: compose restart with the service name, then curl."),
    S("down", "show", "`down` stops and removes the whole stack.",
      "docker compose down", sh="[ -z \"$(docker ps -aq --filter label=com.docker.compose.project=notes-app)\" ]"),
  ]),
  T("debug", "Debug a broken container", "Crashes, wrong ports, \"it works on my machine\": find out why in under a minute.", [
    S("crash", "show", "Start one with a bad setting. It will die straight away.",
      "docker run -d --name gym-bad -e PORT=eighty notes:dev", sh="docker inspect gym-bad >/dev/null 2>&1"),
    S("ps", "show", "Not in `docker ps`. With `-a` you see it: **Exited (1)**. Any exit code other than 0 means it failed.",
      "docker ps -a --filter name=gym-bad", typed=R + r"(ps|container\s+ls)\b.*(-a\b|--all)"),
    S("logs", "show", "Logs keep the last words of a dead container. Read the last line of the error.",
      "docker logs gym-bad", typed=R + r"(container\s+)?logs\b.*\bgym-bad\b"),
    S("code", "show", "`inspect` with `-f` pulls out one field. Scripts and CI use this to check results.",
      "docker inspect -f '{{.State.ExitCode}}' gym-bad", typed=R + r"(container\s+)?inspect\b.*ExitCode"),
    S("fix", "try", "**Your turn:** run a fixed copy named `gym-fixed` with `PORT=9000`, published as **8111:9000**, and curl its /health.",
      "docker run -d --name gym-fixed -e PORT=9000 -p 8111:9000 notes:dev\ncurl -s localhost:8111/health", sh="sleep 1; " + web(8111, "/health"),
      hint="Inside the container the app now listens on 9000, so the second number in -p is 9000."),
    S("oops", "show", "Another classic: this publishes port 80, but the app listens on 8000. The container is \"Up\", yet curl fails.",
      "docker run -d --name gym-oops -p 8112:80 notes:dev; sleep 1; curl -s localhost:8112 || echo FAILED", sh=up("gym-oops")),
    S("ports", "try", "**Your turn:** find the mistake with `docker port gym-oops`, delete gym-oops, and run it again on **8112** with the right inside port.",
      "docker port gym-oops\ndocker rm -f gym-oops\ndocker run -d --name gym-oops -p 8112:8000 notes:dev", sh="sleep 1; " + web(8112, "/health"),
      hint="The app listens on 8000: -p 8112:8000."),
    S("shell", "show", "Last tool: a shell **inside** the image. Look around (`ls`, `env`, `ps`), then type `exit`. It counts once you're back.",
      "docker run --rm -it notes:dev sh", typed=R + r"(run|exec)\b.*-\w*(it|ti)\w*\b.*\b(ba)?sh\s*$"),
    S("clean", "try", "**Your turn:** delete gym-bad, gym-fixed and gym-oops.", "docker rm -f gym-bad gym-fixed gym-oops",
      sh=gone("gym-bad", "gym-fixed", "gym-oops"), hint="One rm -f with three names."),
  ]),
  T("prod", "Production-ready image", "What a reviewer checks before an image ships: no root, a health check, and stages so only what runs ends up in it.", [
    S("file", "show", "A **multi-stage** Dockerfile: `build` installs dependencies, `test` runs the tests, and the final stage copies in only the finished venv. It also drops root (`USER 1000`) and adds a `HEALTHCHECK`. Replace the Dockerfile with this.",
      "nano Dockerfile", sh=f"grep -q '^FROM .* AS build' {APP}/Dockerfile && grep -q '^USER' {APP}/Dockerfile && grep -q '^HEALTHCHECK' {APP}/Dockerfile", file=DOCKERFILE_3),
    S("build", "show", "Give it a real version tag this time.",
      "docker build -t notes:1.0.0 .", sh="[ \"$(docker image inspect -f '{{.Config.User}}' notes:1.0.0 2>/dev/null)\" = 1000 ]"),
    S("user", "show", "Who does the app run as? Not root, so a break-in gets far less.",
      "docker run --rm notes:1.0.0 id", typed=R + r"run\b.*\bnotes:1\.0\.0\s+id\b"),
    S("run", "show", "Run it, wait a few seconds, then `ps`: the STATUS gets **(healthy)** once the check passes.",
      "docker run -d --name gym-prod -p 8113:8000 notes:1.0.0; sleep 8; docker ps --filter name=gym-prod",
      sh="[ \"$(docker inspect -f '{{.State.Health.Status}}' gym-prod 2>/dev/null)\" = healthy ]"),
    S("health", "try", "**Your turn:** print only the health status with `docker inspect -f '{{.State.Health.Status}}'`.",
      "docker inspect -f '{{.State.Health.Status}}' gym-prod", typed=R + r"(container\s+)?inspect\b.*Health\.Status.*\bgym-prod\b",
      hint="Like the ExitCode step in Debug, with .State.Health.Status."),
    S("sizes", "show", "Compare your tags. `dev` vs `1.0.0`.", "docker images notes", typed=R + r"(images|image\s+ls)\b.*\bnotes\b"),
    S("rm", "try", "**Your turn:** delete gym-prod.", "docker rm -f gym-prod", sh=gone("gym-prod"), hint="rm -f and the name."),
  ]),
  T("ci", "CI: test before you ship", "What a CI pipeline does on every push: run the tests in the build, stop on red, tag the image with the commit.", [
    S("test", "show", "`--target test` builds up to the test stage, so the tests run inside the build. This is the step CI runs first.",
      "docker build --target test -t notes:test .", sh="docker image inspect notes:test >/dev/null 2>&1"),
    S("break", "try", "**Your turn:** break it on purpose. In app.py change `\"app\": \"notes\"` to `\"app\": \"oops\"`, then run the test build again. It should **fail**.",
      "sed -i 's/\"app\": \"notes\"/\"app\": \"oops\"/' app.py\ndocker build --target test -t notes:test .",
      typed=R + r"build\b.*--target\s+test\b", sh=f"! (cd {APP} && docker build -q --target test . >/dev/null 2>&1)",
      hint="nano app.py (or the sed in the answer), then the same build as the last step."),
    S("code", "show", "`$?` is the exit code of the last command. Not 0 = failed, and that's the signal that stops a pipeline.",
      "echo $?", typed=r"\becho\s+\$\?"),
    S("fix", "try", "**Your turn:** put `\"notes\"` back and rerun the test build until it passes.",
      "sed -i 's/\"app\": \"oops\"/\"app\": \"notes\"/' app.py\ndocker build --target test -t notes:test .",
      typed=R + r"build\b.*--target\s+test\b", sh=f"cd {APP} && docker build -q --target test . >/dev/null 2>&1", hint="Undo your change, then build again."),
    S("script", "show", "Put the pipeline in a script, the same steps a GitHub Actions workflow runs. It tags the image with the **git commit**, so you always know which code is in it. Make `ci.sh`:",
      "nano ci.sh", sh=f"grep -q 'set -e' {APP}/ci.sh && grep -q 'target test' {APP}/ci.sh", file=CI_SH),
    S("run", "show", "Run your pipeline.", "bash ci.sh", sh=f"docker image inspect notes:$(git -C {APP} rev-parse --short HEAD) >/dev/null 2>&1"),
    S("commit", "try", "**Your turn:** commit your work (`git add -A && git commit -m 'Dockerize notes'`) and run ci.sh again. New commit, new tag.",
      "git add -A && git commit -m 'Dockerize notes'\nbash ci.sh\ndocker images notes",
      sh=f"[ \"$(git -C {APP} rev-list --count HEAD)\" -ge 2 ] && docker image inspect notes:$(git -C {APP} rev-parse --short HEAD) >/dev/null 2>&1",
      hint="Commit first, then bash ci.sh. docker images notes shows both commit tags."),
  ]),
  T("ship", "Ship it to a registry", "Push the image somewhere servers (and Kubernetes) can pull it from. Here, a private registry running in your lab.", [
    S("registry", "show", "A **registry** stores images. Docker Hub and ghcr.io are registries; this one is your own, on port 5000.",
      "docker run -d --name gym-registry -p 5000:5000 registry:2", sh=up("gym-registry")),
    S("tag", "show", "An image's name says where it lives: `registry/name:tag`. Give your 1.0.0 image a second name that points at your registry.",
      "docker tag notes:1.0.0 localhost:5000/notes:1.0.0", sh="docker image inspect localhost:5000/notes:1.0.0 >/dev/null 2>&1"),
    S("push", "show", "`push` uploads it.", "docker push localhost:5000/notes:1.0.0",
      sh="curl -fs -m 5 localhost:5000/v2/notes/tags/list | grep -q '1.0.0'"),
    S("catalog", "show", "Registries have a web API. Ask yours what it holds.",
      "curl -s localhost:5000/v2/_catalog; curl -s localhost:5000/v2/notes/tags/list", typed=r"\bcurl\b.*:5000/v2/"),
    S("latest", "try", "**Your turn:** also push it as `localhost:5000/notes:latest` (tag, then push).",
      "docker tag notes:1.0.0 localhost:5000/notes:latest\ndocker push localhost:5000/notes:latest",
      sh="curl -fs -m 5 localhost:5000/v2/notes/tags/list | grep -q latest", hint="Same two commands as before, with :latest."),
    S("rmi", "show", "Pretend you're a fresh server: delete your local copy.",
      "docker rmi localhost:5000/notes:1.0.0", sh="! docker image inspect localhost:5000/notes:1.0.0 >/dev/null 2>&1"),
    S("deploy", "try", "**Your turn:** \"deploy\" it: run `localhost:5000/notes:1.0.0` as `gym-ship` on port **8114**. Docker pulls it from the registry first.",
      "docker run -d --name gym-ship -p 8114:8000 localhost:5000/notes:1.0.0\ncurl -s localhost:8114/", sh="sleep 1; " + web(8114, "/health"),
      hint="docker run -d with a name, -p 8114:8000, and the full registry name."),
    S("digest", "show", "A tag can be moved to a new image; a **digest** can't. Deploys that must never change pin the digest. Your Portfolio's CI pushes to ghcr.io and the cluster pulls it in exactly this way.",
      "docker image inspect -f '{{.RepoDigests}}' localhost:5000/notes:1.0.0", typed=R + r"(image\s+)?inspect\b.*RepoDigests"),
  ]),
  T("cleanup", "Clean up", "Docker fills disks quietly. Check what it uses and clear it out.", [
    S("df", "show", "Space used by images, containers, volumes and build cache.", "docker system df", typed=R + r"system\s+df\b"),
    S("rm", "show", "Remove every gym container at once. `$( )` runs the inner command and pastes its output in.",
      "docker rm -f $(docker ps -aq --filter name=gym-)", sh="[ -z \"$(docker ps -aq --filter name=^gym-)\" ]"),
    S("images", "try", "**Your turn:** delete the notes images you built: `docker rmi` with notes:dev, notes:test and notes:1.0.0.",
      "docker rmi notes:dev notes:test notes:1.0.0", sh="! docker image inspect notes:dev >/dev/null 2>&1 && ! docker image inspect notes:1.0.0 >/dev/null 2>&1",
      hint="rmi takes several names, like rm."),
    S("prune", "show", "Leftover layers with no name (`<none>`) and old build cache. `-f` skips the \"are you sure?\".",
      "docker image prune -f && docker builder prune -f", typed=R + r"(builder|buildx)\s+prune\b"),
    S("after", "try", "**Your turn:** check the space again.", "docker system df", typed=R + r"system\s+df\b", hint="Same as the first step here."),
  ]),
]

# notes-app: what the gym gives you, made once in ~/gym/notes-app (a git repo, like real work).
APP_PY = r'''"""notes: a small web API. Every setting comes from an environment variable."""
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

MESSAGE = "hello from notes"
VERSION = os.environ.get("APP_VERSION", "dev")
GREETING = os.environ.get("GREETING", MESSAGE)
REDIS_HOST = os.environ.get("REDIS_HOST")      # set it to count visits in Redis


def hits():
    if not REDIS_HOST:
        return None
    import redis                                # only needed when Redis is in use
    return redis.Redis(host=REDIS_HOST, port=6379, socket_timeout=2).incr("hits")


def answer(path):
    if path == "/health":
        return 200, {"status": "ok"}
    if path == "/":
        return 200, {"app": "notes", "message": GREETING, "version": VERSION, "hits": hits()}
    return 404, {"error": "not found"}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        code, data = answer(self.path)
        body = (json.dumps(data) + "\n").encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):         # log to stdout, where docker logs reads it
        print(f"{self.address_string()} {fmt % args}", flush=True)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    print(f"notes {VERSION} listening on port {port}", flush=True)
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()
'''

TEST_PY = r'''import unittest

import app


class TestNotes(unittest.TestCase):
    def test_health(self):
        self.assertEqual(app.answer("/health"), (200, {"status": "ok"}))

    def test_home(self):
        code, data = app.answer("/")
        self.assertEqual(code, 200)
        self.assertEqual(data["app"], "notes")

    def test_missing(self):
        self.assertEqual(app.answer("/nope")[0], 404)


if __name__ == "__main__":
    unittest.main()
'''

FILES = {"app.py": APP_PY, "test_app.py": TEST_PY, "requirements.txt": "redis==5.2.1\n",
         ".gitignore": ".env\nscratch/\n__pycache__/\n*.env\n",
         ".env": "# Local secrets. Never commit this, never ship it.\nAPI_KEY=sk_live_demo_0000000000_not_real\n",
         "README.md": "# notes\n\nA small web API. `python app.py`, then `curl localhost:8000/`.\nTests: `python -m unittest`.\n"}


def _setup():
    lines = ["[ -f gym/notes-app/app.py ] && exit 0", "mkdir -p gym/notes-app/scratch && cd gym/notes-app"]
    for name, text in FILES.items():
        lines.append(f"cat > {name} <<'GYMEOF'\n{text.rstrip(chr(10))}\nGYMEOF")
    lines += ["head -c 30000000 /dev/zero > scratch/old-db-dump.sql",
              "git init -q -b main . && git config user.name 'You' && git config user.email 'you@lab.local'",
              "git add -A && git commit -qm 'notes: first version'", "true"]
    return "\n".join(lines) + "\n"


import gym_labs  # noqa: E402  the other labs' gyms

GYMS = {"docker": {"title": "Docker gym", "tagline": "Ship one real app, from your laptop to a registry: the way developers and DevOps teams use Docker.",
                   "topics": TOPICS, "setup": _setup(), "clean": None}, **gym_labs.GYMS}
STEPS = {(lab, f"{t['id']}/{s['id']}"): s for lab, g in GYMS.items() for t in g["topics"] for s in t["steps"]}
SET_UP = set()


BLURB = {"linux": "Move around, files, grep, pipes, permissions", "bash": "Variables, scripts, if, loops",
         "git": "Commits, branches, undo", "docker": "Containerize an app, Compose, debug, CI, push to a registry",
         "containers": "Dockerfiles, layers, non-root", "net": "IPs, DNS, curl, ports, HTTPS",
         "k8s": "Pods, deployments, services, YAML", "security": "Hashes, SSH keys, secrets",
         "backups": "restic, restores, databases", "ci": "YAML, JSON, workflows, tests", "iac": "Ansible and OpenTofu"}
ORDER = ["linux", "bash", "git", "docker", "ci", "k8s", "net", "iac", "containers", "security", "backups"]
KEYS = {"docker": "docker-gym-v3"}


def summary():
    """For the course pages: each lab's gym, its size, and the browser key its progress is kept under."""
    return [{"lab": l, "title": GYMS[l]["title"].replace(" gym", ""), "blurb": BLURB.get(l, ""),
             "steps": sum(len(t["steps"]) for t in GYMS[l]["topics"]),
             "key": KEYS.get(l, "gym-" + l)} for l in ORDER if l in GYMS]


def lab_of(body):
    lab = body.get("lab") or "docker"
    if lab not in GYMS:
        raise KeyError(lab)
    return lab


def public(lab, run_in_lab):
    g = GYMS[lab]
    if g["setup"] and lab not in SET_UP:       # sample files the steps use, made once
        run_in_lab(lab, g["setup"], timeout=60)
        SET_UP.add(lab)
    return {"lab": lab, "title": g["title"], "tagline": g.get("tagline", ""), "key": KEYS.get(lab, "gym-" + lab),
            "labs": {k: v["title"] for k, v in GYMS.items()},
            "topics": [{"id": t["id"], "title": t["title"], "goal": t.get("goal", ""),
                        "steps": [{k: s[k] for k in ("id", "kind", "say", "cmd", "hint", "file")} for s in t["steps"]]} for t in g["topics"]]}


def history(home):
    try:
        with open(os.path.join(home, ".bash_history"), errors="replace") as f:
            return f.readlines()
    except OSError:
        return []


def mark(body, lab_env):
    """Where the lab's history ends right now: a step only counts commands typed after this."""
    _, home = lab_env(lab_of(body))
    return {"n": len(history(home))}


def check(body, run_in_lab, lab_env):
    lab = lab_of(body)
    s = STEPS[(lab, body["id"])]
    _, home = lab_env(lab)
    if s["typed"]:
        lines = history(home)
        since = int(body.get("since") or 0)
        new = lines[since:] if since <= len(lines) else lines[-20:]   # the file got trimmed: look at the end
        r = re.compile(s["typed"])
        if not any(r.search(l.strip()) for l in new):
            return {"ok": False}
    if s["sh"]:
        code, _ = run_in_lab(lab, s["sh"], timeout=90)
        if code != 0:
            return {"ok": False}
    return {"ok": True}


CLEAN = r"""
[ -d gym/notes-app ] && (cd gym/notes-app && docker compose -p notes-app down -v --remove-orphans >/dev/null 2>&1)
ids="$(docker ps -aq --filter name=^gym-)"; [ -n "$ids" ] && docker rm -f $ids >/dev/null
imgs="$(docker images --format '{{.Repository}}:{{.Tag}}' | grep -E '^(notes|localhost:5000/notes|notes-app-app):')"; [ -n "$imgs" ] && docker rmi -f $imgs >/dev/null 2>&1
docker network rm gym-net >/dev/null 2>&1; docker volume rm gym-data >/dev/null 2>&1
docker rmi gym-app:1 gym-app:2 >/dev/null 2>&1
rm -rf gym/notes-app alpine-release gym-app gym-compose
true
"""
GYMS["docker"]["clean"] = CLEAN


def reset(body, run_in_lab):
    lab = lab_of(body)
    g = GYMS[lab]
    code, _ = run_in_lab(lab, g["clean"], timeout=120)
    if g["setup"]:
        run_in_lab(lab, g["setup"], timeout=60)
    return {"ok": code == 0}
