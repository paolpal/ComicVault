(function () {
    var target = document.getElementById('scan-status');
    var button = document.getElementById('scan-button');
    var toast = document.getElementById('scan-toast');
    var toastTimer;
    var source;
    var pendingScan = null;
    var starting = false;
    var running = false;

    function setMessage(message) {
        target.textContent = message;
        button.setAttribute('title', message || 'Avvia scansione');
        button.setAttribute('aria-label', message || 'Avvia scansione');
    }

    function updateButton() {
        var active = running || starting;
        button.className = active ? 'scan-running' : '';
        button.setAttribute('aria-disabled', active ? 'true' : 'false');
    }

    function showStatus(status) {
        if (status.state === 'unavailable') {
            setMessage(status.message);
            return;
        }
        if (pendingScan && status.scan_id !== pendingScan) return;
        if (starting && !pendingScan) return;
        var wasRunning = running || starting || pendingScan;
        running = status.state === 'running' || status.state === 'starting';
        if (status.state === 'completed' && wasRunning) {
            toast.className = 'scan-toast visible';
            clearTimeout(toastTimer);
            toastTimer = setTimeout(function () { toast.className = 'scan-toast'; }, 5000);
        }
        if (status.state === 'completed' || status.state === 'failed') pendingScan = null;
        updateButton();
        setMessage(status.message || (running ? 'Scansione in corso.' : 'Nessuna scansione in corso.'));
    }

    function connect() {
        if (!window.EventSource) {
            setMessage('Il browser non supporta gli aggiornamenti della scansione.');
            return;
        }
        source = new EventSource('/api/scans/events');
        source.onmessage = function (event) {
            try { showStatus(JSON.parse(event.data)); }
            catch (error) { setMessage('Risposta della scansione non valida.'); }
        };
        source.onerror = function () {
            setMessage('Connessione agli aggiornamenti interrotta. Riconnessione in corso…');
        };
    }

    button.onclick = function (event) {
        if (event) event.preventDefault();
        if (starting || running) return false;
        starting = true;
        updateButton();
        setMessage('Avvio della scansione…');
        var xhr = new XMLHttpRequest();
        xhr.open('POST', '/api/scans', true);
        xhr.onreadystatechange = function () {
            if (xhr.readyState !== 4) return;
            starting = false;
            var result;
            try { result = JSON.parse(xhr.responseText); }
            catch (error) { result = {}; }
            if (xhr.status === 202) {
                pendingScan = result.scan_id;
                running = true;
                updateButton();
                setMessage('Preparazione della scansione…');
                // Reopen to receive a fresh snapshot even if a scan finishes quickly.
                if (source) source.close();
                connect();
            } else if (xhr.status === 409) {
                running = true;
                updateButton();
                setMessage(result.message || 'Una scansione è già in corso.');
            } else {
                running = false;
                updateButton();
                setMessage(result.message || 'Impossibile avviare la scansione.');
            }
        };
        xhr.send(null);
        return false;
    };
    connect();
}());
