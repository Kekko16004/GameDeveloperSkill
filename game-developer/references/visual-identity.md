# Visual identity: one look, born from this game

Two choices of the owner, always in this order: **the direction of the whole game**, then **the interface**, drawn over a real picture of the game. Never the interface first, never on an empty page.

## 1. The direction (before kits, models and screens)

`gd-concept-designer` prepares three directions. They differ in **shape, light and material**, not only in palette. Each is one picture (concept image, or a dressed corner of the greybox) plus:

- **Where it comes from:** a real source that belongs to the game's world: a craft, a period of print, a place, a material, a machine (Ligurian majolica, 1970s bus timetables, ship signal flags, theatre lighting). "Stylised", "low poly", "cinematic" are techniques, not directions.
- **Shape rule:** what silhouettes do (all heavy at the top; no right angles; everything leans towards the light).
- **Light rule:** where light comes from and what it means in play.
- **Colour rule:** 4-6 colours with a job each (player, danger, goal, world, rest) and one colour that appears only for the game's rule.
- **Surface rule:** how detailed, how worn, what is never textured.
- **One thing it forbids.**

Ask with `panel.py --ask --images`. **When the look is delegated** (`direction.py status`), the main session picks one, says why (`direction.py decide --topics look --text "…" --why "…"`), shows all three with "tell me what to change" and goes on. The choice becomes `.gds/art/IDENTITY.md`: the chosen picture, the six rules, 3 "yes" and 3 "no" examples. Every art, level, effects and interface worker reads it first; [art-direction.md](art-direction.md) scores against it.

## 2. The interface

**Where from:** the interface is an object of the world or follows its rules. Ask: if someone in this game had to show the player their health, what would they use? The answer gives the material, the shape and the movement. Light that dims, wax that melts, a ticket that gets punched. If the honest answer is "nothing", a very quiet interface is a valid direction.

1. Take a **real screenshot** of the current level at 1920x1080, in play, with the look applied. `showcase.py shot` already has it.
2. Three or four variants of the **in-game screen** over that picture. They must differ in *structure*: in the world / at the edges / on the character / almost nothing. Recoloured copies of one layout count as one.
3. The owner picks from the images. From the pick come the tokens (`.gds/ui/tokens.css`: type, sizes, colours, corners, movement, sound).
4. The other screens (title, pause, settings, end, what the loop needs) follow the tokens. With high involvement: 3 variants each, all in one question. With low involvement: one good proposal each, shown together for approval.
5. The **title screen is a place in the game**, not a wallpaper with a list: the level, a moment, a still life of the world, with the choices placed inside it.

Build and engine conversion: [ui-bridge.md](ui-bridge.md).

## 3. Interface that looks generated: rejected on sight

- a row of rounded cards with icon, title, sentence; panels of glass and blur; purple to blue gradients; neon outline on everything
- health, stamina and mana bars in the top left corner because "games have them"
- emoji or a stock icon set used as the game's symbols
- a default font (Inter, Roboto, Arial, Orbitron for science fiction, Cinzel for fantasy) without a reason written in IDENTITY.md
- everything centred, everything the same size, every corner the same radius
- text that explains what the player can see ("Welcome, adventurer!", "Your journey begins")
- a mini-map, a quest list, a level number that the game does not use

`python SKILL/scripts/slop_check.py PROJECT` finds the measurable part of this list. The rest is looked at, in the picture, by a worker who did not draw it.

## 4. Must hold in any direction

Text at least 24 px at 1080p (18 for secondary), contrast 4.5:1 over the brightest and the darkest place of the level, state never by colour alone, everything reachable by keyboard and gamepad with visible focus, text at 150% and long languages without overlap, 5% safe margin inside the visible picture (with black bars, inside the bars), the centre of the screen free during play.

Gate: the chosen picture next to the real screen in the engine, at the same size, with every difference written in one line.
