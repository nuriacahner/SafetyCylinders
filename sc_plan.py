"""SafetyCylinders - the plan, pure Python (no adsk), so it can be tested offline.

lines: [{'id', 'role' ('screw' / 'kwire'), 'p0', 'p1'}], points in cm (Fusion's units).
"""

import math

CM = 10.0


def diameters(screw_d_mm, screw_f, kwire_d_mm, kwire_f):
    """Safety diameters in mm: original diameter x factor (None when not entered)."""
    s = screw_d_mm * screw_f if screw_d_mm > 0 and screw_f > 0 else None
    k = kwire_d_mm * kwire_f if kwire_d_mm > 0 and kwire_f > 0 else None
    return s, k


def plan(lines, screw_d_mm, screw_f, kwire_d_mm, kwire_f, suffix, existing_names):
    """(rows, problems). One row per line: name, role, diameter, ends, length."""
    s, k = diameters(screw_d_mm, screw_f, kwire_d_mm, kwire_f)
    roles = set(l['role'] for l in lines)
    problems = []
    if not lines:
        problems.append('No tagged trajectory lines found.')
    if 'screw' in roles and s is None:
        problems.append('Enter the screw diameter (and a factor above 0).')
    if 'kwire' in roles and k is None:
        problems.append('Enter the k-wire diameter (and a factor above 0).')
    ids = [l['id'] for l in lines]
    dup = sorted(set(i for i in ids if ids.count(i) > 1))
    if dup:
        problems.append('These IDs are on more than one line: %s. Pick the lines of one '
                        'sketch only.' % ', '.join(dup))
    rows = []
    for l in sorted(lines, key=sort_key):
        d = s if l['role'] == 'screw' else k
        name = '%s%s' % (l['id'], suffix)
        length = math.dist(l['p0'], l['p1']) * CM
        rows.append({'id': l['id'], 'role': l['role'], 'name': name, 'diam_mm': d,
                     'p0': l['p0'], 'p1': l['p1'], 'len_mm': length})
        if length < 0.1:
            problems.append('%s is shorter than 0.1 mm.' % l['id'])
    taken = sorted(r['name'] for r in rows if r['name'] in existing_names)
    if taken:
        problems.append('Bodies with these names already exist: %s. Delete or rename them '
                        'first, so there is one set of safety cylinders.' % ', '.join(taken))
    return rows, problems


def sort_key(l):
    """K-wires after screws, by number: S1, S2, ..., S10, K1, K2."""
    i = l['id'] or ''
    n = ''.join(ch for ch in i[1:] if ch.isdigit())
    return (0 if i[:1].upper() == 'S' else 1, int(n) if n else 0, i)
