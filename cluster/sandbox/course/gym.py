"""Docker gym: short drills for practising docker commands in the "docker" lab's real terminal.

Each drill is checked one of two ways (or both):
  typed  a regex that one of your recent commands must match (read from the lab's ~/.bash_history,
         which the lab's bash writes after every command), for commands that only show things
  sh     a shell check that must exit 0, run in the docker lab against the lab's Docker engine
Everything the gym makes is named gym-*, so "Clean slate" can remove just that.
"""
import os
import re

D = []


def drill(sec, id, title, task, hint, answer, typed=None, sh=None):
    D.append({"sec": sec, "id": id, "title": title, "task": task, "hint": hint, "answer": answer,
              "typed": typed, "sh": sh})


R = r"(?:^|[;&|]\s*)docker\s+"     # a docker command at the start of a line, or after ; && |

# ---------- warm-up
drill("Warm-up", "version", "Say hello to the engine",
      "Show the version of the Docker client and the engine it talks to.",
      "There's a subcommand literally called version.", "docker version",
      typed=R + r"(version|info)\b")
drill("Warm-up", "pull", "Download an image",
      "Pull the small alpine image without running it.",
      "pull takes an image name.", "docker pull alpine",
      sh="docker image inspect alpine >/dev/null 2>&1")
drill("Warm-up", "images", "See your images",
      "List the images the engine has stored.",
      "Either the short form or docker image ls.", "docker images",
      typed=R + r"(images|image\s+(ls|list))\b")
drill("Warm-up", "hello", "A container that says something",
      "Run alpine once and make it print hello gym. It should exit by itself.",
      "Anything after the image name is the command to run inside it.", "docker run alpine echo hello gym",
      typed=R + r"(container\s+)?run\b.*\balpine\b.*\becho\b")

# ---------- containers
drill("Containers", "web", "Run a web server in the background",
      "Run nginx detached, named gym-web, with its port 80 published on port 8090. Then curl localhost:8090.",
      "-d runs it in the background, --name names it, -p host:container publishes a port.",
      "docker run -d --name gym-web -p 8090:80 nginx",
      sh="[ \"$(docker inspect -f '{{.State.Running}}' gym-web 2>/dev/null)\" = true ] && curl -fs localhost:8090 | grep -qi nginx")
drill("Containers", "ps", "What's running?",
      "List only the running containers.", "Two letters, like the Linux command.", "docker ps",
      typed=R + r"(ps|container\s+(ls|list))\b(?!.*(-a\b|--all))")
drill("Containers", "psa", "Everything, stopped ones too",
      "List all containers, including the ones that already exited (like the hello one).",
      "ps has a flag for all.", "docker ps -a",
      typed=R + r"(ps|container\s+(ls|list))\b.*(\s-a\b|--all|\s-\w*a\w*\b)")
drill("Containers", "logs", "Read the logs",
      "Show gym-web's logs. You should see your curl request in them.",
      "logs takes a container name.", "docker logs gym-web",
      typed=R + r"(container\s+)?logs\b.*\bgym-web\b")
drill("Containers", "tail", "Just the last lines, and keep watching",
      "Show only the last 3 lines of gym-web's logs and keep following new ones. Curl it again in another window if you like, then press Ctrl+C.",
      "--tail N and -f (follow).", "docker logs --tail 3 -f gym-web",
      typed=R + r"(container\s+)?logs\b(?=.*(--tail|-n)\b)(?=.*(\s-f\b|--follow|\s-\w*f\w*\b)).*\bgym-web\b")
drill("Containers", "exec", "Run a command inside",
      "Without opening a shell, run nginx -v inside gym-web.",
      "exec <container> <command>.", "docker exec gym-web nginx -v",
      typed=R + r"(container\s+)?exec\b(?!.*-\w*t).*\bgym-web\b")
drill("Containers", "shell", "Open a shell inside",
      "Open an interactive shell inside gym-web, look around (ls /usr/share/nginx/html), then type exit. The check sees it once you've exited.",
      "-i keeps input open, -t gives you a terminal. nginx has bash and sh.", "docker exec -it gym-web bash",
      typed=R + r"(container\s+)?exec\b.*-\w*(it|ti)\w*\b.*\bgym-web\b.*\b(ba)?sh\b")
drill("Containers", "stop", "Stop it",
      "Stop gym-web (don't remove it).", "stop takes a name.", "docker stop gym-web",
      sh="[ \"$(docker inspect -f '{{.State.Status}}' gym-web 2>/dev/null)\" = exited ]")
drill("Containers", "start", "Start it again",
      "Start the same gym-web container again. Its name, settings and port come back with it.",
      "The opposite of stop.", "docker start gym-web",
      typed=R + r"(container\s+)?start\b.*\bgym-web\b",
      sh="[ \"$(docker inspect -f '{{.State.Running}}' gym-web 2>/dev/null)\" = true ]")
drill("Containers", "restart", "Restart in one go",
      "Restart gym-web with a single command.", "One word.", "docker restart gym-web",
      typed=R + r"(container\s+)?restart\b.*\bgym-web\b")
drill("Containers", "rm", "Remove it",
      "Remove gym-web for good. It's running, so you'll need to stop it first or force it.",
      "rm, with -f to force a running one.", "docker rm -f gym-web",
      typed=R + r"(container\s+)?(rm|remove)\b.*\bgym-web\b",
      sh="! docker inspect gym-web >/dev/null 2>&1")
drill("Containers", "throwaway", "A container that cleans up after itself",
      "Run alpine with uname -a so the container is deleted as soon as it exits.",
      "There's a flag that removes the container when it exits.", "docker run --rm alpine uname -a",
      typed=R + r"(container\s+)?run\b.*--rm\b.*\balpine\b")
drill("Containers", "env", "Pass in a setting",
      "Run alpine detached, named gym-env, running sleep 3600, with the environment variable COLOR=blue. Then prove it with docker exec gym-env env.",
      "-e NAME=value sets an environment variable.", "docker run -d --name gym-env -e COLOR=blue alpine sleep 3600",
      sh="docker inspect -f '{{.State.Running}} {{range .Config.Env}}{{.}} {{end}}' gym-env 2>/dev/null | grep -q '^true .*COLOR=blue'")
drill("Containers", "limits", "Keep it small",
      "Run nginx detached, named gym-small, limited to 64 MB of memory and half a CPU.",
      "--memory 64m and --cpus 0.5.", "docker run -d --name gym-small --memory 64m --cpus 0.5 nginx",
      sh="[ \"$(docker inspect -f '{{.HostConfig.Memory}} {{.HostConfig.NanoCpus}}' gym-small 2>/dev/null)\" = '67108864 500000000' ]")
drill("Containers", "policy", "Come back after a crash",
      "Run nginx detached, named gym-always, with the restart policy unless-stopped.",
      "--restart takes no, on-failure, always or unless-stopped.", "docker run -d --name gym-always --restart unless-stopped nginx",
      sh="[ \"$(docker inspect -f '{{.HostConfig.RestartPolicy.Name}}' gym-always 2>/dev/null)\" = unless-stopped ]")

# ---------- looking inside
drill("Looking inside", "ip", "Find a container's IP",
      "Use inspect to find gym-env's IP address on the default bridge network, and save just the address to ~/answers/gym-ip.txt.",
      "inspect -f '{{...}}' prints just the fields you ask for. The address sits under .NetworkSettings.Networks.",
      "docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' gym-env > ~/answers/gym-ip.txt",
      sh="a=\"$(tr -d ' \\n' < answers/gym-ip.txt 2>/dev/null)\"; [ -n \"$a\" ] && docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}} {{end}}' gym-env | grep -qw \"$a\"")
drill("Looking inside", "stats", "How much is it using?",
      "Show CPU and memory use of your containers once, without the live screen.",
      "stats has a --no-stream flag.", "docker stats --no-stream",
      typed=R + r"(container\s+)?stats\b.*--no-stream")
drill("Looking inside", "top", "Its processes",
      "List the processes running inside gym-small.", "Like the Linux command of the same name.", "docker top gym-small",
      typed=R + r"(container\s+)?top\b.*\bgym-")
drill("Looking inside", "cp", "Copy a file out",
      "Copy /etc/alpine-release out of gym-env into ~/answers/alpine-release, then cat it.",
      "docker cp container:path destination.", "docker cp gym-env:/etc/alpine-release ~/answers/alpine-release",
      sh="grep -q '^[0-9]' answers/alpine-release 2>/dev/null")
drill("Looking inside", "diff", "What changed in it?",
      "Make a file in gym-env (docker exec gym-env touch /tmp/me), then show which files changed in the container compared to its image.",
      "There's a subcommand called diff.", "docker exec gym-env touch /tmp/me && docker diff gym-env",
      typed=R + r"(container\s+)?diff\b.*\bgym-env\b")

# ---------- images
drill("Images", "tag", "Give an image another name",
      "Tag alpine as gym/alpine:v1.", "tag source target.", "docker tag alpine gym/alpine:v1",
      sh="docker image inspect gym/alpine:v1 >/dev/null 2>&1")
drill("Images", "history", "How was it built?",
      "Show the layers (the build history) of the nginx image.", "image history.", "docker history nginx",
      typed=R + r"(image\s+)?history\b.*\bnginx\b")
drill("Images", "build", "Build your own image",
      "Make a folder ~/gym-app with a Dockerfile that starts FROM alpine and has CMD [\"echo\",\"built by me\"]. Build it as gym-app:1.",
      "cd ~/gym-app, write the Dockerfile (nano or printf), then docker build -t name:tag . (note the dot).",
      "mkdir -p ~/gym-app && cd ~/gym-app && printf 'FROM alpine\\nCMD [\"echo\",\"built by me\"]\\n' > Dockerfile && docker build -t gym-app:1 .",
      sh="docker image inspect gym-app:1 >/dev/null 2>&1 && docker run --rm gym-app:1 | grep -q .")
drill("Images", "runbuilt", "Run what you built",
      "Run your gym-app:1 image and see its message.", "Like any other image.", "docker run --rm gym-app:1",
      typed=R + r"(container\s+)?run\b.*\bgym-app:1\b")
drill("Images", "rmi", "Delete an image name",
      "Remove the gym/alpine:v1 tag. (alpine itself stays, because it's the same image under another name.)",
      "rmi, or image rm.", "docker rmi gym/alpine:v1",
      typed=R + r"(rmi|image\s+(rm|remove))\b.*\bgym/alpine:v1\b",
      sh="! docker image inspect gym/alpine:v1 >/dev/null 2>&1 && docker image inspect alpine >/dev/null 2>&1")

# ---------- storage
drill("Storage", "volume", "Make a volume",
      "Create a named volume called gym-data.", "volume create.", "docker volume create gym-data",
      sh="docker volume inspect gym-data >/dev/null 2>&1")
drill("Storage", "persist", "Data that outlives a container",
      "Write the text kept into /data/note.txt in gym-data from one throwaway alpine container, then read it back from a new one.",
      "-v gym-data:/data mounts the volume. Use --rm and sh -c 'echo kept > /data/note.txt'.",
      "docker run --rm -v gym-data:/data alpine sh -c 'echo kept > /data/note.txt' && docker run --rm -v gym-data:/data alpine cat /data/note.txt",
      sh="docker run --rm -v gym-data:/data alpine cat /data/note.txt 2>/dev/null | grep -q kept")
drill("Storage", "bind", "Serve your own folder",
      "Make ~/site/index.html containing my page, then run nginx detached, named gym-site, on port 8091, with ~/site bind-mounted at /usr/share/nginx/html. curl localhost:8091 should show my page.",
      "-v \"$HOME/site\":/usr/share/nginx/html (a bind mount needs a full path).",
      "mkdir -p ~/site && echo 'my page' > ~/site/index.html && docker run -d --name gym-site -p 8091:80 -v \"$HOME/site\":/usr/share/nginx/html nginx",
      sh="docker inspect -f '{{range .Mounts}}{{.Type}} {{end}}' gym-site 2>/dev/null | grep -q bind && curl -fs localhost:8091 | grep -qi 'my page'")

# ---------- networks
drill("Networks", "net", "Make a network",
      "Create a user-defined bridge network called gym-net.", "network create.", "docker network create gym-net",
      sh="docker network inspect gym-net >/dev/null 2>&1")
drill("Networks", "dns", "Find each other by name",
      "Run nginx detached, named gym-api, on gym-net. Then from a throwaway busybox on gym-net, wget -qO- http://gym-api.",
      "--network gym-net on both. On your own network, Docker's DNS turns names into addresses.",
      "docker run -d --name gym-api --network gym-net nginx && docker run --rm --network gym-net busybox wget -qO- http://gym-api",
      sh="docker run --rm --network gym-net busybox wget -qO- -T 5 http://gym-api 2>/dev/null | grep -qi nginx")
drill("Networks", "connect", "Join a second network",
      "Connect the running gym-env container to gym-net too, then list gym-net's containers with network inspect.",
      "network connect <network> <container>.", "docker network connect gym-net gym-env && docker network inspect gym-net",
      sh="docker inspect -f '{{range $k, $v := .NetworkSettings.Networks}}{{$k}} {{end}}' gym-env 2>/dev/null | grep -qw gym-net")
drill("Networks", "port", "Which ports are published?",
      "Show the published ports of gym-site.", "There's a subcommand called port.", "docker port gym-site",
      typed=R + r"(container\s+)?port\b.*\bgym-site\b")

# ---------- compose
drill("Compose", "up", "Start an app from a file",
      "In ~/gym-compose, write a compose.yaml with one service, web, using nginx and publishing 8092:80. Start it in the background, then curl localhost:8092.",
      "services: web: image: nginx, ports: [\"8092:80\"]. Then docker compose up -d.",
      "mkdir -p ~/gym-compose && cd ~/gym-compose && printf 'services:\\n  web:\\n    image: nginx\\n    ports: [\"8092:80\"]\\n' > compose.yaml && docker compose up -d",
      sh="curl -fs localhost:8092 | grep -qi nginx && docker ps --filter label=com.docker.compose.project=gym-compose -q | grep -q .")
drill("Compose", "cps", "See the app's containers and logs",
      "From ~/gym-compose, list the app's containers and then show its logs.",
      "Most docker commands have a compose version: ps, logs.", "docker compose ps && docker compose logs",
      typed=R + r"compose\b.*\blogs\b")
drill("Compose", "scale", "More copies",
      "Run 3 copies of a service. Add a second service, echo, using traefik/whoami (no ports), then docker compose up -d --scale echo=3.",
      "Add  echo:  with  image: traefik/whoami  under services, then --scale echo=3.",
      "cd ~/gym-compose && printf '  echo:\\n    image: traefik/whoami\\n' >> compose.yaml && docker compose up -d --scale echo=3",
      sh="[ \"$(docker ps -q --filter label=com.docker.compose.project=gym-compose --filter label=com.docker.compose.service=echo | wc -l)\" -ge 3 ]")
drill("Compose", "down", "Take it all down",
      "Stop and remove the whole compose app with one command.", "The opposite of up.", "cd ~/gym-compose && docker compose down",
      typed=R + r"compose\b.*\bdown\b",
      sh="[ -z \"$(docker ps -aq --filter label=com.docker.compose.project=gym-compose)\" ]")

# ---------- cleaning up
drill("Cleaning up", "df", "How much space is Docker using?",
      "Show Docker's disk use: images, containers, volumes and build cache.", "system df.", "docker system df",
      typed=R + r"system\s+df\b")
drill("Cleaning up", "prune", "Sweep up stopped containers",
      "Remove every stopped container in one go (say y when it asks).", "container prune.", "docker container prune",
      typed=R + r"container\s+prune\b",
      sh="[ -z \"$(docker ps -aq --filter status=exited --filter status=created)\" ]")
drill("Cleaning up", "stopall", "Stop everything at once",
      "Stop every running container with one line, by feeding docker ps -q into docker stop.",
      "$( ) puts one command's output into another.", "docker stop $(docker ps -q)",
      typed=R + r"(container\s+)?stop\b.*\$\(\s*docker\s+(ps|container\s+ls)\b.*-\w*q")

IDS = {d["id"]: d for d in D}


def public():
    return [{k: d[k] for k in ("sec", "id", "title", "task", "hint", "answer")} for d in D]


def typed_ok(home, rx):
    try:
        with open(os.path.join(home, ".bash_history"), errors="replace") as f:
            lines = f.readlines()[-600:]
    except OSError:
        return False
    r = re.compile(rx)
    return any(r.search(l.strip()) for l in lines)


def check(body, run_in_lab, lab_env):
    d = IDS[body["id"]]
    _, home = lab_env("docker")
    if d["typed"] and not typed_ok(home, d["typed"]):
        return {"ok": False, "msg": "Not yet: I haven't seen that command in the terminal. Run it, then check again."}
    if d["sh"]:
        code, out = run_in_lab("docker", d["sh"], timeout=40)
        if code != 0:
            return {"ok": False, "msg": "Not yet: the engine doesn't look right for this one. Read the task again, or tap Hint."}
    return {"ok": True, "msg": "Done."}


CLEAN = r"""
docker compose -p gym-compose down -v --remove-orphans >/dev/null 2>&1
ids="$(docker ps -aq --filter name=^gym-)"; [ -n "$ids" ] && docker rm -f $ids >/dev/null
docker network rm gym-net >/dev/null 2>&1
docker volume rm gym-data >/dev/null 2>&1
docker rmi gym/alpine:v1 gym-app:1 >/dev/null 2>&1
rm -f answers/gym-ip.txt answers/alpine-release
true
"""


def reset(body, run_in_lab):
    code, out = run_in_lab("docker", CLEAN, timeout=90)
    return {"ok": code == 0}
