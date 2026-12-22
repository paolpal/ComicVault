document.addEventListener("DOMContentLoaded", function() {
    var modal = document.getElementById("settingsModal");
    var closeBtn = document.querySelector(".close-modal");
    var opener;
    function closeSettings() {
        modal.style.display = "none";
        modal.setAttribute("aria-hidden", "true");
        if (opener) opener.focus();
    }
    // find all gear icons
    var gearIcons = document.querySelectorAll(".fa-gear");
    for (var i = 0; i < gearIcons.length; i++) {
        var btn = gearIcons[i].parentElement;
        btn.addEventListener("click", function(e) {
            e.preventDefault();
            opener = this;
            modal.style.display = "block";
            modal.setAttribute("aria-hidden", "false");
            closeBtn.focus();
        });
    }

    if (closeBtn) {
        closeBtn.addEventListener("click", function() {
            closeSettings();
        });
    }

    window.addEventListener("click", function(event) {
        if (event.target == modal) {
            closeSettings();
        }
    });
    document.addEventListener("keydown", function(event) {
        if (modal.style.display !== "block") return;
        if (event.key === "Escape" || event.keyCode === 27) {
            event.preventDefault();
            closeSettings();
        } else if (event.key === "Tab" || event.keyCode === 9) {
            var buttons = modal.querySelectorAll("button");
            var first = buttons[0];
            var last = buttons[buttons.length - 1];
            if (event.shiftKey && document.activeElement === first) {
                event.preventDefault();
                last.focus();
            } else if (!event.shiftKey && document.activeElement === last) {
                event.preventDefault();
                first.focus();
            }
        }
    });

    function getCookie(name) {
        var value = "; " + document.cookie;
        var parts = value.split("; " + name + "=");
        if (parts.length === 2) return parts.pop().split(";").shift();
        return "high"; // default
    }

    function setCookie(name, value, days) {
        var expires = "";
        if (days) {
            var date = new Date();
            date.setTime(date.getTime() + (days*24*60*60*1000));
            expires = "; expires=" + date.toUTCString();
        }
        document.cookie = name + "=" + (value || "")  + expires + "; path=/";
    }

    var currentRes = getCookie("image_resolution");
    var resBtns = document.querySelectorAll(".res-btn");
    for (var j = 0; j < resBtns.length; j++) {
        if (resBtns[j].getAttribute("data-res") === currentRes) {
            resBtns[j].className += " active";
            resBtns[j].setAttribute("aria-pressed", "true");
        }
        resBtns[j].addEventListener("click", function() {
            var res = this.getAttribute("data-res");
            setCookie("image_resolution", res, 365);
            window.location.reload();
        });
    }
});
