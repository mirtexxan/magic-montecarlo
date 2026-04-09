# Magic Deck Monte Carlo Checker

Applicazione desktop Python (Tkinter + Matplotlib) per analizzare una sequenza di carte e verificare se e compatibile con un mescolamento casuale.

## Formato sequenza

- `T` = terra (land)
- `M` = non-terra (spell, creatura, ecc.)
- La sequenza puo essere inserita a mano, caricata da file o generata casualmente dal pannello con il dado

Esempio:

```text
TTMMMTMMTMMMT...
```

## Funzionalita principali

- Inferenza automatica della composizione del mazzo dalla sequenza (`carte totali`, `terre`, `non-terre`)
- Simulazione Monte Carlo con numero di simulazioni configurabile
- Due modalita di test triplette (evento: esattamente `1T + 2M`)
  - non sovrapposte toroidali (media su 3 fasi)
  - sovrapposte (finestre mobili di 3)
- Banner di esito rapido
- Grafici PMF e CDF della distribuzione simulata
- Bottone `Mostra dettagli...` con report statistico completo in finestra dedicata
- Salvataggio impostazioni runtime

## Requisiti

- Python 3.10+
- Dipendenze in `requirements.txt`

Installazione:

```powershell
pip install -r requirements.txt
```

## Avvio

```powershell
python src/main.py
```

## Configurazione

- Le impostazioni runtime sono in `settings.json`
- Se il file non esiste, viene creato automaticamente con i valori di default

## Struttura cartelle

- `src/`: codice applicativo
- `extra/`: file di supporto/test (non essenziali al runtime)

## Nota interpretativa

L'"indice statistico di anomalia (1 - p-value)" e una misura statistica derivata dal test. Non rappresenta una probabilita diretta di manipolazione intenzionale.
