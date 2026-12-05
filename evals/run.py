"""Run evals of the scena plugin under Claude Code or Codex.

    uv run evals/run.py --harness claude [--runs N] [--jobs N] [--model M]
        [--effort E] [EVAL...]

Each eval is a folder that holds `prompt.scena.xml`, the prompt to play,
and `eval.toml`, which states the eval's purpose and the lines that each
file should hold after the prompt is played. A file that does not exist
holds no lines. When no eval is named, every eval in `evals/` is run.

Each run copies the prompt into a new folder with a random name, so that
the agent takes no hints from the name, and plays it there with the
harness's own `scena:play`, from the plugin in this working tree. The
run's folder and the harness's output are kept beside one another in the
output folder, for inspection. Several runs are made at once, 4 by
default. A run fails if the harness exits with an error status, or if it
does not end within 60 seconds, when it is stopped.

By default the agent is a modest model at low reasoning effort: `sonnet`
under Claude Code, and `gpt-6.1-terra` under Codex.

Under Codex, the plugin is installed in a temporary Codex home, which
holds a copy of the user's `auth.json` and is deleted after the evals,
or when the runner is interrupted or terminated.

The runner prints each run's result, and writes a record of the counts
to `evals/results/`.
"""

import argparse
import os
import secrets
import shutil
import signal
import subprocess
import tempfile
import tomllib
from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parent.parent
PLUGIN = REPOSITORY / "plugins" / "scena"
EVALS = REPOSITORY / "evals"
RESULTS = EVALS / "results"
PROMPT = "prompt.scena.xml"
TOML = "eval.toml"
MODELS = {"claude": "sonnet", "codex": "gpt-6.1-terra"}
TIMEOUT = 60


def claude_command(*, model: str, effort: str) -> list[str]:
    """Return the command that plays the prompt under Claude Code."""
    return [
        "claude",
        "-p",
        f"/scena:play {PROMPT}",
        "--model",
        model,
        "--effort",
        effort,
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


def codex_command(*, model: str, effort: str) -> list[str]:
    """Return the command that plays the prompt under Codex."""
    return [
        "codex",
        "exec",
        "--model",
        model,
        "--config",
        f'model_reasoning_effort="{effort}"',
        "--json",
        "--skip-git-repo-check",
        "--sandbox",
        "workspace-write",
        f"$scena:play {PROMPT}",
    ]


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
        text = path.read_text(encoding="utf-8") if path.exists() else ""
        if (found := text.splitlines()) != lines:
            problems.append(f"{name} holds {found}, not {lines}")
    return problems


def expectation(*, evaluation: Path) -> dict[str, list[str]]:
    """Return the lines that the eval expects each file to hold.

    Raise ValueError if the folder is not an eval.
    """
    if not (evaluation / PROMPT).is_file():
        raise ValueError(f"{evaluation} is not an eval: it holds no {PROMPT}")
    path = evaluation / TOML
    try:
        files = tomllib.loads(path.read_text(encoding="utf-8"))["expect"]["files"]
    except (OSError, tomllib.TOMLDecodeError, KeyError) as error:
        raise ValueError(f"{path} does not state [expect.files]") from error
    if not all(isinstance(lines, list) for lines in files.values()):
        raise ValueError(f"{path} must give each file's lines as a list")
    return files


def run_once(
    *,
    prompt: Path,
    expected: dict[str, list[str]],
    out: Path,
    command: list[str],
    env: dict[str, str],
) -> tuple[Path, list[str]]:
    """Play the prompt once, and return the run's folder and its problems."""
    sandbox = out / secrets.token_hex(3)
    sandbox.mkdir(parents=True)
    shutil.copy(prompt, sandbox)
    with (out / f"{sandbox.name}.jsonl").open("w", encoding="utf-8") as output:
        try:
            status = subprocess.run(
                command,
                cwd=sandbox,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=output,
                stderr=subprocess.STDOUT,
                timeout=TIMEOUT,
                check=False,
            ).returncode
        except subprocess.TimeoutExpired:
            return sandbox, [f"the run did not end within {TIMEOUT} seconds"]
    exited = [f"the harness exited with status {status}"] if status else []
    return sandbox, exited + check(expected=expected, sandbox=sandbox)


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
        f"- Model: {args.model}",
        f"- Effort: {args.effort}",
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
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--model", help="default: sonnet or gpt-6.1-terra")
    parser.add_argument("--effort", default="low")
    parser.add_argument(
        "--out", type=Path, default=Path(tempfile.gettempdir()) / "scena-evals"
    )
    parser.add_argument("evals", type=Path, nargs="*", help="default: every eval")
    args = parser.parse_args()
    args.model = args.model or MODELS[args.harness]
    args.evals = [path.resolve() for path in args.evals] or sorted(
        path.parent for path in EVALS.glob(f"*/{PROMPT}")
    )
    try:
        args.expected = {
            evaluation.name: expectation(evaluation=evaluation)
            for evaluation in args.evals
        }
    except ValueError as error:
        parser.error(str(error))
    if len(args.expected) < len(args.evals):
        parser.error("two of the evals have the same name")
    return args


def main() -> None:
    """Run each eval the given number of times, and record the counts."""
    args = parse_args()
    command = {"claude": claude_command, "codex": codex_command}[args.harness](
        model=args.model, effort=args.effort
    )
    passed = dict.fromkeys((evaluation.name for evaluation in args.evals), 0)
    # Termination is handled as an interrupt is, so that the harness's
    # environment is removed.
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    pool = ThreadPoolExecutor(max_workers=args.jobs)
    with harness_env(harness=args.harness) as env:
        try:
            runs = [
                (
                    evaluation.name,
                    pool.submit(
                        run_once,
                        prompt=evaluation / PROMPT,
                        expected=args.expected[evaluation.name],
                        out=args.out,
                        command=command,
                        env=env,
                    ),
                )
                for evaluation in args.evals
                for _ in range(args.runs)
            ]
            for name, run in runs:
                sandbox, problems = run.result()
                verdict = "FAIL" if problems else "PASS"
                print(f"{verdict} {name} {sandbox}", *problems, sep="\n  ")
                passed[name] += not problems
        finally:
            # The runs that have not started are dropped, and those under
            # way end, before the environment is removed.
            pool.shutdown(cancel_futures=True)
    print(f"Recorded in {record(args=args, passed=passed)}")


if __name__ == "__main__":
    main()
