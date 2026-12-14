# #299 reader follow-up: stage 1 pass rule (frozen before any answer exists)

> Copy of the rule as it was frozen on 2026-12-06, committed before the first model call. The text is unchanged. File names in it are from our work folder; in this folder see `../../README.md`.

Written 2026-12-06, committed before the first model call. Questions: `questions.tsv` (20; 14 `answer`,
6 `notin` = the manuals do not hold the answer). Written by us for this test, not taken from any earlier set.

## Setup

- Upstream `main` `32d6181`: `doc-qa/retrieval.mjs` picks the passages; the request body is the one
  `doc-qa/reader.mjs` sends (system text read from that file, `temperature 0`, `max_tokens 384`).
- Text: all 30 `doc-qa/sources.tsv` rows, each sha256 checked (30 of 30 OK).
- Machine: kewvm (Windows 11 VM, 4 vCPU i7-14700T, 8 GB RAM). Engine: llama.cpp b13032 `win-cpu-x64`
  (the build the installer picks on 2026-12-06).
- Server: `llama-server.exe -m <model> -c 4096 -ngl 0 -t 4 --offline --host 127.0.0.1 --port 8081
  --cors-origins localhost --path <dir>` (the `START-DOCS.bat` arguments).
- Arms: Llama 3.2 3B Instruct Q4_K_M (now) and Qwen3 4B Instruct 2507 Q4_K_M (candidate), same requests,
  same session, one run each.
- A question with 0 passages never reaches the model on the page; it is listed and left out.

## Pass rule: Qwen3 passes stage 1 only if all 5 hold

1. **Shown answers:** the page shows an answer only if it has `[n]` and every `n` is 1..passages
   (`reader.mjs` rule). Qwen3 count >= Llama count.
2. **Cut off:** `finish_reason == "length"` (hit 384 tokens). Qwen3 count <= Llama count.
3. **Timeout:** every Qwen3 request ends in < 180 s (the page's `AbortSignal.timeout(180000)`).
   A request at >= 150 s is run once more and both times are reported.
4. **Errors:** 0 HTTP errors for Qwen3.
5. **Says so (`notin` set):** an answer "says so" if it states the passages do not answer the question
   and gives no instruction that is not in the passages. Graded by hand, blind: answers of both arms
   shuffled with labels hidden; grades saved before unblinding. Qwen3 count >= Llama count.

Reported, not graded: peak working set per arm, prompt and answer tokens, speed, Markdown/emoji in answers
(the page shows the answer as plain text).

If stage 1 fails: post the results on #299 and stop. If it passes: stage 2 (blind faithfulness check of the
`answer` set) gets its own rule, committed before its grading.
