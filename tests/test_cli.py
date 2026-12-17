"""Test the Scena command line."""

import errno
import ntpath
import os
import subprocess
from importlib.metadata import version
from pathlib import Path
from shutil import which

import pytest

from scena_lang import cli


def test_version(*, capsys):
    with pytest.raises(SystemExit) as exit_:
        cli.main(argv=["--version"])
    assert exit_.value.code == 0
    assert capsys.readouterr().out == f"{version('scena-lang')}\n"


@pytest.mark.parametrize(
    "argv", [[], ["unknown"], ["check", "--unknown"], ["format", "--check", "--diff"]]
)
def test_usage_errors_exit_two(*, argv, capsys):
    with pytest.raises(SystemExit) as exit_:
        cli.main(argv=argv)
    assert exit_.value.code == 2
    assert "usage:" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("argv", "under"),
    [(["check"], "."), (["format", "first", "second"], "first, second")],
)
def test_an_empty_search_is_successful(*, argv, under, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "first").mkdir()
    (tmp_path / "second").mkdir()
    (tmp_path / "first" / "notes.xml").write_bytes(b"<prompt>")
    assert cli.main(argv=argv) == 0
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"No prompts found under {under}\n"


@pytest.mark.parametrize("has_git", [True, False])
def test_default_directory_search_outside_a_repository(
    *, has_git, tmp_path, monkeypatch, capsys
):
    monkeypatch.chdir(tmp_path)
    if not has_git:
        monkeypatch.setenv("PATH", "")
    directory = tmp_path / "nested directory"
    directory.mkdir()
    prompt = directory / "broken.scena.xml"
    prompt.write_bytes(b"<prompt>")
    (tmp_path / ".gitignore").write_text("nested directory/\n", encoding="utf-8")
    (tmp_path / "notes.xml").write_bytes(b"<prompt>")
    assert cli.main(argv=["check"]) == 1
    captured = capsys.readouterr()
    assert captured.out.count("\n") == 1
    assert captured.out.startswith(f"{prompt.relative_to(tmp_path)}:1:")
    assert captured.err == ""


def run_git(*, directory, arguments):
    executable = which("git")
    assert executable is not None
    subprocess.run([executable, *arguments], cwd=directory, check=True)


def test_search_uses_git_ignore_rules_but_accepts_named_files(
    *, tmp_path, monkeypatch, capsys
):
    run_git(directory=tmp_path, arguments=["init", "-q"])
    directory = tmp_path / "prompts"
    directory.mkdir()
    (tmp_path / ".gitignore").write_text("root-ignored.scena.xml\n", encoding="utf-8")
    (directory / ".gitignore").write_text("local-*.scena.xml\n", encoding="utf-8")
    (tmp_path / ".git" / "info" / "exclude").write_text(
        "private.scena.xml\n", encoding="utf-8"
    )
    for name in (
        "root-ignored.scena.xml",
        "local-ignored.scena.xml",
        "private.scena.xml",
        "local-tracked.scena.xml",
        "deleted.scena.xml",
        "with spaces.scena.xml",
        "plain.xml",
    ):
        (directory / name).write_bytes(b"<prompt/>")
    run_git(
        directory=tmp_path,
        arguments=[
            "add",
            "-f",
            "prompts/local-tracked.scena.xml",
            "prompts/deleted.scena.xml",
        ],
    )
    (directory / "deleted.scena.xml").unlink()

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GIT_LITERAL_PATHSPECS", "1")
    assert (
        cli.main(
            argv=[
                "format",
                "prompts",
                "prompts/local-ignored.scena.xml",
                "prompts/plain.xml",
            ]
        )
        == 0
    )
    assert capsys.readouterr() == ("", "")
    for name in (
        "local-ignored.scena.xml",
        "local-tracked.scena.xml",
        "with spaces.scena.xml",
        "plain.xml",
    ):
        assert (directory / name).read_bytes() == b"<prompt/>\n"
    for name in ("root-ignored.scena.xml", "private.scena.xml"):
        assert (directory / name).read_bytes() == b"<prompt/>"


def test_a_git_failure_exits_two(*, tmp_path, monkeypatch, capsys):
    run_git(directory=tmp_path, arguments=["init", "-q"])
    (tmp_path / ".git" / "index").write_bytes(b"invalid")
    monkeypatch.chdir(tmp_path)
    assert cli.main(argv=["check"]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "ls-files" in captured.err


def test_diagnostic_path_normalises_an_absolute_path_on_another_drive(*, monkeypatch):
    monkeypatch.setattr(cli.os, "path", ntpath)
    assert (
        cli.format_display_path(path=r"Z:\directory\..\example.xml")
        == r"Z:\example.xml"
    )


def test_check_follows_ignored_includes_and_reports_one_normalised_path(
    *, tmp_path, monkeypatch, capsys
):
    run_git(directory=tmp_path, arguments=["init", "-q"])
    (tmp_path / ".gitignore").write_text("lib/\n", encoding="utf-8")
    (tmp_path / "lib").mkdir()
    library = tmp_path / "lib" / "broken.scena.xml"
    library.write_bytes(b"<prompt>")
    (tmp_path / "a.scena.xml").write_text(
        '<prompt><include from="lib/broken.scena.xml"/></prompt>',
        encoding="utf-8",
    )
    alias = library.parent / ".." / "lib" / library.name
    (tmp_path / "b.scena.xml").write_text(
        f'<prompt><include from="{alias}"/></prompt>',
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    assert cli.main(argv=["check"]) == 1
    captured = capsys.readouterr()
    assert captured.out.count("\n") == 1
    assert captured.out.startswith(f"{library.relative_to(tmp_path)}:1:")
    assert captured.err == ""


@pytest.mark.parametrize(
    "source",
    [
        pytest.param(b"\xef\xbb\xbf<prompt/>", id="utf8-bom"),
        pytest.param(b"<prompt><!-- \xff --></prompt>", id="invalid-utf8"),
        pytest.param("<prompt/>".encode("utf-16"), id="utf16"),
        pytest.param("<prompt/>".encode("utf-32-be"), id="utf32-without-bom"),
        pytest.param(
            b'<?xml version="1.0" encoding="iso-8859-1"?><prompt/>',
            id="non-utf8-declaration-in-ascii",
        ),
    ],
)
def test_both_commands_reject_other_encodings(*, source, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    path = tmp_path / "prompt.scena.xml"
    path.write_bytes(source)
    message = (
        f"{path.name}: Prompt must be encoded in UTF-8 without a byte order mark\n"
    )
    assert cli.main(argv=["check", path.name]) == 1
    assert capsys.readouterr() == (message, "")
    assert cli.main(argv=["format", path.name]) == 2
    assert capsys.readouterr() == ("", message)
    assert path.read_bytes() == source


def test_check_rejects_a_non_utf8_included_file(*, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "main.scena.xml").write_bytes(
        b'<prompt><include from="library.xml"/></prompt>'
    )
    (tmp_path / "library.xml").write_bytes(b"\xef\xbb\xbf<prompt/>")
    assert cli.main(argv=["check", "main.scena.xml"]) == 1
    assert capsys.readouterr() == (
        "library.xml: Prompt must be encoded in UTF-8 without a byte order mark\n",
        "",
    )


def test_invalid_git_configuration_stops_search(*, tmp_path, monkeypatch, capsys):
    run_git(directory=tmp_path, arguments=["init", "-q"])
    path = tmp_path / "ignored.scena.xml"
    path.write_bytes(b"<prompt/>")
    (tmp_path / ".gitignore").write_text(f"{path.name}\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GIT_CONFIG_COUNT", "broken")

    assert cli.main(argv=["format"]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "unable to parse command-line config" in captured.err
    assert path.read_bytes() == b"<prompt/>"


def test_check_reports_an_unreadable_named_path_and_continues(
    *, tmp_path, monkeypatch, capsys
):
    monkeypatch.chdir(tmp_path)
    unreadable = Path("private") / "named.xml"
    (tmp_path / "broken.xml").write_bytes(b"<prompt>")
    is_dir = Path.is_dir

    def check_directory_readability(*args):
        (path,) = args
        if path == unreadable:
            raise PermissionError(errno.EACCES, "Permission denied", path)
        return is_dir(path)

    monkeypatch.setattr(Path, "is_dir", check_directory_readability)
    assert cli.main(argv=["check", str(unreadable), "broken.xml"]) == 1
    captured = capsys.readouterr()
    assert captured.out.startswith(f"{unreadable}: Permission denied\nbroken.xml:1:")
    assert captured.err == ""


def test_format_reports_an_unreadable_directory_and_continues(
    *, tmp_path, monkeypatch, capsys
):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PATH", "")
    unreadable = Path("private")
    unreadable.mkdir()
    visible = tmp_path / "visible.xml"
    visible.write_bytes(b"<prompt/>")
    scandir = os.scandir

    def scan(*args):
        (path,) = args
        if path in (unreadable, str(unreadable)):
            raise PermissionError(errno.EACCES, "Permission denied", path)
        return scandir(path)

    monkeypatch.setattr(os, "scandir", scan)
    assert cli.main(argv=["format", str(unreadable), visible.name]) == 2
    assert capsys.readouterr() == ("", f"{unreadable}: Permission denied\n")
    assert visible.read_bytes() == b"<prompt/>\n"


def test_diff_quotes_file_names_with_tabs_and_newlines(*, capsysbinary):
    cli.show_diff(
        name="line\nbreak\ttab.scena.xml",
        original=b"<prompt/>\n\n",
        formatted=b"<prompt/>\n",
    )
    diff = capsysbinary.readouterr()
    assert diff.err == b""
    label = b'"line\\012break\\011tab.scena.xml"'
    assert diff.out.startswith(b"--- " + label + b"\n+++ " + label + b"\n")
