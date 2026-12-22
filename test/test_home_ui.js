const assert = require('assert');
const fs = require('fs');
const vm = require('vm');

const comics = Array.from({length: 50}, () => ({
    style: {}, cover: {style: {}}, hidden: false,
    querySelector() { return this.cover; }
}));
const content = {clientWidth: 1000, clientHeight: 650, scrollTop: 0};
const pagination = {};
const grid = {style: {}, getAttribute() { return null; }};
function element() {
    return {children: [], appendChild(child) { this.children.push(child); },
        setAttribute(name, value) { this[name] = value; },
        set innerHTML(value) { this.children = []; }};
}
const numbers = element();
const picker = element();
let resize;
const document = {
    querySelector(selector) { return selector === '.content' ? content : selector === '.comics-grid' ? grid : pagination; },
    querySelectorAll() { return comics; },
    getElementById(id) { return {'page-numbers': numbers, 'page-select': picker}[id]; },
    createElement() { return element(); }
};
const window = {
    getComputedStyle() { return {paddingLeft: '20', paddingRight: '20', paddingTop: '20', paddingBottom: '20'}; },
    addEventListener(event, callback) { if (event === 'resize') resize = callback; }
};
vm.runInNewContext(fs.readFileSync('frontend/static/js/home.js', 'utf8'), {
    document, window, clearTimeout() {}, setTimeout(callback) { callback(); }
});

assert.strictEqual(comics.filter(comic => !comic.hidden).length, 12);
assert.strictEqual(grid.style.width, '960px');
assert.strictEqual(picker.children.length, 5);
assert.strictEqual(numbers.children[0]['aria-current'], 'page');
numbers.children[1].onclick();
assert.strictEqual(comics[12].hidden, false);
content.clientWidth = 520;
resize();
assert.strictEqual(grid.style.width, '480px');
assert.strictEqual(picker.value, '2');
assert.strictEqual(picker.children.length, 9);
assert.strictEqual(comics[12].hidden, false);
picker.value = '8';
picker.onchange();
assert.strictEqual(comics.filter(comic => !comic.hidden).length, 2);
assert.strictEqual(numbers.children[numbers.children.length - 1]['aria-current'], 'page');
numbers.children[0].onclick();
assert.strictEqual(picker.value, '0');
