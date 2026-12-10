# v2 audit and decision record

Sources: original six skill files, supplied UI screenshots, public documentation in browser.md. Live selectors, status semantics beyond published documentation, session availability and account data remain unverified.

| Defect | v2 remedy |
|---|---|
| Empty ledger accepted as structure pass | Separate shape, coverage and completion gates |
| Unvalidated category or activity fields | Required fields, canonical activity types, class/session checks |
| Duplicate IDs only | Stable source key unique across discovery paths |
| Weak evidence requirement | Structured item-level evidence, observed timestamp, observed state and student confirmation |
| Ambiguous deadline and forum rules | Separate session/assessment dates, stable ordering, per-thread identities, no universal forum count assumption |
| No checkpoint implementation | atomic same-directory write and replace; single writer |
| State ambiguity | separate agent status and raw LMS state; explicit unresolved states |
| No executable regression suite | stdlib offline tests; no live LMS calls |

Decision: prioritize reliability and legitimate learning assistance, not unattended attendance, progress or submission impersonation. A verified LMS UI status is distinct from actual learning. Preserve observed dates as an example configuration, and never infer universal scoring from 33% progress in one screenshot. No real student data or screenshots included.
