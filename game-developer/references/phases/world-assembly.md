# PHASE world-assembly (Nucleon, quando il mondo ha piu' di un'area)

Un solo worker (`gd-level-designer`), sotto il lock del livello persistente. Leggi [level-builder.md](../level-builder.md) "Nucleon", [nucleon/core.md](../nucleon/core.md) §11, [nucleon/gameplay-extra.md](../nucleon/gameplay-extra.md) "Level streaming".
1. Il livello persistente (`<levels>/Main.nclevel`) elenca ogni sottolivello costruito: `levels add` (file gia' esistente) o `levels new`; per ognuno `levels set` (streaming `always` per l'hub, `volume` con i suoi Level Streaming Volumes `entity_add streaming_volume`, oppure `distance`), le trasformazioni se l'area e' spostata.
2. Le impostazioni del mondo stanno SOLO qui: sole, cielo, post, meteo, game mode, Player Start iniziale (quelle dei sottolivelli il gioco le ignora).
3. `levels save` del persistente (id 0) e play-test di integrazione: un GDS test che cammina dal primo sottolivello al secondo (si caricano, il pawn non cade, nessun errore nel log) + shot al confine.
VIETATO: modificare le entita' dei sottolivelli (sono dei loro worker), `save_all` con sottolivelli di altri non salvati.
Gate: `.gds/gates/<NN>-world-assembly.md` con l'elenco `levels list` (nome, file, streaming, volumi), `tests:` del play-test, shot del confine, `perf:` (gate del profiler sul percorso tra due aree), `engine_issues:`.
