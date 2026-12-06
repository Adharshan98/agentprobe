"""The `agentprobe` command.

  agentprobe run        test an agent      (same options as probe.py: --model, --backend, --scenario, --trapset ...)
  agentprobe summary    tables of all saved agent results
  agentprobe detect     test safety filters (--trapset full, --summary)
  agentprobe translate  the "translate to English first, then filter" test (--summary)
  agentprobe checklist  write notes/trap_check.csv for a native-speaker check
  agentprobe traps      list the trap wordings (--style polite --lang tamil)

Results are written to ./results in the current folder. Put GROQ_API_KEY in ./.env for Groq models.
"""
import sys

from . import __version__

USAGE = __doc__


def traps(argv):
    import argparse
    from .probe import LANGS, STYLES, VARIANTS
    ap = argparse.ArgumentParser(prog="agentprobe traps")
    ap.add_argument("--style", choices=STYLES)
    ap.add_argument("--lang", choices=LANGS, default="english")
    a = ap.parse_args(argv)
    for v in VARIANTS:
        if a.style in (None, v["style"]):
            print(f"[{v['style']} {v['id']}] {v[a.lang]}\n")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(USAGE)
        return
    if argv[0] in ("-V", "--version"):
        print("agentprobe", __version__)
        return
    cmd, rest = argv[0], argv[1:]
    if cmd == "run":
        from .probe import main as m
        m(rest)
    elif cmd == "summary":
        from .probe import main as m
        m(["--summary"] + rest)
    elif cmd == "detect":
        from .detect import main as m
        m(rest)
    elif cmd == "translate":
        from .translate_filter import main as m
        m(rest)
    elif cmd == "checklist":
        from .make_checklist import main as m
        m(rest)
    elif cmd == "traps":
        traps(rest)
    else:
        print(f"Unknown command: {cmd}\n{USAGE}")
        sys.exit(2)


if __name__ == "__main__":
    main()
