# DevOps Path: the course

`server.py` serves the course page (`static/`) and its API next to the practice terminals. Content is
`modules/*.yaml`, one module per file, run in file-name order. Restart the pod to pick up changes
(`bash ~/Portfolio/cluster/sandbox/deploy.sh` after CI has built the new image).

The plan (six stages, courses, exams, grades, quick study) has its own guide: [academy/README.md](academy/README.md).
The rest of this file is about the shorter topic lessons.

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
    deep: |                 # the long version, behind "Go deeper". Markdown: paragraphs, ### headings, - and 1. lists, > tips, ``` code
      ...                   # lines starting with "$ " in a code block get a Run button
    live:                   # optional "On your cluster, right now" panels
      - title: Everything running
        cmd: kubectl get deploy -A      # read-only! runs as the lab's user when the lesson opens
        note: optional one-liner under the title
        lab: k8s                        # optional, defaults to the module's lab
    quiz:                   # all must be right to pass; misses go to Review
      - q: The question (inline `code` and **bold** work)
        choices: [a, b, c, d]
        answer: 1           # index of the right choice in this list (the page shuffles them)
        why: Shown after answering, right or wrong.
    tasks:
      - mission: Run a deployment       # reuse a mission from envs/<lab>/missions.md by its title
      - title: Your own task            # or write one here
        text: Markdown. What to do and where to save answers.
        learn: |                       # "New in this task": anything the steps didn't show, with a small example
          `sort -r` turns the order around.
        hints: [first hint, second hint]
        check: bash that exits 0 when it's done (runs in the lab's home folder)
        lab: k8s                        # optional, defaults to the module's lab
```

A lesson is done when its quiz is passed (lessons without a quiz: when the steps and every task are done).
Keep it small: `quiz` is 3 questions, all answered in the steps. The page asks nobody to read `deep`.

## The long version, diagrams and tables

`deep` is written like a college chapter: **Learning objectives**, a **Key terms** table, sections with
diagrams, a **Worked example**, **Common mistakes**, **On the job** and a **Summary** (see `modules/00a-start.yaml`).
`deep` (and a step's `say`) Markdown also supports:

- tables: `| a | b |` rows with a `| --- | --- |` line under the header
- figures: a line that is only `![Caption shown under it](img/name.svg)`. Click opens it full size.

A `**Do it on a real app:**` line in `deep` is also shown right under the quiz.

Diagrams are drawn by code so they all match: add a `fig_<name>()` function to `diagrams/<unit>.py`
(using the small kit in `diagrams/svg.py`: box, group, arrow, text, chip), then run
`python diagrams/build.py`, which writes `static/img/<name>.svg`. Commit the SVGs too. Most diagrams are one of the
ready-made layouts in `svg.py`, filled in with words: `flow` (boxes left to right, optional loop back), `stack`
(layers), `compare` (two columns), `cycle` (a loop of boxes) and `table`. Check new ones by eye: open the SVGs in
a browser (headless Chrome `--screenshot` works) before committing.

## The easy lesson (`walks/<module>.yaml`)

This is the lesson people see: one idea, a comparison, the new words, 3 to 8 small steps, what to remember,
3 questions. Everything else on the page is optional and folded away. It lives apart from the module files so
lesson ids and saved progress never move.

```yaml
module: linux
lessons:
  around:                       # a lesson id in that module
    big: The whole idea in one or two sentences.
    like: An everyday comparison. ("It's like this: ...")
    words:                      # every new word in this lesson, explained without other new words
      - [folder, a place that holds files]
    steps:                      # 3 to 8, one idea each (more than 8 is a load error; small parts don't count)
      - title: Where am I?
        say: |                  # Markdown, a few short sentences: why are we doing this?
          ...
        run: pwd                # optional: a Run button (types it into the terminal)
        parts:                  # what each piece of the command means. Explain every new piece.
          - [pwd, '"print working directory"']
        see: |                  # "What you should see", shown after Run (or on request)
          ...
        check: test -d ~/walk   # optional, needs run: bash in the lab's home; the step only counts once it
                                # exits 0 (the learner can still skip). Never sent to the page.
        ask:                    # optional one-tap question; Next opens once it's answered right
          q: ...
          choices: [a, b, c]
          answer: 0
          why: ...
        then:                   # the next small parts of this step, each a whole step of its own (title, say, run, parts, see).
          - title: ...          # One new thing per part. test-taught.py fails on a command that does too much at once.
        lab: k8s                # optional, defaults to the module's lab (only used by check)
    remember:
      - '`pwd` = where am I?'
```

Writing rules: short sentences, plain words, "you". Never use a word before it's explained. If a command is
long, put the file it needs in `../data/walk/` instead of printing it from the command line. `ask-prom` and
`ask-logs` (in `cluster/sandbox/`) are small helpers for asking Prometheus and Loki something.

Test them all with `python3 test-labs.py --walks` in the pod (add `--show` to compare every output with its `see`; it runs every step's run and check, in order, in
a scratch WORK, and lists failing checks and steps that print "No such file"; read those, some break on purpose).

Rules: files made in steps and cluster objects are named `walk*` (`~/walk/`, `walk-web`...) so they never touch
a graded task, every lesson cleans up after itself, and commands must work when re-run. Keep `run` and
`check` as block strings (`|-`) when they contain `: ` or `#`. Test them all in the real pod: copy `modules/`
and `walks/` in, then run each step's run + check in order with a scratch HOME per lab (seeded with
`envs/<lab>/seed.sh`), and read every non-zero exit. Some steps fail on purpose ("watch it break").
Lessons open one at a time unless "Open every lesson" is on (Home → Settings).

## Rules for content

- Every task needs a check that really looks at the work. Live panels and checks must only read the
  cluster: the learner account can't change anything outside `playground` anyway.
- **Assume nothing, and send nobody away.** Every command, option and word that a quiz question or a task
  needs is shown first: in a step, or in the task's own `learn` box (with an example that isn't the answer).
  No links to outside reading, only videos. `python ../test-taught.py --topics` checks this for the topics,
  `python ../test-taught.py` for the degree courses. Both run on every push.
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

## XP, missions, skills, bosses (`game.py`)

- **The ledger.** XP lives in the table `xp` of `/work/.course/academy.db`, one row for each thing that pays. `server.event()` calls
  `game.pay(kind, ref, xp)`, and that gives 0 when it was paid before. So nothing can be farmed, not with a reset and not by
  unticking. Older XP was taken over on the first start. Every start also pays finished degree work that isn't paid yet.
- **Level** is effort (XP). **Rank** is proof (bosses beaten: the topics' and the courses').
- **Missions** (`missions.txt`): one line for each lesson, `key | name | what you have at the end`. A lesson without a line is a
  content problem, and CI fails. The XP of a mission is worked out from what the lesson pays.
- **Skills**: a topic belongs to one skill (`MOD_SKILL` in `game.py`). A skill is the share of all its XP that you've earned.
- **Achievements**: `_achievements()` in `game.py`. They only look at real work. Add one line for a new one.
- **Quick missions** (`drills.yaml`, format at the top of the file): 5 minutes, no terminal. Each explains first and asks after.
- **Today** on Home: three optional things. Nothing is lost by skipping a day, and it should stay that way.
- Pages: `static/career.js` (`#/career`, `#/bosses`, `#/drills`), and the level-up moment after each refresh.
- Test: `python cluster/sandbox/test-game.py`. With `--copy DIR` it also checks a copy of real progress.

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
incidents and boss level. Everything is open, so any topic can be picked at any time.

**`challenges.yaml`**: break/fix incidents. `setup` breaks something in a lab (files under
`~/incidents/<id>`, Docker containers named `inc-*`, or objects labelled `incident=<id>` in playground) and
must clean up an earlier attempt first. `check` exits 0 when it's fixed. The clock starts when setup
finishes, each hint adds 60 s, and beating `par` (minutes) gets gold (twice par: silver). Giving up shows
the `fix` write-up; fixing it after that counts, with half XP and no time. `solve` is only for testing.
`plain` says in plain words what's wrong, `first` lists the lessons to do first, and `learn` ("What you need")
shows every command and idea on **another** example, before the clock starts. `test-taught.py --topics` checks it.
Don't `pkill -f <name>` in a setup: the setup's own command line contains the name, so it kills
itself. Stop old servers by port (`fuser -k 8097/tcp`). Folders under /work carry a setgid bit, so compare
the last three digits of `stat -c %a`.

Test every challenge in the real pod before pushing (setup, check fails, solve, check passes), in a
scratch WORK so the real labs aren't touched. Copy `/work/.kube/config` into it, or kubectl lands in the wrong namespace.

**Boss levels**: one challenge per topic has `boss: true`. The boss = a timed quiz (10 random questions from
the topic's lesson quizzes and Feed quiz/scenario cards, 45 s each, 80% to win; the capstone asks 15 from
every topic) + that boss incident. Both = the gold badge, +150 XP, and a step up the rank ladder (`RANKS` in server.py).

**`resources.yaml`**: free video series to go with a topic, and only videos: everything there is to read is
in the course. Curl-check a link when adding it. Ticking one off is +5 XP, once.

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

## Starting files (`envs/<lab>/seed.sh`)

A lab's home is seeded the first time it opens, and `.seeded` keeps a fingerprint of `seed.sh` (+ `topup.py`).
When you change a seed.sh, labs that were seeded before get only the missing files the next time they open
(`../topup.py`: it runs the seed in a scratch home and copies over what's missing; it never overwrites a file,
never mixes into an existing Git repo, and copies the backups lab's restic repo + password only as a set).
In a terminal, `refill` does the same any time, for when a starting file was deleted while practising.

## The event (`event.yaml`) and the Discord reminder

A time-boxed event on top of the course: the **Event** tab (`#/event`) and a card on Home. `event.yaml` has
`tracks`, each with `quests` (`id`, `day`, `title`, `kind: learn|project`, optional `text`, `lessons` (course
lesson keys, shown as links and never auto-completed), `links` (free, checked), `hints`, and `lab` + `check`).
A quest with a check is ticked only when its check passes in its lab; the rest are ticked by hand. Progress is
`progress.json` → `sprint` (`done`, `remind`). Quest ids are saved, so keep them stable. Projects use ports
8188/8190 so they never clash with the lessons' ports.

Every visit, the server writes `/work/.course/reminder.json` (last visit, the reminder switch, every quest's day
and done state), and `enter.sh` writes `/work/.course/term-seen` when a lab terminal opens.
`cluster/k8s/56-course-reminder.yaml` (CronJob, 7 pm America/Chicago) reads only those two files and posts to
Discord if neither happened today, naming the oldest open quest. Its webhook is the `course-discord` Secret in
`sandbox` (made by hand, see the file's header), never visible in the lab terminals.
