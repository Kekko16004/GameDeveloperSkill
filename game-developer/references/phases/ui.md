# PHASE ui (tutte le schermate: un giro di varianti, una scelta, un giro di costruzione)

Vale per titolo, schermata di gioco, pausa, fine partita, impostazioni e per ogni schermata del GDD. Un worker (`gd-game-ui`) per schermata e per giro; `UI_STEP=tokens|variants|build` e `UI_SCREEN=<nome>` nel prompt.
Leggi `visual-identity.md` (§2-4 per intero), `.gds/art/IDENTITY.md`, `ui-bridge.md`, la pagina del gioco in `GDD.md`.

## variants

Prerequisito: **una foto vera del livello**, 1920x1080, presa giocando e col look applicato. Senza foto il lavoro non parte: si aspetta la prima scena con le luci.

1. Rispondi in una riga: *se qualcuno in questo mondo dovesse mostrare questa informazione, con che cosa lo farebbe?* La risposta decide materiale, forma e movimento.
2. Fai **3-4 varianti** sopra la foto, diverse per **struttura**: dentro il mondo · sui bordi · sul personaggio · quasi niente. La stessa disposizione ricolorata conta come una sola. Con `designer` installata usa quella (`mode=game`, passa `UI_ROUTE=`); senza, scrivi HTML seguendo `visual-identity.md`.
3. Immagini a grandezza vera in `.gds/ui/mocks/<schermata>/`, più la galleria.
4. `slop_check.py PROJECT` sui file; guarda ogni variante e scarta da solo quelle che cadono nel §3 di `visual-identity.md`.

Con `UI_ROUTE=concept|both` le direzioni sono prima **immagini** (strumento di immagini del client), una schermata e un ruolo per giro; l'HTML si fa solo dopo la scelta. Strumento assente → `direct`, scritto nel gate.
Il worker **non chiede** al proprietario: il parent raccoglie tutte le schermate in una domanda sola (`panel.py --ask --images`). Ordine: prima la schermata di gioco, da cui nascono i token; poi le altre. Con `involvement: low` una sola proposta curata per schermata, da approvare insieme.

## tokens

Dalla schermata scelta: `.gds/ui/tokens.css` con caratteri, misure, colori, angoli, movimento e suoni. Ogni carattere ha il suo motivo scritto in `IDENTITY.md`.

## build

1. Costruisci **la schermata scelta**, non una simile: Nucleon pagina NUI in `UI/` · Unity UI Toolkit (`ui-transpiler.mjs`) · Web HTML della pagina · Unreal UMG · Godot Control.
2. Il **titolo è un luogo del gioco**, non uno sfondo con un elenco; è la prima cosa che si vede all'avvio. Partire dentro il livello senza titolo = FAIL.
3. Schermata di gioco: solo ciò che il giocatore usa. L'obiettivo si capisce senza leggere un paragrafo. Pausa: ferma davvero il gioco. Fine: si riprova con un tasto.
4. Tastiera, mouse e controller, focus sempre visibile; testo al 150% e lingua più lunga senza sovrapposizioni; ogni testo è una chiave della tabella.
5. Foto in gioco **accanto alla variante scelta**, stessa grandezza, con ogni differenza scritta in una riga.

DO NOT: regole di gioco nella schermata, file di altre schermate, cambiare la scelta del proprietario.
Gate `.gds/gates/11-ui-<schermata>.md`: variante scelta e fonte, foto vera e foto scelta, prova di focus e comandi, testi, `slop:`, orfani (`design_review.py screens`).
