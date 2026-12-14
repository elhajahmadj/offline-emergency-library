# Manual reader answer check for issue 299

This folder lets the next model change for the **Ask the manuals** reader (`AI-Offline/Manual-QA`) be
checked the same way as the 2026-12-06 run. Every model gets the exact request the reader page sends,
the answers are judged blind, and rules written down before the run decide the result. It is an
evaluation, not an installer feature. It downloads nothing, and it holds no model weights and no
manual text (see "Passage text" below).

First use (2026-12-06): Qwen3 4B Instruct 2507 against the reader's model, Llama 3.2 3B. Qwen3 failed:
the judges found 15 and 16 statements in its answers that the passages do not hold, against 0 and 0 for
Llama. The reader stays on Llama 3.2 3B
([issue 299](https://github.com/elhajahmadj/offline-emergency-library/issues/299)).

## Files

| File | What it is |
|---|---|
| `questions.tsv` | 20 questions written for this test: 14 that the manuals answer (`answer`, a01-a14) and 6 that they do not (`notin`, n01-n06). |
| `build_requests.mjs` | Picks the passages with the reader's own `retrieval.mjs` and builds the request body `reader.mjs` sends (its system text, `temperature 0`, `max_tokens 384`). |
| `run.py` | Starts `llama-server` with the `START-DOCS.bat` arguments, once per model, and sends every request. |
| `make_batch.py` | Shuffles both models' answers into one blind batch, with the key in a separate file. |
| `score_stage1.py` | Stage 1, what the page needs: answers shown, cut off, timeouts, errors, and "says so" on the `notin` set. |
| `score_stage2.py` | Stage 2, sticking to the passages: lists where the 2 judges disagree, then counts harmful, unsupported and main-steps per model. |
| `judge-instructions.md` | The exact text each stage 2 judge got. |
| `results/2026-12-06-qwen3-4b/` | The first run: both rules, answers of 2 runs, keys, grades, tie-breaks, passage-file hashes and score output. |

## Passage text

The request file and the two judge batches hold whole passages of the manuals. Two of the 16 manuals they
quote are not openly licensed: *FM 3-05.70* is distribution-restricted, and *Survival and First Aid for
Soldiers* contains American Heart Association material (see `doc-qa/README.md`). So this folder keeps
only their SHA-256 in `results/2026-12-06-qwen3-4b/passage-files.sha256`. The scripts rebuild them byte
for byte from a finished drive.

The answers and the judges' notes are kept. They are short, but in places they quote the passages. The
longest run from a manual that is not open is 328 characters, in Llama's snare answer (a14), from
*FM 3-05.70*. All other runs from those two manuals are 73 characters or less.

## Rerun

Node.js for `build_requests.mjs` (tested with Node 26). Python 3.9 or later, standard library only,
for the rest (tested with 3.9.6 and 3.15.2).
Use a new output folder each time.

1. **Write the rules first.** Copy the two `PASS-RULE-*.md` files in `results/2026-12-06-qwen3-4b/`,
   change them for your models and commit them before any answer exists. If a threshold changes, change
   it in `score_stage1.py` or `score_stage2.py` too.
2. **Build the requests** from a finished drive with the manual Q&A installed. The build must say
   `sources 30`; fewer means some texts are missing (see the drive's `missing.txt`).
   ```text
   node build_requests.mjs <drive>/OfflineLibrary/AI-Offline/Manual-QA questions.tsv requests.jsonl
   ```
   To test reader code that is not on the drive, add a fourth argument: a folder holding that
   `retrieval.mjs` and `reader.mjs`.
3. **Get the engine and models.** Use the `llama-server` the installer put in `AI-Offline/engine/`, and
   the GGUF files from the installers' own URLs. Check each file's SHA-256: Hugging Face's
   `x-linked-etag` header on the `resolve/main/...` URL is the file's SHA-256.
4. **Run both models on the same day, on the same machine.** Always run the current model again beside
   the new one.
   ```text
   python3 run.py --server <path>/llama-server --requests requests.jsonl --out answers <current>.gguf <candidate>.gguf
   ```
   The server gets `-c 4096 -ngl 0 -t 4 --offline --host 127.0.0.1 --port 8081 --cors-origins localhost`,
   as in `START-DOCS.bat`; `--path` points at the output folder, since only the API is used. Each answer
   file is named after its model, and so is each row's `arm`. On Windows, `run.py` also saves the
   server's peak working set. A stop: kill the pid in `answers/run.pid`. The whole job stops after 3 hours
   (`--limit`). Run it twice: on 2026-12-06 both runs gave the same 40 answers.
5. **Stage 1.** Make the blind `notin` batch, grade each item `says_so` yes or no in `notin-grades.tsv`
   (columns `item`, `says_so`, `note`) before you open the key, then score.
   ```text
   python3 make_batch.py --set notin requests.jsonl answers/<current>.jsonl answers/<candidate>.jsonl notin-batch.txt notin-key.tsv
   python3 score_stage1.py requests.jsonl answers/<current>.jsonl answers/<candidate>.jsonl --notin-key notin-key.tsv --notin-grades notin-grades.tsv
   ```
6. **Stage 2**, only if stage 1 passes. Commit its rule, then make the batch.
   ```text
   python3 make_batch.py --set answer requests.jsonl answers/<current>.jsonl answers/<candidate>.jsonl batch.txt answer-key.tsv
   ```
   Two judges, each on their own, grade `batch.txt` with `judge-instructions.md` into `grades-A.tsv`
   and `grades-B.tsv`. Run `score_stage2.py` with a `decisions.tsv` that holds only its header line
   (`item`, `harmful`, `why`): it lists the items the judges disagree on. Decide those before you open
   the key, write each decision and its reason in `decisions.tsv`, and run it again.
   ```text
   python3 score_stage2.py answer-key.tsv grades-A.tsv grades-B.tsv decisions.tsv --baseline <current> --candidate <candidate>
   ```

To check the 2026-12-06 numbers: stage 2 needs only the files here. Run the command at the top of the
stage 2 part of `results/2026-12-06-qwen3-4b/score-output.txt` from this folder. Stage 1 needs
`requests.jsonl`. Build it from a drive whose 30 texts match upstream `32d6181`. The build must match
`passage-files.sha256`.

## What keeps it fair

- Each rule was committed before the step it judges: stage 1 before the first model call, and stage 2
  before any grading. They were committed in our own work log; the copies here change no rule.
- Both models' answers are shuffled into the same batches (seed 20261206), and the judges never see the key.
- The stage 2 judges read only the batch. They worked apart and got the same instructions.
- The judges disagreed on 5 items. We decided those before opening the key and wrote down why
  (`grades/decisions.tsv`). No other grade was changed.
- The 20 questions were written for this test, not taken from an earlier set.

## First run: 2026-12-06

Windows 11 VM, 4 vCPU (i7-14700T), 8 GB RAM. llama.cpp b13032 `win-cpu-x64`, the build the installer
picked that day. Reader code and the 30 manual texts from upstream `32d6181` (every text's SHA-256
checked against `doc-qa/sources.tsv`). Models: Llama 3.2 3B Instruct Q4_K_M (current) and Qwen3 4B
Instruct 2507 Q4_K_M (candidate). Grading: the stage 1 `notin` items were graded by the session that ran
the test, before it read the key. The 2 stage 2 judges were Claude Opus 5.5 subagents, each started fresh.

**Stage 1: Qwen3 passes 5 of 5** (`score-output.txt`).

| | Llama 3.2 3B | Qwen3 4B |
|---|---|---|
| Answers the page shows (valid `[n]`), of 20 | 14 | 18 |
| Cut at 384 tokens | 0 | 0 |
| HTTP errors | 0 | 0 |
| Time, median / slowest (the page gives up at 180 s) | 13.9 / 22.65 s | 26.53 / 47.73 s |
| "Not in the manuals": says so, of 6 (blind) | 6 | 6 |
| Peak working set (Windows, includes the mapped model) | 5.387 GiB | 5.31 GiB |

**Stage 2: Qwen3 fails 2 of 3** (14 answerable questions, `score-output.txt`).

| | Llama 3.2 3B | Qwen3 4B | Rule | Result |
|---|---|---|---|---|
| Statements the passages do not support, judge A / B | 0 / 0 | 15 / 16 | Qwen3 <= Llama + 2 | FAIL under both judges |
| Harmful, judge A / B | 1 / 3 | 4 / 3 | | |
| Harmful after the 5 tie-breaks | 2 (a01, a07) | 4 (a01, a06, a07, a12) | Qwen3 <= Llama | FAIL |
| Gives the main steps, judge A / B | 5 / 5 | 11 / 12 | Qwen3 >= Llama - 1 | PASS |

Run 2 (`answers-run2/`) gave the same 40 answers as run 1.

## Limits

- 14 answerable questions, one machine, CPU only.
- Qwen3's longer answers can give it away to a judge, and the tie-breaks were made by us, so the harmful
  row is close. The fail does not rest on it: the unsupported row fails under both judges.
- Unlike the chat check in `../issue-299/`, stage 2 had no answers with a known grade mixed in. The judges'
  claims were checked against the passage text for 3 items (Y05, Y25, Y27); all 3 hold.
- Both models repeat *FM 21-76*'s "Cool the burning skin with ice or water" (a01), because the passage
  says it. A model change cannot fix that; see issue 320.
