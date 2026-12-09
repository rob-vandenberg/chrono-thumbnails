# AGENTS.md: guide for AI agents and contributors

Chrono Thumbnails is an open-source desktop program for Linux that makes thumbnail sheets of video files, written in Python with a
Qt 6 user interface through PySide6. Per video it reads the length and the shape and works out the grid itself (D-003).

## 0. The basic rule

1. Every value is a field of the profile; the program forces no limit of its own (D-007).
2. Every frame stands upright, as a player shows the video (D-005).
3. A video that cannot be read fails alone; the run goes on (§4.2).

Every changelist says how it keeps this rule. What the rule does not settle is asked, never chosen.

## 1. Orientation

| File | Purpose | When to read |
|---|---|---|
| `AGENTS.md` | Project-specific technical rules (this file) | Loaded by itself |
| `PROJECT-RULES.md` | Every rule the owner set for this project, numbered (OR-nn); only the owner changes it; private, not in git | Loaded by itself |
| `STATUS.md` | Where we are now, the next task, open questions | Every session, first |
| `TODO.md` | The short-term to-do list; private, not in git | Every session, after `STATUS.md` |
| `DECISIONS.md` | The entry point to every design decision: `decisions/D-nnn.md` is one short file per decision | Every session, in full |
| `FEATURES.md` | Every planned option with its step; private, not in git | When picking a task |
| `ARCHITECTURE.md` | Module map and layers | Before any code task |
| `ROADMAP.md` | The steps, each with a status | When picking or finishing a task |
| `DEVLOG.md` | Append-only log, one entry per completed task | When you need history |

## 2. Naming

| Context | Form |
|---|---|
| Project name, user-facing text | **Chrono Thumbnails** |
| Project identifier, repository name, release file names | `chrono-thumbnails` |
| Python package, module names | `chrono_thumbnails` |
| Release and delivery file names (PY-1) | `chrono-thumbnails-x.y.z-amd64.deb`, `-x86_64.rpm`, `-x64-setup.exe` (hyphens, the master scripts) |

The program whose options served as the model is called "the reference program" everywhere; its name never appears in the repository.

## 3. Technology

1. **Language:** Python 3.14, virtual environment in `.venv`.
2. **Type checking:** Pyrefly in **strict** mode. Zero type errors is a hard gate.
3. **GUI:** Qt 6 through **PySide6**; only the `ui` layer imports it.
4. **Video:** `ffprobe` and `ffmpeg`, called as processes (D-011).
5. **License:** AGPL-3.0 only. Every dependency must be license-compatible.

## 4. Golden rules

### 4.1 Frames stand upright
The rotation stored in a file is read in both ways it can be stored, and ffmpeg turns each frame before it is scaled (D-005).

### 4.2 Never crash on input
Video files are hostile input: missing fields, odd values, broken files, odd file names.
1. A bad file gives an error for that file only, never a crash and never a stalled run.
2. Numbers that come from a file are checked before use.
3. Every crash fix comes with a regression test built from the input that caused it.
4. A file name always reaches ffmpeg as `file:` plus its full path, never through a shell.

### 4.3 Tests are the gate
1. Every change comes with tests.
2. A task is only done when the tests related to the change pass, the type check of §3 passes and the layer check passes.
3. Test videos are made by ffmpeg during the run (`tests/conftest.py`); no video is stored in the repository.
4. **A test is unambiguous.** Its result never depends on what ran before it, nor on timing; it answers every window it opens; it
   leaves nothing behind; its name is the same in every run; no test takes longer than 20 seconds.
5. **The window tests also run in Dutch:** `pytest tests/ui --language nl` must pass as `pytest tests/ui` does. A test finds a
   widget by its key, never by its words; a test that checks the US English words themselves carries `@pytest.mark.english_words`.
6. **No code decides by a text a person sees:** `tests/test_no_shown_text_logic.py` refuses a shown text compared or looked up.

## 5. Code conventions

1. Versions: PY-1 to PY-3. A change of only documents keeps the version.
2. Small modules with a single clear responsibility; names spelled out in full.
3. Standard library first, well-maintained packages second, own code last.

## 6. Workflow with AI agents

The owner's rules apply in full: the general rules (G-nn), the Python rules (PY-nn) and `PROJECT-RULES.md` (OR-nn).
1. **Checks.** Run Pyrefly also with `--python-platform win32`. Prove that a new test fails on the previous version of the code.
2. **Scripts meant for later** go in `scratchpad/` (private, never in git).
3. **Never** use `pkill -f`.

## 7. Before you finish a task

1. The task passes the gate of 4.3.2.
2. `ROADMAP.md`: update the step's status.
3. `STATUS.md`: rewrite it.
4. `DEVLOG.md`: append a short entry.
5. `DECISIONS.md`: a new or changed decision file for every design decision made.
6. Deliver it with `./commit.sh "message"` and the scripts after it, as far as the delivery level in `HANDOVER.md` goes;
   `./push.sh` copies it to the Windows machine. Say in the report what the scripts reported (OR-10, OR-15).
