# Lesson 25 — Git and GitHub

## Why this exists

Two problems as old as programming: "it worked yesterday, what changed?" and
"how do two people edit the same project without destroying each other's work?"
**Git** is the time machine: every commit is a snapshot you can return to,
compare, or branch from. **GitHub** is the shared copy in the cloud — plus pull
requests, the review-and-test gate every professional team uses. Your entire
LessonTrace project was built this way: every fix you've watched was a branch,
commits, a PR, CI checks, then merge.

## The picture: the snapshot album and the parallel universes

```text
   commits = snapshots in an album, each with a note:

   a1b2c  add search endpoint
   d3e4f  fix citation check         ← you can return here ANY time
   g5h6i  add rate limiting          ← main is here now

   a BRANCH = a parallel universe for trying things safely:

   main:     a1b2c ── d3e4f ── g5h6i ─────────── merge ◄──┐
                          \                              │
   branch:                └── try-new-idea ── fix-it ────┘
                               if the idea fails: delete the universe,
                               main never even noticed
```

The core moves:

```bash
git clone <url>          # download the project with its whole album
git status               # what's changed right now?
git add file.py          # stage: put changes in the snapshot-to-be
git commit -m "message"  # SNAP — save the snapshot with a note
git push                 # upload your snapshots to GitHub
git pull                 # download others' snapshots
git checkout -b my-idea  # open a parallel universe
git log --oneline        # browse the album
```

The pull request ritual (the professional part):

1. Push your branch, open a **PR** on GitHub: "please merge my universe into main".
2. CI runs the tests automatically — red means stop.
3. Reviewers comment; you push more commits; repeat.
4. Merge — and only now does main change. In this workflow, avoid editing main directly.

## Link to what you know

Think of a practice exercise: save a first version, change one line, then
compare the two versions. The modules lesson (18) is
why there are many files; Git is how many files' histories stay coherent
together. The terminal (lesson 2) is where it all happens.

## Simulate by hand

Predict each situation — no computer needed:

| Situation | What does the command do? |
| --- | --- |
| You edited 3 files, want them in ONE snapshot | which commands, in what order? |
| `git status` shows "modified: x.py" but commit says "nothing to commit" | what was forgotten? |
| You want to experiment without endangering main | ? |

## Code last

In your `learn-python` folder: `git init` (start a fresh album), add your
practice files, make your first commit. Change a file, `git status`, commit
again. `git log --oneline` — two snapshots. Then edit a file again WITHOUT committing
and run `git diff` — NOW it shows your uncommitted changes against the last
snapshot. (After a commit, plain `git diff` is empty — everything is already
snapshotted. To compare two snapshots use `git log -p`.) This is the daily
loop of every programmer on earth.

## Break it on purpose

In a disposable practice folder, change one tracked example, then compare
`git diff` with `git show HEAD:file.py` (use your own filename). The first
shows your unstaged change, the second the committed version. A commit
protects you from accidental edits; a remote backup also protects you
from losing your computer.

## In LessonTrace

- This standalone repository starts with the complete API. `git log` shows
  changes recorded here; the study sheets explain how the layers were built.
- **CI checks**: `.github/workflows/` defines tests, lint and mypy for changes
  affecting the API. Branch rules determine whether checks block merging.
- Interview line: "I work in small branches with focused commits — each PR is
  one idea, reviewable and revertable. The commit history of my project is
  itself a portfolio."

## Practice exercise

Initialize git in your practice folder. Then live in the loop for a week of
study: every exercise session ends with add+commit+push. Create a GitHub account
if you don't have one, create a private repo, connect it
(`git remote add origin <the-url-github-shows>`), and push with
`git push -u origin main` — without the remote line, push has no destination
and fails. Bonus: deliberately
break a file, commit, then find the breakage in `git log` and use `git diff`
to see exactly which line broke it.

## Check questions

1. What's the difference between `git add` and `git commit` — why two steps
   instead of one?
2. Why avoid editing main directly — what does the branch + PR + CI sequence
   protect that direct editing doesn't?
3. Which work could you recover if you lost your laptop: an unsaved edit,
   a local-only commit, or a commit pushed to a remote? Why?
