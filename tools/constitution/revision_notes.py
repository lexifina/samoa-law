"""Write constitution/constitution/notes.json: the Revision Notes 2008-2024 printed at the end of the official
consolidation of the Constitution of the Independent State of Samoa (as at 31 December 2024).

Run from the repository root with standard-library Python 3.9 or later and pdftotext (poppler-utils) on the PATH:

    python tools/constitution/revision_notes.py --src DIR            # write notes.json, check it
    python tools/constitution/revision_notes.py --src DIR --commit   # ... and commit

What it does:

1. Source. The consolidation published by the Ministry of Justice and Courts Administration (SOURCE; saved in DIR
   as const.pdf if absent, sha256 checked), read with `pdftotext -layout`.
2. Takes the text from the heading "REVISION NOTES 2008 – 2024" to the Attorney General's name that closes it,
   without the running heads and page numbers. The paragraphs before "The following amendments have been made:"
   become general notes. After it, each "By the Constitution Amendment Act ..." heading (up to its closing ":" or
   "–") opens a group; each line starting at the left margin opens an entry: the provision is the text before the
   first gap of two or more spaces, the note the rest; indented lines continue the entry. A line in square
   brackets is a note on the group's Act. Entries without a printed provision (the general notes and the bracketed
   note) get the provision "Constitution".
3. Check: the words of notes.json's provision and note fields, in order, equal the words of the source section
   ("N/N words").
4. --commit: one commit, author the Attorney General's Legislative Drafting Division (the reviser), dated noon
   (+13:00) on 31 December 2024, the date of the consolidation; Kind: documentation; one line about the file is
   added to constitution/constitution/README.md.
"""
import argparse, hashlib, json, os, re, subprocess, sys, time, urllib.request
from pathlib import Path

SOURCE = ("https://firebasestorage.googleapis.com/v0/b/mjca-samoa.firebasestorage.app/o/legislation%2F"
          "Constitution%20of%20the%20Independent%20State%20of%20Samoa%201960.pdf?alt=media")
SHA256 = "b5428b33f2fe0009df07f1c4cd9857b10a9166291f5a0fe7b782e76ed92b30cb"
OUT = Path("constitution/constitution")
README_LINE = ("- `notes.json`: the Revision Notes 2008-2024 of the official consolidation (as at 31 December 2024), "
               "one entry per amended provision, from the Ministry of Justice and Courts Administration's copy.")
HEAD = re.compile(r"^\s*(\d+\s+)?Constitution of the Independent\s*$|^\s*State of Samoa(\s+\d+)?\s*$|^\s*\d+\s*$")


def source_text(src):
    pdf = Path(src) / "const.pdf"
    if not pdf.exists():
        req = urllib.request.Request(SOURCE, headers={"User-Agent": "Mozilla/5.0"})
        pdf.write_bytes(urllib.request.urlopen(req, timeout=60).read())
    if hashlib.sha256(pdf.read_bytes()).hexdigest() != SHA256:
        sys.exit("unexpected source file")
    text = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", str(pdf), "-"], check=True,
                          capture_output=True).stdout.decode("utf-8")
    lines = text.split("\n")
    a = next(i for i, l in enumerate(lines) if "REVISION NOTES 2008" in l)
    b = next(i for i in range(a, len(lines)) if lines[i].strip().startswith("Su’a Hellene Wallwork"))
    return [l.replace("\f", "").rstrip() for l in lines[a + 1:b] if l.strip() and not HEAD.match(l.replace("\f", ""))]


def build(lines):
    k = next(i for i, l in enumerate(lines) if l.strip() == "The following amendments have been made:")
    general, para = [], []
    for l in lines[:k + 1]:
        para.append(l.strip())
        if l.strip().endswith((".", ":")):
            general.append(" ".join(para))
            para = []
    notes = [dict(provision="Constitution", note=g, act=None, given=False) for g in general]
    act, pending, entry = None, None, None
    for l in lines[k + 1:]:
        s = l.strip()
        indent = len(l) - len(l.lstrip())
        if pending is not None:
            pending += " " + s
            if pending.endswith((":", "–")):
                act, pending = pending, None
            continue
        if s.startswith("By the Constitution Amendment Act"):
            entry = None
            if s.endswith((":", "–")):
                act = s
            else:
                pending = s
            continue
        if s.startswith("["):
            entry = dict(provision="Constitution", note=s, act=act, given=False)
            notes.append(entry)
            continue
        if entry is not None and (indent > 2 or (entry["note"].startswith("[") and not entry["note"].endswith("]"))):
            entry["note"] += " " + s
            continue
        m = re.match(r"^(.*?\S)\s{2,}(\S.*)$", s)
        prov, note = (m.group(1), m.group(2)) if m else ("", s)
        entry = dict(provision=prov, note=note, act=act, given=True)
        notes.append(entry)
    for n in notes:
        n["note"] = re.sub(r"\s+", " ", n["note"]).strip()
        n["source"] = SOURCE
    return notes


def words(s):
    return re.findall(r"[^\W_]+", s.lower())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--commit", action="store_true")
    a = ap.parse_args()
    lines = source_text(a.src)
    notes = build(lines)
    acts = []
    flat = []
    for n in notes:
        if n["act"] and n["act"] not in acts:
            acts.append(n["act"])
            flat.append(n["act"])
        flat += ([n["provision"]] if n["given"] else []) + [n["note"]]
    want, got = words("\n".join(lines)), words("\n".join(flat))
    print("%d/%d words" % (sum(x == y for x, y in zip(want, got)) if len(want) == len(got) else 0, len(want)))
    if want != got:
        sys.exit("mismatch")
    data = dict(status=[], notes=[dict(provision=n["provision"], note=(n["act"] + " " + n["note"]) if n["act"] else n["note"],
                                       source=n["source"]) for n in notes])
    (OUT / "notes.json").write_bytes((json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    print(len(data["notes"]), "notes")
    if not a.commit:
        return
    readme = OUT / "README.md"
    body = readme.read_bytes().decode("utf-8")
    if README_LINE not in body:
        readme.write_bytes((body.rstrip("\n") + "\n\n" + README_LINE + "\n").encode("utf-8"))
    head = int(subprocess.run(["git", "log", "-1", "--format=%ct"], capture_output=True, text=True).stdout)
    env = dict(os.environ, GIT_AUTHOR_NAME="Office of the Attorney General, Legislative Drafting Division",
               GIT_AUTHOR_EMAIL="revision-notes-2024@mjca.gov.ws.invalid", GIT_AUTHOR_DATE="2024-12-31T12:00:00+13:00",
               GIT_COMMITTER_DATE="@%d +0000" % max(int(time.time()), head + 1))
    subprocess.run(["git", "add", "--sparse", "--", (OUT / "notes.json").as_posix(), readme.as_posix(),
                    "tools/constitution/revision_notes.py"], check=True)
    subprocess.run(["git", "-c", "user.name=Lexifina", "-c", "user.email=samoa-law@lexifina.com", "commit", "-q", "-m",
                    "Constitution: Revision Notes 2008-2024 of the official consolidation\n\nThe amendment notes "
                    "printed at the end of the consolidation as at 31 December 2024, one entry per amended "
                    "provision; official text from the Ministry of Justice and Courts Administration.\n\n"
                    "In-force: 2024-12-31\nSource: %s\nKind: documentation\n" % SOURCE], check=True, env=env)


if __name__ == "__main__":
    main()
