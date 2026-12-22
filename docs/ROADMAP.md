# Roadmap

Idee valide non ancora implementate (dalle vecchie bozze in `docs/ideas/`, rimosse il 2026-09-25, e dall'audit). In ordine di impatto.

| # | Idea | Perché | Note |
|---|---|---|---|
| 1 | Test end-to-end Unreal 5.8 di `gds_ue.py` | il ramo realistico è scritto ma non eseguito (qui c'è solo UE 5.4) | serve installare UE 5.8 |
| 2 | `GDS.SceneLint`: compenetrazioni prop-prop e raggiungibilità NavMesh | due classi di bug ancora viste solo in Play Mode | OverlapBox tra bounds + `NavMesh.CalculatePath` spawn → goal |
| 3 | Biomi in `GDS.World` (più layer/scatter set per regione, transizioni) | mondi grandi più vari | maschera di rumore a bassa frequenza → set di layer e scatter. **Nucleon: coperto** dal componente Procedural World (biomi per altezza, pendenza, umidità; world-gen.md); Unity resta da fare |
| 4 | Strade/fiumi su terrain (spline che scava e appiattisce) | collega villaggi e landmark | Splines package + carve dell'heightmap |
| 5 | Meteo e ciclo giorno/notte runtime | mood e gameplay (survival, horror) | componente runtime che interpola i preset LookDev. **Nucleon: coperto** dal sistema `nc.weather` dell'engine (preset, ora del giorno, vento, fulmini) e dal comando `ncli weather`; Unity/UE restano da fare |
| 6 | Behaviour tree / State Tree template per NPC | nemici oltre chase/attack | Unity Behavior package; UE State Tree |
| 7 | Varietà villaggi (layout per cultura: medievale, nordico, desertico, asiatico) | villaggi meno ripetitivi | preset di spec `village_*.json` + palette |
| 8 | Template di gioco completi (`/game-template fps` ecc.) | partenza più veloce | GDD + world spec + systems già decisi per riga di `genres.md` |
| 9 | Salvataggio dei chunk voxel modificati | sandbox persistente | diff per chunk su disco |
| 10 | Godot come terzo motore | solo se richiesto | non prioritario |
| 11 | Primo run delle strade nuove di Nucleon (worldgen, perf-gate, profile_read, editor in parallelo, inbox) su un gioco vero | tutte scritte il 2026-11-30 sulla base dei documenti del motore, mai eseguite dalla skill | prima partita con Nucleon: un test per ciascuna, poi questa tabella |
| 12 | `game-launch-strategist` al contratto gdl-v5 (legge `.gds/gates`, `.gds/design-review`, `.gds/GAME_TASKS.md`, poi i posti vecchi) | senza, nei progetti nuovi il launch non trova i gate | `dev-link.md` + `project_scan.py` della skill launch |
| 13 | Prova completa della versione 5 su Nucleon vero, poi su Unity | qui gli editor non c'erano: coperti solo da test automatici ed editor finti | `docs/PROVA-V5.md` |
