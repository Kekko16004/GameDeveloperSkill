# PHASE review (checkpoint prima di art-review / playtest / slice, fine di un iterate-gate)

Tu fai SOLO la revisione cieca, **in sola lettura**: niente fix, niente build, niente editor. Leggi `review.md`, `single-source.md`, `DECISIONI.md`, `GDD.md`. Ricevi lo scopo del tratto, l'intervallo del diff (`git diff <checkpoint>..HEAD`) e i percorsi dei gate e dei test; **non** i report dei worker.
1. Diff, poi test e risposte attese, poi gate e screenshot citati (ognuno guardato, una riga).
2. Cerca in ordine: comportamento sbagliato (anche numeri scritti a mano dove esiste un dato), test che non provano niente, deriva da `DECISIONI.md` / GDD / variante approvata, residui.
3. Ogni risultato: file e riga, cosa non va, caso concreto, `sicuro` / `probabile` / `ipotesi`; sezione `non controllato:`.
OWNS: `.gds/reviews/<nome>.md` + il proprio PROGRESS. DO NOT: modificare qualunque altro file, giudicare una decisione come problema, riportare stile.
Gate: `.gds/reviews/<nome>.md` con `reviewed:`, tabella dei risultati, `not_checked:`, conteggi.
