# DevOps Path: the course

`server.py` serves the course page (`static/`) and its API next to the practice terminals. Content is
`modules/*.yaml`, one module per file, run in file-name order. Restart the pod to pick up changes
(`bash ~/Portfolio/cluster/sandbox/deploy.sh` after CI has built the new image).

## A module file

```yaml
id: k8s                     # short and stable: progress is saved under module/lesson ids
title: Kubernetes
badge: Cluster Pilot        # the badge name you earn for finishing it
lab: k8s                    # which terminal opens next to its lessons (a folder in ../envs/)
summary: One line for the course map.
intro: |                    # optional, Markdown, shown on the module page
  ...
lessons:
  - id: desired
    title: Desired state
    minutes: 20
    teach: |                # Markdown: paragraphs, ### headings, - and 1. lists, > tips, ``` code
      ...                   # lines starting with "$ " in a code block get a Run button
    live:                   # optional "On your cluster, right now" panels
      - title: Everything running
        cmd: kubectl get deploy -A      # read-only! runs as the lab's user when the lesson opens
        note: optional one-liner under the title
        lab: k8s                        # optional, defaults to the module's lab
    sources:                # what the lesson is based on (keep every link free, and check it)
      - title: Kubernetes docs, overview
        url: https://kubernetes.io/docs/concepts/overview/
    quiz:                   # all must be right to pass; misses go to Review
      - q: The question (inline `code` and **bold** work)
        choices: [a, b, c, d]
        answer: 1           # index of the right choice in this list (the page shuffles them)
        why: Shown after answering, right or wrong.
    tasks:
      - mission: Run a deployment       # reuse a mission from envs/<lab>/missions.md by its title
      - title: Your own task            # or write one here
        text: Markdown. What to do and where to save answers.
        hints: [first hint, second hint]
        check: bash that exits 0 when it's done (runs in the lab's home folder)
        lab: k8s                        # optional, defaults to the module's lab
```

A lesson is done when it's been read, its quiz is passed and every task's check has passed once.
Lessons open one at a time unless "Open every lesson" is on (Home → Settings).

## Rules for content

- Every task needs a check that really looks at the work. Live panels and checks must only read the
  cluster: the learner account can't change anything outside `playground` anyway.
- Keep sources free and on topic, and curl-check them when adding.
- Quick test, from this folder: `SANDBOX=.. python -c "import runpy; print(runpy.run_path('server.py')['PROBLEMS'])"`
  prints problems like a mission title that doesn't exist or an answer out of range (`[]` is good).

## The Roadmap (`roadmap.yaml`)

The Roadmap tab: stages in the order to learn them. Each stage lists course modules (their lessons fill its
progress bar), homelab `milestones` you tick yourself (+20 XP, saved under their `id`, so keep ids stable), and
`ready` statements for when to move on. Every module must belong to a stage: the quick test above reports a
module that isn't in one, or a stage that names a module that doesn't exist.

## The Feed (`feed/*.yaml`)

Phone-first cards you swipe through like Reels, with no terminal needed. One file per course module.
Inside a level, cards are shown in file order, so put an idea before the question about it.

```yaml
module: k8s                 # a course module id; the card's lab and lesson links come from it
cards:
  - id: k8s-probes          # unique across every file: likes, saves and progress use it
    type: concept           # concept | command | bug | quiz | scenario | order
    level: 2                # 1 Basics, 2 Working, 3 Troubleshooting, 4 Design
    needs: [k8s-service]    # optional: cards (any module) to learn first. Needs that reach into
                            # other modules are how later cards build on earlier ones
    title: Ready vs alive
    body: |                 # Markdown, short: it has to fit a phone screen
      ...
    deep: |                 # optional: the sideways "deep dive" pane
      ...
    lesson: rollouts        # optional: a "Lesson" button to the full course lesson
    try: kubectl get pods   # optional: a "Try it" button that opens the lab terminal with this typed in
```

By type:
- `command`: `cmd`, plus `parts: [[piece, "what it does"], ...]` that you tap one at a time
- `bug`: `code: |` and `bad:` (the 1-based line number to tap), plus `why`
- `quiz`: `q`, `choices`, `answer` (index), `why`. A `scenario` is the same plus `setup:` (Markdown)
- `order`: `steps` in the right order (the page mixes them up), plus `why`

Bug, quiz, scenario and order cards stop the feed until you answer. Idea and command cards count as
learned after they've been on screen for a moment, and questions count once you get them right. The
next level of a module opens at 60% of the level before, and the next module opens at 60% of this
one's Basics. "Open every card", on the last card, turns that rule off. Missed questions come back
after 10 minutes, then 1, 3 and 7 days. Each batch is mostly new cards, with review cards at
positions 4 and 8 and one "stretch" card from the level above at the end. The quick test above
checks the feed files too.

Feed progress lives under `feed` in the same progress.json: `learned`, `seen`, `answers`, `review`,
`likes`, `folders` ("Saved" and "Try on the Pi" to start with) and `open_all`.

## Progress

`/work/.course/progress.json` on the labs' volume: per-lesson read/quiz/tasks, an event log (XP,
streaks, the activity map) and the Review queue. Delete it to start the course over. Missions already
passed with `learn` in a terminal are counted the first time the course starts.

## Watch-alongs (`videos.yaml`)

The videos from the DevOps plan, in order, on the Videos tab. Each entry has `links` (title, channel,
url, minutes: check new ones with YouTube's oEmbed), `covers`, `listen` (Markdown tying the video to
the homelab), a `quiz` (same format as a lesson's), `practice` (lesson keys like `net/nat`, which open
as soon as the video is marked watched) and optional `tasks` (same as lesson tasks, each with its own
`lab`). Progress is under `videos` in progress.json. The quick test above checks this file too.

## netlab

`netlab nat up|down`, `netlab fw up|down`, `netlab status`: small networks of containers on the pod's
own Docker engine, used by the Networking lessons on NAT and firewalls (see `../netlab`).

## Topic hubs, Incidents and Boss levels

Every topic (course module) has a hub page, `#/t/<module>`: its lessons, Feed cards, videos, break/fix
incidents, boss level and free outside resources. Everything is open, so any topic can be picked at any time.

**`challenges.yaml`**: break/fix incidents. `setup` breaks something in a lab (files under
`~/incidents/<id>`, Docker containers named `inc-*`, or objects labelled `incident=<id>` in playground) and
must clean up an earlier attempt first. `check` exits 0 when it's fixed. The clock starts when setup
finishes, each hint adds 60 s, and beating `par` (minutes) gets gold (twice par: silver). Giving up shows
the `fix` write-up; fixing it after that counts, with half XP and no time. `solve` is only for testing.
Don't `pkill -f <name>` in a setup: the setup's own command line contains the name, so it kills
itself. Stop old servers by port (`fuser -k 8097/tcp`). Folders under /work carry a setgid bit, so compare
the last three digits of `stat -c %a`.

Test every challenge in the real pod before pushing (setup, check fails, solve, check passes), in a
scratch WORK so the real labs aren't touched. Copy `/work/.kube/config` into it, or kubectl lands in the wrong namespace.

**Boss levels**: one challenge per topic has `boss: true`. The boss = a timed quiz (10 random questions from
the topic's lesson quizzes and Feed quiz/scenario cards, 45 s each, 80% to win; the capstone asks 15 from
every topic) + that boss incident. Both = the gold badge, +150 XP, and a step up the rank ladder (`RANKS` in server.py).

**`resources.yaml`**: free, browser-based resources per topic (practice / read / watch / tool). Curl-check
every link when adding, and keep them free. Ticking one off is +5 XP, once.

## Reps (`#/reps`)

One-tap questions for when music or a podcast is on: no terminal, no typing. The pool is built at start-up
from every lesson quiz, the Feed's quiz and scenario cards, video self-checks, and one "what does this part do?"
question per part of each Feed command card (`load_reps` in server.py), so new content shows up here by itself.

- A question is **understood** after 3 right answers in a row, with a wait between tries (2 min, 5 min, 30 min).
  A wrong answer starts it over and brings it back in 2 minutes. Understood ones come back after a week to check.
- Order: due missed/half-learned ones first, a new one every third question (in course order), then weekly checks.
- Each answer counts toward the streak. A day's reps are one `reps` event (n, xp, understood, goal), so a long
  session can't push older history out of the event log. XP: +1 per right, +5 per newly understood, +10 for the daily goal (10/20/40/60).
- Progress: `p["reps"]` = `{items: {id: {box, due, right, wrong}}, goal, auto}`.
