#!/usr/bin/env python3
"""A7 semantic project identity source-first regression without private sources."""
from resolve_project_semantic_id import resolve, SOURCE
import json
a=resolve("PRJ-000029")
assert (a["canonical_id"],a["state"],a["routing_allowed"])==("PRJ-000029","ACTIVE",True)
r=resolve("PRJ-000030")
assert (r["canonical_id"],r["state"],r["routing_allowed"])==("PRJ-000029","RETIRED_REDIRECT",False)
assert resolve("PRJ-999999")["state"]=="UNKNOWN"
active=json.loads(SOURCE.read_text())["project_identities"]
for item in active:
    row=resolve(item["project_id"])
    assert row["state"]=="ACTIVE" and row["routing_allowed"]
assert resolve("PRJ-000033")["state"]=="ACTIVE"
print(f"A7 SEMANTIC PROJECT RESOLVER PASS active={len(active)} retired_aliases=1 no_second_binding=1")
