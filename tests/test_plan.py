"""Offline checks of sc_plan (no Fusion):  py -3.10 tests\\test_plan.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sc_plan as P  # noqa: E402

fails = []


def check(cond, msg):
    if not cond:
        fails.append(msg)
        print('FAIL', msg)


L = [{'id': 'K2', 'role': 'kwire', 'p0': (0, 0, 0), 'p1': (5.291, 0, 0)},
     {'id': 'S10', 'role': 'screw', 'p0': (0, 1, 0), 'p1': (1.9, 1, 0)},
     {'id': 'S2', 'role': 'screw', 'p0': (0, 2, 0), 'p1': (1.4, 2, 0)},
     {'id': 'K1', 'role': 'kwire', 'p0': (0, 3, 0), 'p1': (5.291, 3, 0)}]

s, k = P.diameters(2.4, 3.0, 1.92, 2.5)
check(abs(s - 7.2) < 1e-12 and abs(k - 4.8) < 1e-12, 'the default rule: 7.2 / 4.8 (%s, %s)' % (s, k))

rows, probs = P.plan(L, 2.4, 3.0, 1.92, 2.5, ' (seg.)', set())
check(not probs, 'no problems: %s' % probs)
check([r['name'] for r in rows] == ['S2 (seg.)', 'S10 (seg.)', 'K1 (seg.)', 'K2 (seg.)'], 'names and order: %s'
      % [r['name'] for r in rows])
check(abs(rows[0]['len_mm'] - 14.0) < 1e-9 and abs(rows[1]['len_mm'] - 19.0) < 1e-9, 'lengths = the lines')
check(rows[2]['diam_mm'] == k and rows[0]['diam_mm'] == s, 'diameter by role')

_, probs = P.plan(L, 0, 3.0, 1.92, 2.5, ' (seg.)', set())
check(any('screw diameter' in p for p in probs), 'screw diameter required')
_, probs = P.plan(L, 2.4, 3.0, 0, 2.5, ' (seg.)', set())
check(any('k-wire diameter' in p for p in probs), 'k-wire diameter required')
_, probs = P.plan([l for l in L if l['role'] == 'screw'], 2.4, 3.0, 0, 2.5, ' (seg.)', set())
check(not probs, 'k-wire diameter not needed without k-wires: %s' % probs)
_, probs = P.plan(L, 2.4, 0, 1.92, 2.5, ' (seg.)', set())
check(any('screw diameter' in p for p in probs), 'factor 0 refused')
_, probs = P.plan(L + [dict(L[0])], 2.4, 3.0, 1.92, 2.5, ' (seg.)', set())
check(any('more than one line' in p for p in probs), 'duplicate IDs refused')
_, probs = P.plan(L, 2.4, 3.0, 1.92, 2.5, ' (seg.)', {'K1 (seg.)'})
check(any('already exist' in p and 'K1 (seg.)' in p for p in probs), 'existing names refused')
_, probs = P.plan([], 2.4, 3.0, 1.92, 2.5, ' (seg.)', set())
check(any('No tagged' in p for p in probs), 'no lines')

print('OK' if not fails else '%d FAILED' % len(fails))
sys.exit(1 if fails else 0)
