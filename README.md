# 📦 Comic Vault – Docker Guide

Questa guida spiega come avviare e gestire l'applicazione **Comic Vault** con **Docker Compose** in modalità **development** e **production**.

## Struttura

- `frontend/`: server dell'interfaccia, template HTML, CSS, JavaScript e immagini.
- `app/`: backend Flask, API della libreria, scansione, servizi e accesso a MongoDB.
- `test/`: test del backend e della comunicazione con il frontend.

Docker Compose espone il frontend sulla porta 25000; il backend e MongoDB sono
raggiungibili solo sulla rete interna. Il frontend usa `BACKEND_URL` per
contattare il backend e inoltra le richieste di immagini e scansione, mantenendo
gli URL e i progressi salvati nel browser. Il frontend conserva il JavaScript
esistente per i dispositivi meno recenti. Le librerie esterne usate dalle pagine
continuano a richiedere una connessione ai rispettivi CDN.

Per avviare i due servizi senza Docker, avviare il backend con `run.py` sulla
porta 5000 e, in un altro terminale, eseguire dalla cartella `frontend`:

```bash
BACKEND_URL=http://localhost:5000 flask --app app run --port 5001
```

Aprire quindi `http://localhost:5001`. Installare prima le dipendenze di
`requirements.txt` e `frontend/requirements.txt` e configurare MongoDB.

---

## Scansione della libreria

Il pulsante di aggiornamento avvia la scansione in background tramite
`POST /api/scans`. La pagina riceve stato e avanzamento tramite
`GET /api/scans/events` (Server-Sent Events); se la connessione cade, il
browser tenta automaticamente la riconnessione. Lo stato è condiviso tramite
MongoDB e una seconda scansione concorrente viene rifiutata. L'endpoint
`GET /api/scans/status` è disponibile per leggere lo stato corrente.

## 🏭 Modalità Production (Default)

Questa è la modalità di default, perfetta per **Portainer** e deploy automatici:

* Il codice viene copiato nell'immagine (niente volume del sorgente).
* Viene usato **Gunicorn** come server.
* Nessun reload automatico.

### Avviare l'app

Il tunnel Cloudflare non viene avviato. L’interfaccia è disponibile su `http://localhost:25000`.

```bash
docker compose up --build
```

### Avviare in background

```bash
docker compose up -d --build
```

### Avviare anche il tunnel Cloudflare

Configurare `CLOUDFLARE_TUNNEL_TOKEN` nell'ambiente o nel file `.env`, poi attivare il profilo `tunnel`:

```bash
docker compose --profile tunnel up -d --build
```

Se il tunnel era già in esecuzione da un avvio precedente, fermarlo con:

```bash
docker compose --profile tunnel stop tunnel
```

### Fermare i container

```bash
docker compose down
```

---

## 🚀 Modalità Development

In questa modalità:

* Il codice sorgente viene montato come **volume**.
* Flask gira in `FLASK_ENV=development` con **hot-reload**.
* Non serve ricostruire l'immagine ad ogni modifica al codice Python.

### Avviare l'app

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml --env-file env/private.env up
```

### Avviare in background

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml --env-file env/private.env up -d
```

### Ricostruire l'immagine (solo se cambi `requirements.txt` o `Dockerfile`)

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml --env-file env/private.env up --build
```

### Fermare i container

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml down
```

---

## 🔧 Comandi utili

### Vedere i log

```bash
docker compose logs -f
```

### Accedere al container dell’app

```bash
docker compose exec comic-vault bash
```

### Accedere a MongoDB

```bash
docker compose exec comic-vault-db mongosh
```

