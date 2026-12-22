(function () {
    var list = document.querySelector('.chapter-list');
    var content = document.querySelector('.content');
    var timer;

    function layout() {
        var style = window.getComputedStyle(content);
        var width = content.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
        var columns = Math.floor(width / 175);
        list.style.width = window.innerWidth <= 500 || !columns ? '100%' : (columns * 175) + 'px';
    }

    window.addEventListener('resize', function () {
        clearTimeout(timer);
        timer = setTimeout(layout, 100);
    });
    layout();
}());
