# PHASE design-review (dopo la slice; prima e dopo ogni gate di gameplay/UI/flusso)

Tu fai SOLO la review, **in sola lettura** sul gioco: niente fix. Leggi `design-review.md`, `DECISIONI.md`, gli ultimi gate, e se ci sono `launch/fg/waves/wNN-mappa-gioco.md` / `-schermate.md` / `-runs.md` (punto di partenza, non si rifanno).
1. `.gds/design-review/game-map.md` dal codice e dai dati, con file e discrepanze.
2. `.gds/design-review/screen-map.md`: tabella + blocco `screens`; `design_review.py screens` (con `--before` se c'è una versione in `history/`).
3. `.gds/design-review/runs.md`: ≥ 3 run a tempi con i segni; `design_review.py runs` (con `--before`).
4. Copia le versioni "prima" in `.gds/design-review/history/*-gNN.md`.
OWNS: `.gds/design-review/**`. DO NOT: toccare codice, scene, `launch/`; giudicare decisioni come problemi.
Gate: `.gds/gates/review-gNN.md` con i numeri dei due script e l'elenco: orfani, tratti morti > 20 s, momenti con > 4 UI insieme, spirali, discrepanze.
