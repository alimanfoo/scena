# Changelog

Each release of Scena, newest first, with what it changed for a user.
[docs/releasing.md](docs/releasing.md) gives the rules for versions.

## 0.1.0 (2026-12-06)

The first release. It defines prompts, routines and actions, and
provides the plugin's two skills, for Claude Code and Codex.

In the language, a prompt is an XML file, with no document type
declaration, whose root element, `prompt`, holds named routines. When a
prompt is performed, its routine named `main` is performed, and a
routine's actions are performed in order.
([#16](https://github.com/alimanfoo/scena/pull/16),
[#19](https://github.com/alimanfoo/scena/pull/19),
[#23](https://github.com/alimanfoo/scena/pull/23))

`scena:play` performs a prompt.
([#18](https://github.com/alimanfoo/scena/pull/18),
[#19](https://github.com/alimanfoo/scena/pull/19))

`scena:author` writes a prompt to the file that the user names, runs the
checker on it, and reviews it. The checker is part of the plugin, and
runs with uv. ([#26](https://github.com/alimanfoo/scena/pull/26),
[#30](https://github.com/alimanfoo/scena/pull/30))
