# Kits: made for this game, or free ones

Asked once per game, after the direction is chosen ([visual-identity.md](visual-identity.md)):

> Who gives this game its objects? **Original kit** (recommended): I build a small family of pieces for this game with NModeller. Nobody else has it; it takes longer. **Free kit**: faster, but others use the same pieces; I repaint it and make the important ones myself. **Mixed**: original for what the player sees up close, free for the background.

Record `kit: original|free|mixed` in `GDD.md`, one line in `DECISIONI.md`. Engine facts and commands of the modeller: [nmodeller.md](nmodeller.md). With `modelBackend: blender` the same method applies with Blender scripts ([hero-procedural.md](hero-procedural.md)).

## 1. Plan the family before modelling

`.gds/art/kit/KIT.md`, from the level list, not from imagination:

- **Pieces:** 12-25 for a slice. Structure (wall, corner, floor, opening, stairs, edge), props that fill (3 sizes), **2-3 landmark pieces**, the interactive ones. Each with: what it is for, how many times it appears, size in metres.
- **Grid:** one module (for example 2 m), heights, wall thickness, door 1.0 x 2.1 m, pivot always at the same corner on the floor. Written once, read by all scripts.
- **Shape rule** from IDENTITY.md turned into numbers: taper 6%, chamfer 3 cm, lean 2°, no edge under 2 cm. This is what makes twenty pieces look like one hand.
- **Materials:** 3-5 for the whole kit. Wear and colour by vertex colour or one small atlas.

## 2. One golden piece first

Model the most frequent structural piece and one prop. Export, import in the engine, light it with the real look, photograph it at the player's distance beside the chosen direction. Show it to the owner (`showcase.py asset … --status review`) when models are among the approvals. **No other piece starts before the golden pair is right**: a mistake here is repeated twenty times.

## 3. Build the rest

- One script per piece, `Tools/kit/<piece>.forma`, all including the shared file with grid, shape numbers and materials. Rebuilding from zero gives the same result.
- In parallel, 3-4 pieces per worker, grouped by function so joints match.
- Variation is made by parameters (3 seeds for stones, planks, plants), not by scaling one piece.
- Every piece passes: `inspect --lint` clean, `check-glb` with zero errors, joints closed at every grid step, levels of detail, a simple collision, triangles inside the budget.

## 4. The family photo

Assemble a test room with every piece at least once, lit with the game's look. A worker who did not model answers, looking at the picture:

1. Are they from the same hand? Name the odd one out.
2. Does the silhouette read in black on white?
3. Does the surface make sense up close and from ten metres?
4. Where is the eye allowed to rest?
5. Would someone recognise the game from this picture alone?

"No" to 1, 2 or 5 sends pieces back. Maximum three rounds, then the owner sees it with the open points written.

## 5. When the kit is free

- One family only; licence and source in `ASSET-LEDGER.md`.
- **Repaint** to the game's colour rule, replace the 3 most recognisable pieces of the kit, model the landmark and every interactive object.
- Never the kit's own demo layout, trees or characters unchanged in a picture meant for the store.

Characters, creatures and hero objects are never kit pieces: [characters.md](characters.md), [asset-contract.md](asset-contract.md).
