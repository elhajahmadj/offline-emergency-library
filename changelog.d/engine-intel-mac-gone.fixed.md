- **Fresh installs get the AI engine again.** llama.cpp stopped publishing its Intel Mac build on
  2026-12-11, so none of the recent builds had the files for all 8 platforms and both installers
  skipped the engine on every computer. They now use `b13171`, the last build with all 8 files,
  when no recent build has them. The source health check follows the same rule. Part of #324.
  _[@boostedchaos](https://github.com/boostedchaos) - PR #TBD._
