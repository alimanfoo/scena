# Vocabulary

Scena's vocabulary is the set of terms that
[the specification](../spec.md) and [the semantics](semantics.md)
define. The specification defines the terms of the language. The
semantics defines the terms of the execution environment and of its
formal model. Each term is defined once, in bold.

Each term has one meaning, and each concept one term. The code, the
documents, the skills and the issues use the terms with these meanings,
and do not use a term in another sense where it could be misread. A
concept that needs a term is defined in the specification or the
semantics, not here.

All other words have their ordinary meanings, or their established
meanings in their field.

## Deprecated terms

These words have been used for a concept that has another term. Each is
deprecated only in the sense given.

| Deprecated                                           | Use instead                                    |
| ---------------------------------------------------- | ---------------------------------------------- |
| perform, for a prompt or an instruction              | [execute](../spec.md#prompts)                  |
| pass, for one execution of a loop's instructions     | [iteration](../spec.md#for-each)               |
| conversation, for a session                          | [session](semantics.md#execution-environment)  |
| child, for any subagent                              | [subagent](semantics.md#execution-environment) |
| test or evaluate, for what an agent does with a test | [decide](../spec.md#tests)                     |
| entry point or initial routine                       | [routine named `main`](../spec.md#prompts)     |
| unit, for a prompt with its includes                 | [prompt](../spec.md#prompts)                   |
| Scena XML                                            | [prompt file](../spec.md#prompts)              |
