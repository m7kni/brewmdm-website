/*
 * Carries the token from the unsubscribe link's query string into the form.
 *
 * The Worker serves this page for GET /unsubscribe?token=... without acting on
 * it, because mail clients and link scanners prefetch links and would otherwise
 * unsubscribe people who never clicked. Confirming here is what makes it a
 * deliberate act.
 */
(function () {
  "use strict";

  var form = document.getElementById("brew-unsubscribe");
  if (!form) return;

  var token = new URLSearchParams(window.location.search).get("token");
  if (!token) {
    form.hidden = true;
    var missing = document.getElementById("brew-unsubscribe-missing");
    if (missing) missing.hidden = false;
    return;
  }

  form.querySelector('input[name="token"]').value = token;
  form.action = "/unsubscribe?token=" + encodeURIComponent(token);
})();
