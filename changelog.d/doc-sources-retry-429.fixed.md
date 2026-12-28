- **The manual source check no longer fails on a busy server.** An archive.org answer of
  HTTP 408 (timeout) or 429 (too many requests) that outlasts the retries is now a warning,
  like a 5xx. It was reported as "source gone". 404 and the other 4xx still fail.
  _[@boostedchaos](https://github.com/boostedchaos) - PR #330._
