- **Manual reader answer check.** `evaluations/issue-299-reader/` sends each model the exact
  request the Ask the manuals page sends, has the answers judged blind against the passages,
  and scores them with pass rules written before the run. Includes the first run (Qwen3 4B
  Instruct 2507 against Llama 3.2 3B: the reader stays on Llama). No installer changes. Part of #299.
  _[@boostedchaos](https://github.com/boostedchaos) - PR #TBD._
