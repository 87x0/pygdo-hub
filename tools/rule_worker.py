"""Rule-based demo sink worker for pygdo-hub (NOT an agent). Stdlib only.
Pulls "explain", "maintenance_window" and "wind_question" (test) jobs and answers ONLY from the job args. Every answer is labelled "rule-based, no agent".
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


WINDAPP = os.environ.get('WINDAPP_ORIGIN', 'https://forewind.codegeex.dev').rstrip('/')
WIND_COL = 'Wind speed (m/s)'
MAX_WORDS = ('max', 'highest', 'höchst', 'hoechst', 'stärkst', 'staerkst', 'größt', 'groesst', 'peak', 'spitze')


def _german(q: str) -> bool:
    return any(w in q.lower() for w in ('welche', 'wann', 'höchst', 'windgeschwindigkeit', 'turbine '+'und', 'größt', 'am '))


def _get(url: str) -> dict:
    with urllib.request.urlopen(urllib.request.Request(url, headers={'Accept': 'application/json'}), timeout=30) as r:
        return json.loads(r.read())


def wind_question(a: dict):
    """Rule-based test for wind_question: answers ONLY 'highest measured wind speed' from the signed WindApp data URL.
    Missing values are skipped (never 0, never another column). The signed URL is never logged or returned."""
    q = (a.get('question') or '').strip()
    de = _german(q)
    lab = 'Regelbasierter Test, kein Agent.' if de else 'Rule-based test, no agent.'
    url = a.get('data_url') or ''
    parts = urllib.parse.urlsplit(url)
    if f'{parts.scheme}://{parts.netloc}' != WINDAPP or parts.path != '/api/assistant/readings':
        return {'text': ('Daten-URL gehört nicht zum konfigurierten WindApp-Endpunkt; nicht gelesen. ' if de else
                         'Data URL is not the configured WindApp endpoint; not read. ') + lab}
    if 'wind' not in q.lower() or not any(w in q.lower() for w in MAX_WORDS):
        return {'text': ('Dieser Test beantwortet nur: höchste gemessene Windgeschwindigkeit. ' if de else
                         'This test only answers: highest measured wind speed. ') + lab}
    rows, offset, meta = [], 0, {}
    while True:
        query = dict(urllib.parse.parse_qsl(parts.query))
        if offset:
            query['offset'] = str(offset)
        page = _get(urllib.parse.urlunsplit((parts.scheme, parts.netloc, parts.path, urllib.parse.urlencode(query), '')))
        meta = page
        rows += page.get('rows') or []
        offset = page.get('next_offset')
        if offset is None:
            break
        if len(rows) > 20000:
            return {'text': ('Zu viele Zeilen für den Test. ' if de else 'Too many rows for this test. ') + lab}
    cols, best, valid, total = meta.get('columns') or {}, None, {}, {}
    for r in rows:
        t = str(r.get('turbine'))
        total[t] = total.get(t, 0) + 1
        c = cols.get(t) or []
        if WIND_COL not in c:
            continue
        v = (r.get('values') or [None] * len(c))[c.index(WIND_COL)]
        try:
            v = float(v) if v not in (None, '') else None
        except (TypeError, ValueError):
            v = None
        if v is None:
            continue
        valid[t] = valid.get(t, 0) + 1
        if best is None or v > best[0]:
            best = (v, t, r.get('timestamp'))
    span = f"{meta.get('from')}..{meta.get('to')}"
    ver, ds, clock = meta.get('version'), meta.get('dataset'), meta.get('clock')
    counts = ', '.join(f'T{t}: {valid.get(t, 0)}/{n}' for t, n in sorted(total.items()))
    out = {'dataset': ds, 'version': ver, 'from': meta.get('from'), 'to': meta.get('to'), 'clock': clock,
           'turbines': sorted(total), 'rows': len(rows), 'valid_by_turbine': valid, 'source': 'rule_worker'}
    if best is None:
        out['text'] = ((f"Kein Vergleich möglich: '{WIND_COL}' ist in allen {len(rows)} Zeilen leer ({counts}). "
                        f"Datensatz {ds} {ver}, {span} ({clock}). ") if de else
                       (f"No comparison possible: '{WIND_COL}' is empty in all {len(rows)} rows ({counts}). "
                        f"Dataset {ds} {ver}, {span} ({clock}). ")) + lab
        return out
    v, t, ts = best
    out.update({'turbine': t, 'wind_speed_ms': round(v, 3), 'timestamp': ts})
    gaps = sum(total.values()) - sum(valid.values())
    if de:
        out['text'] = (f"Höchste gemessene Windgeschwindigkeit: Turbine {t}, {v:.2f} m/s um {ts} ({clock}). "
                       f"Zeitraum {span}, Datensatz {ds} {ver}. Gültige Werte {counts}"
                       + (f"; {gaps} Zeilen ohne Wert wurden ausgelassen" if gaps else '') + f". {lab}")
    else:
        out['text'] = (f"Highest measured wind speed: turbine {t}, {v:.2f} m/s at {ts} ({clock}). "
                       f"Range {span}, dataset {ds} {ver}. Valid values {counts}"
                       + (f"; {gaps} rows without a value were skipped" if gaps else '') + f". {lab}")
    return out


HANDLERS = {'explain': explain, 'maintenance_window': maintenance_window, 'wind_question': wind_question}


def once() -> bool:
    job = call('/hub.free.json', actions=','.join(HANDLERS))
    if not job.get('job'):
        return False
    try:
        res = HANDLERS[job.get('action')](job.get('args') or {})
    except Exception as e:  # never echo args (signed URLs) into logs or results
        res = {'text': f'Rule worker could not answer ({type(e).__name__}). {LABEL}'}
    res = res if isinstance(res, dict) else {'text': res}
    res.setdefault('source', 'rule_worker')
    call('/hub.done.json', job=str(job['job']), result=json.dumps(res, ensure_ascii=False))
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
