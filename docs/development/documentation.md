# Documentation guide

This guide is for those who write Scena's documents.

## Locations

- **User documentation** is for those who use Scena. It is kept in
  `docs/`, outside `docs/development/`, with the example prompts that it
  shows.
- **Developer documentation** is for those who develop Scena. It is kept
  in `docs/development/`, with the prompts that carry out a release. Its
  records of planned work are kept in `specs/`, each in a dated folder.
- **Entry points** are kept at the root of the repository, where their
  readers look for them: the README, which links to the start of each
  kind of documentation, and `AGENTS.md`, which states the steps that an
  agent takes before it starts work, and the instructions that it
  follows throughout a session. `CLAUDE.md` imports `AGENTS.md`.

The documentation site publishes the documents in `docs/` and
`docs/development/`. Add each new document to `mkdocs.yml`, in the
section for its kind. The site does not build without it.

## Register

Both kinds of documentation are written in a precise technical register,
as one experienced developer writes for another. Claims are stated
plainly rather than through metaphor.

The [tutorial](../guide.md) is the exception. It is playful, and teaches
the language through scenes from comedy and literature, so that learning
it is a pleasure. What it says about Scena is as accurate as in any
other document.

## Maintained documents

A maintained document describes Scena as it is, and changes with it. The
maintained documents are the README, `AGENTS.md`, and every document and
prompt in `docs/` and `docs/development/`, with two exceptions, which
are records:

- the changelog's section for each release;
- the measurement's [results](measurement.md#results).

The documents in `specs/` are records too.
