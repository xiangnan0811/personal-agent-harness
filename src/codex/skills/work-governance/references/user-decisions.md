# Decisions during work

Use these examples selectively. A simple clarification can fit in one sentence.
Keep the explanation with the question, including in a terminal form. If space
is tight, cut internal history and identifiers first. Put shared consequences
once above the options. Make labels meaningful even when shown alone.

## Find the decision

- **Technical disagreement.** Two reviewers prefer different internal retry
  implementations. Check the existing contract and test failure handling.
  If both preserve the same guarantees, choose the better fit and proceed.
- **Wrong choices.** A user wants a service running on a replacement server.
  Both proposed folders leave the service stopped. Investigate start and health
  checks. If the user says “I don't understand the folder question”, explain
  what would happen after restore and correct the success criterion. Don't
  treat confusion as acceptance of the first option.
- **Prior decision.** A user ruled out changes to container settings. A worker
  suggests mounting extra storage. Investigate alternatives within the agreed
  constraint. Reopen only if new evidence materially changes feasibility or
  risk. Explain that evidence and retain the original constraint until changed.

## Show the difference in practice

Example when upgrade effort is still open, in the user's language:

> 你希望在 NAS 上换一次镜像就能升级。现在小文件能恢复，大文件扫描会耗尽临时空间。
> 镜像自己无法扩大这块空间。
>
> - A. 继续只换镜像。现有用户省去配置，但要等我们验证另一种扫描方式，交付时间还不确定。
> - B. 首次升级时再更新一次容器启动配置。以后照常换镜像，可以沿用现有的大文件扫描方式。
>
> 我建议 A，因为你希望普通用户自己就能升级。如果大文件恢复更急，B 能更早用上。
> 这次能接受首次升级多改一次配置吗？

For a backup, start with a failure the user can picture. If a server disappears
tomorrow, central records survive in the archive. Unsent measurements on that
server may be lost. Compare creating a recovery point now, briefly pausing
reachable collectors to include their queues, and waiting for full access.
Explain the monitoring gap versus time without a new backup. Recommend based
on the user's recovery priority. Avoid implying a partial copy protects every host.

## Interpret the reply

Ask for the smallest outstanding choice. Group independent related choices
when useful. Defer branches that depend on an earlier answer. For a missing
fact, ask for that fact directly. For permission, name the action, scope,
impact and what waiting means. Keep advice visible in words even with a default.

Check how the host obtained the answer. A timeout may return populated fields.
Leave unanswered choices open, continue independent work and preserve any
existing authorization. If the user rejects the framing or supplies another
option, update the plan from their actual words. Resolve contradictions before
acting on the affected part. On handoff retain the decision and its scope,
including any conditions, separately from recommendations still awaiting input.
