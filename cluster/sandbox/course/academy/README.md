# The plan and its courses

Program, year, course, module, lesson. A program is a list of years with courses. A course knows nothing
about programs, so a second program (computer science, security, cloud) can use the same courses.

```
academy/programs/<id>.yaml            years, and the courses in each; a course without files shows as planned
academy/courses/<id>/course.yaml      the syllabus: objectives, grading (weights add up to 100), plan
academy/courses/<id>/NN-name.md       one module each, in order, with its lessons
academy/courses/<id>/assignments.md   homework, lab reports, exams, final project
academy/courses/<id>/quick.yaml       optional: scenarios, typed commands and signs for quick study
```

Code: `../academy.py` (loading, progress, grades, tests), `../quick.py` (quick study), `../lessonfile.py`
(the `@block` format; the comments there list every block), `../static/academy.js` and `.css` (all pages).
Your record is `/work/.course/academy.db` (SQLite). It's separate from the topic lessons' `progress.json`.

## The plan (`programs/devops.yaml`)
220 hours in six `stages`. Each has `hours` (learn, project, test), what you `can` do afterwards, and `topics`: short lessons
to look at until the stage is written. A stage with a `course` is written. `milestones` say after which stage something
starts, `projects` is one app that grows, and `tracks` are optional. Loading reports hours that don't add up and names that don't
exist. A stage counts when its test is passed. A saved GitHub link marks nothing as done. Why, and what's next: [PLAN.md](PLAN.md).

## The path through a course (`courses/<id>/path.yaml`)
Which part of the course its stage asks for. Every lesson is in it unless it's under `optional`, with the reason. Also
the homework, the bosses and the stage `test`, which takes goals from `stage.md` (or from an exam). Modules under `known` are what the
student is fine with: folded away, never next, on a path of their own in quick study, and the tests take them as known. "Next", the counts, and what's coming up
follow the path. The rest stays open and keeps paying XP. `test-taught.py` walks the path without the optional lessons, and
`test-academy.py stage` does the stage test on a server.

## A failed quiz
It says which questions were wrong, not the answers. It can be taken again at once, as often as you like, whatever the
score was: no waiting, no locks. Topic lessons work the same way.

## A lesson
Five parts on the same idea: **Start** (small steps), **Watch** (lectures), **Read** (short
pages), **Do** (a lab the server checks), **Prove** (a quiz). `linux1/02-files.md` is the one to copy.
- Assume the reader knows nothing. Explain every new word and every piece of a command before it's used. Plain words, short sentences.
- Everything is inside the course. Only the videos come from outside: no books, no links to read, no "look it up online".
- A step has: why you'd want this at work, the idea, the command, every piece of it, how to read the result, and what the usual
  mistake looks like. Add a **Try it yourself** with the answer. `linux1/02-files.md` is the one to copy. Modules in `DEEP` in
  `test-taught.py` are held to this. Say what a word means even when a later module explains it in full.
- A lab, quiz, homework or exam only needs what a step or a page showed before. `test-taught.py` checks that.
- **One new thing at a time.** A step with more than one thing to do is cut into small parts: start the next part with `@then Its title`,
  followed by its own text, `@run`, parts and `@see`. The page says "Step 2 of 6 · part 1 of 3". A command joins at most two things,
  has at most two pipes and at most three pieces that are new. `test-taught.py` fails on anything bigger. Parts run in the same terminal.
- At most 8 steps (small parts don't count). Give a video a start and an end if only a part is about the lesson.
- Each lab task has a `@check` that fails before the work and says what's missing, and a `@solve` for the tests.
- Labs get less help over the years: steps, then hints, then only the goal, then several faults at once.

## Tests
- Module test: 7 questions on the module and 3 on earlier ones. 80% passes.
- Mastery check: a week later, 6 questions and the module's `@solo` task, no hints.
- Exams: questions (from `@exam` first), and goals on the server. `@setup` gets a random `SEED` and prints
  `SET NAME=value`. `{NAME}` in a goal's text and `$NAME` in its check are filled in from that.

## Bosses (`bosses.md`)

One at the end of each act: `@boss id :: title :: after module :: minutes :: act`, then the story, `@setup`, and goals like in a lab
(`@task`, `@check`, `@solve`) plus `@why`, which shows after handing in. A check prints what it still sees wrong. All goals have to
be met. A boss pays 200 XP, counts for the rank, shows on the record, and doesn't change the grade.
Only use what was taught up to that module: `test-taught.py` checks it. Test one with `test-academy.py <id> --seed N`, and try
several seeds, because the faults change with the seed.

## Quick study
A path of short stops, made for a phone: `../quick.py` makes it, `../static/quick.js` shows it. Each lesson is cut into stops of 2 or 3
of its small steps (explained first, then asked), with a check at the end, and each module ends with a mix. Nothing is locked.
There's one for each course, one for the modules under `known` (`<course>-basics`), and one for each topic (`t-<module>`, from
`../walks`). It keeps its own place: nothing done there marks a lesson or moves where you are in it, and `test-quick.py` checks that.
It all comes from the lessons by itself: words, pieces of commands (`code :: what it does`), commands to build from tiles, and quiz
questions. The clearer a step's pieces are explained, the better its exercises, because the explanation is the question.
Questions missed in a quiz, test or exam come back too. Questions under `@exam` are never shown there.

`quick.yaml` is optional. It adds `scenarios` and `commands` to type, `signs` (what stands on a lesson's circle), and `no_build`
(commands that are no good as tiles, because another order is just as right). `python test-quick.py --show` prints every exercise.

## The campus server
`campus` (in `cluster/sandbox`) starts a container with systemd in the pod's own Docker. `campus reset` gives a clean
server and keeps the home folder. It can't mount disks or load kernel modules, and the lessons say so where it matters.

## Before you push
```
python3 test-taught.py                             nothing is asked before it's taught (needs no server, takes a second)
python3 test-quick.py                              every quick study stop can be made and solved (a few seconds)
python3 test-academy.py --course linux1            every step, lab, homework, exam and project, on a server of its own
python3 test-academy.py --course linux1 final --seed 7     an exam with other values
```
Run it in the pod (or anywhere with Docker). CI checks that all files load without a problem, and runs test-taught.py.
A video reported as broken on the site is in the table `flag`, and under `flags` in `/api/academy/state/<course>`.
