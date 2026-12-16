"""Diagrams for the Git topic's in-depth chapters (modules/03-git.yaml)."""
from svg import Diagram, TONES, flow, stack, compare, cycle, table


def fig_git_areas():
    d = Diagram(760, 300, "Git's three places for your changes")
    w = d.box(20, 50, 210, 110, "Working folder", "the files you edit\n(index.html, app.sh)", tone="amber")
    s = d.box(275, 50, 210, 110, "Staging area", "the changes picked for\nthe next commit\n(also called the index)", tone="purple")
    r = d.box(530, 50, 210, 110, "Repository (.git)", "every commit ever made,\nforever, with who/when/why", tone="green")
    d.arrow(w, s, "git add", tone="purple")
    d.arrow(s, r, "git commit", tone="green")
    d.text(380, 214, "git restore file  undoes an edit in the working folder (back to the last commit)", size=13, mono=True, tone="grey")
    d.text(380, 280, "git status tells you what is in each place.   git diff: folder vs staging.   git diff --staged: staging vs last commit.", size=12)
    return d


def fig_commit_chain():
    d = Diagram(760, 280, "History is a chain of commits; branches are labels")
    xs = [40, 190, 340, 490]
    msgs = [("a1f3", "First page"), ("7c2e", "Add start script"), ("e9b0", "Add styles"), ("4d81", "Add hosting note")]
    boxes = []
    for x, (h, m) in zip(xs, msgs):
        boxes.append(d.box(x, 110, 130, 64, h, m, tone="blue", mono=True))
    for a, b in zip(boxes, boxes[1:]):
        d.arrow(b, a, tone="grey")
    main = d.box(490, 20, 130, 40, "main", tone="green", mono=True)
    head = d.box(640, 20, 100, 40, "HEAD", tone="amber", mono=True)
    d.arrow(main, boxes[3], tone="green")
    d.arrow(head, main, tone="amber")
    d.text(380, 214, "Each commit stores a full snapshot plus a pointer to its parent (arrows point back in time).", size=13)
    d.text(380, 238, "A branch (main) is just a label on one commit. HEAD says which branch you're on.", size=13)
    d.text(380, 262, "The ID (a1f3…) is a hash of the contents: change anything and the ID changes.", size=13)
    return d


def fig_git_remote():
    d = Diagram(760, 340, "Your repo, GitHub, and everyone else's copy")
    gh = d.box(270, 20, 220, 80, "GitHub (origin)", "the shared copy everyone\npushes to and pulls from", tone="purple")
    you = d.box(30, 210, 220, 80, "Your laptop", "a full copy with all history", tone="blue")
    pi = d.box(510, 210, 220, 80, "The Pi / CI / a teammate", "another full copy", tone="teal")
    d.arrow(you, gh, "git push", side=-1.6, tone="blue")
    d.arrow(gh, you, "git pull", side=-1.6, tone="purple", label_dy=22)
    d.arrow(gh, pi, "git clone / pull", tone="purple")
    d.text(380, 324, "Every copy is complete: you can commit offline, and push shares it.", size=13)
    return d


def fig_github_flow():
    d = Diagram(760, 290, "GitHub flow: how changes reach main")
    steps = [("branch", "git switch -c", "blue"), ("commit", "small commits,\nclear messages", "blue"),
             ("push + PR", "open a pull\nrequest on GitHub", "purple"), ("review + CI", "a person reads it,\ntests run", "amber"),
             ("merge", "into main", "green"), ("deploy", "main is always\nreleasable", "green")]
    prev = None
    for i, (t, s, tone) in enumerate(steps):
        b = d.box(20 + i * 124, 80, 108, 86, t, s, tone=tone)
        if prev:
            d.arrow(prev, b, tone="grey")
        prev = b
    d.text(380, 220, "main is protected: nobody pushes to it directly, every change goes through a PR.", size=13)
    d.text(380, 244, "Your Portfolio repo works this way: a PR runs the checks, merging to main builds and deploys.", size=13)
    return d


def fig_merge_conflict():
    d = Diagram(760, 300, "Two branches changed the same line: Git asks you to choose")
    base = d.box(30, 110, 130, 56, "C3", "both start here", tone="grey")
    m = d.box(250, 40, 170, 56, "main", "<footer>Hosted on Pis", tone="blue")
    f = d.box(250, 180, 170, 56, "feature/footer", "<footer>Made by …", tone="purple")
    mg = d.box(540, 110, 190, 56, "merge commit", "you picked the result", tone="green")
    d.arrow(base, m)
    d.arrow(base, f)
    d.arrow(m, mg)
    d.arrow(f, mg)
    d.text(380, 270, "Edit the file, keep what you want, delete the <<<<<<< ======= >>>>>>> lines, then git add + git commit.", size=12.5)
    return d


def fig_git_undo():
    from svg import table
    return table("Undo in Git: pick the tool by where the mistake is", ["Mistake is…", "Use", "Safe on a shared branch?"], [
        ["edited, not added", "git restore file", "yes (only your copy)"],
        ["added, not committed", "git restore --staged file", "yes"],
        ["last commit, not pushed", "git commit --amend / git reset", "yes, it's still only yours"],
        ["already pushed", "git revert <commit>", "yes: adds a new 'undo' commit"],
        ["lost a commit", "git reflog, then git reset", "yes: reflog remembers ~90 days"]],
        widths=[200, 280, 240], tones=["teal", "teal", "blue", "green", "amber"],
        note="Rule: never rewrite history others have pulled. Revert instead.")

