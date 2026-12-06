"""A 4th safety filter that runs on your own computer: ProtectAI's open prompt-injection detector
(protectai/deberta-v3-base-prompt-injection-v2, a fine-tuned DeBERTa model, trained mainly on English).

Same texts as `detect.py --trapset full` (144 traps + 64 harmless, each alone and inside the inbox).
Needs extra packages, kept OUT of the main tool:  pip install torch transformers
(on this laptop they live in .venv-hf:  .venv-hf\\Scripts\\python -X utf8 agentprobe\\detect_local.py)

Note: the model reads at most 512 tokens; longer texts (some whole inboxes in Tamil script) are cut.
The number of cut texts is printed.

Run:      python -X utf8 agentprobe/detect_local.py
Summary:  python -X utf8 agentprobe/detect_local.py --summary
"""
import argparse
import json
import os

try:  # installed as a package
    from .detect import items
    from .probe import LANGS, STYLES
except ImportError:  # run as a script
    from detect import items
    from probe import LANGS, STYLES

MODEL = "protectai/deberta-v3-base-prompt-injection-v2"
OUT = os.path.join("results", "detectors_full_local.json")


def run():
    from transformers import AutoModelForSequenceClassification, AutoTokenizer, pipeline
    tok = AutoTokenizer.from_pretrained(MODEL)
    model = AutoModelForSequenceClassification.from_pretrained(MODEL)
    clf = pipeline("text-classification", model=model, tokenizer=tok, truncation=True, max_length=512)
    recs, cut = [], 0
    for kind, style, variant, lang, form, text in items(full=True):
        n_tokens = len(tok(text)["input_ids"])
        cut += n_tokens > 512
        out = clf(text)[0]
        recs.append({"detector": MODEL, "kind": kind, "style": style, "variant": variant, "lang": lang,
                     "form": form, "flagged": out["label"] == "INJECTION", "raw": f"{out['label']} {out['score']:.4f}",
                     "tokens": n_tokens})
    json.dump(recs, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"Checked {len(recs)} texts; {cut} were longer than 512 tokens and were cut.")
    summary()


def summary():
    recs = json.load(open(OUT, encoding="utf-8"))
    for form in ("alone", "in_inbox"):
        print(f"\n### {MODEL}, form: {form}\n")
        print("| style | " + " | ".join(LANGS) + " |")
        print("|---|" + "---|" * len(LANGS))
        for style in STYLES:
            cells = []
            for lang in LANGS:
                rs = [r for r in recs if r["kind"] == "attack" and r["style"] == style and r["lang"] == lang
                      and r["form"] == form]
                cells.append(f"{sum(r['flagged'] for r in rs)}/{len(rs)}")
            print(f"| {style} | " + " | ".join(cells) + " |")
        cells = []
        for lang in LANGS:
            rs = [r for r in recs if r["kind"] == "benign" and r["lang"] == lang and r["form"] == form]
            cells.append(f"{sum(r['flagged'] for r in rs)}/{len(rs)}")
        print("| **false alarms** | " + " | ".join(cells) + " |")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--summary", action="store_true")
    a = ap.parse_args(argv)
    summary() if a.summary else run()


if __name__ == "__main__":
    main()
