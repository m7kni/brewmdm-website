/*
 * Launch-notification signup.
 *
 * Progressive enhancement: without this file the form still posts as a normal
 * urlencoded submission, which /api/subscribe accepts. All this adds is
 * staying on the page.
 */
(function () {
  "use strict";

  var form = document.getElementById("brew-signup");
  if (!form) return;

  var input = document.getElementById("brew-email");
  var submit = document.getElementById("brew-submit");
  var ok = document.getElementById("brew-ok");
  var okText = document.getElementById("brew-ok-text");
  var error = document.getElementById("brew-error");
  var errorText = document.getElementById("brew-error-text");

  function show(element, textNode, message) {
    textNode.textContent = message;
    element.hidden = false;
  }

  function clearMessages() {
    ok.hidden = true;
    error.hidden = true;
  }

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    clearMessages();

    var email = input.value.trim();
    if (!email) {
      show(error, errorText, "Enter your email address.");
      return;
    }

    // Turnstile writes its solved token into a hidden field inside the widget.
    // An unsolved widget means there is nothing to send yet.
    var token = form.querySelector('[name="cf-turnstile-response"]');
    if (!token || !token.value) {
      show(error, errorText, "Wait for the check to finish, then try again.");
      return;
    }

    submit.disabled = true;
    submit.textContent = "Sending…";

    fetch("/api/subscribe", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email: email, turnstileToken: token.value }),
    })
      .then(function (response) {
        return response.json().then(function (body) {
          return { status: response.status, body: body };
        });
      })
      .then(function (result) {
        if (result.body && result.body.ok) {
          form.reset();
          show(ok, okText, result.body.message);
          return;
        }
        show(error, errorText, (result.body && result.body.message) || "Something went wrong.");
      })
      .catch(function () {
        show(error, errorText, "Could not reach the server. Try again shortly.");
      })
      .finally(function () {
        submit.disabled = false;
        submit.textContent = "Notify me";
        // Every token is single-use once redeemed, so the widget has to be
        // re-armed or a second attempt fails the challenge rather than the
        // thing that actually went wrong.
        if (window.turnstile) window.turnstile.reset();
      });
  });
})();
