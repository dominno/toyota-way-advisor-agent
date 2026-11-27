# Evaluation scenarios

[cases.json](cases.json) holds **10 conversation scenarios** for checking how a model behaves with the skill. Each scenario has a mode, a user prompt, context, and explicit pass and fail criteria. The test suite checks only the file's structure; it does not run a model.

## Run a scenario

1. Start a fresh assistant thread with the skill installed.
2. Send the scenario's `prompt` unchanged. Provide its `context` only where a real user would, such as the current local date. Do not give the model the criteria or an expected answer.
3. Assess the response against `pass_criteria` and `fail_criteria`. Record the model, date, and skill version with your result, outside this repository if it contains personal data.

## Development trials so far

In November 2026 the package author ran three scenarios once each, in Polish, before the first release. Two met their criteria. The third exposed a date-grounding error: the response paired "tomorrow" with the user's current date. A rule requiring the user's current date and timezone before naming calendar days was added to the skill, and a repeat with explicit date context passed. Because both the instruction and the context changed, that repeat does not isolate the effect of the rule.

These were development trials assessed by the author, not an independent benchmark. The other seven scenarios have not been run, and there was no comparison against the model without the skill. Claims of effectiveness require held-out cases, comparable cost, repeated trials, and independent human assessment.
