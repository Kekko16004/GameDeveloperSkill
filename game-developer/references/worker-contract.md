# Il contratto di ogni worker

`scripts/brief.py` lo mette in testa al foglio di ogni lavoro, con le righe di contesto già compilate. Il parent non lo copia e non lo rilegge.

## Contesto minimo (le uniche righe per ogni worker)

```
PROJECT=<abs path del progetto>  (file di lavoro in PROJECT/.gds/)
FOLDERS=<cartella di ogni tipo, copiata da `gds_paths.py content PROJECT`: levels, meshes, materials, textures, scripts, ui, audio, prefabs, animations, vfx, data; content = la principale>
GDD=<abs path GDD.md>
CONTEXT=<abs path .gds/GAME_CONTEXT.md (progetti vecchi: alla radice)>
TASKS=<abs path .gds/GAME_TASKS.md (progetti vecchi: alla radice)>
SKILL=<abs path game-developer/>
PHASE=<id> (+ TASK-id)
ENGINE=unity|nucleon|unreal|godot   (scelta dell'utente, `engine:` del GDD; il worker legge SOLO la riga del suo engine in engines.md)
IDENTITY=<abs path .gds/art/IDENTITY.md> + kit e preset delle luci (GDD)
GENRE=<riga di genres.md>
```

**Cartelle.** Nelle guide `<levels>`, `<meshes>`, `<scripts>`, `<content>`… sono le cartelle di `FOLDERS=`: il worker le sostituisce, non le indovina e non ne crea altre. Un file fuori posto si sposta coi suoi riferimenti prima di chiudere (`gds_paths.py check PROJECT`).

Vietato incollare conversazioni, screenshot chat, o "abbiamo già fatto greybox". Il worker rilegge `GDD.md` (prima di tutto "The game in one page"), `GAME_CONTEXT.md`, `GAME_TASKS.md`, `.gds/art/kit-catalog.json`, `.gds/art/blueprints/` e `.gds/gates/` da disco.

## Contratto (in OGNI prompt di worker o helper, dopo il contesto)

```
DECISIONI=<abs path DECISIONI.md>  — leggilo PER PRIMO. Quello che c'è è deciso: non riaprirlo, non segnalarlo come problema.
OWNS=<lista esplicita dei file/cartelle che questo worker può scrivere>
DO=<cosa fare, 2-6 punti numerati = gli item del report>
DO NOT=<altre fasi, file vicini, "già che ci sono", bilanciamento non chiesto> + SEMPRE: non toccare la colonna Stato di GAME_TASKS.md (la cambia solo il parent con tasks.py)
PROGRESS=<abs path .gds/progress/<PHASE>-<TASK-id>.md>
REPORT=formato fisso di SKILL/templates/worker-report.md
```

1. **Proprietà dei file.** Scrivi solo in `OWNS`, nel tuo gate e nel tuo PROGRESS. Un file non tuo, o tuo ma cambiato da quando l'hai letto (sha1), **si ferma e lo riporta** in "Stop sui file". Niente merge creativi.
2. **Parallelo.** Mai due worker insieme con file in comune negli `OWNS`, cartelle comprese. Un file condiviso ha un solo proprietario per giro; gli altri chiedono la modifica nel report.
3. **Recinto DO / DO NOT.** Fuori da `DO` si va solo se serve a chiudere un punto di `DO`, e si scrive in "Deviazioni". Tuning, testi e stile non chiesti sono sempre DO NOT.
4. **Report fisso** ([templates/worker-report.md](../templates/worker-report.md)): un punto di DO per riga con il percorso della prova. Punto mancante, lavoro fuori DO non dichiarato, "fatto" senza prova → **FAIL, rilancio** con `GATE ROSSO:` e la differenza.
5. **Avanzamento riprendibile** ([templates/progress-checkpoint.md](../templates/progress-checkpoint.md)): PROGRESS nasce nel primo minuto e si aggiorna dopo OGNI passo. Rilanciato dopo un crollo, il worker lo **legge PROGRESS per primo** e riparte dal "Prossimo passo" (`RIPRENDI da PROGRESS`).
6. **Prove da tenere** in `.gds/captures/`, `.gds/screenshots/`, `docs/`, `.gds/_backup/`. Mai in `Temp/` o `Library/`: Unity li svuota.
7. **Scelte di design dette chiaro.** Una cosa fatta in modo diverso dal brief va in "Deviazioni" e in `design_changes` del gate: cosa, perché, `decided_by: implementer`. **Mai** "il proprietario ha chiesto X" senza la fonte nel brief o in `DECISIONI.md`.
8. **Decisioni: solo proposte.** `Riapre la decisione: D-NNN — prove — proposta` nella sezione "Proposte" ([launch-link.md](launch-link.md) §4).
9. **Salvataggi del proprietario.** Prima di un Play/exe che può scriverli: copia, Play in una cartella temporanea se il gioco lo permette, ripristino con controllo dell'hash. Riga `saves:` nel gate.
10. **Test rosso.** Si corregge e si dice se è cambiato lo script di gioco o il test, e perché. **Mai allargare una tolleranza o togliere un'asserzione per far passare.** La suite intera gira dopo l'ULTIMA modifica; altrimenti il report scrive "suite non eseguita dopo l'ultima modifica".
11. **`engine_gap:`.** Ciò che il motore non fa si scrive nel gate con la riproduzione minima. Un **bug del motore Nucleon** va nella inbox con `engine_inbox.py new` ([nucleon/core.md](nucleon/core.md) §12) e nel gate resta il percorso (`engine_issues:`). Mai aggirarlo in silenzio, mai saltare il passo.
12. **Un editor per livello, per run.** Nucleon: editor headless proprio (`--pref-dir`), lock del proprio livello per ogni run, una sessione `serve` è solo di chi l'ha avviata, le misure da sole ([nucleon/start.md](nucleon/start.md)). Unity / Unreal / Godot: un editor per progetto.
