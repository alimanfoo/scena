# Agent instructions

## Boot sequence

At the start of each session, before you answer anyone or do any work,
take these steps:

1. Run `uv run uncoded sync`, to update the index and the skills that it
   generates.
2. Run `uv run pre-commit install`, so that the hooks run on every
   commit.
3. Load the `uncoded-code-navigation` and `uncoded-doc-navigation`
   skills.
4. Read these documents in full, and follow them. The first states the
   practices that every change follows.
   - [docs/development/practices.md](docs/development/practices.md)
   - [docs/development/documentation.md](docs/development/documentation.md)
   - [docs/development/purpose.md](docs/development/purpose.md)
   - [docs/development/product.md](docs/development/product.md)
   - [docs/development/principles.md](docs/development/principles.md)
   - [docs/development/vocabulary.md](docs/development/vocabulary.md)
   - [docs/development/behaviour.md](docs/development/behaviour.md)
   - [docs/development/standard.md](docs/development/standard.md)
   - [docs/development/proposals.md](docs/development/proposals.md)
   - [docs/development/architecture.md](docs/development/architecture.md)
   - [docs/development/semantics.md](docs/development/semantics.md)
   - [docs/development/release.md](docs/development/release.md)
   - [docs/spec.md](docs/spec.md)

After your context is compacted, take the steps again before you go on.
