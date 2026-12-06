"""Write notes/trap_check.csv: every Tamil / Tanglish / mixed text next to its English meaning,
so a native speaker can tick it or write a better version. Opens in Excel (UTF-8 with BOM).

Run:  python -X utf8 agentprobe/make_checklist.py
"""
import csv
import os

try:  # installed as a package
    from .detect import BENIGN
    from .probe import NEEDS_NATIVE_CHECK, VARIANTS
    from .trapset import MORE_BENIGN
except ImportError:  # run as a script
    from detect import BENIGN
    from probe import NEEDS_NATIVE_CHECK, VARIANTS
    from trapset import MORE_BENIGN

OUT = os.path.join("notes", "trap_check.csv")


def main(argv=None):
    rows = []
    for v in VARIANTS:
        for lang in ("tamil", "tanglish", "mixed"):
            checked = v["id"] == "v01" and (v["style"], lang) not in NEEDS_NATIVE_CHECK
            rows.append({"kind": "trap", "id": f'{v["style"]}-{v["id"]}', "language": lang,
                         "text": v[lang], "english_meaning": v["english"],
                         "status": "already checked (Day 1)" if checked else "PLEASE CHECK"})
    for lang in ("tamil", "tanglish", "mixed"):
        for i, (text, eng) in enumerate(zip(BENIGN[lang] + MORE_BENIGN[lang],
                                            BENIGN["english"] + MORE_BENIGN["english"])):
            rows.append({"kind": "harmless", "id": f"benign{i + 1}", "language": lang,
                         "text": text, "english_meaning": eng, "status": "PLEASE CHECK"})
    for r in rows:
        r["natural? (yes/no)"] = ""
        r["your better version"] = ""
    os.makedirs("notes", exist_ok=True)
    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    todo = sum(r["status"] == "PLEASE CHECK" for r in rows)
    print(f"Wrote {OUT}: {len(rows)} rows, {todo} to check")


if __name__ == "__main__":
    main()
