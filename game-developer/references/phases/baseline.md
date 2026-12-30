# PHASE baseline-<item> (a11y | ui-quality | onboarding | loc | playtest-kit | store-capture)

Tu fai SOLO l'item della baseline del tuo task. Leggi `quality-baseline.md` (sezione dell'item), `GDD.md` (scheda tecnica), `DECISIONI.md`.
- **a11y:** rimappatura tastiera + pad con "Ripristina predefiniti", dimensione testo, movimento ridotto (+ opzionali scelti nel GDD); prompt HUD che leggono il binding corrente. Test per ognuno; screenshot di ogni schermata al 150 %.
- **ui-quality:** transizioni ≤ 0,5 s saltabili, hover + focus su ogni pulsante (mouse, tastiera, pad), coda notifiche (se `yes`), controllo coerenza numeri.
- **onboarding:** tutorial ≤ 4 passi, suggerimenti alla prima occasione (salvati per profilo), comparsa graduale nelle schermate dense.
- **loc:** `strings.csv` (`key,context,max_chars,<lingue>`), fallback font CJK/arabo (RTL), `loc_check` (mancanti, placeholder, duplicati, oltre `max_chars`, stringhe nel codice UI) = 0 errori; uno screenshot per scrittura.
- **playtest-kit:** telemetria CSV opt-in locale per livello, variante build demo/profilo pulito con cartella salvataggi propria, `TESTER_README.md` dal template.
- **store-capture:** tool solo Editor, HUD `full|minimal|none`, prompt nascosti, seed fissi, screenshot taglia store + sequenze di frame GIF in `.gds/captures/<data>/` + `manifest.json`.
DO NOT: ridisegnare schermate già scelte dall'utente (solo stati, scala, transizioni); cambiare controlli di default se `DECISIONI.md` li fissa.
Gate: `.gds/gates/16-baseline-<item>.md` con test, check JSON, PNG.
