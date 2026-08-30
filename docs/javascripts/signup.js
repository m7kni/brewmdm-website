/*
 * Launch-notification signup.
 *
 * Progressive enhancement: without this file the form still posts as a normal
 * urlencoded submission, which /api/subscribe accepts. All this adds is
 * staying on the page.
 */
(() => {
  "use strict";

  // Read in the <head> by a separate inline script, which is what hides the
  // card on a return visit without the form flashing up first.
  // This writes the timestamp; the head script is what reads it and enforces
  // the expiry window, so the two must agree on the key.
  var STORAGE_KEY = "brewmdm:notified";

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

  /**
   * The failed state the design draws puts the fault on the field as well as in
   * the sentence, so the two are not the same signal twice. aria-invalid is the
   * hook for both the border and the accessibility tree.
   */
  function fail(message) {
    input.setAttribute("aria-invalid", "true");
    show(error, errorText, message);
  }

  function clearMessages() {
    ok.hidden = true;
    error.hidden = true;
    input.removeAttribute("aria-invalid");
  }

  /**
   * Every Turnstile token is single-use once redeemed, so a widget that has
   * been spent must be re-armed or the *next* attempt fails the challenge
   * rather than reporting whatever actually went wrong. Only on a failed
   * attempt: after a success the widget is gone and there is nothing to arm.
   */
  function rearm() {
    submit.disabled = false;
    submit.textContent = "Notify me";
    if (window.turnstile) window.turnstile.reset();
  }

  /**
   * Spends the form. The address stays on screen, read-only, under the
   * confirmation -- the submitted state the design draws. Re-offering a live
   * form invites the same person to sign up twice and burns a fresh challenge
   * on each go, and the reply is deliberately identical whether or not they
   * were already on the list, so the form cannot tell them anything useful.
   */
  function succeed(message) {
    form.classList.add("brew-form--done");
    input.readOnly = true;
    submit.disabled = true;
    // Left saying "Sending…" otherwise: rearm() is the only other place that
    // restores the label and it runs on failure alone.
    submit.textContent = "Notify me";
    show(ok, okText, message);
    try {
      localStorage.setItem(STORAGE_KEY, String(Date.now()));
    } catch (_e) {
      // Private browsing and blocked storage both throw. The confirmation
      // still shows; it just will not survive a reload.
    }
  }

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    clearMessages();

    var email = input.value.trim();
    if (!email) {
      fail("Enter your email address.");
      return;
    }

    // Turnstile writes its solved token into a hidden field inside the widget.
    // An unsolved widget means there is nothing to send yet. The widget is
    // interaction-only, so this covers two cases at once: the background check
    // has not finished, or it has surfaced a challenge that needs solving.
    var token = form.querySelector('[name="cf-turnstile-response"]');
    if (!token?.value) {
      fail("The check has not finished. If a challenge appears, complete it, then try again.");
      return;
    }

    submit.disabled = true;
    submit.textContent = "Sending…";

    fetch("/api/subscribe", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email: email, turnstileToken: token.value }),
    })
      .then((response) => response.json().then((body) => ({ status: response.status, body: body })))
      .then((result) => {
        if (result.body?.ok) {
          succeed(result.body.message);
          return;
        }
        fail(result.body?.message || "Something went wrong.");
        rearm();
      })
      .catch(() => {
        fail("Could not reach the server. Try again shortly.");
        rearm();
      });
  });
})();
