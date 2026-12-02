# Scena

Scena is a language for agent prompts. An agent reads and follows a Scena
prompt directly, with nothing compiled or rendered first. XML gives the prompt
its structure, which tools can check, and prose carries the instructions,
which the agent follows.

A prompt gives the agent a scenario, not a script. It says what situations to
expect, what to aim for in each, and which routines to use, and the agent
improvises the rest. Where XSLT has the same construct, Scena uses its name:
`if`, `choose`, `when`, `otherwise`, `for-each`, `param`, `with-param`, `try`
and `catch`.

```xml
<whenever>
  <condition>you are about to add new code to existing code</condition>
  <action>
    <do>Tidy first. Make a behaviour-preserving change that makes the new code easy to add, then add it.</do>
    <example>Extract a helper before adding a sibling case.</example>
  </action>
</whenever>
```

Here be dragons! Scena is a draft, tested so far only in small recorded runs,
which are in [`tests/results/`](tests/results/).

## Files

- [`spec.md`](spec.md): the language and its semantics.
- [`practice.md`](practice.md): suggested practice for writing prompts.
- [`scena.rnc`](scena.rnc): the schema, in RELAX NG compact syntax.
- [`plugins/scena/`](plugins/scena/): the plugin with the `play` skill.
- [`examples/`](examples/): two prompts from the
  [dream](https://github.com/alimanfoo/dream) plugin, adapted to Scena, and a
  lead that hands a review to a subagent with a callback.
- [`ideas.md`](ideas.md): features the language might add, and tests that
  combine features, none tried yet.

## Playing a prompt

The `scena` plugin's `play` skill has an agent read a prompt file in full and
follow it. In Claude Code:

```
/plugin install scena --marketplace alimanfoo/scena
/scena:play path/to/prompt.scena.xml
```

After the file name, give each of the prompt's params its value as
`--name value`, as in `/scena:play examples/big.scena.xml --parent-issue GH123`.

The skill is plain prose, in
[`plugins/scena/skills/play/SKILL.md`](plugins/scena/skills/play/SKILL.md). It
says what to do with a prompt, and gives the few rules for reading one that
agents don't follow unprompted.

## Validating a prompt

`zanni`, the command-line tool, is planned. Until it exists, convert the schema
to RELAX NG's XML syntax and validate with `xmllint`:

```sh
pip install rnc2rng
rnc2rng scena.rnc > scena.rng
xmllint --noout --relaxng scena.rng examples/big.scena.xml
```

The schema checks structure only. Section 3.2 of the spec lists the further
rules that a checker should apply.

## The names

In commedia dell'arte, companies performed without scripts. A scenario pinned
up backstage set out each scene, and the actors improvised the lines. The
_zanni_ were the quick-witted servants who improvised schemes to carry out
their masters' wishes. A Scena prompt is the scene, and `zanni` is the tool
that plays it through.

## Licence

MIT. See [`LICENSE`](LICENSE).
