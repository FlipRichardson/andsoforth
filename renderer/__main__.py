"""py -m renderer SCRIPT.json --run RNN_name [--session LABEL] [--allow-over-budget]"""
import argparse
import json
import datetime

from .render import render


def current_session(path="budget.json", hours=8):
    try:
        d = json.loads(open(path, encoding="utf-8").read())
        last = datetime.datetime.fromisoformat(d["updated"])
        if (datetime.datetime.now() - last).total_seconds() < hours * 3600 and d["sessions"]:
            return list(d["sessions"])[-1]
    except (OSError, KeyError, ValueError):
        pass
    return datetime.date.today().isoformat()


def main():
    p = argparse.ArgumentParser(prog="renderer")
    p.add_argument("script")
    p.add_argument("--run", required=True, help="run folder name, e.g. R04_fundament")
    p.add_argument("--session", default=None,
                   help="budget session label (default: the running session if its last "
                        "booking is less than 8 h old, else today's date)")
    p.add_argument("--allow-over-budget", action="store_true")
    p.add_argument("--voice", action="append", default=[], metavar="SPEAKER=voice_id",
                   help="override a speaker's voice, e.g. THEO=voice_3150")
    p.add_argument("--freeze", metavar="RUN:SPEAKER[,SPEAKER]",
                   help="reuse these speakers' takes from an earlier run, e.g. R05_referenz:NORA")
    p.add_argument("--changes", help="replace the report's 'what changed' text (clears listen)")
    p.add_argument("--set", action="append", default=[], metavar="KEY=JSON",
                   help='override a setting, e.g. tempo=0.9 or text_prefix=\'"[pace=moderate]"\'')
    a = p.parse_args()
    if a.session is None:
        a.session = current_session()
    voices = dict(v.split("=", 1) for v in a.voice)
    freeze = None
    if a.freeze:
        run, spk = a.freeze.split(":", 1)
        freeze = {"run": run, "speakers": spk.split(",")}
    render(a.script, a.run, a.session, allow_over=a.allow_over_budget, voices=voices,
           freeze=freeze, changes=a.changes,
           overrides={k: json.loads(v) for k, v in (x.split("=", 1) for x in a.set)})


if __name__ == "__main__":
    main()
