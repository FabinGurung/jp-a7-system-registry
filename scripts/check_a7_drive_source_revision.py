#!/usr/bin/env python3
"""Read-only A7 source parity gate. Never exports private rows or source locators."""
import hashlib
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "registry/curations/system-governance-public-20261128.json"
PROMPT_HEADER = ["Prompt / topic","Owner","Purpose","Applicable repositories","Version","Effective date","Original source","Status / section"]
SYNC_HEADER = ["Repository / owner","Owning Drive folder","Source / owner entry point","GitHub repository","Workflow observed","Run evidence","Pages target","Observed stages","Discrepancy / next check","Observed date","Exact revision parity"]
P_COLS = (0,1,2,3,4,5,7)
S_COLS = (0,3,4,5,6,7,8,9,10)
P_KEYS = ("topic","owner","purpose","scope","version","effective_date","status")
S_KEYS = ("repository","github","workflow","run","pages","observed","next","date","revision_parity")
RANGES = ("'Start Here'!A1:B1","'Prompt Library'!A1:H100","'Synchronization'!A1:K100")
PUBLIC_URL = "https://fabingurung.github.io/jp-a7-system-registry/governance.html"

class GateError(Exception):
    pass

def require(condition, code):
    if not condition:
        raise GateError(code)

def rows(values, header, cols, keys):
    require(bool(values) and values[0] == header, "SOURCE_SCHEMA_MISMATCH")
    out = []
    for raw in values[1:]:
        if not any(raw):
            continue
        require(len(raw) <= len(header), "SOURCE_ROW_WIDTH")
        r = list(raw) + [""] * (len(header)-len(raw))
        out.append(dict(zip(keys, (str(r[i] or "") for i in cols))))
    require(all(x[keys[0]] for x in out), "SOURCE_KEY_MISSING")
    require(len({x[keys[0]] for x in out}) == len(out), "SOURCE_DUPLICATE_KEY")
    return out

def compare(snapshot, blocks, version_before, version_after):
    require(version_before and version_before == version_after, "DRIVE_CHANGED_DURING_READ")
    require(len(blocks) == 3, "SOURCE_RANGE_COUNT")
    v = blocks[0]
    require(len(v)==1 and len(v[0])==2 and v[0][0]=="A7 Governance and Synchronization — LIVE", "SOURCE_IDENTITY_MISMATCH")
    require(re.fullmatch(r"V[0-9]{6}",str(v[0][1])), "SOURCE_VERSION_INVALID")
    p = rows(blocks[1], PROMPT_HEADER, P_COLS, P_KEYS)
    s = rows(blocks[2], SYNC_HEADER, S_COLS, S_KEYS)
    # Compare against already reviewed public values, never emit new source text.
    expected_p = snapshot["prompts"]
    expected_s = snapshot["synchronization"]
    same = p == expected_p and s == expected_s
    safe_bytes = json.dumps({"prompts":expected_p,"synchronization":expected_s},ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
    return {"schema":"a7-source-check/1","source_read_stable":True,
            "source_register_version_matches_public":v[0][1]==snapshot["source_version"],
            "reviewed_projection_matches":same,
            "prompt_count_matches":len(p)==len(expected_p),
            "repository_count_matches":len(s)==len(expected_s),
            "reviewed_projection_sha256":hashlib.sha256(safe_bytes).hexdigest(),
            "scope":"Prompt and synchronization fields only; extraction, private source links and owner source parity excluded"}

def get_json(url, token):
    req=urllib.request.Request(url,headers={"Authorization":"Bearer "+token,"Accept":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=30) as res:
            return json.load(res)
    except Exception:
        raise GateError("GOOGLE_READ_FAILED") from None

def live_page_matches(snapshot, page):
    return all(html.escape(x["topic"]) in page and html.escape(x["purpose"]) in page for x in snapshot["prompts"]) and all(html.escape(x["observed"]) in page and x["run"] in page for x in snapshot["synchronization"])

def online():
    sid=os.environ.get("A7_REGISTER_ID","")
    token=os.environ.get("GOOGLE_OAUTH_ACCESS_TOKEN","")
    require(re.fullmatch(r"[A-Za-z0-9_-]{20,200}",sid) and token,"PROTECTED_CONFIGURATION_MISSING")
    fid=urllib.parse.quote(sid,safe="")
    drive="https://www.googleapis.com/drive/v3/files/"+fid+"?fields=version%2CmimeType%2Ctrashed&supportsAllDrives=true"
    before=get_json(drive,token)
    require(before.get("mimeType")=="application/vnd.google-apps.spreadsheet" and before.get("trashed") is False,"SOURCE_TYPE_INVALID")
    base="https://sheets.googleapis.com/v4/spreadsheets/"+fid+"/values:batchGet?"
    params=urllib.parse.urlencode([("ranges",r) for r in RANGES]+[("valueRenderOption","FORMATTED_VALUE")])
    data=get_json(base+params,token)
    after=get_json(drive,token)
    snap=json.loads(SNAPSHOT.read_text())
    receipt=compare(snap,[x.get("values",[]) for x in data.get("valueRanges",[])],before.get("version"),after.get("version"))
    # Public GET is intentionally not authenticated.
    try:
        with urllib.request.urlopen(urllib.request.Request(PUBLIC_URL,headers={"User-Agent":"A7-source-check/1"}),timeout=30) as res:
            page=res.read(2_000_000).decode("utf-8")
        receipt["served_reviewed_projection_matches"]=live_page_matches(snap,page)
    except Exception:
        receipt["served_reviewed_projection_matches"]=False
    receipt["publisher_commit"]=os.environ.get("GITHUB_SHA","")
    receipt["workflow_run"]=os.environ.get("GITHUB_RUN_ID","")
    # Only booleans, public snapshot hash and public workflow metadata leave process.
    print(json.dumps(receipt,sort_keys=True))
    return 0 if receipt["reviewed_projection_matches"] and receipt["source_register_version_matches_public"] and receipt["served_reviewed_projection_matches"] else 1

def self_test():
    snap=json.loads(SNAPSHOT.read_text())
    def table(header,cols,keys,records):
        data=[header]
        for rec in records:
            row=["PRIVATE_TEST_SENTINEL"]*len(header)
            for i,k in zip(cols,keys):
                row[i]=rec[k]
            data.append(row)
        return data
    blocks=[[["A7 Governance and Synchronization — LIVE",snap["source_version"]]],
            table(PROMPT_HEADER,P_COLS,P_KEYS,snap["prompts"]),
            table(SYNC_HEADER,S_COLS,S_KEYS,snap["synchronization"])]
    good=compare(snap,blocks,"101","101")
    require(good["reviewed_projection_matches"] and good["source_register_version_matches_public"],"TEST_BASELINE")
    require("PRIVATE_TEST_SENTINEL" not in json.dumps(good),"TEST_PRIVACY")
    blocks[0][0][1]="V999999"
    require(not compare(snap,blocks,"101","101")["source_register_version_matches_public"],"TEST_VERSION")
    blocks[2][1][7]="PRIVATE_TEST_SENTINEL_CHANGED"
    result=compare(snap,blocks,"101","101")
    require(not result["reviewed_projection_matches"] and "PRIVATE_TEST_SENTINEL" not in json.dumps(result),"TEST_CHANGED_SOURCE")
    for test,code in [(lambda:compare(snap,blocks,"101","102"),"DRIVE_CHANGED_DURING_READ")]:
        try:
            test()
        except GateError as exc:
            require(str(exc)==code,"TEST_WRONG_ERROR")
        else:
            raise GateError("TEST_EXPECTED_REJECTION")
    blocks[1].append(blocks[1][1][:])
    try:
        compare(snap,blocks,"101","101")
    except GateError as exc:
        require(str(exc)=="SOURCE_DUPLICATE_KEY","TEST_DUPLICATE")
    else:
        raise GateError("TEST_EXPECTED_DUPLICATE_REJECTION")
    page=(ROOT/"site/governance.html").read_text()
    require(live_page_matches(snap,page) and not live_page_matches(snap,""),"TEST_PUBLIC_PAGE")
    print("A7 SOURCE GATE PASS: stable revision, schema, duplicate rejection, drift, privacy, public readback fixtures")
    return 0

if __name__=="__main__":
    try:
        sys.exit(self_test() if sys.argv[1:]==["--self-test"] else online())
    except GateError as exc:
        print("A7 SOURCE GATE BLOCKED: "+str(exc),file=sys.stderr)
        sys.exit(1)
    except Exception:
        print("A7 SOURCE GATE BLOCKED: UNEXPECTED_ERROR",file=sys.stderr)
        sys.exit(1)
