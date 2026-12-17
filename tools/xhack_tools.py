#!/usr/bin/env python3
"""
xhack_tools.py - portabil, stdlib-only, al uneltelor-cheie XHack AI pentru orice agent cu shell.

Implementeaza local, fara dependinte externe:
  - hunt_map  : harta programului (scope, endpointuri, teste, coverage, brief)
  - repeater  : replay request HTTP brut + comparatie payload/control + matrix pe profile auth
  - log_vuln  : inregistrare findings + verificare HTTP automata (payload vs control) + raport Markdown
  - js_hunt   : descarcare JS / scanare secrete + extragere endpointuri (LinkFinder-style)

Starea se pastreaza in directorul de lucru (implicit ./.xhack).
Ruleaza `python xhack_tools.py <comanda> --help` pentru detalii.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import http.client
import json
import os
import re
import ssl
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
DEFAULT_DIR = ".xhack"


# --------------------------------------------------------------------------- store
def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def store_dir(arg: str | None) -> Path:
    p = Path(arg or DEFAULT_DIR)
    p.mkdir(parents=True, exist_ok=True)
    return p


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


# --------------------------------------------------------------------------- HTTP core
def _decode(b: bytes) -> str:
    return b.decode("utf-8", "replace")


def parse_raw_request(raw: bytes) -> dict:
    """Parse method, target, headers(list of [name,value]), body from a raw HTTP request."""
    for sep in (b"\r\n\r\n", b"\n\n"):
        idx = raw.find(sep)
        if idx != -1:
            head, body = raw[:idx], raw[idx + len(sep):]
            break
    else:
        head, body = raw, b""
    lines = head.replace(b"\r\n", b"\n").split(b"\n")
    if not lines or b" " not in lines[0]:
        raise ValueError("Invalid request line; expected: METHOD /path HTTP/1.1")
    parts = lines[0].decode("latin1").split(" ")
    method = parts[0].upper()
    target = parts[1] if len(parts) > 1 else "/"
    headers: list[list[str]] = []
    for ln in lines[1:]:
        if not ln.strip():
            continue
        if b":" in ln:
            k, v = ln.split(b":", 1)
            headers.append([k.decode("latin1").strip(), v.decode("latin1").strip()])
    return {"method": method, "target": target, "headers": headers, "body": body}


def build_target(target: str, headers: list[list[str]], base_url: str | None) -> tuple[str, str]:
    """Return (scheme, host_header, path). Path always begins with '/'."""
    if target.startswith("http://") or target.startswith("https://"):
        u = urllib.parse.urlsplit(target)
        return u.scheme, u.netloc, (u.path or "/") + (("?" + u.query) if u.query else "")
    if base_url:
        u = urllib.parse.urlsplit(base_url)
        prefix = u.path.rstrip("/")
        if not target.startswith("/"):
            target = "/" + target
        return u.scheme, u.netloc, prefix + target
    host = next((v for k, v in headers if k.lower() == "host"), None)
    if not host:
        raise ValueError("Relative request target and no --base-url and no Host header")
    return "https", host, target if target.startswith("/") else "/" + target


def http_send(method: str, scheme: str, host: str, path: str, headers: list[list[str]],
              body: bytes, timeout: float = 30.0, insecure: bool = False) -> dict:
    ctx = None
    if scheme == "https":
        ctx = ssl.create_default_context()
        if insecure:
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
    t0 = time.monotonic()
    conn = (http.client.HTTPSConnection(host, timeout=timeout, context=ctx)
            if scheme == "https" else http.client.HTTPConnection(host, timeout=timeout))
    try:
        conn.putrequest(method, path, skip_host=True, skip_accept_encoding=True)
        has_host = False
        for k, v in headers:
            if k.lower() == "host":
                has_host = True
            if k.lower() in ("content-length", "connection"):
                continue
            conn.putheader(k, v)
        if not has_host:
            conn.putheader("Host", host)
        if body:
            conn.putheader("Content-Length", str(len(body)))
        conn.putheader("Connection", "close")
        conn.endheaders(body if body else None)
        resp = conn.getresponse()
        data = resp.read(2_000_000)
        elapsed = time.monotonic() - t0
        rheaders = [[k, v] for k, v in resp.getheaders()]
        return {"status": resp.status, "reason": resp.reason, "headers": rheaders,
                "body": data, "elapsed": round(elapsed, 3)}
    finally:
        conn.close()


def run_raw(req: dict, base_url: str | None = None, timeout: float = 30.0,
            insecure: bool = False) -> dict:
    scheme, host, path = build_target(req["target"], req["headers"], base_url)
    return http_send(req["method"], scheme, host, path, req["headers"], req["body"], timeout, insecure)


def body_preview(b: bytes, cap: int = 4000) -> str:
    s = _decode(b)
    return s if len(s) <= cap else s[:cap] + f"\n... [+{len(s) - cap} bytes]"


def print_response(r: dict, cap: int = 4000) -> None:
    print(f"HTTP {r['status']} {r['reason']}  ({r['elapsed']}s, {len(r['body'])} bytes)")
    for k, v in r["headers"]:
        print(f"{k}: {v}")
    print("")
    print(body_preview(r["body"], cap))


# --------------------------------------------------------------------------- hunt_map
def hm_path(d: Path) -> Path:
    return d / "hunt_map.json"


def hm_load(d: Path) -> dict:
    return load_json(hm_path(d), {"program": None, "scope": [], "out_of_scope": [], "rules": "",
                                  "notes": "", "endpoints": {}, "tests": [], "findings": []})


def ep_key(method: str, url: str) -> str:
    return f"{method.upper()} {url}"


def cmd_hunt_map(a) -> int:
    d = store_dir(a.dir)
    hm = hm_load(d)
    if a.action == "init":
        hm.update({"program": a.program, "scope": a.scope or [], "out_of_scope": a.out_of_scope or [],
                   "rules": a.rules or "", "notes": a.notes or ""})
        save_json(hm_path(d), hm)
        print(f"Program initializat: {a.program} | scope: {', '.join(hm['scope']) or '-'}")
        return 0
    if a.action == "add-endpoint":
        key = ep_key(a.method, a.url)
        ep = hm["endpoints"].get(key, {"method": a.method.upper(), "url": a.url, "params": [],
                                        "sources": [], "first_seen": now_iso(), "tests": []})
        ep["last_seen"] = now_iso()
        if a.source and a.source not in ep["sources"]:
            ep["sources"].append(a.source)
        if a.params:
            for p in [x.strip() for x in a.params.split(",") if x.strip()]:
                if p not in ep["params"]:
                    ep["params"].append(p)
        hm["endpoints"][key] = ep
        save_json(hm_path(d), hm)
        print(f"Endpoint salvat: {key}")
        return 0
    if a.action == "mark":
        key = ep_key(a.method, a.url)
        hm["tests"].append({"url": a.url, "method": a.method.upper(), "vclass": a.vclass,
                            "result": a.result, "note": a.note or "", "at": now_iso()})
        ep = hm["endpoints"].get(key)
        if ep is not None:
            ep["tests"].append({"vclass": a.vclass, "result": a.result, "note": a.note or "",
                                "at": now_iso()})
        save_json(hm_path(d), hm)
        print(f"Marcat: {a.method.upper()} {a.url} | {a.vclass} -> {a.result}")
        return 0
    # brief / list
    eps = hm["endpoints"]
    tested = {ep_key(t["method"], t["url"]) for t in hm["tests"]}
    untested = [k for k in eps if k not in tested]
    print(f"PROGRAM: {hm.get('program') or '(neinitiat)'}")
    print(f"SCOPE: {', '.join(hm.get('scope') or []) or '-'}")
    if hm.get("out_of_scope"):
        print(f"OUT OF SCOPE: {', '.join(hm['out_of_scope'])}")
    if hm.get("rules"):
        print(f"RULES: {hm['rules']}")
    if hm.get("notes"):
        print(f"NOTES: {hm['notes']}")
    print(f"ENDPOINTS: {len(eps)} | TESTED: {len([k for k in eps if k in tested])} | UNTESTED: {len(untested)}")
    if a.action == "list":
        for k, ep in eps.items():
            mark = "tested" if k in tested else "UNTESTED"
            print(f"  [{mark}] {k}  params={','.join(ep['params'])}  src={','.join(ep['sources'])}")
    if untested:
        print("UNTESTED:")
        for k in untested:
            print(f"  - {k}")
    if hm["tests"]:
        print("RECENT TESTS:")
        for t in hm["tests"][-15:]:
            print(f"  - {t['method']} {t['url']} | {t['vclass']} -> {t['result']} {('- ' + t['note']) if t['note'] else ''}")
    return 0


# --------------------------------------------------------------------------- repeater
def load_request_file(path: str) -> dict:
    raw = Path(path).read_bytes()
    return parse_raw_request(raw)


def apply_mods(req: dict, a) -> dict:
    req = {"method": req["method"], "target": req["target"],
           "headers": [list(h) for h in req["headers"]], "body": req["body"]}
    for hv in (a.set_header or []):
        if ":" not in hv:
            continue
        k, v = hv.split(":", 1)
        k, v = k.strip(), v.strip()
        found = False
        for h in req["headers"]:
            if h[0].lower() == k.lower():
                h[1] = v
                found = True
        if not found:
            req["headers"].append([k, v])
    for k in (a.remove_header or []):
        req["headers"] = [h for h in req["headers"] if h[0].lower() != k.lower()]
    head = req["target"]
    if a.replace:
        for rep in a.replace:
            if "=" in rep:
                old, new = rep.split("=", 1)
                if old in req["body"].decode("latin1"):
                    req["body"] = req["body"].decode("latin1").replace(old, new).encode("latin1")
                if rep and old and old in head:
                    head = head.replace(old, urllib.parse.quote(new, safe=""))
    req["target"] = head
    if a.body is not None:
        req["body"] = a.body.encode("utf-8", "replace")
    if a.method:
        req["method"] = a.method.upper()
    return req


def cmd_repeater(a) -> int:
    d = store_dir(a.dir)
    if a.action == "replay":
        req = load_request_file(a.request)
        req = apply_mods(req, a)
        try:
            r = run_raw(req, a.base_url, a.timeout, a.insecure)
        except Exception as e:
            print(f"ERROR: {e}", file=sys.stderr)
            return 2
        if a.json:
            print(json.dumps({"status": r["status"], "reason": r["reason"], "headers": r["headers"],
                              "body": _decode(r["body"]), "elapsed": r["elapsed"]}, indent=2, ensure_ascii=False))
        else:
            print_response(r, a.max_body)
        if a.save:
            caps = load_json(d / "captures.json", {"captures": []})
            cap = {"id": "cap_" + hashlib.sha1((req["method"] + req["target"] + str(time.time())).encode()).hexdigest()[:8],
                   "at": now_iso(), "request": {"method": req["method"], "target": req["target"],
                                                 "headers": req["headers"], "body": _decode(req["body"])},
                   "response": {"status": r["status"], "headers": r["headers"], "body": _decode(r["body"])[:256000],
                                "elapsed": r["elapsed"]}}
            caps["captures"].append(cap)
            save_json(d / "captures.json", caps)
            print(f"\n[stored capture: {cap['id']}]")
        return 0

    if a.action == "compare":
        payload = apply_mods(load_request_file(a.payload), a)
        control = apply_mods(load_request_file(a.control), a)
        try:
            rp = run_raw(payload, a.base_url, a.timeout, a.insecure)
            rc = run_raw(control, a.base_url, a.timeout, a.insecure)
        except Exception as e:
            print(f"ERROR: {e}", file=sys.stderr)
            return 2
        tp, tc = _decode(rp["body"]), _decode(rc["body"])
        print(f"PAYLOAD : HTTP {rp['status']} | {len(rp['body'])}B | {rp['elapsed']}s")
        print(f"CONTROL : HTTP {rc['status']} | {len(rc['body'])}B | {rc['elapsed']}s")
        ok = rp["status"] != rc["status"] or tp != tc
        for m in (a.expect or []):
            rx = re.compile(m, re.I | re.S)
            in_p = bool(rx.search(tp))
            in_c = bool(rx.search(tc))
            print(f"EXPECT  : /{m}/  payload={'YES' if in_p else 'no'} control={'YES' if in_c else 'no'}")
            ok = ok and in_p and not in_c
        for m in (a.expect_not or []):
            rx = re.compile(m, re.I | re.S)
            in_p = bool(rx.search(tp))
            print(f"EXPECT_NOT: /{m}/ payload={'YES' if in_p else 'no'}")
            ok = ok and (not in_p)
        if a.expect_time_min is not None:
            t_ok = rp["elapsed"] >= a.expect_time_min and rc["elapsed"] < a.expect_time_min
            print(f"TIMING  : payload={rp['elapsed']}s control={rc['elapsed']}s threshold={a.expect_time_min}s -> {'OK' if t_ok else 'NO'}")
            ok = ok and t_ok
        if a.show_diff:
            diff = list(difflib.unified_diff(tc.splitlines(), tp.splitlines(), "control", "payload", lineterm=""))
            print("\n".join(diff[:200]))
        print(f"VERDICT : {'VERIFIED (diferenta reprodusa)' if ok else 'NOT VERIFIED'}")
        return 0 if ok else 1

    if a.action == "matrix":
        req = load_request_file(a.request)
        profiles = load_json(Path(a.profiles), {})
        if not isinstance(profiles, dict):
            print("ERROR: profiles JSON trebuie sa fie {nume: {Header: val}}", file=sys.stderr)
            return 2
        results = {}
        variants = {"anon": {}} | profiles
        for name, hdrs in variants.items():
            r2 = {"method": req["method"], "target": req["target"],
                  "headers": [list(h) for h in req["headers"] if h[0].lower() not in
                              {k.lower() for k in (hdrs or {}).keys()}],
                  "body": req["body"]}
            for k, v in (hdrs or {}).items():
                r2["headers"].append([k, v])
            try:
                resp = run_raw(r2, a.base_url, a.timeout, a.insecure)
            except Exception as e:
                print(f"{name:16} ERROR {e}")
                continue
            h = hashlib.sha256(resp["body"]).hexdigest()[:12]
            results[name] = (resp["status"], len(resp["body"]), h)
            print(f"{name:16} HTTP {resp['status']}  {len(resp['body']):7}B  sha={h}")
        # flag identical bodies across identities (possible broken access control)
        groups = {}
        for name, (st, ln, h) in results.items():
            groups.setdefault(h, []).append(name)
        for h, names in groups.items():
            if len(names) > 1 and "anon" in names and len(names) > 1:
                print(f"NOTE: body identic intre: {', '.join(names)} -> verificati daca datele sunt sensibile / IDOR")
        return 0

    print("Unknown repeater action", file=sys.stderr)
    return 2


# --------------------------------------------------------------------------- log_vuln
def vuln_path(d: Path) -> Path:
    return d / "findings.json"


def verify_http_http(payload_path: str, control_path: str, expects: list[str],
                     base_url: str | None, timeout: float, insecure: bool) -> dict:
    rp_req, rc_req = load_request_file(payload_path), load_request_file(control_path)
    rp = run_raw(rp_req, base_url, timeout, insecure)
    rc = run_raw(rc_req, base_url, timeout, insecure)
    tp, tc = _decode(rp["body"]), _decode(rc["body"])
    checks, ok = [], True
    for m in expects:
        rx = re.compile(m, re.I | re.S)
        in_p, in_c = bool(rx.search(tp)), bool(rx.search(tc))
        checks.append({"expect": m, "in_payload": in_p, "in_control": in_c})
        ok = ok and in_p and not in_c
    if not expects:
        ok = rp["status"] != rc["status"] or tp != tc
    return {"verified": ok, "method": "http", "at": now_iso(),
            "payload_status": rp["status"], "control_status": rc["status"],
            "payload_len": len(rp["body"]), "control_len": len(rc["body"]),
            "checks": checks}


def cmd_log_vuln(a) -> int:
    d = store_dir(a.dir)
    data = load_json(vuln_path(d), {"findings": []})
    if a.action == "list":
        for f in data["findings"]:
            print(f"{f['id']} | {f['severity']:8} | {f.get('cvss','?'):4} | verified={f.get('verified')} | {f['title']}")
        return 0

    if a.action == "add":
        if not a.title:
            print("ERROR: --title este obligatoriu", file=sys.stderr)
            return 2
        vid = "VULN-" + hashlib.sha1((a.title + now_iso()).encode()).hexdigest()[:6].upper()
        ver = None
        if a.payload and a.control:
            try:
                ver = verify_http_http(a.payload, a.control, a.expect or [], a.base_url, a.timeout, a.insecure)
            except Exception as e:
                ver = {"verified": False, "method": "http", "error": str(e), "at": now_iso()}
        finding = {
            "id": vid, "at": now_iso(), "title": a.title, "severity": (a.severity or "info").lower(),
            "cvss": a.cvss, "cwe": a.cwe, "target": a.target, "location": a.location, "param": a.param,
            "description": a.description, "impact": a.impact, "proof": a.proof, "repro": a.repro,
            "remediation": a.remediation, "verified": bool(ver and ver.get("verified")),
            "verification": ver, "suspected": not (ver and ver.get("verified")),
        }
        data["findings"].append(finding)
        save_json(vuln_path(d), data)
        md = render_finding_md(finding)
        rp = d / "reports" / f"{vid}.md"
        rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_text(md, encoding="utf-8")
        print(f"Salvat {vid} | verified={finding['verified']} | {rp}")
        if ver:
            print(json.dumps(ver, indent=2, ensure_ascii=False))
        return 0

    if a.action == "verify":
        f = next((x for x in data["findings"] if x["id"] == a.id), None)
        if not f:
            print("ERROR: finding inexistent", file=sys.stderr)
            return 2
        if not (a.payload and a.control):
            print("ERROR: --payload si --control sunt necesare pentru re-verificare", file=sys.stderr)
            return 2
        ver = verify_http_http(a.payload, a.control, a.expect or [], a.base_url, a.timeout, a.insecure)
        f["verification"] = ver
        f["verified"] = bool(ver.get("verified"))
        f["suspected"] = not f["verified"]
        save_json(vuln_path(d), data)
        (d / "reports" / f"{f['id']}.md").write_text(render_finding_md(f), encoding="utf-8")
        print(f"{f['id']} verified={f['verified']}")
        return 0

    if a.action == "report":
        if not data["findings"]:
            print("Nu exista findings.")
            return 0
        out = Path(a.out or (d / "final_report.md"))
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render_report(data["findings"]), encoding="utf-8")
        print(f"Raport scris: {out}")
        return 0
    return 2


def render_finding_md(f: dict) -> str:
    lines = [f"# {f['id']} — {f['title']}", "",
             f"- **Severity:** {f['severity']}  |  **CVSS v4:** {f.get('cvss') or 'n/a'}  |  **CWE:** {f.get('cwe') or 'n/a'}",
             f"- **Target:** {f.get('target') or 'n/a'}",
             f"- **Location / param:** {f.get('location') or 'n/a'} / {f.get('param') or 'n/a'}",
             f"- **Status:** {'VERIFIED' if f.get('verified') else 'SUSPECTED (neverificat)'}", ""]
    for k, label in (("description", "Description"), ("impact", "Impact"), ("proof", "Proof of concept"),
                     ("repro", "Reproduction steps"), ("remediation", "Remediation")):
        if f.get(k):
            lines += [f"## {label}", "", str(f[k]), ""]
    if f.get("verification"):
        lines += ["## Automated verification", "", "```json",
                  json.dumps(f["verification"], indent=2, ensure_ascii=False), "```", ""]
    return "\n".join(lines)


def render_report(findings: list[dict]) -> str:
    v = [f for f in findings if f.get("verified")]
    s = [f for f in findings if not f.get("verified")]
    order = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
    findings = sorted(findings, key=lambda x: order.get(x.get("severity", "info"), 9))
    out = ["# Security Assessment Report", "", f"Generated: {now_iso()}", "",
           f"Total findings: {len(findings)} (verified: {len(v)}, suspected/unverified: {len(s)})", "",
           "| ID | Severity | CVSS | Title | Verified |", "|----|----------|------|-------|----------|"]
    for f in findings:
        out.append(f"| {f['id']} | {f['severity']} | {f.get('cvss') or ''} | {f['title'].replace('|', '/')} | {'YES' if f.get('verified') else 'NO'} |")
    out.append("")
    if s:
        out += ["## Unverified / leads (not confirmed)", ""] + [f"- {f['id']}: {f['title']}" for f in s] + [""]
    for f in findings:
        out += ["---", "", render_finding_md(f)]
    return "\n".join(out)


# --------------------------------------------------------------------------- js_hunt
SECRET_PATTERNS = [
    ("aws_access_key_id", r"\bAKIA[0-9A-Z]{16}\b"),
    ("aws_secret_access_key", r"(?i)aws.{0,20}secret.{0,20}[\"']?([A-Za-z0-9/+=]{40})[\"']?"),
    ("google_api_key", r"\bAIza[0-9A-Za-z_\-]{35}\b"),
    ("stripe_live_secret", r"\bsk_live_[0-9a-zA-Z]{24,}\b"),
    ("github_token", r"\bgh[pousr]_[A-Za-z0-9]{36}\b"),
    ("slack_token", r"\bxox[baprs]-[0-9A-Za-z\-]{10,72}\b"),
    ("jwt", r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\b"),
    ("private_key", r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY-----"),
    ("generic_api_key", r"(?i)(?:api[_-]?key|apikey|access[_-]?token|auth[_-]?token|client[_-]?secret)\s*[\"']?\s*[:=]\s*[\"']([A-Za-z0-9_\-\.]{16,})[\"']"),
    ("password_field", r"(?i)(?:password|passwd|pwd)\s*[\"']?\s*[:=]\s*[\"']([^\"'\s]{6,})[\"']"),
    ("firebase_url", r"\bhttps://[a-z0-9\-]+\.firebaseio\.com\b"),
    ("s3_bucket", r"\b[a-z0-9.\-]+\.s3(?:[.\-][a-z0-9\-]+)?\.amazonaws\.com\b"),
]
ENDPOINT_RE = re.compile(
    r"""(?:"|'|`)((?:[a-zA-Z]{1,10}://|//)[^"'`\s]{1,}\.[a-zA-Z]{2,}[^"'`\s]{0,}"""
    r"""|(?:/|\.\./|\./)[^"'`><,;| *()(\[\]%$^/\\][^"'`\s]{0,}|(?:[a-zA-Z0-9_\-]+/)[a-zA-Z0-9_\-]{2,}\.[a-zA-Z0-9]{2,5}[^"'`\s]{0,})(?:"|'|`)"""
)
SKIP_EXT = re.compile(r"\.(?:png|jpe?g|gif|svg|ico|woff2?|ttf|eot|css|map|mp4|webp)(?:\?|$)", re.I)


def fetch_url(url: str, timeout: float = 30.0, insecure: bool = False) -> bytes:
    ctx = ssl.create_default_context()
    if insecure:
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
        return r.read(4_000_000)


def scan_js_text(text: str) -> dict:
    secrets, seen = [], set()
    for kind, pat in SECRET_PATTERNS:
        for m in re.finditer(pat, text):
            val = m.group(1) if m.groups() else m.group(0)
            key = (kind, val)
            if key in seen:
                continue
            seen.add(key)
            line = text.count("\n", 0, m.start()) + 1
            secrets.append({"type": kind, "match": val[:120], "line": line})
    endpoints, eseen = set(), set()
    for m in ENDPOINT_RE.finditer(text):
        ep = m.group(1)
        if len(ep) > 200 or SKIP_EXT.search(ep) or ep in eseen:
            continue
        eseen.add(ep)
        endpoints.add(ep)
    return {"secrets": secrets, "endpoints": sorted(endpoints)}


def cmd_js_hunt(a) -> int:
    texts: list[tuple[str, str]] = []
    if a.file:
        p = Path(a.file)
        texts.append((str(p), p.read_text(encoding="utf-8", errors="replace")))
    for u in (a.url or []):
        try:
            raw = fetch_url(u, a.timeout, a.insecure)
            texts.append((u, raw.decode("utf-8", "replace")))
        except Exception as e:
            print(f"[warn] {u}: {e}", file=sys.stderr)
    if not texts:
        print("ERROR: niciun --url sau --file", file=sys.stderr)
        return 2
    report = {}
    total_s = total_e = 0
    for src, text in texts:
        res = scan_js_text(text)
        report[src] = res
        total_s += len(res["secrets"])
        total_e += len(res["endpoints"])
        print(f"=== {src}  ({len(text)} chars)")
        if res["secrets"]:
            print("  SECRETS:")
            for s in res["secrets"][:40]:
                print(f"    [{s['type']}] line {s['line']}: {s['match']}")
        if a.endpoints and res["endpoints"]:
            print(f"  ENDPOINTS ({len(res['endpoints'])}):")
            for e in res["endpoints"][:100]:
                print(f"    {e}")
    print(f"TOTAL: {total_s} potential secrets, {total_e} endpoints in {len(texts)} file(s)")
    if a.out:
        out = Path(a.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"JSON scris: {out}")
    return 0


# --------------------------------------------------------------------------- argparse
def add_http_opts(p, base=True):
    if base:
        p.add_argument("--base-url", help="scheme://host[:port][/prefix] pentru request target relativ")
    p.add_argument("--timeout", type=float, default=30.0)
    p.add_argument("--insecure", action="store_true")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="XHack-style pentest toolkit (stdlib only)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    # hunt_map
    hm = sub.add_parser("hunt_map", help="harta programului: scope, endpointuri, teste, coverage")
    hm.add_argument("--dir", default=DEFAULT_DIR)
    hms = hm.add_subparsers(dest="action", required=True)
    p = hms.add_parser("init"); p.add_argument("--program", required=True); p.add_argument("--scope", nargs="*"); p.add_argument("--out-of-scope", nargs="*"); p.add_argument("--rules", default=""); p.add_argument("--notes", default="")
    p = hms.add_parser("add-endpoint"); p.add_argument("--url", required=True); p.add_argument("--method", default="GET"); p.add_argument("--source", default=""); p.add_argument("--params", default="")
    p = hms.add_parser("mark"); p.add_argument("--url", required=True); p.add_argument("--method", default="GET"); p.add_argument("--vclass", required=True); p.add_argument("--result", required=True, choices=["tested_clean", "confirmed", "suspected", "skipped"]); p.add_argument("--note", default="")
    hms.add_parser("brief"); hms.add_parser("list")
    hm.set_defaults(func=cmd_hunt_map)

    # repeater
    rp = sub.add_parser("repeater", help="replay HTTP brut, compare payload/control, matrix auth")
    rp.add_argument("--dir", default=DEFAULT_DIR)
    rs = rp.add_subparsers(dest="action", required=True)
    p = rs.add_parser("replay"); p.add_argument("--request", required=True); add_http_opts(p)
    p.add_argument("--set-header", action="append", help="'Name: value' (repetabil)"); p.add_argument("--remove-header", action="append")
    p.add_argument("--replace", action="append", help="old=new (inlocuieste in body si, URL-encodat, in path)"); p.add_argument("--body"); p.add_argument("--method")
    p.add_argument("--max-body", type=int, default=4000); p.add_argument("--json", action="store_true"); p.add_argument("--save", action="store_true")
    p = rs.add_parser("compare"); p.add_argument("--payload", required=True); p.add_argument("--control", required=True); add_http_opts(p)
    p.add_argument("--set-header", action="append"); p.add_argument("--remove-header", action="append"); p.add_argument("--replace", action="append"); p.add_argument("--body"); p.add_argument("--method")
    p.add_argument("--expect", action="append", help="regex care trebuie sa apara in payload si nu in control"); p.add_argument("--expect-not", action="append"); p.add_argument("--expect-time-min", type=float); p.add_argument("--show-diff", action="store_true")
    p = rs.add_parser("matrix"); p.add_argument("--request", required=True); p.add_argument("--profiles", required=True, help="JSON {nume: {Header: val}}"); add_http_opts(p)
    rp.set_defaults(func=cmd_repeater)

    # log_vuln
    lv = sub.add_parser("log_vuln", help="inregistreaza findings, verifica HTTP si genereaza raport")
    lv.add_argument("--dir", default=DEFAULT_DIR)
    ls = lv.add_subparsers(dest="action", required=True)
    p = ls.add_parser("add")
    for name in ("title", "severity", "cvss", "cwe", "target", "location", "param", "description", "impact", "proof", "repro", "remediation"):
        p.add_argument("--" + name.replace("_", "-"), dest=name)
    p.add_argument("--payload", help="fisier request HTTP brut cu payload"); p.add_argument("--control", help="fisier request HTTP brut benign (control)"); p.add_argument("--expect", action="append", help="regex prezent in payload, absent in control"); add_http_opts(p)
    p = ls.add_parser("verify"); p.add_argument("--id", required=True); p.add_argument("--payload", required=True); p.add_argument("--control", required=True); p.add_argument("--expect", action="append"); add_http_opts(p)
    ls.add_parser("list")
    p = ls.add_parser("report"); p.add_argument("--out")
    lv.set_defaults(func=cmd_log_vuln)

    # js_hunt
    js = sub.add_parser("js_hunt", help="descarca JS si cauta secrete + endpointuri")
    js.add_argument("--url", action="append"); js.add_argument("--file"); js.add_argument("--timeout", type=float, default=30.0)
    js.add_argument("--insecure", action="store_true"); js.add_argument("--endpoints", action="store_true"); js.add_argument("--out")
    js.set_defaults(func=cmd_js_hunt)

    a = ap.parse_args(argv)
    return a.func(a)


if __name__ == "__main__":
    sys.exit(main())
