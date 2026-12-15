# Format and check prompts from the command line

## What do I want and why?

I want to use Scena in other repositories, starting with dream, where
some of the skills will move to Scena. More generally, Scena will be
used in all sorts of projects, and prompts are code. They'll be written
in different ways, by people and by agents. Developers will want
formatting and linting for prompts, the same as for any other code, to
keep up quality.

So Scena should provide a command-line tool that formats and checks
prompts, like ruff does for Python. Run from a hook, it gives immediate
feedback on quality problems and stops them entering a repository,
whether a person or an agent made the edit.

## How do I see it working?

**Format and check prompts on commit.** The goal is that badly formatted
or invalid prompts don't get into, say, dream.

1. I configure hooks in dream that run Scena's format and check commands
   on the prompts I choose.
2. Someone, a person or an agent, edits a prompt and commits it.
3. The format command lays out the prompt by Scena's layout convention.
4. The check command checks the prompt, and reports any errors.
5. If a prompt had to be reformatted or has errors, the commit is
   stopped, and whoever made the edit sees what to fix.

The outcome: dream's prompts are kept formatted and valid, as Scena's
own are today.

**Format or check prompts by hand.** A developer or an agent runs the
format or check command on the prompts they name, from a terminal, and
gets the same result as the hook would give.

Which files are formatted and checked, and when, is up to whoever
configures it, as with any linter. This is a new use case beside "Check
a prompt" and "Format a prompt", which run through the plugin's skills.
It needs no plugin, no skills and no agent.

## What limits this?

It has to work in any repository, not only in Scena's. There's nothing
about it particular to dream.

## What's still open?

- A repository pins its own version of the tool, but its users play its
  prompts with whatever release of the plugin they have installed.
  Before 1.0, any minor release can change the language, so the two
  versions can disagree about what a valid prompt is. I've left what
  should happen then open for now.
- The tool's commands would join what users rely on from one release to
  the next. That makes them part of Scena's interface, for the purposes
  of versioning, which `docs/releasing.md` doesn't list yet.
