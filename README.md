# Scena

Scena is a scripting language for agents. Instructions are written in
prose, with XML for control flow.

[Documentation](https://alimanfoo.github.io/scena/)

## Command line

The `scena-lang` package requires Python 3.12 or later. Run it from PyPI
with [uv](https://docs.astral.sh/uv/), or install it with
`python -m pip install scena-lang` and run `scena-lang` directly.

```sh
uvx scena-lang format
uvx scena-lang check
uvx scena-lang --version
```

Both subcommands accept file or directory paths and default to the
current directory. Directory searches recurse over `.scena.xml` files
and honour Git ignores in a worktree. Explicit files bypass both
filters. Use `--` before paths starting with `-`. The checker also
follows includes and subagent references and checks the text files named
by contexts and rules. Write prompts in UTF-8 without a byte order mark.

`check` prints each diagnostic once on stdout as `FILE:LINE: MESSAGE`,
or `FILE: MESSAGE` when no line is known. Paths are normalised relative
to the working directory when possible. `format` rewrites files in place
by default. Use `format --check` to print `Would reformat: FILE` for
each file that needs formatting, or `format --diff` to print a unified
diff. Both options leave files unchanged. Formatting errors are reported
on stderr as `FILE: MESSAGE`.

| Exit status | `check`                   | `format`                                    |
| ----------- | ------------------------- | ------------------------------------------- |
| 0           | No errors                 | Success, including in-place changes         |
| 1           | Prompt or file errors     | Changes found in `--check` or `--diff` mode |
| 2           | Usage or internal failure | Usage, internal or file formatting failure  |

If a search finds no prompts, both subcommands report
`No prompts found under …` on stderr and exit 0.

## Pre-commit hooks

Configure the hooks in `.pre-commit-config.yaml`. Replace `v<version>`
with a [Scena release tag](https://github.com/alimanfoo/scena/releases)
that includes the hooks, and use Python 3.12 or later for the hook
environment.

```yaml
repos:
  - repo: https://github.com/alimanfoo/scena
    rev: v<version>
    hooks:
      - id: scena-format
      - id: scena-check
```

If pre-commit selects an older Python, set `language_version` on each
Scena hook to an installed Python 3.12 or later, such as `python3.12`.

Run `pre-commit install` to enable the hooks. They process staged
`.scena.xml` files. If `scena-format` rewrites a file, pre-commit stops
the commit. Review and stage the formatted file, fix any diagnostics
from `scena-check`, and retry. In CI, `pre-commit run --all-files`
checks every tracked prompt, including prompts that refer to changed
files.
