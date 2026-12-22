const assert = require('assert');
const fs = require('fs');
const vm = require('vm');
const script = fs.readFileSync('frontend/static/js/continue_reading.js', 'utf8');
function run(data) {
    function element() { return {children: [], style: {}, appendChild(child) { this.children.push(child); }}; }
    const grid = element();
    const document = {getElementById() { return grid; }, createElement() { return element(); }};
    vm.runInNewContext(script, {document, localStorage: {getItem() { return data; }}});
    return grid;
}
assert.match(run(null).innerHTML, /No reading history/);
assert.match(run('{').innerHTML, /unavailable/);
const grid = run(JSON.stringify({older: {timestamp: 1, title: 'Older', url: '/old', cover: '/cover', chapter_number: 1, page_number: 0, total_pages: 10}, newer: {timestamp: 2, title: '<New>', url: '/new', cover: '/cover', chapter_number: 2, page_number: 4, total_pages: 9}}));
assert.strictEqual(grid.children.length, 2);
const link = grid.children[0].children[0];
assert.strictEqual(link.href, '/new');
assert.strictEqual(link.children[2].textContent, '<New>');
assert.strictEqual(link.children[1].children[0].style.width, '50%');
