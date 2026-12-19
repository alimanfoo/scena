# Tutorial

## Installation

Install the Scena plugin from your terminal using the commands for your
agent.

For **Claude Code**, run:

```sh
claude plugin marketplace add alimanfoo/marketplace
claude plugin install scena@alimanfoo
```

For **Codex**, run:

```sh
codex plugin marketplace add alimanfoo/marketplace
codex plugin add scena@alimanfoo
```

To check a prompt you wrote or edited, enter
`/scena:check my-prompt.scena.xml` in Claude Code or
`$scena:check my-prompt.scena.xml` in Codex. The skill reports the
checker's diagnostics verbatim and leaves the files unchanged. To check
or format prompts from a terminal or on commit, see the
[command line and pre-commit hooks](command-line.md).

## The cheese shop

You are the customer in Monty Python's cheese shop. The agent is the
proprietor. Ask for any cheese you like. The proprietor will give up to
five excuses before saying farewell.

```xml
--8<-- "cheese-shop.scena.xml"
```

### Play the cheese shop

[Download the cheese shop](examples/cheese-shop.scena.xml){download="cheese-shop.scena.xml"}
into your working directory, then open your agent there.

In **Claude Code**, enter:

```text
/scena:play cheese-shop.scena.xml
```

In **Codex**, enter:

```text
$scena:play cheese-shop.scena.xml
```

Try “Wensleydale?”, then “Stilton?”, then “Good afternoon.” On one
visit, Claude Code explained the shortage of Wensleydale like this:

> A coach party from Yorkshire cleared the whole wheel.

### [`<prompt>`](spec.md#prompts)

Everything between `<prompt>` and `</prompt>` belongs to one prompt.
Save it in a file ending in `.scena.xml`. The agent reads it directly.

### [`<context>`](spec.md#context)

```xml
--8<-- "cheese-shop.scena.xml:2:2"
```

These are facts the proprietor knows before you come in. They apply
throughout the prompt. Whichever cheese you name, the second sentence
settles the question of stock.

### [`<routine>`](spec.md#routines)

A routine gives a sequence of instructions a name. Playing the prompt
starts the one named `main`. To see what the sequence does, imagine a
shop with just its first and last instructions:

```xml
--8<-- "cheese-shop.scena.xml:4:7,14:15"
```

This proprietor welcomes you and immediately thanks you for your visit.
The intervening lines in the full prompt give you time to be a customer.

### [`<say>`](spec.md#say) and [`<yield>`](spec.md#yield)

```xml
--8<-- "cheese-shop.scena.xml:5:8"
```

The `<say>` element tells the proprietor what to say and leaves the
wording to them. At the `<yield/>`, the task waits for your next
message, then resumes on the following line with your reply available to
it.

### [`<while>`](spec.md#while)

```xml
--8<-- "cheese-shop.scena.xml:9:13"
```

“Stilton?” satisfies the `<test>`, so the proprietor gives an excuse and
waits again. “Good afternoon” takes you past the loop to the farewell.
The test is decided before each iteration. After the fifth excuse, the
proprietor waits for your next reply and then thanks you.

To have the agent write a variation for you, try:

```text
/scena:author bookshop.scena.xml Adapt the cheese shop for a bookseller who lends every book to the same aunt.
```

Use `$scena:author` in Codex. The author writes, checks, reviews and
formats the file. Its checker and formatter use
[uv](https://docs.astral.sh/uv/). Read the result, ask for any changes,
then play it.

## At the crossroads

Alice asks the Cheshire Cat which way she ought to go. The Cat would
first like to know where she wants to get to. In this scene from
_Alice's Adventures in Wonderland_, you take Alice's part. Two paths
lead away from the Cat. Tea is available at either destination.

```xml
--8<-- "crossroads.scena.xml"
```

### [`<choose>`](spec.md#choose)

The exchange begins just as it did in the shop. The Cat asks a question
and waits. This time your reply chooses a path. Say “the March Hare” and
the agent passes over the first `<when>` and executes the second. Only
the first matching branch runs. Ask for the railway station and both
tests evaluate to false. The Cat then offers the directions in
`<otherwise>` with undiminished confidence.

[Play the crossroads](examples/crossroads.scena.xml){download="crossroads.scena.xml"}
by saving the file and giving its name to `scena:play`, as you did for
the shop.

## The tin of pineapple

In Jerome K. Jerome's _Three Men in a Boat_, three friends have a tin of
pineapple and no tin-opener. Between them they do a great deal of work
on the tin. Imagine being the one who has to announce lunch afterwards.
The agent has their luncheon report and must draw up a menu.

```xml
--8<-- "pineapple.scena.xml"
```

### [`<do>`](spec.md#do)

The instruction to make a list gives the agent work to carry out. The
list is available to the instructions that follow. “Mustard ready” puts
mustard on it. “Tin of pineapple dented” leaves the fruit an
indeterminate distance from the table.

### [`<assert>`](spec.md#assert)

```xml
--8<-- "pineapple.scena.xml:12:12"
```

This checks the list the agent actually made. If the condition holds,
the next instruction announces pineapple. If it fails, the agent skips
that announcement. Nobody gets credit for nearly opening a tin.

### [`<try>`](spec.md#try) and [`<catch>`](spec.md#try)

The assertion sits inside a `<try>`. Its failure passes control to the
first matching `<catch>`. The one in the prompt has no test, so it
accepts any failure from the body. The agent still has to announce a
course. It has mustard and the entire French language at its disposal.

[Save the luncheon prompt](examples/pineapple.scena.xml){download="pineapple.scena.xml"}
and play it twice. On the second outing, change _dented_ to _open and
ready to serve_ and see which announcement you get.

## An interview with Lady Bracknell

In Oscar Wilde's _The Importance of Being Earnest_, Lady Bracknell
examines a prospective son-in-law. His income is satisfactory. His
account of having been found in a handbag at Victoria Station requires
some consideration.

You are the candidate. Lady Bracknell has two questions on her desk and
a procedure on file for asking each of them. Save these two files
together and play the interview.

[The interview](examples/interview.scena.xml){download="interview.scena.xml"}

```xml
--8<-- "interview.scena.xml"
```

[The enquiry procedure](examples/enquiry.scena.xml){download="enquiry.scena.xml"}

```xml
--8<-- "enquiry.scena.xml"
```

### [`<include>`](spec.md#includes)

The first file includes `enquiry.scena.xml`, so Lady Bracknell can call
the routine defined in the second file. The path is relative to the file
containing the include. Playing the interview starts its `main`. The
enquiry's routine runs only when called.

### [`<call>`](spec.md#call) and [`<param>`](spec.md#parameters)

```xml
--8<-- "interview.scena.xml:8:10"
```

The enquiry declares a parameter named `subject`. This call supplies
_income_ as the content of `<with-param>`, a value taken exactly as
written, so the agent asks about your means. The next call supplies
_parentage_. A `select` attribute in place of the content would describe
a value for the agent to find out instead. Both calls run in the
interviewer's session. She remembers what you told her about the money.

### [`<rule>`](spec.md#rule)

The enquiry's rule requires perfect civility throughout that routine,
including any routines it calls. A rule placed directly inside
`<prompt>` would apply to the whole interview, even the committee's
decision.

### [`<if>`](spec.md#if), [`<return>`](spec.md#return) and [`<exit>`](spec.md#exit)

Follow the same enquiry with three different answers to the question
about income:

- **“Five thousand pounds a year.”** The second `<if>` finds the
  particulars satisfactory. Its `<return/>` ends this call, and the
  caller proceeds to parentage.
- **“Oh, enough.”** If Lady Bracknell judges this insufficient, both
  tests are false. She records the matter for further enquiry, reaches
  the end of the routine and proceeds to parentage just the same.
- **“I wish to withdraw.”** The first `<if>` takes this branch. Its
  `<exit/>` ends the whole task from inside the call. Nobody asks about
  your parents. The handbag can remain in the cloakroom.

## Holmes meets Watson

Sherlock Holmes first meets Dr Watson in Arthur Conan Doyle's
[_A Study in Scarlet_](https://www.gutenberg.org/ebooks/244) (1887). You
play Watson. Introduce yourself and give Holmes something to infer from
your account.

```xml
--8<-- "holmes-watson.scena.xml"
```

### [`<think>`](spec.md#think)

[Play Holmes meets Watson](examples/holmes-watson.scena.xml){download="holmes-watson.scena.xml"}
and reply “I'm an army doctor, just back in London. My left shoulder is
stiff, and my face is tanned, though my wrists are pale.” Holmes uses
`<think>` to work out where you served from the account alone. The
deliberation uses no tool calls or messages. The following `<say>` gives
the deduction and explains the clues.

## The meeting above Magrathea

In Douglas Adams's _The Hitchhiker's Guide to the Galaxy_, a whale and a
bowl of petunias come into existence some distance above a planet. The
whale has questions. The petunias have been through this before. Our
scene gives the agent the job of taking the minutes.

```xml
--8<-- "magrathea.scena.xml"
```

### [`<parallel>`](spec.md#parallel)

Both `<do>` instructions belong to the same agent. It can begin the
petunias' review while the whale's questions are outstanding, as
capacity permits. Neither contribution depends on the other. The
minutes, however, require both. The `<say>` after `</parallel>` waits
for all the work that started. If several children fail, the group
reports their failures together.

[Play the meeting](examples/magrathea.scena.xml){download="magrathea.scena.xml"}.

## The Bellman musters his crew

In Lewis Carroll's _The Hunting of the Snark_, the Bellman puts to sea
with a crew whose qualifications have little obvious bearing on the
capture of a Snark. Here he records three recruits by profession and
asks them to supply the missing connection. The Bellman writes the roll
to `muster.txt`. Each recruit writes an application in private. There
are two pencils.

Save the muster and the form in the same directory, then play the
muster.

[The muster](examples/crew.scena.xml){download="crew.scena.xml"}

```xml
--8<-- "crew.scena.xml"
```

[The application form](examples/application.scena.xml){download="application.scena.xml"}

```xml
--8<-- "application.scena.xml"
```

### [`<for-each>`](spec.md#for-each)

`<items>` gives the list as written, one `<item>` per recruit, and the
Bellman reads it once. He writes the Barrister as present before writing
the Broker. Each item's iteration finishes before the next begins.

### [`<subagent>`](spec.md#subagent)

Each application goes to a fresh agent with its own session. The
subagent plays the file named in `from`. Its only clue to which recruit
it represents is the profession passed with `<with-param>`, whose
`select` describes the value for the Bellman to find out. The Bellman
receives its report. To audition for one part on its own, give
`scena:play` the file `application.scena.xml` followed by
`--profession Barrister`.

### [`<for-all>`](spec.md#for-all)

Here `<items>` describes the same crew list with `select`. The
`<for-all>` starts one child for each item. `max-concurrent="2"` lets at
most two recruits write at once. The Bellman waits for all the started
work and gets the reports back in muster order, whoever finishes first.
A `<for-all>` can also hold a single `<do>` when the current agent can
do the work itself.

### The sailing orders

By the quay, it occurs to the Bellman that some legal advice might be in
order. It also occurs to him that the tide is going out. This
alternative to the muster uses the same application form. Save the
[sailing orders](examples/dispatch.scena.xml){download="dispatch.scena.xml"}
beside it and play the orders.

```xml
--8<-- "dispatch.scena.xml"
```

#### [`<callback>`](spec.md#callback)

A [synchronous subagent](spec.md#subagent) makes the Bellman wait for
the report. Adding a callback lets him carry on once the Barrister has
been sent for. When the report arrives, the callback runs once with that
report as its input. It can put the opinion on record even if `main` has
finished and the ship has sailed.

## Tea with the Dormouse

Back in Wonderland, the Dormouse is sitting between the Hatter and the
March Hare. It can sleep through quite a lot of conversation and still
consider itself a participant. The agent plays the Dormouse. You can
test its claim.

```xml
--8<-- "tea-party.scena.xml"
```

### [`<whenever>`](spec.md#handlers)

The Dormouse makes its opening remark and `main` ends. The `<whenever>`
at the foot of the file stays installed. On each later user turn its
test examines the new message. A match starts a fresh task to deliver
one unlikely fact.

[Play the tea party](examples/tea-party.scena.xml){download="tea-party.scena.xml"}
and mention tea. Then talk about the weather. Three turns later you can
bring up tea again and the Dormouse will still have something to say on
the subject.

## Another visit to the cheese shop

The first cheese-shop prompt gives the proprietor up to five excuses.
This version keeps the conversation going until you say you're done.

[Play the open-ended cheese shop](examples/cheese-shop-converse.scena.xml){download="cheese-shop-converse.scena.xml"}.

```xml
--8<-- "cheese-shop-converse.scena.xml"
```

### [`<converse>`](spec.md#converse)

The opening `<say>` still asks which cheese you would like. At
`<converse>`, the task waits for your next turn. The conversation's
`<rule>` guides each excuse, and its `<until>` says when the
conversation ends. Ask for any number of cheeses, then say “That's all,
thank you.” The condition holds, so the agent continues to the farewell.
