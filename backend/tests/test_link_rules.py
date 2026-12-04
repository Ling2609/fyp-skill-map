"""4 Dec (audit): the link rules exist twice (frontend linkRules.js, which marks the bad box before saving, and the
real check here). Both test files read shared/link-cases.json, so the two copies agree on every case."""
import json
from pathlib import Path

import pytest
from fastapi import HTTPException

from app.routers.profile import _check_link, _other_links

CASES = json.loads((Path(__file__).resolve().parents[2] / "shared" / "link-cases.json").read_text(encoding="utf-8"))["cases"]


def _ok(field: str, url: str) -> bool:
    try:
        if field == "other":
            _other_links([{"label": "My page", "url": url}])
        else:
            _check_link(field, url)
        return True
    except HTTPException:
        return False


@pytest.mark.parametrize("case", CASES, ids=lambda c: f'{c["field"]}:{c["url"]!r}')
def test_server_link_rule_matches_the_shared_table(case):
    assert _ok(case["field"], case["url"]) is case["ok"]
