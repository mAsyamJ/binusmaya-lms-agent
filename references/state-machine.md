# State machine and acceptance gates

## Two independent dimensions
Agent status: DISCOVERED, PREPARED, AWAITING_STUDENT, VERIFIED, BLOCKED, NOT_AVAILABLE, RECONCILE_REQUIRED. Raw LMS status is separate and preserved exactly (for example Not Started). Availability is separate from completion; locked/closed records are BLOCKED, not complete. A verified claim needs genuine student action and structured item-level evidence. No synthetic completion or unattended graded posting.

Transitions: DISCOVERED -> PREPARED / AWAITING_STUDENT / BLOCKED / NOT_AVAILABLE / VERIFIED (existing genuine completion); PREPARED -> AWAITING_STUDENT / BLOCKED; AWAITING_STUDENT -> VERIFIED / BLOCKED / RECONCILE_REQUIRED; RECONCILE_REQUIRED -> VERIFIED / AWAITING_STUDENT / BLOCKED after read-only reconciliation. Reopened items must be rechecked. Only a fresh observation can support VERIFIED. Store the current raw LMS state, next action and evidence; never infer that a green category means all items are complete.

## Identity and coverage
Expected pairs derive from scope courses x inclusive session range. Each pair has exactly one coverage record. Each of six known categories has observed status INVENTORIED, EMPTY, UNAVAILABLE or BLOCKED. Preserve additional categories in notes and investigate rather than assume they are equivalent. Every inventoried category must have at least one activity. Cross-route assessment deduplication uses a stable source_key, not title. If no stable identifier is exposed, derive from verified class/course/session/type and exact item identifier; flag ambiguous identity BLOCKED, never combine by title only. Thread identity is distinct from forum contribution identity; count genuine existing contributions and respect instructor-specific rules.

## Deadlines
Store raw UI timestamps, due_at, session_end_at and deadline_source (ITEM, SESSION, UNKNOWN). ITEM requires explicit item due date; SESSION requires explicit session end. Unknown sorts last. Scheduler returns pending items ordered by deadline, then stable key, with overdue/current/unknown buckets. Prioritize configured cutoff without dropping later or unknown items from inventory. Check opening/closing rules live before any student action.

## Persistence
Single writer owns run ledger; checkpoint after each observation. Atomic write via same-directory temporary file + fsync + replace. Keep prior source evidence local. Stop and reconcile if browser or ledger identity changes. Never auto-promote local draft to LMS submitted. Report structure/coverage/completion independently.

## Acceptance
Shape gate validates data types, scope, uniqueness, timestamps, evidence structure. Coverage gate requires all expected pairs and category accounting; blockers are explicitly represented. Completion gate additionally requires live-access declaration, fully inventoried/empty categories, no blockers and all actual activities VERIFIED. These are structural checks, not independent proof of truth; live reviewer must inspect the evidence.

## Activity evidence object
Each entry: `kind`, `item_id`, `observed_at` (timezone-aware), `observed_state` (exact raw LMS state), `reference` (private evidence pointer), `completion_observed` (boolean, true only for actual completed item evidence). The validator checks consistency but cannot determine freshness or whether the declared observation is truthful. A live reviewer must check both.
