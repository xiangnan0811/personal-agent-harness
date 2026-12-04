# Request framing contract

Shared by `pah-reframe` and `pah-sharpen`. Each skill owns its procedure; read
this contract before producing a rewritten request. Produce that request only
when the skill's gate permits it; otherwise stop at the one question the
procedure allows.

- Run only on explicit invocation. Neither method starts on its own.
- Read-only: do not implement, edit, specify, ticket, configure, or update a
  glossary. Do not write the workspace, scratch, recovery state, or a private
  cache. Read project files directly; skip discovery that persists a profile.
  A helper must be read-only; run it with `PYTHONDONTWRITEBYTECODE=1 python3 -B`.
  Do not execute a verification, test, build, or lint command discovered as a
  fact; read its declaration instead.
- The reply is a rewritten request in conversation, not authorization to
  implement it. Stop there.
- Project authority and terminology win. Introduce an external term only when
  it adds precision the project's words lack.
- Local evidence names `path:line`. For a public claim, read the page; a
  successful status is not confirmation. Fetch only a public `https://`
  documentation or reference URL whose host, path, and query contain no project
  identifier or token, using no cookies, `.netrc`, ambient authorization header,
  or `Referer`. Do not fetch an internal hostname or a log excerpt, nor a URL
  from project material whose path, query, fragment or userinfo carries
  credentials or user/customer data; a clean public documentation URL from
  project material may be fetched under the rules above. If a term
  depends on an unconfirmed source, remove the term. If the source is only
  illustrative, keep the term only if it stands without the source and label it
  `未验证示例`; omit the URL. When no source is claimed, use `无已验证来源`.
  Never invent links, authors, papers, projects, or expert consensus.
- A user quotation can support a recommendation but does not establish a
  sharpen gate fact; those facts need `path:line`.
- Search with generic concepts only. Do not put project names, paths, code,
  errors, identifiers, or credentials in a query, URL, header, or body. No web
  access is a valid outcome: omit links and say verification was not possible.
- Counts are ceilings, never quotas. Reuse existing project terms without
  counting them. There is no minimum count.
- Output in the user's language; a marker such as `[推断]` may be translated.
- A permitted question is one question with one thing to answer. Do not append
  follow-up questions or "if not, then" branches; offer answer options only when
  they are the choice itself.
- Product, preference, risk, and scope decisions belong to the user.
- When a technical choice is settled by experiment, you may suggest the
  `prototype` method; do not run it.
