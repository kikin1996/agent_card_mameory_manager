---
name: ui-porovnani-a-uprava
description: Saved local UIs for comparing photo versions (Fotober / Claude / Lightroom) and for tuning Fotober photos and for marking plots/pins; reuse them for the next job
metadata:
  type: project
---

The user asked (2026-12-15) to keep the comparison UIs for next time. Fotober = external photo-editing service the user orders from.

- Comparison: `hdr/porovnani/` (`priprav.py` builds previews and pairs by exposure set, `app.py` port 8775, 8774 = Claude preselected). Launcher `Porovnani fotek.command`.
- Fotober editor: `hdr/fotober/` (port 8776): sliders, copy/paste style, "Uložit vše" writes `ulozeno.json`; then Claude runs `vykresli.py` -> `hotovo/<projekt>/{původní velikost,zmenšená velikost}`. Launcher `Uprava Fotober.command`.
- After rendering, `hdr/fotober/uloz.py` copies the photos to `~/Desktop/2026-Plocha/<month>/<client>/<job>/Fotober/{původní velikost,zmenšená velikost}`.
- Marking tool: `hdr/kresleni/` (port 8777): plot outline, map pin, label; each save makes a new copy `*_vyznaceni.jpg` next to the original in both sizes, shapes kept in `ulozene/*.json`, `kresli.py` re-renders them after changes. Launcher `Vyznaceni do fotek.command`.

**Why:** the user compares and tunes every job this way, and dislikes rebuilding it.
**How to apply:** all are currently filled with the Bendl job; for a new job unpack the Fotober ZIP into `hdr/porovnani/fotober/`, adapt job names/paths in each `priprav.py`, keep the old job's `volby*.json` / `ulozeno.json`. The user wants a Project selector far left and the save button top right. See [[drive-slozky]], [[hdr-pravidla]].
