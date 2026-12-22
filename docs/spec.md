# Language reference

## Prompts

A **prompt** is what a **prompt file** holds, together with what the
files that it includes hold. A prompt file is an XML file, which has no
document type declaration, and whose root element is `prompt`. The file
is encoded in UTF-8 without a byte order mark. An element that holds no
content can hold white space, which means nothing. The `prompt` element
holds zero or more includes, then zero or more contexts, then zero or
more rules, then zero or more routines and handlers in any order. Each
routine has a `name` attribute. A **name** is one of the letters `a` to
`z` or `A` to `Z`, followed by any number of those letters, the digits
`0` to `9` and hyphens, in any order. No two routines of a prompt have
the same name. By convention, a prompt's file name ends in `.scena.xml`,
and the prompt has the layout that `scena-lang format` gives it. A
prompt is **valid** if it meets every requirement that this reference
places on what it holds.

**Executing** a prompt installs its handlers and executes its routine
named `main` if it has one. Any other routine is executed only when
called. A request to execute a prompt gives arguments by parameter name
for its routine named `main`. A request cannot be executed as it states
if it omits a parameter with no default or uses a name that is
undeclared or repeated.

A **task** is a part of a prompt's execution that starts in `main`, in a
handler or in a callback, and has its own sequence of instructions and
routine calls. The instructions that a task starts with are its
**body**: those of `main`, of a handler after its test, or of a
callback.

## Includes

An **include** is an `include` element, which holds no content, and
whose `from` attribute is the path of another prompt's file, relative to
the directory of the file that holds the include if it is not absolute.
The contexts, rules, routines and handlers of the prompt that an include
names, and of the prompts that it includes, are the including prompt's
too. A file that more than one include names is included once.

No prompt includes itself, directly or through the prompts that it
includes, and a prompt that is included has no routine named `main`.
Each call in a prompt's file names a routine of that file, or of a file
that it includes, directly or through other files.

## Handlers

A **handler** is a top-level `whenever` element holding a test followed
by one or more instructions. Its test concerns the user message starting
a new turn in the same session. The invocation itself, inputs within a
turn, tool results, agent messages and subagent reports do not trigger
handlers. Handlers remain installed after `main` finishes. An installed
handler alone does not keep a turn open.

For each subsequent user turn, the agent considers the handlers once in
declaration order, as if each included file appeared in place of the
first include that names it. When the test holds, the handler's
instructions execute as a new cooperative task with the message as its
input. An identical message on another turn is a new event, even if an
earlier firing of this handler is still suspended.

The agent executes each matching handler until it finishes or suspends
at a `yield` or `converse` before resuming the tasks already waiting at
the start of the turn. Each of those tasks receives the same input, in
its own place in its own calls. A task that suspends during this turn
waits for the next user turn. An uncaught failure in one handler is
reported as a task failure and the other handlers and waiting tasks can
still execute.

## Routines

A **routine** is a `routine` element, which holds zero or more
parameters, then zero or more contexts, then zero or more rules, then a
sequence of one or more instructions. Each time a routine is executed,
its sequence of instructions is executed. When a sequence of
instructions is executed, its instructions are executed in order, each
one once, unless one fails, as the section on failure describes; a
`return` or an `exit` element ends the sequence early; or the task
suspends at a `yield` or `converse` element and no input resumes it. No
instruction follows a `return` or an `exit` element in the same sequence
of instructions.

## Parameters

A **parameter** is a `param` element whose `name` attribute is a name,
as a routine's is. No two parameters of a routine have the same name. A
parameter may give a default value in either form that a `with-param`
uses. A parameter with no text other than white space and no `select`
attribute has no default.

Each time a routine is executed, an explicitly supplied value takes
precedence over the parameter's default. After the supplied values are
established, the agent establishes the omitted parameters' defaults in
declaration order, before the routine's first instruction. The routine's
contexts and rules are in force. A default with a `select` can fail as a
`with-param` with a `select` can, and its failure propagates from the
routine.

A parameter's name in the text of its routine's instructions, contexts
and rules means its bound value, including while one of those contexts
or rules is in force in a routine that it calls.

## Instructions

An **instruction** is an element that states something for the agent to
do. The agent reads the text of each element of the prompt in the light
of the whole prompt, except the contexts that are not in force, so the
text can refer to other instructions, and to what they produced. The
text cannot cause an instruction to be executed, skipped or repeated, or
change the order in which instructions are executed, other than through
the truth value of a test, the list that the `items` element of a
`for-each` or `for-all` element gives, or a failure.

By convention, text that the agent must write or say exactly, on one
line, is in double quotes, so that it cannot be read as part of the
sentence: `Add the heading "Release notes" to README.md.`, for instance.
Code, such as a command, is a Markdown code span, in backticks. Text
whose line breaks and indentation must be kept, such as several lines of
code, or several lines that the agent must write exactly, is a Markdown
fenced code block. A literal value is not in quotes, since it is the
value itself. A `select` attribute whose text holds double quotes is
delimited with single quotes:
`select='the line after "start" in log.txt'`.

### Do

A `do` element is an instruction that holds text stating a piece of
work. When a `do` element is executed, the agent does the work, and uses
its judgement as to how. If the work is not achieved, the `do` element
fails, as the section on failure describes.

By convention, a `do` element states work whose result can be seen, and
deliberation is expressed in a `think` element.

### Say

A `say` element is an instruction that holds text describing something
to say. When a `say` element is executed, the agent says what the text
describes in the text of the response that it is generating, not in its
thinking or in a tool call.

By convention, consecutive `say` instructions in a task's execution,
even across a branch, are expressed as one `say` element.

### Think

A `think` element is an instruction that holds text other than white
space, stating something to think about. When it is executed, the agent
thinks about what its text states without making a tool call or sending
a message. Scena gives no guarantee about how the agent uses or retains
its conclusion. A following `assert` can fail if a required conclusion
does not hold.

### Call

A `call` element is an instruction whose `routine` attribute names a
routine of the prompt and which holds only `with-param` elements. Each
names one of the routine's parameters in its `name` attribute and gives
that parameter's value as the section on values describes. The names are
distinct and cover every parameter with no default. The agent
establishes the supplied values in document order in the caller's scope.
Then it executes the named routine in place of the call, binding its
parameters as above. No routine calls itself, either directly or through
the routines that it calls.

### Subagent

A `subagent` element is an instruction whose `from` attribute is the
path of another prompt's file, relative to the directory of the file
that holds the `subagent` element if it is not absolute. That prompt has
a routine named `main`, and the `subagent` element supplies its
`with-param` elements as a call would, optionally followed by one
`callback`. The agent that executes the `subagent` element is its
**caller**. The caller establishes each supplied value and passes it as
the argument: a literal value exactly, and a value that a `select`
attribute describes in text that the subagent can read without the
caller's context, "pull request 42", for instance, rather than "this
pull request".

A prompt executed by a subagent is **non-interactive**. Its file and
every file it includes, directly or through other files, must be free of
`yield`, `converse`, `whenever` and `callback` elements. The same rule
applies to every nested subagent's prompt.

The caller launches a subagent to execute that prompt with those values
as its arguments. The subagent establishes the defaults for omitted
parameters when it enters `main`. It starts with nothing of the caller's
session. A subagent without a callback is **synchronous**. Outside a
[group](#parallel), the caller waits for a synchronous subagent's
execution to end. The subagent's last message is its **report**, which
is what the `subagent` element produced. The text of later instructions
can refer to that report. Nothing else of the subagent's session reaches
the caller, so, by convention, a prompt that a subagent executes ends
with a `say` element that states what its caller needs. What the
subagent changes, such as files, stays changed.

Only the values of the `with-param` elements pass to the subagent. The
routines of the prompt that holds the `subagent` element are not part of
the prompt that the subagent executes, its contexts and rules are not in
force in the subagent's execution, and its rules do not restrict what
the subagent does. A prompt is invalid if a `subagent` element names a
prompt that holds the same element or reaches it through `include` or
`subagent` elements.

### Callback

A `callback` holds one or more instructions. A child of a `parallel` or
`for-all` has no callback.

A subagent with a callback is **asynchronous**. Once the launch
succeeds, the caller continues its work. When the report arrives, the
caller executes the associated callback once as a separate task in the
same session, even if the launching task has ended. Its input is that
launch's report, including a report of failure. If the subagent ends
without a report, the callback receives notice of the missing report.
Failure to establish an argument or launch the subagent propagates at
the launch site and starts no callback.

The callback starts with the prompt's contexts and rules in force and no
parameter values or routine calls from the launching task. It may call
routines of the prompt. Its scheduling relative to other ready work is
unspecified. A `return` from the task's outermost body, an `exit`, or an
uncaught failure ends that task alone. The agent reports an uncaught
failure in the task that incurred it. Pending callbacks still execute.

### Parallel

A `parallel` element holds two or more children, each a `do` or a
`subagent`. A `parallel` or a `for-all` element is a **group**. The
agent establishes all subagent arguments in document order before
starting any child's work. If an argument fails, its failure propagates
at that point.

The agent starts the children in document order, together when possible.
It starts the next child before waiting whenever capacity permits. A
`do` requests its ordinary work from the agent executing the group, with
the same parameters, contexts and rules in force. A subagent executes
its prompt in a fresh session as usual. Children share external state.
Their effects and completions can occur in any order.

The agent attempts every child, even after a failure, and waits for all
started work to finish. If any child failed, the group fails once,
giving each failed child's position and reason. Otherwise it produces
the subagents' reports in document order. A `do` contributes no report
to this list. Later instructions can refer to its work as usual.

### If

An `if` element is an instruction that holds a test, then a sequence of
one or more instructions. When an `if` element is executed, its test is
decided, and if it holds, its sequence of instructions is executed.

### Choose

A `choose` element is an instruction that holds one or more `when`
elements, then at most one `otherwise` element. A `when` element holds a
test, then a sequence of one or more instructions, and an `otherwise`
element holds a sequence of one or more instructions. When a `choose`
element is executed, the tests of its `when` elements are decided in
order, until one holds, and the sequence of instructions of that `when`
element is executed. If none holds, the sequence of instructions of the
`otherwise` element, if there is one, is executed.

### For-each

A `for-each` element is an instruction that holds an `items` element,
then a sequence of one or more instructions. The `items` element gives a
list, as the section on values describes. When a `for-each` element is
executed, the agent establishes the list at that point, and the sequence
of instructions is executed once for each item of the list, in the
list's order. Each execution of the sequence of instructions of a
`for-each` or `while` element is an **iteration**. In an iteration, a
reference to an item of the list, in the text of the elements that the
`for-each` element holds, means the item of that iteration, and where
`for-each` elements are nested, a reference that could mean the item of
more than one of them means the item of the innermost. What the
iterations do does not change the list.

### For-all

A `for-all` element holds an `items` element followed by one `do` or
`subagent`. Its optional `max-concurrent` attribute is a positive
integer written as for the `limit` of a `while`.

The agent establishes the list once. It gives one child for each item,
including repeated items. In the child's `do` text or the `select`
attributes of its `with-param` elements, the **current item** means that
item. The agent establishes subagent arguments in list order and, within
each item, in document order. Failure to establish the list or an
argument propagates before any child starts.

The children execute as for `parallel`, in list order. At most
`max-concurrent` children may be active at once if the attribute is
present. A child is **active** from the start of its work until that
work succeeds or fails, including while a background command is running
to achieve it. A group failure gives each failed child's position, item
and reason. On success the reports are in list order. An empty list
requests no work and produces an empty list of reports.

### While

A `while` element is an instruction that holds a test, then a sequence
of one or more instructions, and whose `limit` attribute is a positive
integer, written in the digits `0` to `9` with no leading `0`. When a
`while` element is executed, its sequence of instructions is executed
repeatedly. Before each [iteration](#for-each), the test is decided, and
if it does not hold, the execution of the `while` element ends. It also
ends after as many iterations as its limit, without deciding the test
again.

### Assert

An `assert` element is an instruction that holds text that describes a
condition. When an `assert` element is executed, the agent decides the
condition as it decides a test, and the `assert` element fails if the
condition does not hold.

### Try

A `try` element is an instruction that holds a sequence of one or more
instructions, then one or more `catch` elements. A `catch` element holds
a test or none, then a sequence of one or more instructions. The `catch`
elements with a test come first, and at most one has none, a
**catch-all**, which comes last.

When a `try` element is executed, its sequence of instructions is
executed. If a failure reaches the `try` element from that sequence, the
tests of its `catch` elements are decided in order, about the failure,
until one holds, and the sequence of instructions of that `catch`
element, or of the catch-all if none holds, is executed. The execution
of the `try` element then ends. If no `catch` element is executed, the
failure propagates outward, as does a failure in the test or the
instructions of a `catch` element: a `try` element does not catch a
failure in its own `catch` elements.

### Return

A `return` element holds no content. It ends the innermost routine call
in the current task. The task continues after the corresponding `call`.
If there is no such call, it ends the current task, whether that task
started in `main`, a handler or a callback. No `try` catches a `return`.

### Exit

An `exit` element is an instruction that holds no content. When an
`exit` element is executed, the current task ends: what is left of the
execution of each sequence of instructions, element and routine that
holds the `exit`, and of each routine whose call led to it, is not
executed, and no `try` element catches it.

### Yield

A `yield` element is an instruction that holds no content. When a
`yield` element is executed, the task suspends until the next user turn.
Other ready tasks can continue. The new turn's input resumes the task
after the `yield`, and the text of the elements executed after it can
refer to the input, as it can to what an instruction produced. A `say`
element before a `yield` can ask a question, and a test after it can
decide whether the input answers it. If no input follows, the task stays
suspended, and nothing fails. Where the input requires the agent to do
other than what the prompt states, such as to skip an instruction, the
prompt cannot be executed as it states, as where the user requires what
a rule forbids.

The suspensions of a [`converse`](#converse) follow the same turn
scheduling. A reply resumes the task within the conversation.

### Converse

A `converse` element holds zero or more contexts, then zero or more
rules, then one `until` element. The exchange between the agent and the
user that a `converse` element requests is its **conversation**. The
`until` holds text other than white space stating the condition that
ends the conversation. The condition can be an outcome the agent works
towards or a stop condition the user decides. The author can state the
conversation's purpose in a context or rule.

A preceding `say` can introduce the conversation. At `converse` the task
first suspends as at a `yield`. After each reply, if its condition
holds, the task continues after `converse`. If the reply shows that the
condition can no longer come to hold, such as when the user declines to
continue, the `converse` fails. Otherwise the agent responds and does
the work the conversation calls for, then suspends again. There is no
limit on turns. If no reply arrives, the task stays suspended.

## Tests

A **test** is a `test` element, which holds text that describes a
condition. When a test is **decided**, the agent finds out whether the
condition holds at that point, and uses its judgement as to how, but
does nothing to make the condition hold, or not hold.

## Values

A `param` with a default and a `with-param` each give a **value**. An
`items` element gives a **list** of values, which are its **items**.

A `param` with a default or a `with-param` either holds a literal value
as its content or has a `select` attribute and no content. An `items`
element either holds one or more `item` elements, each of which holds a
literal value as its content, or has a `select` attribute and no
content.

A **literal value** is the content of its element exactly as written,
except that white space at the start of its first line is removed, as is
the indentation that its later lines share, other than blank lines, and
so are blank lines at its start and end. It can hold several lines, and
it holds text other than white space. It means only itself: a
parameter's name or a reference to an item in it is part of the value as
written.

A `select` attribute holds text other than white space, which describes
the value or the list. The agent finds out what value the text refers
to, or what list it describes, at the point where the element gives it,
as for a test, and that is the element's value or list.

## Failure

A `do`, a `converse`, a test, an `items`, a `with-param`, a `param`, an
`assert`, a `subagent`, a `parallel` or a `for-all` element **fails** in
these cases, each judged against that element alone:

- a `do` element, when its work is not achieved: when the state that it
  asks for does not hold after it, whatever a command reported;
- a `converse` element, as [Converse](#converse) describes;
- a test, or an `items`, `with-param` or `param` element with a `select`
  attribute, when the agent cannot establish what it asks for;
- an `assert` element, when its condition does not hold, or cannot be
  established;
- a synchronous `subagent` element, when the subagent's execution is
  terminated by a failure that no `try` element catches, when the caller
  cannot have a subagent execute the prompt, or when the subagent's
  execution ends without a report;
- a `subagent` element with a callback, when the launch fails;
- a `parallel` or a `for-all` element, when any of its children fails.

A `say` or `think` element does not fail. Nor does a `do` element whose
work the agent does not attempt because a rule in force forbids it: such
a prompt cannot be executed as it states, as the section on rules says.

When an element fails, what is left of the innermost sequence of
instructions that holds it is not executed, and the failure
**propagates** to the element that holds the sequence, and so on
outward, through the elements that hold it and the routines that called
its routine, each of which fails too, until a `try` element catches it.

A failure that no `try` element catches ends the current task. The agent
reports which element failed and why.

## Contexts and rules

A `context` or `rule` either holds text or has a `from` attribute and no
content. A `from` attribute names a UTF-8 text file with a path resolved
as for an include. The content or file holds text other than white
space. The file supplies the element's text, including any markup as
written. The agent reads it when reading the prompt, using the text at
the start of the execution throughout.

A context or a rule is **in force** while the element that holds it is
executed: one of the prompt throughout the execution of the prompt, and
one of a routine while the routine is executed, including while the
routines that it calls are executed. Those of a `converse` are in force
for the conversation's work.

### Context

A **context** is a `context` element whose text states information. A
context is not an instruction, and requests nothing: while it is in
force, the agent reads the text of the prompt in the light of it, and
while it is not, the context does not change what that text means.

### Rule

A **rule** is a `rule` element whose text states a constraint. A rule is
not an instruction: it restricts everything that the agent does while
the rule is in force, including what no instruction requests. A rule
permits nothing that would otherwise be forbidden, and it does not
prevail over the harness, or over what the user or the project's
instructions require. Where one of them requires what a rule forbids,
the prompt cannot be executed as it states. So too where a rule forbids
the work of an instruction executed while the rule is in force.
