"""Docker gym: learn docker by doing, one tiny step at a time, in the docker lab's real terminal.

Each topic is a short chain of steps that build on each other:
  show  a few words on what it is, and the exact command to type
  try   "your turn": a small change on what you just did, with a hint and the answer hidden
A step is checked one of two ways (or both), and the page polls so it moves on by itself:
  typed  a regex one of your commands must match, counting only commands typed since the step
         opened (read from the lab's ~/.bash_history, which its bash writes after every command)
  sh     a shell check that must exit 0, run in the docker lab against the lab's Docker engine
Everything the gym makes is named gym-*, so "Clean slate" can remove just that.
"""
import os
import re

R = r"(?:^|[;&|]\s*)docker\s+"     # a docker command at the start of a line, or after ; && |


def S(id, kind, say, cmd, typed=None, sh=None, hint=None, file=None):
    return {"id": id, "kind": kind, "say": say, "cmd": cmd, "typed": typed, "sh": sh, "hint": hint, "file": file}


TOPICS = [
  {"id": "first", "title": "First steps", "steps": [
    S("version", "show", "Docker has two parts: the **client** (the `docker` command you type) and the **engine** (the program that actually runs containers). This shows both.",
      "docker version", typed=R + r"(version|info)\b"),
    S("hello", "show", "`run` starts a **container** (a program in its own little box) from an **image** (the packed-up program). If the image isn't here yet, Docker downloads it first.",
      "docker run hello-world", typed=R + r"run\b.*\bhello-world\b"),
    S("psa", "show", "`ps` lists containers. `-a` means *all*, including stopped ones. hello-world printed its message and stopped, so its STATUS says Exited.",
      "docker ps -a", typed=R + r"(ps|container\s+ls)\b.*(\s-a\b|--all)"),
    S("images", "show", "Images are the programs Docker has downloaded. hello-world is in the list now.",
      "docker images", typed=R + r"(images|image\s+ls)\b"),
    S("echo", "show", "`alpine` is a tiny Linux. Anything you write after the image name is the command to run inside it.",
      "docker run alpine echo hi", typed=R + r"run\b.*\balpine\s+echo\b"),
    S("echo-me", "try", "**Your turn:** make alpine print your own name.",
      "docker run alpine echo Grayson", typed=R + r"run\b.*\balpine\s+echo\s+\S", hint="Same as before, just change what comes after echo."),
    S("ls", "show", "Containers have their own files. This lists the folders inside an alpine container.",
      "docker run alpine ls /", typed=R + r"run\b.*\balpine\s+ls\b"),
    S("release", "try", "**Your turn:** run alpine with the command `cat /etc/alpine-release` to see which version it is.",
      "docker run alpine cat /etc/alpine-release", typed=R + r"run\b.*\balpine\s+cat\s+/etc/alpine-release", hint="docker run alpine, then the command."),
  ]},
  {"id": "background", "title": "Keep it running", "steps": [
    S("run-d", "show", "`nginx` is a web server, so it keeps running instead of stopping. `-d` runs it in the background so you get your terminal back. `--name` gives it a name you pick.",
      "docker run -d --name gym-web nginx", sh="[ \"$(docker inspect -f '{{.State.Running}}' gym-web 2>/dev/null)\" = true ]"),
    S("ps", "show", "Without `-a`, `ps` shows only running containers. gym-web is there, STATUS says Up.",
      "docker ps", typed=R + r"(ps|container\s+ls)\b"),
    S("logs", "show", "`logs` shows everything a container has printed.",
      "docker logs gym-web", typed=R + r"(container\s+)?logs\b.*\bgym-web\b"),
    S("stop", "show", "`stop` stops it. The container still exists, it's just not running.",
      "docker stop gym-web", sh="[ \"$(docker inspect -f '{{.State.Status}}' gym-web 2>/dev/null)\" = exited ]"),
    S("ps-stopped", "show", "Now plain `docker ps` won't show it, but `docker ps -a` will, as Exited.",
      "docker ps -a", typed=R + r"(ps|container\s+ls)\b.*(\s-a\b|--all)"),
    S("start", "show", "`start` brings the same container back, with the same name and settings.",
      "docker start gym-web", sh="[ \"$(docker inspect -f '{{.State.Running}}' gym-web 2>/dev/null)\" = true ]"),
    S("web2", "try", "**Your turn:** start a second nginx in the background, named `gym-web2`.",
      "docker run -d --name gym-web2 nginx", sh="[ \"$(docker inspect -f '{{.State.Running}}' gym-web2 2>/dev/null)\" = true ]",
      hint="Same as the first step of this topic, with the new name."),
    S("rm-f", "show", "`rm` deletes a container. `-f` forces it, even if it's running.",
      "docker rm -f gym-web2", sh="! docker inspect gym-web2 >/dev/null 2>&1"),
    S("stop-rm", "try", "**Your turn:** delete gym-web the polite way: `stop` it first, then `rm` it (no -f).",
      "docker stop gym-web\ndocker rm gym-web", typed=R + r"(container\s+)?rm\b(?!.*-f).*\bgym-web\b", sh="! docker inspect gym-web >/dev/null 2>&1",
      hint="Two commands, one after the other."),
  ]},
  {"id": "ports", "title": "Ports", "steps": [
    S("p", "show", "A container has its own network, so you can't reach its web server yet. `-p 8090:80` connects port **8090** on this computer to port **80** inside the container.",
      "docker run -d --name gym-site -p 8090:80 nginx", sh="[ \"$(docker inspect -f '{{.State.Running}}' gym-site 2>/dev/null)\" = true ] && docker port gym-site | grep -q 8090"),
    S("curl", "show", "`curl` fetches a web page right in the terminal. You'll see the HTML of nginx's welcome page.",
      "curl localhost:8090", typed=r"\bcurl\b.*:8090"),
    S("port", "show", "`docker port` lists which ports a container has published.",
      "docker port gym-site", typed=R + r"(container\s+)?port\b.*\bgym-site\b"),
    S("site2", "try", "**Your turn:** run another nginx named `gym-site2` on port **8091**, then curl it.",
      "docker run -d --name gym-site2 -p 8091:80 nginx\ncurl localhost:8091", typed=r"\bcurl\b.*:8091", sh="curl -fs localhost:8091 | grep -qi nginx",
      hint="Copy the first command of this topic and change the name and the first number."),
    S("logs2", "show", "Every visit shows up as a line in the logs. You'll see your curl.",
      "docker logs gym-site2", typed=R + r"(container\s+)?logs\b.*\bgym-site2\b"),
    S("rm-both", "try", "**Your turn:** delete gym-site and gym-site2 with one command. (`rm -f` takes more than one name.)",
      "docker rm -f gym-site gym-site2", sh="! docker inspect gym-site >/dev/null 2>&1 && ! docker inspect gym-site2 >/dev/null 2>&1",
      hint="docker rm -f, then both names with a space between."),
  ]},
  {"id": "inside", "title": "Inside a container", "steps": [
    S("box", "show", "`sleep 3600` keeps this alpine running for an hour, so there's time to go inside it.",
      "docker run -d --name gym-box alpine sleep 3600", sh="[ \"$(docker inspect -f '{{.State.Running}}' gym-box 2>/dev/null)\" = true ]"),
    S("exec", "show", "`exec` runs a command in a container that's already running.",
      "docker exec gym-box ls /", typed=R + r"(container\s+)?exec\b.*\bgym-box\s+ls\b"),
    S("exec-os", "try", "**Your turn:** use exec to show the file `/etc/os-release` inside gym-box.",
      "docker exec gym-box cat /etc/os-release", typed=R + r"(container\s+)?exec\b.*\bgym-box\s+cat\s+/etc/os-release",
      hint="Like the last step, but the command is cat and the file."),
    S("shell", "show", "`-it` gives you a live shell inside. Your prompt changes to `/ #`. Type `ls`, look around, then type `exit` to come back. (It counts once you're back.)",
      "docker exec -it gym-box sh", typed=R + r"(container\s+)?exec\b.*-\w*(it|ti)\w*\b.*\bgym-box\s+(ba)?sh\b"),
    S("touch", "try", "**Your turn:** make an empty file `/tmp/hello` inside gym-box (the command is `touch /tmp/hello`).",
      "docker exec gym-box touch /tmp/hello", sh="docker exec gym-box test -f /tmp/hello", hint="exec, the container name, then the command."),
    S("diff", "show", "`diff` lists files that changed in a container since it started. Your /tmp/hello is in there.",
      "docker diff gym-box", typed=R + r"(container\s+)?diff\b.*\bgym-box\b"),
    S("cp", "show", "`cp` copies files out of a container (or into it). This copies one file to your home folder.",
      "docker cp gym-box:/etc/alpine-release ~/alpine-release", sh="grep -q '^[0-9]' alpine-release 2>/dev/null"),
    S("cat", "show", "It's a normal file on this computer now.",
      "cat ~/alpine-release", typed=r"\bcat\b.*alpine-release"),
    S("rm-box", "try", "**Your turn:** delete gym-box.",
      "docker rm -f gym-box", sh="! docker inspect gym-box >/dev/null 2>&1", hint="It's running, so use -f."),
  ]},
  {"id": "settings", "title": "Settings", "steps": [
    S("rm-flag", "show", "`--rm` deletes the container as soon as it stops: good for quick one-offs. `env` prints its **environment variables** (settings a program reads).",
      "docker run --rm alpine env", typed=R + r"run\b.*--rm\b.*\balpine\s+env\b"),
    S("e", "show", "`-e` adds a variable. Look for COLOR=blue in the list.",
      "docker run --rm -e COLOR=blue alpine env", typed=R + r"run\b.*-e\s+COLOR=\S+.*\balpine\b"),
    S("e-me", "try", "**Your turn:** set `NAME` to your name and print just that with `sh -c 'echo $NAME'`.",
      "docker run --rm -e NAME=Grayson alpine sh -c 'echo $NAME'", typed=R + r"run\b.*-e\s+NAME=\S+.*\balpine\b.*echo",
      hint="Put -e NAME=... before alpine, and the sh -c part after it."),
    S("memory", "show", "`--memory` caps how much memory it can use, so one container can't eat the whole computer.",
      "docker run -d --name gym-small --memory 64m nginx", sh="[ \"$(docker inspect -f '{{.HostConfig.Memory}}' gym-small 2>/dev/null)\" = 67108864 ]"),
    S("stats", "show", "`stats` shows how much each container is using. `--no-stream` prints it once instead of a live screen.",
      "docker stats --no-stream", typed=R + r"(container\s+)?stats\b.*--no-stream"),
    S("restart", "show", "A **restart policy** tells Docker to start it again if it crashes or the computer reboots.",
      "docker run -d --name gym-always --restart unless-stopped nginx", sh="[ \"$(docker inspect -f '{{.HostConfig.RestartPolicy.Name}}' gym-always 2>/dev/null)\" = unless-stopped ]"),
    S("clean", "try", "**Your turn:** delete gym-small and gym-always with one command.",
      "docker rm -f gym-small gym-always", sh="! docker inspect gym-small >/dev/null 2>&1 && ! docker inspect gym-always >/dev/null 2>&1",
      hint="rm -f takes more than one name."),
  ]},
  {"id": "build", "title": "Build an image", "steps": [
    S("dir", "show", "Make a folder for your image and go into it.",
      "mkdir -p ~/gym-app && cd ~/gym-app", sh="test -d gym-app"),
    S("from", "show", "A **Dockerfile** is the recipe for an image. `FROM` picks the image to start from.",
      "echo 'FROM alpine' > Dockerfile", sh="grep -q '^FROM' gym-app/Dockerfile"),
    S("cmd", "show", "`>>` adds a line to the file. `CMD` is what runs when a container starts.",
      "echo 'CMD [\"echo\", \"hello from my image\"]' >> Dockerfile", sh="grep -q '^CMD' gym-app/Dockerfile"),
    S("look", "show", "Look at your recipe: two lines.",
      "cat Dockerfile", typed=r"\bcat\b.*Dockerfile"),
    S("build", "show", "`build` makes the image. `-t` names it (name:version). The `.` at the end means \"the Dockerfile in this folder\".",
      "docker build -t gym-app:1 .", sh="docker image inspect gym-app:1 >/dev/null 2>&1"),
    S("run", "show", "Run your own image like any other.",
      "docker run --rm gym-app:1", typed=R + r"run\b.*\bgym-app:1\b"),
    S("v2", "try", "**Your turn:** change the message (open the file with `nano Dockerfile`, edit, Ctrl+O Enter Ctrl+X), build it as **gym-app:2**, and run it.",
      "nano Dockerfile\ndocker build -t gym-app:2 .\ndocker run --rm gym-app:2",
      sh="docker image inspect gym-app:2 >/dev/null 2>&1 && [ \"$(docker run --rm gym-app:2)\" != \"$(docker run --rm gym-app:1)\" ]",
      hint="Change the words inside the quotes after echo, then build with the new tag :2."),
    S("both", "show", "Both versions are stored side by side.",
      "docker images gym-app", typed=R + r"(images|image\s+ls)\b.*\bgym-app\b"),
  ]},
  {"id": "volumes", "title": "Keep data", "steps": [
    S("temp", "show", "A container's files disappear when the container is deleted. Write a note in one:",
      "docker run --name gym-temp alpine sh -c 'echo hi > /note.txt'", sh="docker inspect gym-temp >/dev/null 2>&1"),
    S("gone", "show", "Delete it, and the note is gone with it.",
      "docker rm gym-temp", sh="! docker inspect gym-temp >/dev/null 2>&1"),
    S("create", "show", "A **volume** is storage that lives outside any container.",
      "docker volume create gym-data", sh="docker volume inspect gym-data >/dev/null 2>&1"),
    S("write", "show", "`-v gym-data:/data` plugs the volume in at the folder /data. Write a note there:",
      "docker run --rm -v gym-data:/data alpine sh -c 'echo kept > /data/note.txt'", sh="docker run --rm -v gym-data:/data alpine grep -q kept /data/note.txt"),
    S("read", "show", "A brand-new container still sees it.",
      "docker run --rm -v gym-data:/data alpine cat /data/note.txt", typed=R + r"run\b.*-v\s+gym-data:/data.*\bcat\b"),
    S("append", "try", "**Your turn:** add a second line, `still here`, to /data/note.txt (`>>` adds), then read it back.",
      "docker run --rm -v gym-data:/data alpine sh -c 'echo still here >> /data/note.txt'\ndocker run --rm -v gym-data:/data alpine cat /data/note.txt",
      sh="docker run --rm -v gym-data:/data alpine grep -q 'still here' /data/note.txt", hint="Like the write step, with >> and the new words."),
    S("ls", "show", "List your volumes.",
      "docker volume ls", typed=R + r"volume\s+(ls|list)\b"),
  ]},
  {"id": "networks", "title": "Networks", "steps": [
    S("create", "show", "A **network** lets containers talk to each other.",
      "docker network create gym-net", sh="docker network inspect gym-net >/dev/null 2>&1"),
    S("api", "show", "Start a web server on that network.",
      "docker run -d --name gym-api --network gym-net nginx", sh="[ \"$(docker inspect -f '{{.State.Running}}' gym-api 2>/dev/null)\" = true ]"),
    S("byname", "show", "Containers on the same network find each other **by name**. `wget -qO-` fetches a page, like curl.",
      "docker run --rm --network gym-net alpine wget -qO- http://gym-api", typed=R + r"run\b.*--network\s+gym-net\b.*\bgym-api\b"),
    S("api2", "try", "**Your turn:** start an nginx named `gym-api2` on gym-net, then fetch it by name the same way.",
      "docker run -d --name gym-api2 --network gym-net nginx\ndocker run --rm --network gym-net alpine wget -qO- http://gym-api2",
      sh="docker run --rm --network gym-net alpine wget -qO- -T 5 http://gym-api2 2>/dev/null | grep -qi nginx", typed=r"wget\b.*gym-api2",
      hint="Two commands: the api step with the new name, then the fetch step with the new name."),
    S("inspect", "show", "`network inspect` shows both containers on it, with their addresses.",
      "docker network inspect gym-net", typed=R + r"network\s+inspect\b.*\bgym-net\b"),
    S("clean", "try", "**Your turn:** delete gym-api and gym-api2, then the network (`docker network rm gym-net`).",
      "docker rm -f gym-api gym-api2\ndocker network rm gym-net", sh="! docker network inspect gym-net >/dev/null 2>&1",
      hint="A network can only be removed once nothing is using it."),
  ]},
  {"id": "compose", "title": "Compose", "steps": [
    S("dir", "show", "**Compose** starts containers from a file, so you don't retype long commands. Make a folder for it:",
      "mkdir -p ~/gym-compose && cd ~/gym-compose", sh="test -d gym-compose"),
    S("file", "show", "Open a new file, type the lines below (2 spaces per step in, never tabs), then save with **Ctrl+O**, **Enter**, and leave with **Ctrl+X**. It says the same as `docker run -p 8092:80 nginx`.",
      "nano compose.yaml", sh="cd gym-compose && docker compose config 2>/dev/null | grep -q 8092",
      file="services:\n  web:\n    image: nginx\n    ports:\n      - \"8092:80\""),
    S("up", "show", "`up -d` starts everything in the file, in the background.",
      "docker compose up -d", sh="curl -fs localhost:8092 | grep -qi nginx"),
    S("curl", "show", "It's up on the port from the file.",
      "curl localhost:8092", typed=r"\bcurl\b.*:8092"),
    S("ps", "show", "`docker compose ps` lists just this app's containers.",
      "docker compose ps", typed=R + r"compose\b.*\bps\b"),
    S("port", "try", "**Your turn:** change the port in compose.yaml to **8093**, run `docker compose up -d` again, and curl 8093.",
      "nano compose.yaml\ndocker compose up -d\ncurl localhost:8093", sh="curl -fs localhost:8093 | grep -qi nginx", typed=r"\bcurl\b.*:8093",
      hint="Only the first number changes: \"8093:80\". up -d again swaps the container for you."),
    S("down", "show", "`down` stops and deletes everything the file started.",
      "docker compose down", sh="[ -z \"$(docker ps -aq --filter label=com.docker.compose.project=gym-compose)\" ]"),
  ]},
  {"id": "cleanup", "title": "Clean up", "steps": [
    S("df", "show", "How much space is Docker using? Images, containers, volumes and build cache.",
      "docker system df", typed=R + r"system\s+df\b"),
    S("prune", "show", "Delete every stopped container at once. `-f` skips the \"are you sure?\".",
      "docker container prune -f", sh="[ -z \"$(docker ps -aq --filter status=exited --filter status=created)\" ]"),
    S("rmi", "show", "`rmi` deletes an image.",
      "docker rmi gym-app:1", sh="! docker image inspect gym-app:1 >/dev/null 2>&1"),
    S("rmi2", "try", "**Your turn:** delete gym-app:2 too.",
      "docker rmi gym-app:2", sh="! docker image inspect gym-app:2 >/dev/null 2>&1", hint="Same as before with :2."),
    S("vol", "try", "**Your turn:** delete the gym-data volume (`volume rm`).",
      "docker volume rm gym-data", sh="! docker volume inspect gym-data >/dev/null 2>&1", hint="docker volume rm, then its name."),
  ]},
]

import gym_labs  # noqa: E402  the other labs' gyms

GYMS = {"docker": {"title": "Docker gym", "topics": TOPICS, "setup": "", "clean": None}, **gym_labs.GYMS}
STEPS = {(lab, f"{t['id']}/{s['id']}"): s for lab, g in GYMS.items() for t in g["topics"] for s in t["steps"]}
SET_UP = set()


BLURB = {"linux": "Move around, files, grep, pipes, permissions", "bash": "Variables, scripts, if, loops",
         "git": "Commits, branches, undo", "docker": "Run, ports, volumes, networks, Compose",
         "containers": "Dockerfiles, layers, non-root", "net": "IPs, DNS, curl, ports, HTTPS",
         "k8s": "Pods, deployments, services, YAML", "security": "Hashes, SSH keys, secrets",
         "backups": "restic, restores, databases", "ci": "YAML, JSON, workflows, tests", "iac": "Ansible and OpenTofu"}
ORDER = ["linux", "bash", "git", "net", "docker", "containers", "k8s", "ci", "iac", "security", "backups"]


def summary():
    """For the course pages: each lab's gym, its size, and the browser key its progress is kept under."""
    return [{"lab": l, "title": GYMS[l]["title"].replace(" gym", ""), "blurb": BLURB.get(l, ""),
             "steps": sum(len(t["steps"]) for t in GYMS[l]["topics"]),
             "key": "docker-gym-v2" if l == "docker" else "gym-" + l} for l in ORDER if l in GYMS]


def lab_of(body):
    lab = body.get("lab") or "docker"
    if lab not in GYMS:
        raise KeyError(lab)
    return lab


def public(lab, run_in_lab):
    g = GYMS[lab]
    if g["setup"] and lab not in SET_UP:       # sample files the steps use (~/gym-files), made once
        run_in_lab(lab, g["setup"], timeout=60)
        SET_UP.add(lab)
    return {"lab": lab, "title": g["title"], "labs": {k: v["title"] for k, v in GYMS.items()},
            "topics": [{"id": t["id"], "title": t["title"],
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
        code, _ = run_in_lab(lab, s["sh"], timeout=60)
        if code != 0:
            return {"ok": False}
    return {"ok": True}


CLEAN = r"""
docker compose -p gym-compose down -v --remove-orphans >/dev/null 2>&1
ids="$(docker ps -aq --filter name=^gym-)"; [ -n "$ids" ] && docker rm -f $ids >/dev/null
docker network rm gym-net >/dev/null 2>&1
docker volume rm gym-data >/dev/null 2>&1
docker rmi gym-app:1 gym-app:2 >/dev/null 2>&1
rm -rf alpine-release gym-app gym-compose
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
