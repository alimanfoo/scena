"""Run evals of the scena plugin under Claude Code or Codex.

    uv run evals/run.py --harness claude [--runs N] [--model M] EVAL...

Each eval is a folder that holds `prompt.scena.xml`, the prompt to play,
and `eval.toml`, which states the eval's purpose and the lines that each
file should hold after the prompt is played.

Each run copies the prompt into a new folder with a random name, so that
the agent takes no hints from the name, and plays it there with the
harness's own `scena:play`, from the plugin in this working tree. The
run's folder and the harness's output are kept beside one another in the
output folder, for inspection.

Under Codex, the plugin is installed in a temporary Codex home, which
holds a copy of the user's `auth.json` and is deleted after the evals.

The runner prints each run's result, and writes a record of the counts
to `evals/results/`.
"""

import argparse
import os
import secrets
import shutil
import subprocess
import tempfile
import tomllib
from collections.abc import Generator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parent.parent
PLUGIN = REPOSITORY / "plugins" / "scena"
RESULTS = REPOSITORY / "evals" / "results"
PROMPT = "prompt.scena.xml"
TIMEOUT = 600


def claude_command(*, model: str | None) -> list[str]:
    """Return the command that plays the prompt under Claude Code."""
    command = [
        "claude",
        "-p",
        f"/scena:play {PROMPT}",
        "--plugin-dir",
        str(PLUGIN),
        "--permission-mode",
        "acceptEdits",
        "--allowedTools",
        "Read Write Edit Skill",
        "--output-format",
        "stream-json",
        "--verbose",
    ]
    return [*command, "--model", model] if model else command


def codex_command(*, model: str | None) -> list[str]:
    """Return the command that plays the prompt under Codex."""
    command = [
        "codex",
        "exec",
        "--json",
        "--skip-git-repo-check",
        "--sandbox",
        "workspace-write",
    ]
    options = ["--model", model] if model else []
    return [*command, *options, f"$scena:play {PROMPT}"]


@contextmanager
def codex_home() -> Generator[dict[str, str]]:
    """Yield an environment whose Codex home has the plugin installed."""
    user_home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    with tempfile.TemporaryDirectory() as home:
        shutil.copy(user_home / "auth.json", home)
        env = {**os.environ, "CODEX_HOME": home}
        for step in (
            ["marketplace", "add", str(REPOSITORY)],
            ["add", "scena@scena"],
        ):
            subprocess.run(
                ["codex", "plugin", *step],
                env=env,
                check=True,
                capture_output=True,
            )
        yield env


@contextmanager
def harness_env(*, harness: str) -> Generator[dict[str, str]]:
    """Yield the environment in which the harness plays a prompt."""
    if harness == "codex":
        with codex_home() as env:
            yield env
    else:
        yield dict(os.environ)


def check(*, expected: dict[str, list[str]], sandbox: Path) -> list[str]:
    """Return how the sandbox's files differ from the expected lines."""
    problems = []
    for name, lines in expected.items():
        path = sandbox / name
        if not path.exists():
            problems.append(f"{name} is missing")
        elif (found := path.read_text(encoding="utf-8").splitlines()) != lines:
            problems.append(f"{name} holds {found}, not {lines}")
    return problems


def run_once(
    *, evaluation: Path, out: Path, command: list[str], env: dict[str, str]
) -> list[str]:
    """Play the eval's prompt once, and return how the result falls short."""
    sandbox = out / secrets.token_hex(3)
    sandbox.mkdir(parents=True)
    shutil.copy(evaluation / PROMPT, sandbox)
    with (out / f"{sandbox.name}.jsonl").open("w", encoding="utf-8") as output:
        subprocess.run(
            command,
            cwd=sandbox,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=output,
            stderr=subprocess.STDOUT,
            timeout=TIMEOUT,
            check=False,
        )
    spec = tomllib.loads((evaluation / "eval.toml").read_text(encoding="utf-8"))
    problems = check(expected=spec["expect"]["files"], sandbox=sandbox)
    verdict = "FAIL" if problems else "PASS"
    print(f"{verdict} {evaluation.name} {sandbox}", *problems, sep="\n  ")
    return problems


def version(*, harness: str) -> str:
    """Return the harness's version, as it reports it."""
    return subprocess.run(
        [harness, "--version"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def record(*, args: argparse.Namespace, passed: dict[str, int]) -> Path:
    """Write the counts of passing runs to a new file in evals/results/."""
    now = datetime.now(UTC)
    path = RESULTS / f"{now:%Y-%m-%d-%H%M%S}-{args.harness}.md"
    lines = [
        f"# Evals on {args.harness}, {now:%Y-%m-%d %H:%M} UTC",
        "",
        f"- Harness: {version(harness=args.harness)}",
        f"- Model: {args.model or 'the harness default'}",
        "",
        "## Passed",
        "",
        *(f"- {name}: {count} of {args.runs}" for name, count in passed.items()),
    ]
    RESULTS.mkdir(exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def parse_args() -> argparse.Namespace:
    """Parse the command line."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--harness", choices=["claude", "codex"], required=True)
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--model")
    parser.add_argument(
        "--out", type=Path, default=Path(tempfile.gettempdir()) / "scena-evals"
    )
    parser.add_argument("evals", type=Path, nargs="+")
    return parser.parse_args()


def main() -> None:
    """Run each eval the given number of times, and record the counts."""
    args = parse_args()
    command = {"claude": claude_command, "codex": codex_command}[args.harness](
        model=args.model
    )
    passed = {}
    with harness_env(harness=args.harness) as env:
        for evaluation in args.evals:
            passed[evaluation.name] = sum(
                not run_once(
                    evaluation=evaluation, out=args.out, command=command, env=env
                )
                for _ in range(args.runs)
            )
    print(f"Recorded in {record(args=args, passed=passed)}")


if __name__ == "__main__":
    main()
