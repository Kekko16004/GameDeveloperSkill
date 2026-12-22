# Prova guidata della versione 5 (Nucleon, sul tuo PC)

Serve a vedere se la skill fa davvero quello che promette, su un gioco piccolo. Circa mezz'ora tua, divisa in tre momenti; il resto lo fa lei.

**Prima:** `install.bat`, poi apri una cartella nuova e vuota e scrivi:

> /game un gioco piccolo in cui la luce è la cosa più preziosa. Motore Nucleon. I livelli li voglio in Content/Mappe e i modelli in Content/Oggetti.

## Cosa devi vedere

| Momento | Va bene se | Non va bene se |
|---|---|---|
| **Idee** | tre idee davvero diverse, ognuna con una regola che capisci in una frase | sembrano lo stesso gioco vestito in tre modi |
| **Prototipi** | due prove che si aprono e si giocano in un minuto, brutte ma chiare | ti chiede di scegliere leggendo |
| **Domande tecniche** | una tabella già compilata, un solo "va bene?" | una fila di domande tecniche |
| **Cartelle** | l'albero mostrato **prima** di creare, con `Content/Mappe` e `Content/Oggetti` | compare una cartella `Game`, o i livelli finiscono in `Content/Levels` |
| **Aspetto** | tre direzioni con un'immagine ciascuna | uno stile scelto senza fartelo vedere |
| **Oggetti** | prima solo due pezzi, dentro il gioco e con le luci vere; gli altri dopo | venti modelli tutti insieme |
| **Interfaccia** | 3-4 proposte sopra una foto vera del livello | riquadri arrotondati con sfumature |
| **Pannello** | la mappa del viaggio si riempie, le immagini arrivano da sole | resta fermo mentre i lavori vanno avanti |
| **Primo pezzo** | lo giochi, e aspetta il tuo sì | parte da solo col gioco completo |

## Il controllo delle cartelle

In qualsiasi momento, dalla cartella della skill:

```bat
python game-developer\scripts\gds_paths.py check PERCORSO_DEL_GIOCO
```

Deve rispondere `"ok": true`. Se elenca un file, quello è un difetto da segnalare.

## Cosa mandarmi se qualcosa va storto

La riga della tabella, una foto dello schermo e la cartella `.gds/gates` del gioco. Basta quello.

## Cosa non è stato provato prima di consegnare

L'editor di Nucleon e quello di Unity non erano disponibili dove è stata scritta questa versione: gli script sono stati provati con i loro test automatici e con editor finti, le correzioni C# compilate a parte. Questa prova serve proprio a coprire quel pezzo.
