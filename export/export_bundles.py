#!/usr/bin/env python3
"""Build the salween-mcp bundles for this kit.

Two bundles come out of one kit commit:

  client/  what approved client users may read through salween-mcp: the client
           edition of the voice-guardian pack (written by the voice-guardian-pack
           skill alongside the staff pack) and the visual values, cleaned, then
           leak-checked. Any leak fails the build.
  gate/    the kit files the brand-gate checks need, plus hold-titles.json
           (export.yml's hold_titles: which client guide §8 hold each internal
           hold is). Server-side only; never served to a client.

Nothing is uploaded. The output directory (default dist/) holds both bundles,
manifest.json and report.md, for a person to review.

Usage:
  python3 export/export_bundles.py [--out dist]
"""

import argparse
import datetime
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "export" / "export.yml"
CONTEXT = "brand/brand-context.md"

errors, warnings = [], []


def err(msg):
    errors.append(msg)


def warn(msg):
    warnings.append(msg)


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def sha256(text):
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


# ------------------------------------------------------------------ cleaning


def strip_comments(text):
    return re.sub(r"<!--.*?-->", "", text, flags=re.S)


def strip_parentheticals(text, starters):
    """Remove '(Source: …)'-style parentheticals, balancing nested brackets
    (sources often hold markdown links with their own parentheses), plus any
    italic asterisks wrapping them and the space before them."""
    out, i = [], 0
    rx = re.compile(r"\s?\*?\((?:%s)" % "|".join(starters))
    while True:
        m = rx.search(text, i)
        if not m:
            out.append(text[i:])
            break
        out.append(text[i:m.start()])
        depth, j = 0, text.index("(", m.start())
        while j < len(text):
            if text[j] == "(":
                depth += 1
            elif text[j] == ")":
                depth -= 1
                if depth == 0:
                    break
            elif text[j] == "\n" and text[j + 1:j + 2] == "\n":
                break  # never swallow past a paragraph break
            j += 1
        j += 1
        if text[j:j + 1] == "*":
            j += 1
        i = j
    return "".join(out)


def select_sections(text, names):
    """Keep only the named H2 sections (prefix match), in file order."""
    parts = re.split(r"^## ", text, flags=re.M)[1:]
    for n in names:
        if not any(p.startswith(n) for p in parts):
            err("section %r not found — renamed in the kit? Update export.yml" % n)
    return "\n".join("## " + p for p in parts if any(p.startswith(n) for n in names))


def clean(text, cfg):
    text = strip_comments(text)
    for rx in cfg.get("drop_line_patterns", []):
        text = "\n".join(l for l in text.splitlines() if not re.search(rx, l))
    text = strip_parentheticals(text, cfg["strip_parentheticals"])
    rx = re.compile("|".join(cfg["placeholder_patterns"]))
    text = "\n".join(l for l in text.splitlines() if not rx.search(l))
    text = re.sub(r"[ \t]+\n", "\n", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"


# --------------------------------------------------------------- kit parsing


def kit_meta():
    m = re.search(r"^\s*version:\s*(\S+)", read(CONTEXT), re.M)
    try:
        commit = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"],
                                capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        commit = None
    return {"context_version": m.group(1) if m else None, "commit": commit}


def stakeholder_names():
    """Client staff names from the sync block: role-only attribution means
    none of these may reach the client bundle."""
    m = re.search(r"^\s*stakeholders:\s*([^#\n]+)", read(CONTEXT), re.M)
    return [n.strip() for n in m.group(1).split(",") if n.strip()] if m else []


def competitor_names(cfg):
    """Competitors named in brand-context: the first column of any table whose
    header starts 'Competitor', plus export.yml's extra short forms."""
    names = list(cfg.get("competitor_names_extra", []))
    header = False
    for line in strip_comments(read(CONTEXT)).splitlines():
        if not line.startswith("|"):
            header = False
            continue
        first = line.strip().strip("|").split("|")[0].strip().strip("*")
        if first.lower().startswith("competitor"):
            header = True
        elif header and first and not re.fullmatch(r"[-: ]+", first):
            names.append(first)
    return sorted(set(names))


def retired_phrases():
    out = []
    for line in strip_comments(read("brand/retired-language.md")).splitlines():
        if line.startswith("|"):
            p = line.split("|")[1].strip().replace("`", "")
            if p and p != "Phrase" and not re.fullmatch(r"[-: ]+", p):
                out.append(p)
    return out


# --------------------------------------------------------- client pack checks


def headings(text):
    return re.findall(r"^## .+$", text, re.M)


def stamped_commit(text):
    m = re.search(r"at source commit\s*\*\*([0-9a-f]{7,40})\*\*", text)
    return m.group(1) if m else None


def check_client_pack(cfg):
    """The client edition must exist, keep the staff pack's ten headings, carry
    no competitor landscape, and be built at the same commit as the staff pack:
    that last test is what ties it to the staff pack's freshness gate."""
    staff_rel, client_rel = cfg["staff_pack"], cfg["client_pack"]
    if not (ROOT / client_rel).exists():
        err("%s does not exist yet — run the voice-guardian-pack skill (4.1.0+), which "
            "writes the client edition for kits with export/export.yml" % client_rel)
        return None
    staff, client = read(staff_rel), read(client_rel)
    if headings(client) != headings(staff):
        extra = [h for h in headings(client) if h not in headings(staff)]
        missing = [h for h in headings(staff) if h not in headings(client)]
        err("client edition headings differ from the staff pack's: missing %s, extra %s"
            % (missing or "none", extra or "none (order differs)"))
    if re.search(r"^###\s+Competitive landscape", client, re.M | re.I):
        err("client edition carries a Competitive landscape subsection")
    opening = "Generated from %s" % cfg["kit"]
    if opening not in client.split("\n## 1.")[0]:
        err("client edition §0 does not open %r" % opening)
    s, c = stamped_commit(staff), stamped_commit(client)
    if not c:
        err("client edition §0 has no source commit stamp")
    elif s and not (s.startswith(c) or c.startswith(s)):
        err("client edition is stamped at %s but the staff pack at %s — regenerate both "
            "editions together" % (c[:7], s[:7]))
    return client


# ------------------------------------------------------- client file values


HEX = re.compile(r"#[0-9a-f]{6}\b", re.I)


def check_values(spec, served):
    """A client file reworded from staff sections must carry exactly their hex
    values: none missing, none extra. Wording may differ; values may not."""
    src = spec["values_from"]
    source = select_sections(strip_comments(read(src["file"])), src["sections"])
    want = {h.lower() for h in HEX.findall(source)}
    have = {h.lower() for h in HEX.findall(served)}
    for h in sorted(want - have):
        err("client/%s is missing %s, which %s carries — update %s to match"
            % (spec["to"], h, src["file"], spec["from"]))
    for h in sorted(have - want):
        err("client/%s carries %s, which is not in %s — a typo, or a colour the "
            "source does not have" % (spec["to"], h, src["file"]))


# ------------------------------------------------------------- leak checks


def leak_check(name, text, cfg, names, competitors, retired, check_retired):
    scan = text
    for allowed in cfg["allow_strings"]:
        scan = scan.replace(allowed, "")
    hits = []
    for rx in cfg["deny_patterns"]:
        hits += [(rx, m.group(0), m.start()) for m in re.finditer(rx, scan, re.I)]
    for rx in cfg.get("deny_patterns_case_sensitive", []):
        hits += [(rx, m.group(0), m.start()) for m in re.finditer(rx, scan)]
    for kind, words in (("name", names + cfg["internal_names"]), ("competitor", competitors)):
        for n in words:
            hits += [(kind, m.group(0), m.start())
                     for m in re.finditer(r"\b%s\b" % re.escape(n), scan, re.I)]
    if check_retired:
        for p in retired:
            pos = scan.lower().find(p.lower())
            if pos >= 0:
                hits.append(("retired phrase", p, pos))
    for kind, hit, pos in hits:
        err("LEAK in client/%s line %d: %r (%s)" % (name, scan[:pos].count("\n") + 1, hit, kind))
    return len(hits)


# ---------------------------------------------------------------------- main


# ------------------------------------------------------------- hold map


HOLD_MAP = "hold-titles.json"
HOLD_ENTRY = re.compile(r"^(\d+)\.\s+\*\*([^*]+?)\*\*", re.M)


def hold_key(title):
    """How salween-mcp compares hold titles: whitespace collapsed, case and a
    trailing full stop ignored."""
    return re.sub(r"\s+", " ", str(title)).strip().rstrip(".").strip().lower()


def hold_map(cfg, guide, gate_files):
    """gate/hold-titles.json: each rules.yml hold's source -> the title of the
    same hold in the client guide's §8, from export.yml's hold_titles.

    salween-mcp uses it to say which §8 hold a check_draft finding falls
    under. The keys (internal hold names, which can name an embargoed party)
    stay in gate/, which is never served; the server sends only the guide's
    own title. Every rules.yml hold must be mapped, and every title must match
    exactly one numbered §8 entry in the client guide as served, so a
    regenerated client edition that renames or drops a hold fails the build
    instead of naming the wrong hold. Returns the JSON text, or None."""
    if guide is None or "brand/rules.yml" not in gate_files:
        return None
    holds = (yaml.safe_load(read("brand/rules.yml")) or {}).get("holds") or []
    titles = cfg.get("hold_titles")
    if not holds:
        return None
    if titles is None:
        warn("export.yml has no hold_titles, so check_draft can't say which §8 hold a "
             "finding falls under")
        return None
    if not isinstance(titles, dict):
        err("hold_titles must map each rules.yml hold name to its client guide §8 title")
        return None
    section = re.search(r"^## 8\..*?(?=^## 9\.|\Z)", guide, re.M | re.S)
    entries = {}
    for m in HOLD_ENTRY.finditer(section.group(0) if section else ""):
        entries.setdefault(hold_key(m.group(2)), []).append(int(m.group(1)))
    sources = {h.get("name"): h.get("source") for h in holds}
    missing = sorted(n for n in sources if n not in titles)
    extra = sorted(n for n in titles if n not in sources)
    if missing:
        err("hold_titles has no entry for rules.yml hold(s) %s: add each, with its "
            "client guide §8 title" % missing)
    if extra:
        err("hold_titles names hold(s) that rules.yml does not have: %s" % extra)
    out = {}
    for name, title in titles.items():
        if name not in sources:
            continue
        found = entries.get(hold_key(title), [])
        if len(found) != 1:
            err("hold_titles[%r]: %r matches %d numbered holds in the client guide's §8 "
                "(needs exactly one; update the title after regenerating the client "
                "edition)" % (name, title, len(found)))
            continue
        src = sources[name]
        if not src or src in out:
            err("rules.yml hold %r has a missing or duplicate source" % name)
            continue
        out[src] = str(title)
    return json.dumps(out, indent=2, ensure_ascii=False, sort_keys=True) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default="dist")
    args = ap.parse_args()

    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    out = ROOT / args.out
    if out.exists():
        shutil.rmtree(out)
    (out / "client").mkdir(parents=True)
    (out / "gate").mkdir(parents=True)

    client = {}
    pack = check_client_pack(cfg)
    if pack is not None:
        client[cfg["client_pack_to"]] = clean(pack, cfg)

    for spec in cfg["client_files"]:
        text = read(spec["from"])
        if spec.get("sections"):
            text = "# %s\n\n%s" % (spec["title"], select_sections(strip_comments(text),
                                                                spec["sections"]))
        client[spec["to"]] = clean(text, cfg)
        if spec.get("values_from"):
            check_values(spec, client[spec["to"]])

    names, competitors, retired = stakeholder_names(), competitor_names(cfg), retired_phrases()
    if not competitors:
        warn("no competitor names found in brand-context — the competitor leak check is off")
    leaks = 0
    for name, text in client.items():
        exempt = name in cfg["retired_check_exempt"]
        leaks += leak_check(name, text, cfg, names, competitors, retired, not exempt)
        (out / "client" / name).write_text(text, encoding="utf-8")

    # brand-gate only trusts rules.yml when every file it was generated from
    # is present and unchanged, so its sources always travel with it.
    gate_files = list(cfg["gate_files"])
    if "brand/rules.yml" in gate_files:
        gen = (yaml.safe_load(read("brand/rules.yml")) or {}).get("generated", {})
        gate_files += [r for r in gen.get("sources", []) if r not in gate_files]
    for rel in gate_files:
        if not (ROOT / rel).exists():
            err("gate file missing from the kit: %s" % rel)
            continue
        dest = out / "gate" / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, dest)

    holds_json = hold_map(cfg, client.get(cfg["client_pack_to"]), gate_files)
    if holds_json is not None:
        (out / "gate" / HOLD_MAP).write_text(holds_json, encoding="utf-8", newline="\n")

    meta = kit_meta()
    manifest = {
        "kit": cfg["kit"],
        "tenant": cfg["tenant"],
        "built_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "commit": meta["commit"],
        "brand_context_version": meta["context_version"],
        "client_pack_source_commit": stamped_commit(pack) if pack else None,
        "client_files": {n: sha256(t) for n, t in sorted(client.items())},
        "gate_files": {r: sha256(read(r)) for r in gate_files if (ROOT / r).exists()},
        "warnings": warnings,
        "errors": errors,
        "status": "fail" if errors else "pass",
    }
    if holds_json is not None:
        manifest["gate_files"][HOLD_MAP] = sha256(holds_json)
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                                       encoding="utf-8")

    report = [
        "# Client export (dry run): %s" % cfg["kit"],
        "",
        "**Status:** %s · commit `%s` · brand-context v%s" % (
            manifest["status"].upper(), (meta["commit"] or "?")[:7], meta["context_version"]),
        "",
        "Nothing was published. Review `client/` in the build output: it is exactly what "
        "approved client users would see.",
        "",
        "## Client bundle",
        "",
    ] + ["- `%s` (%d lines)" % (n, t.count("\n")) for n, t in sorted(client.items())] + [
        "",
        "Competitor names checked: %d. Client staff names checked: %d. Leaks: %d." % (
            len(competitors), len(names), leaks),
        "",
        "## Errors", "",
    ] + (["- " + e for e in errors] or ["None."]) + ["", "## Warnings", ""] + (
        ["- " + w for w in warnings] or ["None."])
    (out / "report.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    print("\n".join(report))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
