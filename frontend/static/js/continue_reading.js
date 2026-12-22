(function () {
    var grid = document.getElementById('history-grid');
    var progress;
    try {
        progress = JSON.parse(localStorage.getItem('comic_progress') || '{}') || {};
    } catch (error) {
        grid.innerHTML = '<div class="empty-state">Reading history is unavailable on this device.</div>';
        return;
    }

    var items = [];
    for (var slug in progress) {
        if (Object.prototype.hasOwnProperty.call(progress, slug) && progress[slug]) {
            items.push(progress[slug]);
        }
    }
    items.sort(function (a, b) { return (b.timestamp || 0) - (a.timestamp || 0); });

    if (!items.length) {
        grid.innerHTML = '<div class="empty-state">No reading history found on this device.</div>';
        return;
    }

    function element(tag, className, text) {
        var node = document.createElement(tag);
        node.className = className;
        if (text !== undefined) node.textContent = text;
        return node;
    }

    for (var i = 0; i < items.length; i++) {
        var item = items[i];
        var percentage = item.total_pages > 1 ? Math.floor(item.page_number / (item.total_pages - 1) * 100) : 0;
        percentage = Math.max(0, Math.min(100, percentage || 0));
        var card = element('div', 'comic');
        var link = element('a', '');
        link.href = item.url;
        var cover = element('span', 'comic-cover');
        var image = element('img', '');
        image.src = item.cover;
        image.alt = '';
        cover.appendChild(image);
        link.appendChild(cover);
        var bar = element('div', 'progress-bar-container');
        var fill = element('div', 'progress-bar-fill');
        fill.style.width = percentage + '%';
        bar.appendChild(fill);
        link.appendChild(bar);
        link.appendChild(element('div', 'comic-title', item.title));
        link.appendChild(element('div', 'comic-meta', 'Ch. ' + item.chapter_number + ' - Pg. ' + (item.page_number + 1) + ' / ' + item.total_pages));
        card.appendChild(link);
        grid.appendChild(card);
    }
}());
