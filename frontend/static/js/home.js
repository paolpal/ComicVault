(function () {
    var content = document.querySelector('.content');
    var comics = document.querySelectorAll('.comic');
    var grid = document.querySelector('.comics-grid');
    var extraHeight = parseInt(grid.getAttribute('data-card-extra'), 10) || 0;
    var pagination = document.querySelector('.pagination');
    var numbers = document.getElementById('page-numbers');
    var picker = document.getElementById('page-select');
    var page = 0;
    var perPage = 1;
    var resizeTimer;

    function render() {
        var pages = Math.max(1, Math.ceil(comics.length / perPage));
        page = Math.min(page, pages - 1);
        for (var i = 0; i < comics.length; i++) {
            comics[i].hidden = i < page * perPage || i >= (page + 1) * perPage;
        }
        pagination.hidden = pages <= 1;
        numbers.innerHTML = '';
        picker.innerHTML = '';
        var lastShown = -1;
        for (var n = 0; n < pages; n++) {
            var option = document.createElement('option');
            option.value = n;
            option.textContent = (n + 1) + ' / ' + pages;
            picker.appendChild(option);
            if (n !== 0 && n !== pages - 1 && Math.abs(n - page) > 1) continue;
            if (lastShown >= 0 && n - lastShown > 1) {
                if (n - lastShown === 2) addPage(lastShown + 1);
                else {
                    var ellipsis = document.createElement('span');
                    ellipsis.className = 'page-ellipsis';
                    ellipsis.textContent = '…';
                    ellipsis.setAttribute('aria-hidden', 'true');
                    numbers.appendChild(ellipsis);
                }
            }
            addPage(n);
            lastShown = n;
        }
        picker.value = String(page);
        if (picker.pagePickerUpdate) picker.pagePickerUpdate();
        content.scrollTop = 0;
    }

    function addPage(number) {
        var button = document.createElement('button');
        button.type = 'button';
        button.textContent = number + 1;
        button.setAttribute('aria-label', 'Pagina ' + (number + 1));
        if (number === page) {
            button.className = 'active';
            button.setAttribute('aria-current', 'page');
        }
        button.onclick = function () { page = number; render(); };
        numbers.appendChild(button);
    }

    function layout() {
        var firstComic = page * perPage;
        var style = window.getComputedStyle(content);
        var width = content.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
        var height = content.clientHeight - parseFloat(style.paddingTop) - parseFloat(style.paddingBottom);
        var cardWidth = Math.max(1, Math.min(150, width - 10));
        var coverHeight = Math.max(40, Math.min(200, height - 67 - extraHeight));
        var columns = Math.max(1, Math.floor(width / (cardWidth + 10)));
        var rows = Math.max(1, Math.floor(height / (coverHeight + 67 + extraHeight)));
        grid.style.width = Math.min(width, columns * (cardWidth + 10)) + 'px';
        perPage = columns * rows;
        for (var i = 0; i < comics.length; i++) {
            comics[i].style.width = cardWidth + 'px';
            comics[i].querySelector('.comic-cover').style.height = coverHeight + 'px';
        }
        page = Math.floor(firstComic / perPage);
        render();
    }

    picker.onchange = function () { page = parseInt(picker.value, 10); render(); };
    window.addEventListener('resize', function () {
        clearTimeout(resizeTimer);
        resizeTimer = setTimeout(layout, 100);
    });
    layout();
}());
