#!/usr/bin/env python3
"""Verify the dated public-safe projection, not current Drive revision parity."""
from pathlib import Path
import json, re, html
R=Path(__file__).resolve().parents[1]
snapshot=json.loads((R/"registry/curations/system-governance-public-20261128.json").read_text())
assert snapshot["refresh_mode"]=="DATED_MANUAL_PROJECTION" and snapshot["private_source_links_omitted"]
assert snapshot["exact_revision_parity_verified_count"]==0
assert snapshot["source_version"]=="V000001"
assert len(snapshot["synchronization"])==10 and len(snapshot["prompts"])==12
assert len({x["repository"] for x in snapshot["synchronization"]})==10
assert snapshot["extraction"]["latest_discovered_run"]==63
assert snapshot["extraction"]["closure"]=="Not verified"
page=(R/"site/governance.html").read_text()
current=page.split('<section class="jp-governance"',1)[1].split('</section><script>',1)[0]
assert not re.search(r"docs\.google\.com|drive\.google\.com|@gmail\.com",current+json.dumps(snapshot),re.I)
for r in snapshot["synchronization"]:
    assert r["run"].startswith(r["github"]+"/actions/runs/")
    assert r["github"]=="https://github.com/FabinGurung/"+r["repository"]
    assert r["pages"]=="https://fabingurung.github.io/"+r["repository"]+"/"
    assert r["revision_parity"]=="NOT VERIFIED"
    assert html.escape(r["observed"]) in current and r["run"] in current
for r in snapshot["prompts"]:
    assert html.escape(r["topic"]) in current and html.escape(r["purpose"]) in current
for target in ["system-prompt-library","synchronization-status","extraction-workflow","knowledge-graph","closed-archived-work"]:
    assert f'id="{target}"' in current
assert current.count('data-filter=')==22
assert "Historical October 2026 operating contract (preserved)" in page
for path,anchor in [("index.html","system-prompt-library"),("repository-status.html","synchronization-status"),("memory-wall.html","system-prompt-library")]:
    assert f'governance.html#{anchor}' in (R/"site"/path).read_text()
assert "JP_A7_System_Registry_and_Knowledge_Graph" not in (R/"site/assets/a7-site-shell.js").read_text()
print("A7 GOVERNANCE PROJECTION PASS: 12 prompt/reference entries; 10 repository evidence records; Run 63; privacy and navigation gates")
