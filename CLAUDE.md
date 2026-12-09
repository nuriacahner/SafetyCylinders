# SafetyCylinders — Fusion 360 add-in

**Safety Cylinders** (PSI → Implant; Solid → Create if the PSI tab is missing). Built
2026-12-09 at the user's request. It makes one solid safety cylinder per tagged trajectory
line, the way the user made them by hand in P8_227_placa_v2 with *Cylinder from Axis*
(AxisCylinder).

## The user's rules (2026-12-09)

- **Diameter** = the original diameter × factor:
  - screws: 3 × 2.4 = 7.2 mm;
  - k-wires: 2.5 × 1.92 = 4.8 mm.
- **Original diameters are typed by hand every time.** They start at 0 and are never
  remembered; OK stays disabled until the ones needed are entered.
- **The factors are editable** (default 3.0 / 2.5).
- **Names come from the tag, not the solid:** `S1 (seg.)`, `K1 (seg.)`. The suffix is a
  field, default ` (seg.)`.
- **Not grouped in the timeline**: the user groups them by hand.
- **A separate add-in.** Not part of Trajectories From Cylinders. Nothing else is
  imported or changed: neither the Osteotomy Planner (the tutor's work) nor Cylinder from
  Axis (AxisCylinder, manifest author Iago Andreu).

## 0.2.0 (2026-12-09, after the user's first run)

- **The user's run on v2 was correct.** They deleted the hand-made set and its group.
  The add-in's 12 `S1 (seg.)`…`K3 (seg.)` lie on their lines (0.00000 mm), 7.2 / 4.8 mm,
  not grouped.
- **New icon:** a filled red-orange cylinder with a dark rod through it. The 0.1.0 icon
  (outline cylinder, orange axis) looked like Trajectories From Cylinders'.
  - **Fusion caches button images by folder path for the whole session.** New files in
    the same folder still showed the old icon after the user's Stop/Run. The icons now
    live in `resources/SafetyCylinders_v2` (shell `RES_DIR`). Next time, use a new folder
    name again.
- **Appearance** field, default **"Tornillos"**, the user's appearance in My Appearances
  (the API calls that library "Private Visual Library"). Every cylinder gets it.
  - `find_appearance`: the design's copy first, else `addByCopy` from My Appearances,
    else any other library; names compare without case.
  - Not found: built with the default, the report says so. The dialog warns in red,
    read-only (`_appearance_exists` copies nothing in).
  - Empty: Fusion's default.
  - Tested in a throwaway document without it: copied in from the Private Visual
    Library and given to both cylinders. A missing name falls back to Steel - Satin.
- **Lesson:** editing a source file with PowerShell 5 `Get-Content` / `Set-Content`
  turned Ø × — into mojibake. It reads BOM-less UTF-8 as ANSI. Repaired; edit source
  files with the editor tools only.

## What it reproduces (measured on v2's hand-made cylinders, 2026-12-09)

All 12 `… [part] (seg.)` bodies:
- lie exactly on their trajectory line (0.0000 mm) and are exactly its length, head to
  tip;
- are one Base Feature each (Cylinder from Axis builds them with
  `TemporaryBRepManager.createCylinderOrCone` + a Base Feature);
- the user grouped them as "Seguretat".

In P8 (the original), S1's safety cylinder is 20 mm and starts 4 mm before the head; all
the others match their line.

**BoneGuide doesn't use names.** Guide Base / Bone Curve take whatever is picked in
*Safety cylinders* (`bg_core.safety_cylinders`); the name only shows in the report.

## How it works

- **Lines:** every tagged line in the design (`OsteotomyPlanner` / `traj_id`, `role`),
  or only the lines picked in *Lines (optional)*.
  - Tags of deleted lines (no parent) are skipped.
  - The same ID on two lines is refused (pick one sketch's lines).
- **Each cylinder:** `createCylinderOrCone(start, r, end, r)` in world coordinates, in
  the root component, through its own Base Feature (parametric) or directly (direct
  design).
  - The body and its Base Feature are named after the tag. The name is set after
    `finishEdit`: names set inside the edit are lost.
  - Attribute `SafetyCylinders` / `spec` (JSON): traj_id, role, diameter, original
    diameter, factor, length, date, version.
- **Refused** when a body with one of the new names already exists, so there is one set.
- `sc_plan.py` is pure Python (diameters, names, order S1…S10, K1…, problems);
  `sc_core.py` is the Fusion part.

## Verified 2026-12-09 (throwaway document, v2's 12 tagged lines copied in)

- Built with 2.4 / 1.92: all 12 equal v2's hand-made cylinders. Diameter 7.2000 / 4.8000,
  same length, ends within 0.00004 mm (the copied lines' rounding). 3 faces each,
  timeline = 12 Base Features named S1 (seg.)…K3 (seg.), no group.
- A second run is refused, with no new body.
- Real dialog (`cmd_def.execute`):
  - not valid with the diameters at 0;
  - typed 2.4 / 1.92 → report 7.20 / 4.80 → OK built the 12;
  - with 2 lines picked (S2, K3) and the k-wire factor 3: only those 2, K3 Ø 5.76.
- Offline: `py -3.10 tests\test_plan.py`.

## Architecture

Same as `../CylinderTrajectories`:
- shell `SafetyCylinders.py` (Stop/Run on change);
- `sc_core.py` + `sc_plan.py` hot-reload; state in `sys.modules['sc_state']`;
- `state().quiet` turns the message boxes off for bridge tests;
- `psi_tab.py` is the suite's shared copy;
- `install.ps1`, `tools/make_icons.py`, manifest 0.1.0, `runOnStartup: true`.
- **Testing note:** `commandCreated` fires after the bridge job that called
  `cmd_def.execute()` returns. Grab the command in one job, drive it in the next.
