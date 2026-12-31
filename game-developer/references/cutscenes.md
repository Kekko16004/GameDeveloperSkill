# Cutscenes that move people

Read when the game needs an intro, an ending or a scene that must be felt. The numbers come from the making of a one-minute film inside NucleonEngine.

## 1. One page before any model

- **One secret, told by objects.** Pick what the viewer understands late and never say it: an empty chair with the mark of a head worn into the velvet, slippers still in place, a blanket with a missing corner of the same wool as the hero's scarf. Two or three objects, each seen twice.
- **A table, one row per shot:** seconds, what the viewer learns, what the hero wants, lens and camera height, key light, sound. A shot that teaches nothing goes. 9-10 shots a minute; the heart of the scene gets the longest one and no camera trick.
- **Sad is not dark.** Pity comes from someone small who still tries: hope first, then the discovery, a held breath, a small useless kindness, an answer from the world at the end.

## 2. Music first

Choose the piece before the camera (CC0 or a licence you can ship; author, page and licence in `docs/credits.md` the same day). Measure the onsets of the chords and put cuts and looks on them; the discovery falls on a rest, the answer on the return of the theme. Leave the last chord alone on a black card. Dialogue is the last resort.

## 3. The camera

- Eyes on the upper third, the camera at the height of the hero's eyes, never of a person's. In the close shot the head fills two thirds of the frame height (65-85 mm).
- Something soft in front, the subject, something far away: three depths in every frame. An object that matters is alone in its light.
- One move at most, slow, for a reason (it reveals, or it comes 3-4 % closer in 8 s). Hold one second after the event: that is where people feel it.

## 4. Light

- **Numbers on the finished frame:** the 95th percentile of the subject at 115/255 or more, shadows not under 8/255. First tries of night interiors came out seven times too dark. Raise the lights, not the exposure.
- One warm key that belongs to the story (the lamp in the hands), one cold rim, almost nothing else. Two shadow-casting lights a shot are enough.
- **Eyes always mirror the lights and keep the colour of the iris.** A hero with dead eyes ruins every other choice; `eye_light.py` of master-modeller measures it on the frame, not on the model.

## 5. The performance

Block it on a grey model with the final skeleton, judge twelve stills per shot. The order that reads as grief: everything stops for 0.4 s, the ears fall one after the other, the head drops and tilts, the lids come down from the outer corner, the hand looks for something to hold. Hands never pass through what they hold: measure the smallest distance between prop, body and clothes on every frame; it must stay positive.

## 6. Shoot

- Fixed time step, one process per shot, 12 warm-up frames, files named by the real frame number. Measure the cost of one frame, multiply, then plan the shots.
- Before the final run: one full-size frame per shot, seen by a critic who did not light it. Dark subject, dead eyes, a prop inside a body, the wrong file still loaded: each of these reached the first tests.
- Slow shots can be rendered one frame in two or three and filled from the motion (`ffmpeg` `minterpolate`); acting close-ups are rendered in full.
- Edit with sound from the first rough cut. Watch it without sound, then listen without picture. In the game it can be skipped, and it is paused with the game.

Engine side in Nucleon: Sequencer assets (`.ncseq`), the offline renderer and its limits are in [the tool list](nucleon/tools.generated.md); check the switches for fur, eyes and clean edges in [look.md](nucleon/look.md).
