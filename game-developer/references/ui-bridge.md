# UI bridge: from the chosen picture to the engine

The look comes from [visual-identity.md](visual-identity.md) §2-4; the order of work (picture of the level → 3-4 variants for every screen → one question to the owner → build) from [phases/ui.md](phases/ui.md). This file says only how the chosen variant becomes a real screen in each engine. The screen in the game must be **the chosen one**, not a relative: photograph them side by side.

## Which screens

The ones the loop needs. Nearly always: title, play, pause, end, settings. The title comes first when the game starts; a game that starts inside the level without it is a FAIL.

- **Title**: a place of the game with the camera in it. Start is one press away. A title over the play or an opening never covers the protagonist and is gone before their close-up.
- **Play**: only what the player uses to decide. The aim is understood without reading a paragraph; a prompt appears next to the thing it is about and shows the key that is bound now.
- **Pause**: the game really stops (sound included); resume is the first focus.
- **End**: what happened, in this world's own words; try again with one key.
- **Settings**: sound, controls (remap), text size, reduced motion, flashes, graphics.

## Nucleon: a web page (NUI)

The game's interface is a real Chromium page, so the chosen HTML already is the screen: no conversion. Details in [nucleon/ui.md](nucleon/ui.md) and [nucleon-loop.md](nucleon-loop.md) §7.

1. `UI/index.html` is one page: your `#hud`, the engine's `#nc-menu` (pause, title, settings), other screens as `<section>` shown by messages. Transparent `body`, `pointer-events: none` on what is only shown; fonts and libraries inside `UI/`, never from the network.
2. Lua to page: `SendNUIMessage({type = "...", ...})`. Page to Lua: `fetch("https://" + GetParentResourceName() + "/name", {method: "POST", body: JSON.stringify(data)})` with `RegisterNUICallback("name", function(data, reply) reply("ok") end)`. `SetNuiFocus(true, true)` only while a menu is open. No game rule lives in the page.
3. Pause and settings: `nc.pause` and `nc.graphics_options.bindWeb()` already drive `#nc-menu`: rewrite its CSS and markup in the game's identity, keep the wiring. The engine's default look left as it was is a FAIL.
4. Check: Play with `ncli play-test --shot` (the page is in the picture), `ncli call web_ui '{"action":"status"}'`, `nui_eval` for the script; look at the picture.
5. A project that still has `.rml` files keeps them: `python SKILL/scripts/html2rml.py mock.html <ui>/<screen>.rml --model <screen>`. A new game never uses it.
   In `.rml` **opacity is inherited**: a panel at 0 leaves visible the children that set their own, so hide it with `visibility: hidden` or `display: none`. In a web page the parent hides them.
6. A pause menu of your own needs `pauseMenu = false` in `project.ncproject` **and** `SetEscapeQuits(false)` once in `onGameStart`; without the second Escape closes the game, and only outside the editor's Play.

## Unity: UI Toolkit

1. `node SKILL/scripts/ui-transpiler.mjs mock.html mock.css <ui> <ScreenName>`: writes UXML, USS and the controller in the owner's folder.
2. The `UIDocument` needs a `PanelSettings` (reference 1920x1080, match width or height); without it nothing is drawn and nothing says why.
3. What the converter cannot carry over (backdrop filters, some gradients, web animations) is written in the gate and rebuilt with USS transitions, never dropped in silence.

## Web

The page itself: HTML and CSS over the canvas, in `page/src/ui`. Text and buttons stay real elements (keyboard, screen reader, zoom). On a phone: safe areas, targets of at least 44 px, nothing under the thumbs.

## Unreal, Godot (experimental)

UMG widgets, Control scenes: rebuild the chosen picture by hand from `tokens.css` (sizes, colours, fonts), then the same comparison.

## Parts of the game inside the interface

A portrait, the item in the hand, a map, a vehicle in the menu are **pictures of the game**, not drawings. Give each one its own camera and texture (Nucleon a second view, Unity `RenderTexture`, Unreal `SceneCapture2D`, Godot `SubViewport`, Web a second viewport), lit like the level. With the `designer` skill the places are listed in `design/ui-slots.json`. No placeholder may be left visible.

## Always

- Hover and focus on every element that can be pressed, for mouse, keyboard and controller, about 0.1 s; focus never disappears and never lands on something hidden.
- Fades of at most 0.5 s, skippable.
- Every screen photographed at 640x360, 1280x720 and 1920x1080: nothing cut, nothing on top of something else. Text at 150% and in the longest language: one picture of each.
- No text in the screen or in the code: only keys of the string table.
- Every number shown twice comes from one place ([quality-baseline.md](quality-baseline.md) §2).
- One notice at a time, short.
