# Command line and pre-commit hooks

Use `scena-lang` to check and format Scena prompts from a terminal, or
run its pre-commit hooks on staged prompts.

## Run scena-lang

The package requires Python 3.12 or later. Run it from PyPI with
[uv](https://docs.astral.sh/uv/):

```sh
uvx scena-lang --version
```

This prints the installed version. Alternatively, install the package
with `python -m pip install scena-lang` and use `scena-lang` in place of
`uvx scena-lang` in the commands below.

## Check a prompt

```sh
uvx scena-lang check my-prompt.scena.xml
```

The checker prints diagnostics for errors and is silent if it finds
none. It follows includes and subagent references and checks the text
files named by contexts and rules. Write prompts in UTF-8 without a byte
order mark.

## Format a prompt

```sh
uvx scena-lang format my-prompt.scena.xml
```

The formatter rewrites the file in place if its layout needs to change.
It prints nothing on success.

## Preview formatting

To list files that would change without rewriting them, run:

```sh
uvx scena-lang format --check my-prompt.scena.xml
```

For each file that needs formatting, this prints `Would reformat: FILE`.
To see the changes as a unified diff instead, run:

```sh
uvx scena-lang format --diff my-prompt.scena.xml
```

Both commands print nothing if the file is already formatted and leave
the file unchanged.

## Set up pre-commit hooks

Install [pre-commit](https://pre-commit.com/#installation), then add the
hooks to `.pre-commit-config.yaml`. Replace `v<version>` with a
[Scena release tag](https://github.com/alimanfoo/scena/releases) that
includes the hooks. The hook environment needs Python 3.12 or later.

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
Enable the hooks with:

```sh
pre-commit install
```

Pre-commit reports that it installed the hook. On each commit the hooks
process staged `.scena.xml` files. If `scena-format` rewrites a file,
pre-commit stops the commit. Review and stage the formatted file, fix
any diagnostics from `scena-check`, and retry. In CI, run
`pre-commit run --all-files` to check every tracked prompt, including
prompts that refer to changed files.

## Paths

Both subcommands accept file or directory paths and default to the
current directory. Directory searches recurse over `.scena.xml` files
and honour Git ignores in a worktree. Explicit files bypass both
filters. Use `--` before paths starting with `-`.

## Output and exit status

`check` prints each diagnostic once on stdout as `FILE:LINE: MESSAGE`,
or `FILE: MESSAGE` when no line is known. Paths are normalised relative
to the working directory when possible. Formatting errors are reported
on stderr as `FILE: MESSAGE`.

| Exit status | `check`                   | `format`                                    |
| ----------- | ------------------------- | ------------------------------------------- |
| 0           | No errors                 | Success, including in-place changes         |
| 1           | Prompt or file errors     | Changes found in `--check` or `--diff` mode |
| 2           | Usage or internal failure | Usage, internal or file formatting failure  |

If the paths hold no prompts and none of them is in error, both
subcommands report `No prompts found under …` on stderr and exit 0.
