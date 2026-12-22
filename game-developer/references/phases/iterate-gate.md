# PHASE iterate-gate (dopo la slice: un gate del piano, da ondata o dalle note del proprietario)

Tu fai SOLO i punti del tuo gate (`.gds/gates/plan-wNN.md` riga NN, o la lista del proprietario). Leggi `DECISIONI.md` per primo, poi `launch-link.md` §5-8, `design-review.md` §4, [templates/gate.md](../../templates/gate.md).
1. **Prima:** misura il problema nel gioco vero (numeri, foto `-before`); review "prima" dalle run toccate.
1b. **Repro prima del fix** (ogni bug, ogni engine): un test che riproduce il bug e **fallisce sulla build attuale** con i numeri del report. Nucleon: copia `Tools/gds/test_bug_template.lua` in `Content/Scripts/test_bug_<chiave>.lua` (`ncli play-test --expect "GDS-TEST bug_<chiave> FAIL"`); Unity: un test PlayMode `Bug_<chiave>`. Poi fix della causa (mai del test), poi PASS + suite intera. Gate: `repro: {before: "FAIL <motivo>", after: PASS}`; il test resta nella suite. Un bug che non si riesce a far fallire in un test non è capito: si torna al punto 1. Se un test diventa rosso dopo un checkpoint verde: `python SKILL/scripts/gds_bisect.py --project PROJECT --test "<il test>"` trova il commit colpevole, citato nel gate.
2. **Causa vera**, poi fix. Bilanciamento, tuning e stile non chiesti = DO NOT.
3. **Verifica la meccanica vera nel gioco normale**, non solo il caso del report: tutte le direzioni e situazioni in cui il giocatore la incontra (davanti / di lato / da dietro, fermo / in corsa, con e senza il perk), con numeri prima → dopo. Un colpo che "non fa niente" da un lato è un bug anche se di fronte funziona.
4. **Foto guardate**, una per una, con una riga su cosa mostrano; una foto che contraddice il testo = rifai.
5. **Salvataggi:** backup e ripristino identici (Contratto 9).
6. **Niente build** se il proprietario non l'ha chiesta. **Niente suite di test** se `DECISIONI.md` dice che prova lui: restano compilazione 0, lint, controlli deterministici (testi, numeri) e, se il gate tocca fisica/controller/collider, la sim di feel nella scena vera.
7. **Dopo:** review "dopo" sulle run toccate; dopo un redesign controllo orfani (`design_review.py screens --before`).
8. Gate con header ([launch-link.md](../launch-link.md) §7): `risks` = rischi di gameplay **introdotti** (cosa può peggiorare); `design_changes` con `decided_by`; `owner_try`; sezione `## Per il proprietario`. Poi `gate_link.py check` ✅.
OWNS: i file del piano per quel gate + `.gds/gates/NN-*.md` + `.gds/screens/NN/`. DO NOT: `launch/**` (lo aggiorna il parent con `gate_link.py`), decisioni, punti di altri gate.
