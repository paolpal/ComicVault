/* Exercise the scan controls without requiring a modern browser runtime. */
var assert = require('assert');
var fs = require('fs');
var vm = require('vm');
var status = { textContent: '' };
var toast = { className: 'scan-toast' };
var timer;
var button = { setAttribute: function (name, value) { this[name] = value; } };
var streams = [];
function EventSource() { streams.push(this); }
EventSource.prototype.close = function () { this.closed = true; };
function XMLHttpRequest() { XMLHttpRequest.last = this; }
XMLHttpRequest.prototype.open = function (method, url) { this.method = method; this.url = url; };
XMLHttpRequest.prototype.send = function () {};
var context = {
    document: { getElementById: function (id) { return id === 'scan-status' ? status : (id === 'scan-toast' ? toast : button); } },
    window: { EventSource: EventSource }, EventSource: EventSource, XMLHttpRequest: XMLHttpRequest,
    setTimeout: function (callback) { timer = callback; return 1; },
    clearTimeout: function () {}, JSON: JSON
};
vm.runInNewContext(fs.readFileSync('frontend/static/js/scan_status.js', 'utf8'), context);
streams[0].onmessage({data: JSON.stringify({state: 'idle'})});
assert.strictEqual(status.textContent, 'Nessuna scansione in corso.');
button.onclick({preventDefault: function () {}});
assert.strictEqual(XMLHttpRequest.last.method, 'POST');
assert.strictEqual(XMLHttpRequest.last.url, '/api/scans');
XMLHttpRequest.last.readyState = 4;
XMLHttpRequest.last.status = 202;
XMLHttpRequest.last.responseText = '{"scan_id":"123"}';
XMLHttpRequest.last.onreadystatechange();
assert.strictEqual(streams[0].closed, true);
streams[1].onmessage({data: JSON.stringify({scan_id: 'old', state: 'completed', message: 'vecchio'})});
assert.strictEqual(status.textContent, 'Preparazione della scansione…');
streams[1].onmessage({data: JSON.stringify({scan_id: '123', state: 'running', message: 'Scansione: 1 / 3'})});
assert.strictEqual(status.textContent, 'Scansione: 1 / 3');
assert.strictEqual(button['aria-disabled'], 'true');
assert.strictEqual(button.className, 'scan-running');
streams[1].onmessage({data: JSON.stringify({scan_id: '123', state: 'completed', message: 'Scansione completata.'})});
assert.strictEqual(status.textContent, 'Scansione completata.');
assert.strictEqual(button['aria-disabled'], 'false');
assert.strictEqual(button.className, '');
assert.strictEqual(toast.className, 'scan-toast visible');
timer();
assert.strictEqual(toast.className, 'scan-toast');
streams[1].onerror();
assert.ok(status.textContent.indexOf('Riconnessione') !== -1);
