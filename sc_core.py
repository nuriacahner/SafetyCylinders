"""SafetyCylinders - the working code. RE-IMPORTED on every command (hot reload).

Safety Cylinders: one solid safety cylinder per tagged trajectory line.
- on the line's axis, from end to end (head -> tip), exactly the line's length;
- diameter = the original screw / k-wire diameter (typed in every time, never
  remembered) x an editable factor (3.0 screws, 2.5 k-wires: 2.4 -> 7.2, 1.92 -> 4.8 mm);
- built like Cylinder from Axis builds one: TemporaryBRepManager.createCylinderOrCone,
  added through its own Base Feature (parametric) or directly (direct design);
- named after the tag: '<traj_id><suffix>', suffix ' (seg.)' by default;
- NOT grouped in the timeline (group them by hand if wanted).

The lines are the ones tagged in the Osteotomy Planner's format (attribute group
'OsteotomyPlanner', traj_id / role), as Trajectories From Cylinders or the planner's
Screws tab tag them. The planner and Cylinder from Axis are not imported or changed.
Each body gets an attribute (group 'SafetyCylinders', 'spec') with what it was made from.
"""

import json
import os
import sys
import time

import adsk.core
import adsk.fusion

ADDIN_DIR = os.path.dirname(os.path.realpath(__file__))
if ADDIN_DIR not in sys.path:
    sys.path.insert(0, ADDIN_DIR)
import importlib  # noqa: E402
import sc_plan  # noqa: E402
importlib.reload(sc_plan)
P = sc_plan

VERSION = '0.2.0'
LOG_PATH = os.path.join(ADDIN_DIR, 'SafetyCylinders.log')
TAG_GROUP = 'OsteotomyPlanner'
OWN_GROUP = 'SafetyCylinders'
DEFAULT_SUFFIX = ' (seg.)'
DEFAULT_APPEARANCE = 'Tornillos'   # looked up in the design, then My Appearances (API: "Private Visual Library")
SCREW_FACTOR = 3.0
KWIRE_FACTOR = 2.5
CM = 10.0
MM = 0.1


def log(msg):
    try:
        with open(LOG_PATH, 'a', encoding='utf-8') as fh:
            fh.write('%s  %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), msg))
    except Exception:
        pass


class _State:
    quiet = False      # tests: no message boxes (they block the bridge)
    last = None


def state():
    m = sys.modules.get('sc_state')
    if m is None:
        import types
        m = types.ModuleType('sc_state')
        m.st = _State()
        sys.modules['sc_state'] = m
    return m.st


# --------------------------------------------------------------------------- #
# lines
# --------------------------------------------------------------------------- #

def _line_dict(ln):
    tid = ln.attributes.itemByName(TAG_GROUP, 'traj_id')
    role = ln.attributes.itemByName(TAG_GROUP, 'role')
    if not tid:
        return None
    g = ln.worldGeometry
    return {'id': tid.value, 'role': role.value if role else 'screw',
            'p0': (g.startPoint.x, g.startPoint.y, g.startPoint.z),
            'p1': (g.endPoint.x, g.endPoint.y, g.endPoint.z),
            'sketch': ln.parentSketch.name}


def tagged_lines(des):
    """Every tagged trajectory line that still exists (tags of deleted lines have no
    parent and are skipped)."""
    out = []
    for a in des.findAttributes(TAG_GROUP, 'traj_id'):
        ln = adsk.fusion.SketchLine.cast(a.parent)
        if ln is None or not ln.isValid:
            continue
        d = _line_dict(ln)
        if d:
            out.append(d)
    return out


def body_names(des):
    return set(b.name for c in des.allComponents for b in c.bRepBodies)


# --------------------------------------------------------------------------- #
# build
# --------------------------------------------------------------------------- #

def build_one(comp, row):
    """A solid cylinder between the line's ends, as Cylinder from Axis builds one."""
    r = row['diam_mm'] * MM / 2.0
    p0 = adsk.core.Point3D.create(*row['p0'])
    p1 = adsk.core.Point3D.create(*row['p1'])
    tmp = adsk.fusion.TemporaryBRepManager.get().createCylinderOrCone(p0, r, p1, r)
    if tmp is None:
        raise RuntimeError('Fusion would not build the cylinder for %s.' % row['id'])
    if comp.parentDesign.designType == adsk.fusion.DesignTypes.ParametricDesignType:
        base = comp.features.baseFeatures.add()
        base.startEdit()
        try:
            comp.bRepBodies.add(tmp, base)
        finally:
            base.finishEdit()
        body = base.bodies.item(0)          # names set inside the edit are lost
        base.name = row['name']
    else:
        body = comp.bRepBodies.add(tmp)
    body.name = row['name']
    body.attributes.add(OWN_GROUP, 'spec', json.dumps({
        'traj_id': row['id'], 'role': row['role'], 'diam_mm': row['diam_mm'],
        'orig_diam_mm': row['orig_mm'], 'factor': row['factor'], 'len_mm': row['len_mm'],
        'made': time.strftime('%Y-%m-%d %H:%M:%S'), 'version': VERSION}))
    return body


def find_appearance(app, des, name):
    """(appearance in the design, where it came from) or (None, why). The design's own
    copy first; otherwise copied in from My Appearances (Private Visual Library) or any
    other library. Names compare without case."""
    name = (name or '').strip()
    if not name:
        return None, 'no appearance asked for'
    low = name.lower()
    for i in range(des.appearances.count):
        a = des.appearances.item(i)
        if a.name.lower() == low:
            return a, 'the design'
    libs = [app.materialLibraries.item(i) for i in range(app.materialLibraries.count)]
    libs.sort(key=lambda l: 0 if 'private' in l.name.lower() else 1)   # My Appearances first
    for lib in libs:
        try:
            n = lib.appearances.count
        except Exception:
            continue
        for j in range(n):
            a = lib.appearances.item(j)
            if a.name.lower() == low:
                return des.appearances.addByCopy(a, a.name), lib.name
    return None, '"%s" not found in the design or any appearance library' % name


def build(des, rows, appearance=None):
    comp = des.rootComponent
    made = []
    for r in rows:
        b = build_one(comp, r)
        if appearance is not None:
            b.appearance = appearance
        made.append(b)
    return made


# --------------------------------------------------------------------------- #
# dialog
# --------------------------------------------------------------------------- #

def _val_mm(inputs, iid):
    v = adsk.core.ValueCommandInput.cast(inputs.itemById(iid))
    return v.value * CM if v.isValidExpression else 0.0


def _val(inputs, iid):
    v = adsk.core.ValueCommandInput.cast(inputs.itemById(iid))
    return v.value if v.isValidExpression else 0.0


def _lines_from_inputs(app, inputs):
    des = adsk.fusion.Design.cast(app.activeProduct)
    sel = inputs.itemById('lines')
    if sel.selectionCount:
        out = []
        for i in range(sel.selectionCount):
            ln = adsk.fusion.SketchLine.cast(sel.selection(i).entity)
            d = _line_dict(ln) if ln else None
            if d:
                out.append(d)
        return out, 'the %d selected line(s)' % sel.selectionCount
    return tagged_lines(des), 'all tagged lines in the design'


def current_plan(app, inputs):
    des = adsk.fusion.Design.cast(app.activeProduct)
    lines, where = _lines_from_inputs(app, inputs)
    sd, sf = _val_mm(inputs, 'screw_d'), _val(inputs, 'screw_f')
    kd, kf = _val_mm(inputs, 'kwire_d'), _val(inputs, 'kwire_f')
    suffix = inputs.itemById('suffix').value
    rows, probs = P.plan(lines, sd, sf, kd, kf, suffix, body_names(des))
    for r in rows:
        r['orig_mm'], r['factor'] = (sd, sf) if r['role'] == 'screw' else (kd, kf)
    return rows, probs, where


def on_created(app, cmd):
    cmd.okButtonText = 'Create cylinders'
    cmd.setDialogMinimumSize(420, 380)
    inputs = cmd.commandInputs
    s = inputs.addSelectionInput('lines', 'Lines (optional)',
                                 'Tagged trajectory lines. None picked: every tagged line in the design.')
    s.addSelectionFilter('SketchLines')
    s.setSelectionLimits(0, 0)
    # the original diameters start at 0: they must be typed every time
    inputs.addValueInput('screw_d', 'Screw diameter', 'mm', adsk.core.ValueInput.createByReal(0.0))
    inputs.addValueInput('screw_f', 'Screw factor', '', adsk.core.ValueInput.createByReal(SCREW_FACTOR))
    inputs.addValueInput('kwire_d', 'K-wire diameter', 'mm', adsk.core.ValueInput.createByReal(0.0))
    inputs.addValueInput('kwire_f', 'K-wire factor', '', adsk.core.ValueInput.createByReal(KWIRE_FACTOR))
    inputs.addStringValueInput('suffix', 'Name suffix', DEFAULT_SUFFIX)
    ap = inputs.addStringValueInput('appearance', 'Appearance', DEFAULT_APPEARANCE)
    ap.tooltip = ('Given to every cylinder. Taken from the design, or copied in from My '
                  'Appearances. Empty: Fusion\'s default.')
    inputs.addTextBoxCommandInput('report', '', '', 15, True)
    inputs.itemById('screw_d').hasFocus = True
    _refresh(app, inputs)


def _refresh(app, inputs):
    rows, probs, where = current_plan(app, inputs)
    sd, sf = _val_mm(inputs, 'screw_d'), _val(inputs, 'screw_f')
    kd, kf = _val_mm(inputs, 'kwire_d'), _val(inputs, 'kwire_f')
    s, k = P.diameters(sd, sf, kd, kf)
    head = ['Screws: %s &nbsp; K-wires: %s' % (
        '<b>%.2f mm</b> (%.3g × %.3g)' % (s, sd, sf) if s else '—',
        '<b>%.2f mm</b> (%.3g × %.3g)' % (k, kd, kf) if k else '—'),
        'From %s:' % where]
    apn = inputs.itemById('appearance').value.strip()
    if apn:
        head.insert(1, 'Appearance: %s' % (apn if _appearance_exists(app, apn) else
                                            '<span style="color:#c00">"%s" not found: the default '
                                            'will be used</span>' % apn))
    body = ['%s &nbsp; Ø %s × %.2f mm' % (
        r['name'], '%.2f' % r['diam_mm'] if r['diam_mm'] else '?', r['len_mm']) for r in rows]
    tail = ['<span style="color:#c00">%s</span>' % p for p in probs]
    inputs.itemById('report').formattedText = '<br>'.join(head + body + tail)


def _appearance_exists(app, name):
    """Read only (the dialog must not copy anything into the design)."""
    des = adsk.fusion.Design.cast(app.activeProduct)
    low = name.lower()
    if any(des.appearances.item(i).name.lower() == low for i in range(des.appearances.count)):
        return True
    for i in range(app.materialLibraries.count):
        lib = app.materialLibraries.item(i)
        try:
            n = lib.appearances.count
        except Exception:
            continue
        if any(lib.appearances.item(j).name.lower() == low for j in range(n)):
            return True
    return False


def on_input_changed(app, inputs, iid):
    _refresh(app, inputs)


def on_validate(app, inputs):
    rows, probs, _w = current_plan(app, inputs)
    return bool(rows) and not probs


def on_execute(app, cmd):
    inputs = cmd.commandInputs
    des = adsk.fusion.Design.cast(app.activeProduct)
    rows, probs, _w = current_plan(app, inputs)
    st = state()
    if probs:
        st.last = {'problems': probs}
        if not st.quiet:
            app.userInterface.messageBox('\n\n'.join(probs), 'Safety Cylinders')
        cmd.executeFailed = True
        cmd.executeFailedMessage = probs[0]
        return
    ap, ap_from = find_appearance(app, des, inputs.itemById('appearance').value)
    made = build(des, rows, ap)
    rep = [{'name': b.name, 'diam_mm': r['diam_mm'], 'len_mm': round(r['len_mm'], 3),
            'appearance': b.appearance.name if b.appearance else None} for b, r in zip(made, rows)]
    log('built (appearance: %s) %s' % (ap_from, json.dumps(rep)))
    st.last = {'bodies': rep, 'appearance_from': ap_from}
    if not st.quiet:
        app.userInterface.messageBox('%d safety cylinder(s) created (not grouped).\nAppearance: %s\n\n%s' % (
            len(made), ('%s (from %s)' % (ap.name, ap_from)) if ap else ap_from,
            '\n'.join('%s  Ø %.2f × %.2f mm' % (x['name'], x['diam_mm'], x['len_mm']) for x in rep)),
            'Safety Cylinders')


# --------------------------------------------------------------------------- #
# dev bridge (tests in throwaway documents)
# --------------------------------------------------------------------------- #

def dev_run(des, screw_d_mm, kwire_d_mm, screw_f=SCREW_FACTOR, kwire_f=KWIRE_FACTOR, suffix=DEFAULT_SUFFIX,
            appearance=DEFAULT_APPEARANCE):
    """What OK does with every tagged line, without the dialog."""
    rows, probs = P.plan(tagged_lines(des), screw_d_mm, screw_f, kwire_d_mm, kwire_f, suffix, body_names(des))
    if probs:
        raise RuntimeError(' '.join(probs))
    for r in rows:
        r['orig_mm'], r['factor'] = (screw_d_mm, screw_f) if r['role'] == 'screw' else (kwire_d_mm, kwire_f)
    ap, ap_from = find_appearance(adsk.core.Application.get(), des, appearance)
    return rows, build(des, rows, ap), ap_from
