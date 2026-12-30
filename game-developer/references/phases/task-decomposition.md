# PHASE task-decomposition

Tu fai SOLO la scomposizione dei task e l'inizializzazione della memoria centrale.
I due template da riempire sono in `SKILL/templates/`: copiali, non riscriverli.
Genera:
1. `.gds/GAME_TASKS.md`: righe numerate (TASK-001..), un task = un deliverable (60-80 totali). Per l'art: **un task per edificio** (`BG-inn`: stanze, piani, carattere → `Tools/buildings/inn.forma`), **un task per blueprint kit/ProBuilder** (`BP-house_a`: volumi, aperture, partizioni, attach, prop, scatter), **un task per il villaggio** (`VL-hamlet`: strade, piazza, pesi edifici) se il GDD e esterno, e **un task per hero asset**. Con `kit: original|mixed`: `kit-build` in catena (piano → coppia d'oro → gruppi di 3-4 pezzi in parallelo → foto di famiglia), poi i blueprint; `kit-fetch` solo con `free|mixed`. In fondo una riga per passaggio di `polish`, in catena. VIETATO "modelli 3D"/"props" generici, VIETATO un task per muro.
   La `Fase` è il nome della fase o la sigla del template (`config/phases.json` "tracks"); se una sigla può voler dire due fasi, scrivi `phase:<fase>` in Note: `brief.py` parte da lì. `Spec / File` = i file che quel worker può scrivere, la descrizione porta ogni numero: il worker non rilegge il GDD per trovarli.
   Ogni task che realizza una scelta del designer porta in Note `needs:TEMA` (temi di `direction.py`: controls, camera, characters, look…); la ricerca e i prototipi scelti portano `pre:brief`.
2. `.gds/GAME_CONTEXT.md`: visione, game loop, win/fail, controlli, mapping script, lookdev preset, kit del gioco e `IDENTITY.md`.
3. `.gds/ASSET-LEDGER.md`: una riga per blueprint e per hero asset, `source:` dal catalogo `cc0-sources.md` o tier gen3d del GDD.
4. `.gds/art/reference/BOARD.md` + 4-8 immagini di riferimento ([art-direction.md](../art-direction.md)).
5. Se il mondo è procedurale (`GDD world`, vedi world-gen.md): `.gds/art/world/<name>.json` partendo da `.gds/art/world/example_<mode>.json` (seed, dimensione, scatter con nomi TODO fino al kit-fetch).
6. Task della baseline di qualità dalla scheda tecnica del GDD ([quality-baseline.md](../quality-baseline.md)): gli ESSENZIALI sempre, gli opzionali solo se `yes`; il task feel-baseline dopo il primo verbo core.
7. `.gds/art/blueprints/PLAN.md`: tabella edifici/aree → `source: native|kit|probuilder`, posizione/rotazione nel livello (griglia Geometra 4 m) o `lot: village`, così building-gen / level-build / village non inventano nulla. Con il kit del gioco: `kit` per tutto ciò che si vede da vicino. Con un kit gratuito, esterni low-poly: edifici nostri per le case, kit per props/recinzioni/lampioni/alberi, ProBuilder per interni.
8. Alla fine: `python SKILL/scripts/tasks.py --project PROJECT sync` (primo riferimento della guardia: da qui uno Stato cambiato fuori da tasks.py si vede) e `tasks.py install-guard` (hook git pre-commit nel repo del gioco; se non è un repo git lo dice e basta).
NON modellare, NON aprire Unity.

Gate: `GAME_TASKS.md` (60-80 task per deliverable, max 90, regole di merge di task-decomposition.md) + `GAME_CONTEXT.md` (con `genre:` e `style:`) + `ASSET-LEDGER.md` + `.gds/art/blueprints/PLAN.md` + `.gds/art/reference/BOARD.md`.
