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
- **The near plane first.** Engines draw nothing closer than it: at the usual 0.3 m a book in the foreground is cut open. NucleonEngine from main `14eab86` moves it by itself, down to 1 mm when something is close (leave Near Clip alone; one mesh around the whole room still cuts at 5 cm). In every other engine, and in Nucleon before that, measure the closest object of every shot and set the plane to a tenth of that distance, for the shot alone (`setPerspective(fov, 0.02, 1000)`, repeated at every cut). Then open the first, middle and last frame at full size and look at the edges of what stands in front, before anybody else sees them.
- **Focus follows the nearer eye, frame by frame,** taken from the head bone and smoothed over 3-4 frames; a fixed distance loses the hero as soon as she leans (a head went from sharp to less than half as sharp in four seconds). Write a focus by hand only to hand the look over to an object.
- One move at most, slow, for a reason (it reveals, or it comes 3-4 % closer in 8 s). Hold one second after the event: that is where people feel it.

## 4. Light

- **Numbers on the finished frame:** the 95th percentile of the subject at 115/255 or more, shadows not under 8/255. First tries of night interiors came out seven times too dark. Raise the lights, not the exposure.
- One warm key that belongs to the story (the lamp in the hands), one cold rim, almost nothing else. Two shadow-casting lights a shot are enough.
- **Eyes always mirror the lights and keep the colour of the iris.** A hero with dead eyes ruins every other choice; `eye_light.py` of master-modeller measures it on the frame, not on the model.

## 5. The performance

Block it on a grey model with the final skeleton, judge twelve stills per shot. The order that reads as grief: everything stops for 0.4 s, the ears fall one after the other, the head drops and tilts, the lids come down from the outer corner, the hand looks for something to hold. Hands never pass through what they hold: measure the smallest distance between prop, body and clothes on every frame; it must stay positive.

**Eyes that stay shut are a model of their own.** Lids made of two turning shells pass in a quick blink (under 0.35 s in all). Held shut in a close shot they turn into two buttons: a round groove, a straight line, bare lids in a furry face. For a hero who sleeps, weeps or keeps them closed, build a second head on the same skeleton and materials: one skin over the eyeball, the coat of the face on it, the line of the eye a soft arc hanging down with fine lashes. Swap it at a cut. Where there is no cut, stop the upper lid at three quarters and keep the lower one almost still: raised, it draws a straight line across the iris. Enlarge the most closed frame of every shot before the final run.

## 6. Shoot

- Fixed time step, one process per shot (a restart begins with darker fur: it shows as a flicker), 12 warm-up frames (40 when fur or foliage fills the picture: the first ones weigh most and leave dark specks), files named by the real frame number. Measure the cost of one frame, multiply, then plan the shots.
- Before the final run: one full-size frame per shot, seen by a critic who did not light it. Dark subject, dead eyes, a prop inside a body, the wrong file still loaded, worn velvet that read as a skull once it filled the frame: each of these reached the first tests.
- **Texture against the lens:** for every shot, texels of the map per pixel of the picture on each surface that is sharp or fills more than a tenth of the frame (`texel_check.py` of master-modeller, at the distance and lens of that shot). Under 0.7 it looks like a blur, on the subject ask for 1.5. Our armchair was fine in the wide shot and melted when the camera reached it: make the map before the take, not after.
- A slow machine renders one frame in two for the acting close-up, one in three for hands, one in six for a still pose, the last frame always included; `fill_frames.py take full_take` makes the rest from the motion and `--check` proves it on hidden frames (on our film a third of the error of holding the frame). Windows and lamps that go out between two rendered frames fade in place by themselves; still look at one frame in the middle of each.
- **Count the specks before the take, not after.** Fur seen against a strong cold rim light with its own shadow breaks into light and dark dots on the cheek and the arm: one test frame at three times its size, with that light on and off, tells whose fault it is (643 specks on a chin, 237 without it). Dim or drop that light, keep the edge of the nape with another.
- A light that turns on is a cut in disguise: render those frames. Frames already good are never deleted for a retouch: new takes go to a new folder.
- Edit with sound from the first rough cut. Watch it without sound, then listen without picture. In the game it can be skipped, and it is paused with the game.

Engine side in Nucleon: Sequencer assets (`.ncseq`), the offline renderer, its right values and its traps are in [film.md](nucleon/film.md); check the switches for fur, eyes and clean edges in [look.md](nucleon/look.md).
