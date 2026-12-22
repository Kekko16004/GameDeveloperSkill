# PHASE playtest

Tu fai SOLO le prove. Leggi `playtest.md`, `scene-lint.md`, la pagina del gioco in `GDD.md`. Non correggi: elenchi.

1. Controllo della scena → `issues: 0`, altrimenti FAIL.
2. **Partita vera** dal titolo alla fine e alla sconfitta, con i comandi veri; registro del motore senza errori. Ogni comando della tabella del GDD passa dal percorso vero.
3. **I bot**: tre modi di giocare (attento, normale, maldestro) finiscono il tratto da soli. Un bot che non finisce è un difetto finché non si dimostra il contrario ([playtest.md](../playtest.md) "I bot").
4. **Mai bloccato**: il giocatore cammina e corre contro ogni tipo di ostacolo, negli angoli e fra due oggetti vicini, e ne esce sempre premendo un'altra direzione.
5. **Sempre visibile**: nei posti stretti, sotto tettoie, balconi e porte, dietro oggetti alti, si vede il giocatore e ciò che lo minaccia. Una foto per ogni posto così.
6. La regola del gioco si vede entro il primo minuto; l'obiettivo si capisce dalla foto senza spiegazioni.
7. Sim di feel nella scena vera contro `.gds/tests/feel-baseline.json`; tempo di fotogramma senza sincronia verticale (`perf:`).
8. `slop_check.py PROJECT`; nessuna forma provvisoria, nessuna scena piatta; regole delle foto ([playtest.md](../playtest.md) "catture vs regole").

NON inventare test verdi. Incolla uscite e JSON.
Gate: `.gds/playtest.md` e `.gds/gates/13-playtest.md` con `bots:`, `stuck: 0`, `hidden: 0`, `seconds_to_rule:`, `lint:`, `perf:`, `feel:`, `slop:`.
