---
name: drive-slozky
description: "Where to upload jobs on Google Drive; edited photos go into EXISTING folders, never new ones"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 1335bcc5-6002-4ea7-9396-50bad5ca5af7
  modified: 2026-12-10T14:41:43.638Z
---

Raw material (cards): Můj disk → Tours-3d → Fotky a videa → year (2026) → month number (12) → project folder.

Edited photos for a client go into the client's shared folder (user sends a link), into the EXISTING `Fotky/původní velikost` and `Fotky/zmenšená velikost` (3400 px) — never create new folders, never touch `drone`.

Finished jobs (when the user asks for a new folder): Můj disk → Tours-3d → 2026 → month (12) → folder named like `Byt Bendl 2kk` / `Stavební pozemek Vřesina`, containing BOTH `Fotky` (original size) and `Fotky zmenšené` (3400 px), drone photos in `drone` in each. This is a different `2026` folder from the raw one in `Fotky a videa`. (Corrected by the user 2026-12-15: only the reduced folder had been uploaded and the names were wrong.) With rclone: `--drive-root-folder-id` of the month folder.

**Current structure (user, 2026-12-27; overrides the above for finished jobs):** `Tours-3d/2026/12/<zakázka>/Fotky hotové/` → `Fotky původní velikost/` and `Fotky zmenšené/` (3400 px), each with the photos + `drone/` + `AI neupraveno/`. AI-edited photos go among the photos (e.g. emptied room); `AI neupraveno/` holds their originals (e.g. the cellar with stuff). Drone: unmarked photos plus the marked one `*_vyznaceni.jpg` (e.g. 3 = two unmarked + one marked). Raw card files go to `Tours-3d/Fotky a videa/2026/12/<zakázka>/fotky`. Upload only jobs the user has reviewed and approved.

**Why:** the user was annoyed at repeating the location; on 2026-12-10 rclone created duplicate "původní velikost"/"zmenšená velikost" folders (Unicode NFC/NFD name mismatch) and the user was upset ("neřikal jsem ti dělat nové").
**How to apply:** look up the existing folder IDs with `rclone lsjson --dirs-only` and upload with `--drive-root-folder-id <folder ID>` directly into them; afterwards verify no duplicate folder names. If no shared link is known, ask for it instead of creating folders. See [[hdr-pravidla]].
