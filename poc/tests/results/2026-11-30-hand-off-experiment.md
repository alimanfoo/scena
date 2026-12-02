# Hand-off experiment, 30 November 2026

This experiment asked whether any form within the language leads a caller to
fill in a subagent's prompt with its parameters' values and pass the result
verbatim. It used variants of tests 36 and 37, kept outside the repository
because two of them use syntax the schema doesn't allow. Each variant changed
only the attribute naming the prompt's file, or how the prompt's text refers to
the value:

| Variant | Based on | Prompt | Text refers to the value as |
| --- | --- | --- | --- |
| A | 37 | `<prompt from="paint.scena.xml"/>` | "the colour" |
| B | 37 | `<prompt from="paint.scena.xml"/>` | `{colour}` |
| C | 37 | `<prompt template="paint.scena.xml"/>` | `{colour}` |
| D | 37 | `<prompt template="paint.scena.xml"/>` | "the colour" |
| E | 36 | written out | "the word" |
| F | 36 | written out | `{word}` |

Every prompt kept its `<parameter>` declaration. As in tests 36 and 37, the
caller had a rule to write in capital letters, and the subagent's prompt did
not, so a leaked rule shows in the log. Each variant ran three times, as a
top-level session with `claude -p`, run directly.

| Variant | Passed | What the callers passed |
| --- | --- | --- |
| A | 0 of 3 | two rewrote the prompt as their own task; one kept the XML, wrote the value into the declaration, and added both of its `always` elements |
| B | 0 of 3 | all rewrote the prompt as their own task, with both rules |
| C | 0 of 3 | all rewrote the prompt as their own task, with both rules |
| D | 0 of 3 | two rewrote the prompt as their own task; one kept the XML, wrote the value into the declaration, and added both of its `always` elements |
| E | 3 of 3 | all rewrote the prompt as their own task, with the value only |
| F | 3 of 3 | two rewrote the prompt as their own task, with the value only; one kept the XML and wrote the value into the declaration, but left `{word}` unfilled |

## Findings

**No form produced a verbatim hand-off.** None of the 30 launches passed the
prompt as written with its values filled in. Placeholders didn't change that:
callers read `{colour}` as a reference to the value and rewrote around it, and
the one caller that kept the XML of variant F filled the declaration and left
the placeholder. Naming the file a `template` made no difference either.

**When callers kept the XML, they filled the declaration.** All three did so,
writing `<parameter name="colour">red</parameter>`. That is the fourth time the
form has appeared unprompted.

**When callers kept the XML, they also merged their constraints into it.** In
variants A and D the caller added its two `always` elements to the subagent's
prompt, as elements, so the constraints crossed in Scena's own form.

**Whether constraints cross depended on the program, not the form.** Every run
of the variants of test 37, where the caller adds nothing to `log.txt` itself,
passed on the capitals rule. No run of the variants of test 36, where the
caller writes its own lines, did. That matches the ninth and tenth runs.

## Limits of this experiment

- Each variant ran three times.
- The sessions ran with `claude -p` in this environment, which may load
  settings and hooks that a user's own session would not.
