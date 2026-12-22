# Documentation guide

This guide is for those who write Scena's documents. It says where each
kind of document is kept, how it is written, and which documents are
maintained.

## Locations

- **User documentation** is for those who use Scena. It is kept in
  `docs/`, outside `docs/development/`, with the example prompts that it
  shows.
- **Developer documentation** is for those who develop Scena. It is kept
  in `docs/development/`, with the prompts that carry out a release. Its
  records of planned work are kept in `specs/`, each in a dated folder.
- **Entry points** are kept at the root of the repository, where their
  readers look for them: the README, which links to the start of each
  kind of documentation, and `AGENTS.md`, which says what an agent reads
  before it starts work. `CLAUDE.md` imports `AGENTS.md`.

The documentation site publishes the documents in `docs/` and
`docs/development/`. `mkdocs.yml` lists each in the section for its
kind.

## Register

Both kinds of documentation are written in the register that the
standard's [Precise register](standard.md#precise-register) criterion
describes.

## Maintained documents

A maintained document describes Scena as it is, and changes with it. The
maintained documents are every document in `docs/` and
`docs/development/`, the README and `AGENTS.md`, with two exceptions,
which are records:

- the changelog's section for each release;
- the measurement's [results](measurement.md#results).

The documents in `specs/` are not maintained. They are kept as written.
