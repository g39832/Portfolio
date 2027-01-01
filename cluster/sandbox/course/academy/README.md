# The degree program

Program, year, course, module, lesson. A program is a list of years with courses. A course knows nothing
about programs, so a second program (computer science, security, cloud) can use the same courses.

```
academy/programs/<id>.yaml            years, and the courses in each; a course without files shows as planned
academy/courses/<id>/course.yaml      the syllabus: objectives, grading (weights add up to 100), plan
academy/courses/<id>/NN-name.md       one module each, in order, with its lessons
academy/courses/<id>/assignments.md   homework, lab reports, exams, final project
academy/courses/<id>/quick.yaml       optional: scenarios and typed commands for quick study
```

Code: `../academy.py` (loading, progress, grades, tests), `../quick.py` (quick study), `../lessonfile.py`
(the `@block` format; the comments there list every block), `../static/academy.js` and `.css` (all pages).
Your record is `/work/.course/academy.db` (SQLite). It's separate from the topic lessons' `progress.json`.

## A lesson
Five parts on the same idea: **Start** (small steps), **Watch** (lectures), **Read** (short
pages), **Do** (a lab the server checks), **Prove** (a quiz). `linux1/04-text.md` is a good one to copy.
- Assume the reader knows nothing. Explain every new word and every piece of a command before it's used. Plain words, short sentences.
- Everything is inside the course. Only the videos come from outside: no books, no links to read, no "look it up online".
- A lab, quiz, homework or exam only needs what a step or a page showed before. `test-taught.py` checks that.
- At most 8 steps. Give a video a start and an end if only a part is about the lesson.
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
be met. A boss is optional, pays 200 XP, counts for the rank, shows on the record, and doesn't change the grade.
Only use what was taught up to that module: `test-taught.py` checks it. Test one with `test-academy.py <id> --seed N`, and try
several seeds, because the faults change with the seed.

## Quick study
Words, pieces of commands, quiz questions, ideas and short videos come from the lessons by themselves. Questions
missed in a quiz, test or exam come back too. Questions under `@exam` are never shown there.

## The campus server
`campus` (in `cluster/sandbox`) starts a container with systemd in the pod's own Docker. `campus reset` gives a clean
server and keeps the home folder. It can't mount disks or load kernel modules, and the lessons say so where it matters.

## Before you push
```
python3 test-taught.py                             nothing is asked before it's taught (needs no server, takes a second)
python3 test-academy.py --course linux1            every step, lab, homework, exam and project, on a server of its own
python3 test-academy.py --course linux1 final --seed 7     an exam with other values
```
Run it in the pod (or anywhere with Docker). CI checks that all files load without a problem, and runs test-taught.py.
A video reported as broken on the site is in the table `flag`, and under `flags` in `/api/academy/state/<course>`.
