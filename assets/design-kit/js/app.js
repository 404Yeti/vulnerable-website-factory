/*
 * Progressive enhancement for the design kit. Pages work without it.
 * Behaviour is wired through data-* attributes; there are no inline handlers.
 * Text is only ever written with textContent: this file must not introduce DOM sinks
 * (innerHTML, insertAdjacentHTML, eval) that a scenario has not declared.
 */
(function () {
  "use strict";

  var app = document.querySelector(".app");
  var navToggle = document.querySelector("[data-nav-toggle]");
  var scrim = document.querySelector(".scrim");

  function setNav(open) {
    if (!app || !navToggle) return;
    if (open) {
      app.setAttribute("data-nav-open", "");
    } else {
      app.removeAttribute("data-nav-open");
    }
    navToggle.setAttribute("aria-expanded", String(open));
    if (scrim) scrim.hidden = !open;
    if (open) {
      var first = document.querySelector(".sidebar a, .sidebar button");
      if (first) first.focus();
    }
  }

  if (navToggle) {
    navToggle.addEventListener("click", function () {
      setNav(!app.hasAttribute("data-nav-open"));
    });
  }
  if (scrim) {
    scrim.addEventListener("click", function () {
      setNav(false);
      navToggle.focus();
    });
  }

  function closeMenus(except) {
    document.querySelectorAll("details.menu[open]").forEach(function (menu) {
      if (menu !== except) menu.removeAttribute("open");
    });
  }

  document.addEventListener("click", function (event) {
    var menu = event.target.closest("details.menu");
    closeMenus(menu);
  });

  document.addEventListener("keydown", function (event) {
    if (event.key !== "Escape") return;
    var openMenu = document.querySelector("details.menu[open]");
    if (openMenu) {
      openMenu.removeAttribute("open");
      openMenu.querySelector("summary").focus();
    }
    if (app && app.hasAttribute("data-nav-open")) {
      setNav(false);
      navToggle.focus();
    }
  });

  document.addEventListener("click", function (event) {
    var opener = event.target.closest("[data-dialog-open]");
    if (opener) {
      var dialog = document.getElementById(opener.getAttribute("data-dialog-open"));
      if (dialog && typeof dialog.showModal === "function") dialog.showModal();
      return;
    }
    var closer = event.target.closest("[data-dialog-close]");
    if (closer) {
      var parent = closer.closest("dialog");
      if (parent) parent.close(closer.getAttribute("data-dialog-close") || "cancel");
      return;
    }
    var dismiss = event.target.closest("[data-dismiss]");
    if (dismiss) {
      var target = dismiss.closest(".alert, .toast");
      if (target) target.remove();
    }
  });

  var confirmDialog = document.getElementById("confirm-dialog");

  document.addEventListener("submit", function (event) {
    var form = event.target;
    if (form.getAttribute("method") === "dialog") return;
    var message = form.getAttribute("data-confirm");
    if (message && !form.hasAttribute("data-confirmed")) {
      event.preventDefault();
      if (!confirmDialog || typeof confirmDialog.showModal !== "function") {
        if (window.confirm(message)) {
          form.setAttribute("data-confirmed", "");
          form.requestSubmit(event.submitter);
        }
        return;
      }
      confirmDialog.querySelector("[data-confirm-message]").textContent = message;
      confirmDialog.addEventListener(
        "close",
        function () {
          if (confirmDialog.returnValue === "confirm") {
            form.setAttribute("data-confirmed", "");
            form.requestSubmit(event.submitter);
          }
        },
        { once: true }
      );
      confirmDialog.showModal();
      return;
    }
    if (form.hasAttribute("data-submitting")) {
      event.preventDefault();
      return;
    }
    form.setAttribute("data-submitting", "");
    var button = event.submitter || form.querySelector("[type=submit]");
    if (button) {
      button.setAttribute("aria-busy", "true");
      // Disable after the submit event so the button's name/value is still sent.
      window.setTimeout(function () {
        button.disabled = true;
      }, 0);
    }
  });

  window.addEventListener("pageshow", function () {
    document.querySelectorAll("form[data-submitting]").forEach(function (form) {
      form.removeAttribute("data-submitting");
      form.removeAttribute("data-confirmed");
      form.querySelectorAll("[aria-busy=true]").forEach(function (button) {
        button.removeAttribute("aria-busy");
        button.disabled = false;
      });
    });
  });

  document.querySelectorAll(".toast[data-autohide]").forEach(function (toast) {
    window.setTimeout(function () {
      toast.remove();
    }, 6000);
  });
})();
