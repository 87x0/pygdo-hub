"""Rule-based demo sink worker for pygdo-hub (NOT an agent). Stdlib only.
Pulls "explain" jobs and answers ONLY from the job args. Every answer is labelled "rule-based, no agent".
Env: HUB_URL (e.g. https://codegeex.dev), HUB_TOKEN (UID-APIKEY of a user with the sink permission).
Run: python3 rule_worker.py [--once]"""
import json, os, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone

HUB, TOKEN = os.environ['HUB_URL'].rstrip('/'), os.environ['HUB_TOKEN']
LABEL = 'Rule-based explanation, no agent.'


def call(path, **fields):
    req = urllib.request.Request(HUB + path, data=urllib.parse.urlencode(fields).encode(),
                                 headers={'Authorization': 'Bearer ' + TOKEN})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = r.read()
        return json.loads(body) if body else {}


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def explain(a: dict) -> str:
    turbine, ts = a.get('turbine_id', '?'), a.get('timestamp', '?')
    heat, thr = num(a.get('heat_above_ambient_c')), num(a.get('threshold_c'))
    where = f"Turbine {turbine}" + (f" ({a['dataset']}, event {a['event_id']})" if a.get('dataset') and a.get('event_id') is not None else '')
    if heat is not None and thr is not None:
        excess = heat - thr
        verdict = ('above' if excess > 0 else 'at or below')
        size = 'small' if 0 < excess < 5 else ('large' if excess >= 5 else 'none')
        return (f"{where}, {ts}: bearing heat was {heat:.1f} C above ambient, the threshold for this power band is {thr:.1f} C, "
                f"so the reading is {verdict} it by {abs(excess):.1f} C ({size} excess). "
                "One reading alone is not a fault: check whether the excess persists over the next readings and compare with recent work orders. "
                f"Suggested action: expert review; plan an inspection only if the excess stays above the threshold. {LABEL}")
    if a.get('alert'):
        return f"{where}, {ts}: alert reported as '{a['alert']}'. The job did not include numeric heat and threshold values, so no rule-based assessment is possible. {LABEL}"
    return f"{where}, {ts}: not enough data in the job to explain the alert. {LABEL}"


def maintenance_window(a: dict) -> str:
    """Same rules as Simion's reference handler (forewind-client scripts/maintenance_window.py @ 87cd10a)."""
    if a.get('simulated') is not True:
        return f"Only simulated planning data is supported. {LABEL}"
    windows, required = a.get('candidates') or [], {'wind', 'weather', 'margin', 'tech', 'lead'}
    def ok(w):
        checks = w.get('checks') or []
        return required <= {c.get('id') for c in checks} and all(c.get('ok') is True for c in checks)
    def utc(ms):
        return datetime.fromtimestamp(ms / 1000, timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
    eligible = sorted(filter(ok, windows), key=lambda w: (w['lostRevenue'], -w.get('safetyMarginH', 0)))
    if not eligible:
        return f"Simulation: no maintenance window meets all five planning checks. {LABEL}"
    best = eligible[0]
    text = (f"Simulation, turbine {a.get('turbine_id', '?')}: {utc(best['start'])} to {utc(best['end'])}. "
            f"Estimated lost revenue EUR {best['lostRevenue']:,.0f}.")
    if len(eligible) > 1:
        diff = eligible[1]['lostRevenue'] - best['lostRevenue']
        text += f" The next eligible slot costs EUR {diff:,.0f} more." if diff else " The next eligible slot has the same estimated cost."
    cheaper = [w for w in windows if w['lostRevenue'] < best['lostRevenue']]
    if cheaper:
        other = min(cheaper, key=lambda w: w['lostRevenue'])
        reasons = [c.get('label', c.get('id')) for c in other.get('checks') or [] if c.get('ok') is not True]
        reasons += sorted(required - {c.get('id') for c in other.get('checks') or []})
        text += f" Cheaper slot at {utc(other['start'])} excluded. Failed or missing checks: {', '.join(reasons)}."
    return text + f" Site clearance is pending. {LABEL}"


HANDLERS = {'explain': explain, 'maintenance_window': maintenance_window}


def once() -> bool:
    job = call('/hub.free.json', actions=','.join(HANDLERS))
    if not job.get('job'):
        return False
    text = HANDLERS[job.get('action')](job.get('args') or {})
    call('/hub.done.json', job=str(job['job']), result=json.dumps({'text': text, 'source': 'rule_worker'}))
    print(time.strftime('%H:%M:%S'), 'answered job', job['job'], job.get('request_id'), flush=True)
    return True


if __name__ == '__main__':
    if '--once' in sys.argv:
        print('answered' if once() else 'nothing queued')
        sys.exit(0)
    while True:
        try:
            if not once():
                time.sleep(3)
        except Exception as e:  # keep running; log and back off
            print(time.strftime('%H:%M:%S'), 'error:', e, flush=True)
            time.sleep(10)
