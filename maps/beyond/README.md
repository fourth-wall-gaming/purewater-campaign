# Beyond Purewater -- GM sheets

The maps for the *Beyond Purewater* part of the Games Master's Guide: the country
outside the city. They are GM sheets. Several letter secrets (the Mermaid's Court's
chamber under Lost Isle, the Unbroken Crown's box at Reedgate, Rusk's depot), so none
of them goes in the Players' Guide.

| Sheet | Kind | Chapter (`guide/gm/`) |
|---|---|---|
| `north-road/` | regional | `32-the-north-road-and-ashwick.md`, *The road north* |
| `ashwick/` | town plan | `32-the-north-road-and-ashwick.md`, *Ashwick* |
| `reedgate-tollhouse/` | building plan | `32-the-north-road-and-ashwick.md`, *Reedgate tollhouse* |
| `vantt-estate/` | site plan | `31-round-the-city.md`, *The Vantt estate* |
| `the-lake/` | regional | `35-the-lake.md` |
| `lost-isle/` | site plan | `35-the-lake.md`, *Lost Isle* |
| `greywatch/` | site plan | `35-the-lake.md`, *Greywatch* |
| `hythe/` | town plan | `36-hythe-and-the-downs-road.md`, *Hythe* |
| `the-downs/` | regional | `36-hythe-and-the-downs-road.md` and `37-the-downs-and-the-greyspine-foothills.md` |

The numbers in each chapter's key are the numbers on its sheet, in the order of `sites`
in that sheet's `labels.yaml`. The six sheets of *The Bones* are in
`../secrets/the-bones/`.

## Making them

As for the Bones sheets: each folder's `prompt.txt` goes into ElevenLabs (a GPT Image
model, 16:9, 4K) with `maps/purewater-map.png` attached as a style reference only, and
the result is saved in the folder as `raw_image.png`, which `labels.yaml` names as its
`source`. The shared style blocks are `_style-region.txt` (the three regional sheets),
`_style-site.txt` (the site and town plans) and `_style-plan.txt` (Reedgate, a building).

Then `uv run maps/sheet.py beyond/<sheet> prep` and `... label`. The label positions are
first guesses made from each prompt's layout: move them to where the drawing put things,
use `title: box` if the drawing has its own cartouche, and export `crop-labelled.png` as
the sheet's JPEG (quality 75). Then add `<!-- map: beyond/<sheet> -->` to its chapter,
above the key it belongs to. The guide build refuses a map line whose JPEG is not yet
committed.

The regional sheets are not to the realm map's scale. The realm map
(`maps/realm/the-realm-of-thornmere.jpg`) stays canon for where the great places lie;
the chapters give the travel times.
