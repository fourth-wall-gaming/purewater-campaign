# The Bones -- GM ONLY

**Nothing in this folder is for players.** These sheets are keyed with the secrets of
*The Bones*: the drowned road, the drowned grove's stump, the shadows in the Lowgate.
The canon is the four place entries in `lore/gm-guide/`:

| Sheet | Lettered JPEG | Entry |
|---|---|---|
| `remade-grove/` | `the-remade-grove.jpg` | `the-bones-the-remade-grove.md` |
| `wildwood/` | `the-wildwood.jpg` | `the-bones-the-wildwood.md` |
| `drakesfall/` | `drakesfall.jpg` | `the-bones-drakesfall.md` |
| `emberhold-valley/` | `emberhold-the-valley.jpg` | `the-bones-emberhold.md`, "The valley" |
| `emberhold-keep/` | `emberhold-the-keep.jpg` | `the-bones-emberhold.md`, "The keep" |
| `emberhold-tower-and-lowgate/` | `emberhold-the-tower-and-the-lowgate.jpg` | `the-bones-emberhold.md`, the tower, the Lowgate and the drowned road |

The numbers in each entry are the numbers on its sheet, in the order of `sites` in
that sheet's `labels.yaml`.

## How they were made

None of these is cut from the city map, so there is no `request.png`. Each was
generated from its `prompt.txt` alone (the shared style block is `_style-site.txt`),
with `maps/purewater-map.png` attached as a style reference, in ElevenLabs (a GPT
Image model, 16:9, 4K). The result is the folder's `raw_image.png`, 3840 x 2160,
which `labels.yaml` names as its `source`. The drawings already have an empty
cartouche, so each title is lettered inside it (`title: box`).

To re-letter one: `uv run maps/sheet.py secrets/the-bones/<sheet> prep`, then
`... label`, then export `crop-labelled.png` as the sheet's JPEG (quality 75). Keep the
`raw_image.png` files somewhere safe: they are not tracked, and a sheet cannot be
re-lettered from a clone without one.

`emberhold-valley/fix-prompt.txt` asked for four corrections to the first valley
drawing. The result, `fix-image.png`, is that sheet's `source`. It put the well inside
the walls and added the stump. It did not move the alder to the crag's foot or add the
arch under it, and its dashed line runs from the gatehouse to the Lowgate, so that line
is keyed as the Lowgate stair (14). The drowned road is not drawn on the valley sheet;
its plan is on the tower and Lowgate sheet.

The Wildwood sheet is a route map, not a survey. The realm map
(`maps/realm/the-realm-of-thornmere.jpg`) stays canon for where the great places lie.
