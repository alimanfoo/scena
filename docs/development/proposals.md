# Proposals

A proposal is a change to this repository, however small, that someone
puts forward in an issue, a review finding, a pull request or a
conversation. Each proposal answers the questions below. A proposal
whose answer to any of them counts against it needs a strong reason to
go ahead.

1. **Purpose.** How does it serve [Scena's purpose](purpose.md), and
   does it fit what [the product](product.md) is? It is weighed against
   the whole project, not only the issue at hand.
2. **Value.** What problem does it solve, and who has met it? A problem
   that nobody has met is not yet a reason.
3. **Evidence.** What shows that the problem is real and that the change
   solves it: records of what agents did, the repository as it stands,
   or behaviour that was tried? A prediction from reading a skill or a
   document is a hypothesis until a record confirms it.
4. **Alternatives.** What else would solve the problem, including
   removing something, making the change where the behaviour is defined,
   or doing nothing?
5. **Cost.** What does it add: new machinery, a new concept, a second
   statement of a fact, or instructions that every session of a skill
   reads?
6. **Impact.** What does it change for the people who use Scena? Does it
   change [the interface](release.md#versions), and does it break
   prompts already written?
7. **Precedent.** What do comparable projects do, and does the reason
   behind their choice apply to Scena?

## Sources

- Swift Evolution, "What goes into a review?": the form, questions for a
  reviewer to answer about a proposal.
- Robert Griesemer, "Go 2, here we come!", 2018: its proposal selection
  criteria for Value ("address an important issue for many people") and
  Impact ("have minimal impact on everybody else").
- The Rust RFC template: Alternatives, Cost and Precedent, from its
  sections "Rationale and alternatives", "Drawbacks" and "Prior art".
