# PHASE juice (risposta del gioco alle azioni: movimento, suono, effetti)

Tieni davanti la parola della sensazione nella pagina del gioco. Parti solo con i verbi funzionanti e i loro test verdi.
Il lavoro si divide in tre con `OWNS` diversi: `juice-feel` (`gd-gameplay-programmer`), `juice-audio` (`gd-audio`), `juice-vfx` (`gd-lookdev-lighting`).

1. Una funzione sola per tutte le risposte, a tre livelli (leggero, medio, forte); numeri nel file dati del gioco.
2. Per ogni verbo: prima, durante, dopo. Prima si sistema chi non ha un "dopo".
3. **La reazione firma**: un effetto che esiste solo in questo gioco e appartiene alla sua regola. Ha più tempo di tutti gli altri insieme.
4. Suoni con almeno 3 varianti per ciò che si sente spesso; fonte e licenza nel ledger.
5. Interruttori per scosse, lampi, movimento ridotto e vibrazione. Con le scosse a zero ogni evento si capisce lo stesso.
6. Un contatto, un fotogramma: suono, particelle, segno e posa partono insieme (`references/staging.md` 4); si prova rigiocando due volte lo stesso percorso.
7. Controllo della scena a zero errori, foto durante un colpo e durante una raccolta, sim di feel non peggiorata.

DO NOT: la stessa ricetta per ogni gioco, cambiare regole o bilanciamento, dire che il gioco è finito.
Gate `.gds/gates/12-juice.md`: una riga per verbo (`verb | tier | anticipation | reaction | what is still weak`), la reazione firma con le sue foto, `feel:`, `lint:`, `perf:` prima e dopo.
