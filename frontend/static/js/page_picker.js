(function () {
    var pickers = document.querySelectorAll('.page-picker, .chapter-page-picker');

    function setup(container) {
        var select = container.querySelector('select');
        if (!select) return;
        var trigger = document.createElement('button');
        var menu = document.createElement('div');
        trigger.type = 'button';
        trigger.className = 'picker-trigger';
        trigger.setAttribute('aria-label', select.getAttribute('aria-label'));
        trigger.setAttribute('aria-expanded', 'false');
        trigger.setAttribute('aria-haspopup', 'true');
        menu.className = 'picker-menu';
        menu.hidden = true;
        container.appendChild(trigger);
        container.appendChild(menu);
        container.className += ' picker-enhanced';

        function update() {
            var selected = select.options[select.selectedIndex];
            trigger.textContent = selected ? selected.textContent : '';
        }
        function close(returnFocus) {
            menu.hidden = true;
            trigger.setAttribute('aria-expanded', 'false');
            if (returnFocus) trigger.focus();
        }
        function choose(value, returnFocus) {
            select.value = value;
            var event = document.createEvent('HTMLEvents');
            event.initEvent('change', true, false);
            select.dispatchEvent(event);
            update();
            close(returnFocus);
        }
        function open(keyboard) {
            menu.innerHTML = '';
            var heading = document.createElement('div');
            heading.className = 'picker-heading';
            heading.textContent = 'Vai alla pagina';
            menu.appendChild(heading);
            var current;
            for (var i = 0; i < select.options.length; i++) {
                (function (option, index) {
                    var button = document.createElement('button');
                    button.type = 'button';
                    button.className = 'picker-option' + (index === select.selectedIndex ? ' current' : '');
                    button.textContent = 'Pagina ' + option.textContent.split('/')[0].replace(/^\s+|\s+$/g, '');
                    if (index === select.selectedIndex) {
                        button.setAttribute('aria-current', 'page');
                        current = button;
                    }
                    button.onclick = function (event) { choose(option.value, event.detail === 0); };
                    menu.appendChild(button);
                }(select.options[i], i));
            }
            menu.hidden = false;
            trigger.setAttribute('aria-expanded', 'true');
            if (current) {
                menu.scrollTop = Math.max(0, current.offsetTop - 100);
                if (keyboard) current.focus();
            }
        }
        trigger.onclick = function (event) { if (menu.hidden) open(event.detail === 0); else close(false); };
        document.addEventListener('click', function (event) {
            if (!container.contains(event.target) && !menu.hidden) close(false);
        });
        container.addEventListener('keydown', function (event) {
            if ((event.key === 'Escape' || event.keyCode === 27) && !menu.hidden) {
                event.preventDefault();
                close(true);
            }
        });
        select.pagePickerUpdate = update;
        update();
    }
    for (var i = 0; i < pickers.length; i++) setup(pickers[i]);
}());
