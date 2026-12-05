"""Test that the schema accepts and rejects the prompts in `tests/schema/`.

`tests/schema/valid/` holds prompts that the schema accepts, and
`tests/schema/invalid/` holds prompts that it rejects. Each invalid prompt
has one fault, which its file name states.
"""

from operator import attrgetter
from pathlib import Path

import pytest
from lxml import etree

TESTS = Path(__file__).resolve().parent
SCHEMA = etree.RelaxNG(file=str(TESTS.parent / "src" / "scena" / "scena.rng"))


def prompts(*, kind):
    return sorted((TESTS / "schema" / kind).glob("*.scena.xml"))


@pytest.mark.parametrize("path", prompts(kind="valid"), ids=attrgetter("name"))
def test_schema_accepts_a_valid_prompt(*, path):
    assert SCHEMA.validate(etree.parse(path))


@pytest.mark.parametrize("path", prompts(kind="invalid"), ids=attrgetter("name"))
def test_schema_rejects_an_invalid_prompt(*, path):
    assert not SCHEMA.validate(etree.parse(path))
