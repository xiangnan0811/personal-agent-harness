## Decision grilling

Use `$grill-with-docs` automatically when a request may contain a material
user-owned decision about product intent, scope, external behavior,
compatibility, irreversible risk, or independent authorization. Inspect the
repository and applicable current decisions before asking anything.

When no material user-owned decision remains, exit the check silently and
continue the authorized work. Do not require a ceremonial question or final
confirmation. Ask one concise question at a time only when its answer changes
the outcome and cannot be established through safe research or verification.
Closer project rules may add a genuine risk gate but must not turn a
repository-answerable fact into a user question.

