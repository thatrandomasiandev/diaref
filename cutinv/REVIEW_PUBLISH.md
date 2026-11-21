# R6 Publish Re-review

Reviewed inputs:

- `cutinv/publish.py`
- `cutinv/SPEC.md`
- Prior publish finding in `cutinv/REVIEW.md`

## Blocking Re-review

No blocking issues found.

Checks:

- A group without `query_order` cannot emit body bytes. `_coerce_group(...)` raises `PublicationRefused("refusal.missing_query_order")` before returning rows, queries, subjects, or an order to `publish_groups(...)`.
- Missing `query_order` no longer falls back to set iteration or `sorted(queries)`.
- Query ordering is the caller-supplied `query_order` tuple. Publication buckets are initialized from that order and emitted only by iterating that order.
- Concatenation across groups follows the order of the `groups` argument because `publish_groups(...)` appends output inside a single forward loop over `groups`.
- `tau != 0` cannot emit a body. `publish_groups(...)` raises `PublicationRefused("refusal.nonzero_tripwire_tau")` before allocating or extending the output body.
- Kept rows are restricted to the group's primary queries and `U_G` subjects: a row is added to an output bucket only when `query in queries and subject in subjects`.

publish_recheck_blocking_total: 0
