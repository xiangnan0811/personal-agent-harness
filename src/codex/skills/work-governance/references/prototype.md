# Question-driven prototype

Use for an explicit prototype request or an authorized design experiment that
needs runnable evidence. Answer one stated design question with disposable
behavior. Treat the result as evidence about that question. [Upstream adaptation](upstream-notices.md).

## Bound the experiment

Identify the question, the minimum observable behavior that would answer it, the relevant constraints and what the experiment deliberately cannot prove. Carry settled decisions rather than reopening the entire design. If the question is vague, derive it from the request and current evidence or ask only the necessary clarification.

Choose the smallest runnable logic/UI with visible state and realistic inputs for that question. For a latency question, expose the measured operation and conditions; for an interaction question, expose the meaningful states and actions. Synthetic data is acceptable when identified and suitable for the question, never as a claim of real integration. Do not stub out the very behavior being investigated.

## Placement and execution

Use an exclusively reserved work directory under [development scratch](development-scratch.md). If the project's router/build tooling requires integration at another project path, obtain that location's explicit authorization before writing; record the exact owned paths and avoid overwriting user content. Do not select an external temp directory, personal tool home, prototype branch or commit by default.

Label the artifact and any visible UI nonproduction. Keep dependencies minimal and within existing authorization; a prototype request does not independently authorize installs, production data writes, remote publication or service exposure. Make important state visible rather than hiding it behind fake success or opaque logs.

Run the behavior needed to exercise the question when authorized. Describe input/actions, observable result and limitations. A compiling scaffold, screenshot of an unexercised screen or a stub returning expected values cannot answer a runnable-behavior question. Missing access or a necessary real integration is an explicit evidence limit, not permission to fabricate the result.

## Return the learning

Report the question, exact artifact/run location, what was exercised, the answer supported by observation, remaining uncertainty and the smallest justified next step. Distinguish measured facts from inference. Keep source/logs only while needed for the experiment, requested demonstration or pending handoff, then use authorized scratch cleanup.

Do not silently adopt the prototype as accepted production code. Production implementation requires its own authority and the [completion contract](completion.md); prototype success alone does not establish production safety, coverage or acceptance. Do not automatically commit, clear context or launch a new session.
