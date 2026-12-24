# Python for DevOps
Examples to run are in ~/examples, your own scripts go in ~/scripts, data is in ~/data. Edit with nano (Ctrl+O saves, Ctrl+X quits). Run a script from your home folder with python3 scripts/name.py.

## Describe a server
Write ~/scripts/server.py. Put `pi5` in a variable called `name` and `8` in one called `ram_gb`, then print this line with an f-string: `pi5 has 8 GB of RAM`
hint: nano scripts/server.py, then python3 scripts/server.py
hint: print(f"{name} has {ram_gb} GB of RAM")
check: python3 "$SANDBOX/envs/python/check.py" server
solve: cp "$SANDBOX/envs/python/solutions/server.py" scripts/

## Fix the type error
scripts/uptime.py should print `Up for 120 hours`, but it crashes. Read the last line of the error, then fix the script. Keep the `* 24`.
hint: python3 scripts/uptime.py
hint: "5" in quotes is text, 5 is a number. And + can't join text to a number: use an f-string.
check: python3 "$SANDBOX/envs/python/check.py" uptime
solve: cp "$SANDBOX/envs/python/solutions/uptime.py" scripts/

## Which services are down?
Finish scripts/down.py: loop over the list and print the name of each service that is down, one per line.
hint: Start with: for s in services:
hint: Inside the loop: if not s["up"]: and under that, print(s["name"])
check: python3 "$SANDBOX/envs/python/check.py" down
solve: cp "$SANDBOX/envs/python/solutions/down.py" scripts/

## Write is_valid_port
Write ~/scripts/ports.py with a function `is_valid_port(n)` that returns True for 1 to 65535 and False for anything else. Importing the file must not print anything, so put any try-outs under `if __name__ == "__main__":`.
hint: def is_valid_port(n): and on the next line, indented, a return
hint: Python lets you write 1 <= n <= 65535
check: python3 "$SANDBOX/envs/python/check.py" ports
solve: cp "$SANDBOX/envs/python/solutions/ports.py" scripts/

## Count the status codes
Write ~/scripts/codes.py. It reads data/access.log and prints each status code with how many times it appears, like `200 11`, one per line, lowest code first.
hint: Each line splits into five parts: ip, method, path, status, ms = line.split()
hint: Count with Counter from collections, then loop over sorted(counts.items())
check: python3 "$SANDBOX/envs/python/check.py" codes
solve: cp "$SANDBOX/envs/python/solutions/codes.py" scripts/

## Find the slowest request
Write ~/scripts/slowest.py. The last column of data/access.log is how many milliseconds the page took. Print the path and time of the slowest request, like `/page 123`.
hint: Remember the biggest one so far in a variable, and compare each line to it
hint: line.split() gives text. Turn it into a number with int(ms) before comparing.
check: python3 "$SANDBOX/envs/python/check.py" slowest
solve: cp "$SANDBOX/envs/python/solutions/slowest.py" scripts/

## Fail loudly and clearly
Write ~/scripts/readport.py. It takes a JSON file's path as its argument and prints the `port` inside. If the file is missing: a message on stderr and exit code 2. If it isn't valid JSON: a message on stderr and exit code 3. No tracebacks.
hint: Look at examples/sturdy.py: it does nearly the same job
hint: except FileNotFoundError: then print("...", file=sys.stderr) and sys.exit(2)
hint: The other exception is json.JSONDecodeError
check: python3 "$SANDBOX/envs/python/check.py" readport
solve: cp "$SANDBOX/envs/python/solutions/readport.py" scripts/

## List the public services
Write ~/scripts/public.py. It reads data/services.json and writes the names of the services where `public` is true to answers/public.json, as a sorted JSON list.
hint: json.load(f)["services"] is a list of dictionaries
hint: sorted(s["name"] for s in services if s["public"])
hint: Write it with json.dump(names, f), with the file opened with "w"
check: python3 "$SANDBOX/envs/python/check.py" public
solve: cp "$SANDBOX/envs/python/solutions/public.py" scripts/

## Bump an image tag
Write ~/scripts/bump.py. `python3 scripts/bump.py 1.5.0` changes the image tag in data/app.yaml to 1.5.0 and leaves everything else alone. Many deploy pipelines do exactly this.
hint: yaml.safe_load(f) gives nested dictionaries and lists
hint: The image is at doc["spec"]["template"]["spec"]["containers"][0]["image"]
hint: image.rsplit(":", 1)[0] is the name without its tag. Save with yaml.safe_dump(doc, f, sort_keys=False).
check: python3 "$SANDBOX/envs/python/check.py" bump
solve: cp "$SANDBOX/envs/python/solutions/bump.py" scripts/

## Build a disk check tool
Write ~/scripts/diskcheck.py with argparse: a path (default /) and a `--warn` option (a whole number, default 80). Print how full the disk is, like `/ is 43% full`. Exit 1 if it is at or over --warn, otherwise 0.
hint: examples/hostinfo.py shows argparse, examples/disk.py shows shutil.disk_usage
hint: parser.add_argument("--warn", type=int, default=80)
hint: Finish with sys.exit(1 if percent >= args.warn else 0)
check: python3 "$SANDBOX/envs/python/check.py" diskcheck
solve: cp "$SANDBOX/envs/python/solutions/diskcheck.py" scripts/

## Run a pipeline step
Write ~/scripts/step.py. It runs the command you give it, like `python3 scripts/step.py ls /tmp`, then prints `OK`, or `FAILED (code)` if the command failed. It must exit with the same code as the command.
hint: sys.argv[1:] is the command as a list, ready for subprocess.run
hint: subprocess.run(sys.argv[1:]).returncode is the exit code
check: python3 "$SANDBOX/envs/python/check.py" step
solve: cp "$SANDBOX/envs/python/solutions/step.py" scripts/

## Write a health checker
Write ~/scripts/health.py. It takes one or more addresses and prints `ADDRESS up` or `ADDRESS DOWN` for each. Give every request a timeout of a few seconds. Exit 1 if any address is down.
hint: Try it on the practice API: python3 api/fakeapi.py & then python3 scripts/health.py http://localhost:8195/health
hint: urllib.request.urlopen(url, timeout=3) raises an OSError when anything goes wrong
hint: Put try/except inside the loop, so one dead address doesn't stop the rest
check: python3 "$SANDBOX/envs/python/check.py" health
solve: cp "$SANDBOX/envs/python/solutions/health.py" scripts/

## Try again, politely
Write ~/scripts/retry.py. It gets the address you give it, trying up to 5 times with a short, growing wait in between, and prints the answer. If every try fails, exit with an error. The practice API's /flaky page fails twice, then works.
hint: for attempt in range(5): with try/except inside
hint: time.sleep(0.2 * 2 ** attempt) waits 0.2, 0.4, 0.8... seconds
hint: On success print and sys.exit(0). After the loop, sys.exit(1).
check: python3 "$SANDBOX/envs/python/check.py" retry
solve: cp "$SANDBOX/envs/python/solutions/retry.py" scripts/

## Set up a project
Make a folder ~/project with a virtual environment at ~/project/.venv. Install the package `tabulate` in it, and write the exact version into ~/project/requirements.txt.
hint: mkdir -p project && python3 -m venv project/.venv
hint: project/.venv/bin/pip install tabulate
hint: project/.venv/bin/pip freeze > project/requirements.txt
check: python3 "$SANDBOX/envs/python/check.py" project
solve: mkdir -p project && python3 -m venv project/.venv && project/.venv/bin/pip install -q tabulate && project/.venv/bin/pip freeze > project/requirements.txt

## Catch the version bug
newest() in ~/versions/versions.py says 1.9.7 is newer than 1.10.0. First write ~/versions/test_versions.py with a test that fails because of it. Then fix newest() until pytest is green.
hint: from versions import newest, then def test_...(): with an assert. Run it with: pytest versions
hint: As text, "1.9.7" is bigger than "1.10.0" because 9 comes after 1. Compare lists of numbers instead.
hint: max(versions, key=lambda v: [int(n) for n in v.split(".")])
check: python3 "$SANDBOX/envs/python/check.py" versions
solve: cp "$SANDBOX/envs/python/solutions/versions.py" "$SANDBOX/envs/python/solutions/test_versions.py" versions/

## Build a service with health and metrics
Write ~/scripts/service.py, a web service on the port in `$PORT` (8195 if it isn't set). /healthz answers `ok`. /metrics has a line `app_requests_total N` that goes up with every request. Anything else is a 404.
hint: Start from examples/exporter.py: cp examples/exporter.py scripts/service.py
hint: Rename the metric, then test it: PORT=8195 python3 scripts/service.py & and curl localhost:8195/metrics
check: python3 "$SANDBOX/envs/python/check.py" service
solve: cp "$SANDBOX/envs/python/solutions/service.py" scripts/

## Report the restarting pods
Write ~/scripts/restarts.py. It reads `kubectl get pods -A -o json` from a pipe and prints `COUNT namespace/name` for every pod that has restarted, most restarts first. Add up all of a pod's containers. A pending pod may have no containerStatuses at all.
hint: Test on saved data: python3 scripts/restarts.py < data/pods.json
hint: json.load(sys.stdin)["items"], then p["status"].get("containerStatuses", [])
hint: Collect (count, name) pairs in a list, then sorted(rows, reverse=True)
check: python3 "$SANDBOX/envs/python/check.py" restarts
solve: cp "$SANDBOX/envs/python/solutions/restarts.py" scripts/

## Catch unpinned images
Write ~/scripts/unpinned.py. It reads the same JSON from a pipe and prints every image that has no tag or uses `:latest`, sorted, each one once. Exit 1 if there are any, so it can block a pipeline.
hint: Test on saved data: python3 scripts/unpinned.py < data/pods.json
hint: Careful with localhost:5000/logger: that : is a port, not a tag. Look only after the last /
hint: image.rsplit("/", 1)[-1].partition(":")[2] is the tag, or "" if there isn't one
check: python3 "$SANDBOX/envs/python/check.py" unpinned
solve: cp "$SANDBOX/envs/python/solutions/unpinned.py" scripts/
