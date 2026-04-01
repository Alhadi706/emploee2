"""Phase 11A.5 — Live validation: prediction survives all layers."""
import json, urllib.request, urllib.error

URL = 'http://localhost:7860/api/v1/ask'
TENANT = 'DEMO_TENANT'

results = []

def call(label, payload, with_tenant=True):
    headers = {'Content-Type': 'application/json'}
    if with_tenant:
        headers['X-Tenant-ID'] = TENANT
    req = urllib.request.Request(
        URL,
        data=json.dumps(payload).encode('utf-8'),
        headers=headers,
        method='POST',
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            d = json.load(r)
        return d
    except urllib.error.HTTPError as e:
        body = e.read().decode('utf-8', 'ignore')
        print(f"[{label}] HTTP {e.code}: {body[:200]}")
        return None
    except Exception as ex:
        print(f"[{label}] EXC: {ex}")
        return None


def check(name, cond, detail=''):
    marker = 'OK' if cond else 'FAIL'
    results.append((name, cond))
    print(f"[{marker}] {name}  {detail}", flush=True)


print("=" * 60)
print("  Phase 11A.5 — Prediction Transmission Validation")
print("=" * 60)

# ─── Case 1: no-history case — first question for project 999 (unlikely to have traces)
print("\n--- Case 1: No-history (novel project) ---")
d1 = call('C1-no-history', {'question': 'كم عدد الاصول؟', 'project_id': '999', 'module': 'gis'})
if d1:
    check('C1: prediction key exists',      'prediction' in d1,           str(list(d1.keys())))
    check('C1: decision key exists',        'decision' in d1,             str(list(d1.keys())))
    check('C1: response key exists',        'response' in d1,             d1.get('response','')[:60])
    p1 = d1.get('prediction') or {}
    check('C1: prediction not None or is dict',  d1.get('prediction') is None or isinstance(d1.get('prediction'), dict), str(type(d1.get('prediction'))))
    if isinstance(p1, dict):
        check('C1: prediction.engine=trend_engine_v1', p1.get('engine') == 'trend_engine_v1', p1.get('engine',''))
        print(f"       trend={p1.get('trend')} confidence={p1.get('confidence')} insight={p1.get('insight','')[:60]}")

# ─── Case 2a: Stable trace — call same question twice to build history
print("\n--- Case 2: Build trace history (call twice, same project) ---")
payload_q = {'question': 'كم عدد المشاريع؟', 'project_id': '18', 'module': 'gis'}
d2a = call('C2a-first', payload_q)
d2b = call('C2b-second', payload_q)
if d2b:
    check('C2: prediction key exists in 2nd call', 'prediction' in d2b, str(list(d2b.keys())))
    p2 = d2b.get('prediction') or {}
    if isinstance(p2, dict):
        check('C2: prediction.engine present',  p2.get('engine') is not None, p2.get('engine', 'None'))
        check('C2: prediction.grounded=True',   p2.get('grounded') is True,   str(p2.get('grounded')))
        check('C2: prediction.trend present',   p2.get('trend') is not None,  p2.get('trend', 'None'))
        print(f"       trend={p2.get('trend')} confidence={p2.get('confidence')} insight={p2.get('insight','')[:60]}")

# ─── Case 3: Third call — same question (more trace history)
print("\n--- Case 3: Third call — more historical traces available ---")
d3 = call('C3-third', payload_q)
if d3:
    p3 = d3.get('prediction') or {}
    check('C3: prediction key exists',  'prediction' in d3,              str(list(d3.keys())))
    if isinstance(p3, dict):
        check('C3: engine=trend_engine_v1', p3.get('engine') == 'trend_engine_v1', p3.get('engine',''))
        print(f"       trend={p3.get('trend')} confidence={p3.get('confidence')}")

# ─── Case 4: Check decision is separate from prediction
print("\n--- Case 4: decision !== prediction (kept separate) ---")
d4 = call('C4-decision-separate', {'question': 'اعطني بيانات الاصول', 'project_id': '18', 'module': 'gis'})
if d4:
    dec = d4.get('decision') or {}
    pred = d4.get('prediction') or {}
    check('C4: decision key exists',        'decision' in d4,                            str(list(d4.keys())))
    check('C4: prediction key exists',      'prediction' in d4,                          str(list(d4.keys())))
    check('C4: decision.engine present',    isinstance(dec, dict) and 'engine' in dec,   str(dec.get('engine', 'None')))
    check('C4: decision.risk_level present',isinstance(dec, dict) and 'risk_level' in dec, str(dec.get('risk_level', 'None')))
    if isinstance(pred, dict) and isinstance(dec, dict):
        check('C4: prediction.engine != decision.engine',
              pred.get('engine') != dec.get('engine'),
              f"pred={pred.get('engine')} dec={dec.get('engine')}")

# ─── Case 5: Verify response shape — all fields present
print("\n--- Case 5: Full response shape survey ---")
d5 = d4 or d2b or d1
if d5:
    for key in ('response', 'model_used', 'latency_ms', 'metadata', 'decision', 'prediction'):
        check(f'C5: key={key} present', key in d5, str(d5.get(key,'MISSING'))[:60])

# ─── Summary ─────────────────────────────────────────────────
print()
passed = sum(1 for _, ok in results if ok)
total = len(results)
print("=" * 60)
print(f"  Phase 11A.5 Live Tests: {passed}/{total} passed")
print("=" * 60)

import sys
sys.exit(0 if passed == total else 1)
