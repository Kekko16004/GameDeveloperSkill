# Provenienza e crediti

Idee e testi adattati da altri progetti aperti. Ogni riga dice da dove, con quale licenza e cosa è stato preso.

| Fonte | Commit | Licenza | Cosa è stato preso | Dove |
|---|---|---|---|---|
| [mango-gamedev](https://github.com/Federico-Anastasi/mango-gamedev) (Federico Anastasi) | `e43b961` (2026-12-11) | MIT | **Idee e metodi, riscritti in italiano e adattati** al flusso sempre continuo di questa skill (nessuna copia letterale di blocchi lunghi): revisore cieco in sola lettura (formato dei risultati, ordine di ricerca); un numero in un solo posto con origine dichiarata (`misurato`, `deciso`, `direzione d'arte`, `da verificare`, `arbitrary`); soglia di regressione del frame time dal rumore delle corse (2 prima + 2 dopo, mediana, p99, frame più lungo solo per gli scatti); stato del gioco come testo, orologio comandato, segnale di pronto; carta onesta della consegna; regole per domandare, mostrare e ascoltare; stato di una proposta nel registro delle decisioni; pagina del movimento di una scena prima del livello; igiene delle ondate di lavoro in parallelo; salvataggi come dati con versione e migrazione; controllo automatico dei riferimenti del testo della skill | `agents/gd-reviewer.md`, `references/review.md`, `references/single-source.md`, `references/owner-communication.md`, `references/scene-movement.md`, `references/playtest.md` (sezioni "Cosa espone il gioco…", "Quando qualcosa non sembra giusto", "Il proprietario che gioca", "La carta onesta"), `references/optimization.md` ("Regression threshold"), `references/quality-baseline.md` §8, `references/workers.md` (5b, PHASE review), `references/context-management.md`, `templates/DECISIONI.md`, `scripts/check_refs.py` |

La licenza MIT di mango-gamedev richiede di conservare l'avviso di copyright e di licenza nelle copie sostanziali del software: qui non c'è codice copiato, solo metodo riscritto; l'attribuzione resta comunque in questa tabella.

> MIT License, Copyright (c) 2026 Federico Anastasi (mango-gamedev). Testo completo: https://github.com/Federico-Anastasi/mango-gamedev/blob/main/LICENSE

Il progetto della skill (`DesignerSkill`, `GameLaunchAnalyzer`, kit CC0 e le altre dipendenze) tiene le proprie licenze nei rispettivi repo e in [cc0-sources.md](references/cc0-sources.md).
