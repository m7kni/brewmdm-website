/* The cookie bar's behaviour — the consent UI for every site we run.
 *
 * OWNED BY THE HUB, and injected like brand.css: copied into each child clone
 * at build time as docs/javascripts/consent-bar.js and listed in the generated
 * config's extra_javascript. A tracked copy in a child repo is drift.
 * m7kni.com, brewmdm.app and portieapp.app are not children of that build and
 * vendor their own copy. Those copies are BYTE-IDENTICAL on purpose, so keeping
 * them in step is a diff, not a reading exercise. Change it here first, then
 * copy outward.
 *
 * Material emits extra_javascript at the END of the body, which is fine: this
 * waits for Zaraz's APIReady either way, and a consent UI that appears a beat
 * after the text does not block reading — the whole point of the bar.
 *
 * NOTHING HERE DECIDES WHETHER ANALYTICS RUNS. GA4 is bound to the "analytics"
 * purpose in each zone's Zaraz config, so the tag stays unloaded until that
 * purpose is granted. With this script blocked, broken or never served the tag
 * still does not fire. This is the UI for a decision enforced upstream of it,
 * which is why a JS-dependent consent UI is safe here: no script means no
 * consent means no analytics.
 *
 * Zaraz's own dialog is off (consent.hideModal on the zone). It used
 * showModal(), so the page behind it was inert rather than dimmed.
 *
 * ONE PURPOSE, so Accept and Reject are the whole interface — a checkbox for a
 * single item is a worse version of two buttons. Verified live on all four
 * zones: purposes = {analytics}. If a zone ever gains a second purpose this
 * file is no longer sufficient and needs per-purpose controls.
 */
(function () {
  "use strict";

  var PURPOSE = "analytics";

  /* The cookie name is NOT the same on every zone: m7kni.io, m7kni.com and
     brewmdm.app write "zaraz-consent" while portieapp.app writes "cf_consent".
     Reading the wrong one means choiceMade() is always false and the bar
     reappears on every page load forever, having already recorded a choice.
     Checking both is what lets one file serve every site. */
  var COOKIES = ["zaraz-consent", "cf_consent"];

  /* Do NOT use zaraz.consent.getAll() to decide whether to ask. It defaults
     every purpose to false and merges the cookie over the top:
         ({...Object.fromEntries(purposes.map(p => [p, false])), ...JSON.parse(cookie)})
     so with no cookie it returns {analytics: false} rather than undefined, and
     "declined" is indistinguishable from "never asked". The bar then concludes
     a choice was made on the first visit and stays hidden — which, with
     hideModal set, leaves the site with NO consent UI at all. The cookie's
     existence is the only signal separating the two states, which is precisely
     why Zaraz merges over it. */
  function choiceMade() {
    var jar = document.cookie.split("; ");
    for (var i = 0; i < COOKIES.length; i++) {
      var prefix = COOKIES[i] + "=";
      var raw = null;
      for (var j = 0; j < jar.length; j++) {
        if (jar[j].indexOf(prefix) === 0) { raw = jar[j]; break; }
      }
      if (!raw) continue;
      var value = raw.slice(prefix.length);
      if (!value) continue; // setAll(null) clears it by writing an empty value
      try {
        var parsed;
        try {
          // Written URL-encoded by some browsers, raw by others; try both.
          parsed = JSON.parse(decodeURIComponent(value));
        } catch (e) {
          parsed = JSON.parse(value);
        }
        if (parsed && typeof parsed[PURPOSE] === "boolean") return true;
      } catch (e) {
        /* unparseable: treat as never asked */
      }
    }
    return false;
  }

  function build() {
    var bar = document.createElement("div");
    bar.className = "m7-cookiebar";
    bar.hidden = true;
    // A region rather than a dialog: it does not trap focus and the page stays
    // usable behind it, which is the entire point of the change.
    bar.setAttribute("role", "region");
    bar.setAttribute("aria-label", "Cookies");
    bar.innerHTML =
      '<div class="m7-cookiebar__inner">' +
        '<p class="m7-cookiebar__text">We use Google Analytics to see which pages get read. ' +
        'It does not run unless you agree, and saying no changes nothing about how the site ' +
        'works. <a href="/privacy/">Privacy policy</a>.</p>' +
        '<div class="m7-cookiebar__actions">' +
          '<button type="button" class="m7-cookiebar__btn m7-cookiebar__btn--reject" data-consent="reject">Reject</button>' +
          '<button type="button" class="m7-cookiebar__btn m7-cookiebar__btn--accept" data-consent="accept">Accept</button>' +
        '</div>' +
      '</div>';

    bar.addEventListener("click", function (event) {
      var action = event.target.getAttribute && event.target.getAttribute("data-consent");
      if (!action) return;
      var granted = action === "accept";
      window.zaraz.consent.setAll(granted);
      // The pageview that happened before the choice was queued, not discarded.
      // Without this the first visit is missing from analytics even after Accept.
      if (granted && window.zaraz.consent.sendQueuedEvents) {
        window.zaraz.consent.sendQueuedEvents();
      }
      hide(bar);
    });

    // The bar sits at the end of the body, so wherever focus came from has to
    // be remembered for it to go back there when the bar closes.
    bar.tabIndex = -1;
    bar.addEventListener("focusin", function (event) {
      var from = event.relatedTarget;
      if (from && from !== document.body && !bar.contains(from)) bar.enteredFrom = from;
    });
    // Escape closes a bar that was reopened, leaving the stored choice alone.
    // On a first visit there is no choice to leave, so it stays.
    bar.addEventListener("keydown", function (event) {
      if (event.key !== "Escape" || !choiceMade()) return;
      event.preventDefault();
      hide(bar);
    });
    document.body.appendChild(bar);
    return bar;
  }

  /* The only route back to the choice, because the bar shows once and then
     stays away. The privacy policy points at it by name, so it must exist on
     every page — hence the body fallback rather than giving up when the
     footer's markup is not what we expected. Deliberately NOT
     zaraz.showConsentModal(), which with hideModal set would reopen the
     centred blocking dialog this bar replaces. */
  function addManageControl() {
    // The corporate theme hides Material's footer.
    var host = document.querySelector(".m7-footer") ||
      document.querySelector(".md-copyright") || document.body;
    // Scoped to the host, NOT the whole document: the privacy page carries its
    // own in-content Manage cookies button, and a document-wide check would
    // read that as "this site ships its own" and leave every other page in the
    // footer with no route back. The check is only here to avoid doubling up
    // with a footer control a site already renders itself.
    if (host.querySelector("[data-consent-open]")) return;
    var button = document.createElement("button");
    button.type = "button";
    button.className = "m7-cookiebar-manage";
    button.setAttribute("data-consent-open", "");
    button.textContent = "Manage cookies";
    host.appendChild(button);
  }

  /* A fixed bar covers whatever is under it, including the control that has
     focus. Room at the end of the page lets the last links scroll clear of it,
     and scroll padding makes the browser scroll them clear on focus. */
  function reserve(height) {
    // Leave room for the focused control's outline as well as its box.
    var value = height ? height + 4 + "px" : "";
    document.documentElement.style.scrollPaddingBottom = value;
    document.body.style.paddingBottom = value;
    // Material's independently scrolling sidebars use the same clearance.
    document.documentElement.style.setProperty("--m7-cookiebar-offset", value);
  }

  function keepFocusVisible(bar) {
    if (bar.hidden || bar.classList.contains("m7-cookiebar--in-flow")) return;
    var focused = document.activeElement;
    if (!focused || focused === document.body || bar.contains(focused)) return;
    // Scroll padding alone cannot move focus that was already behind the bar.
    if (focused.getBoundingClientRect().bottom > bar.getBoundingClientRect().top) {
      focused.scrollIntoView({ block: "nearest" });
    }
  }

  function syncLayout(bar) {
    if (bar.hidden) return;
    var height = bar.offsetHeight;
    // Give most of the screen to the page when text wraps or the view is short.
    var inFlow = height > document.documentElement.clientHeight / 2;
    var movingIntoFlow = inFlow && !bar.classList.contains("m7-cookiebar--in-flow");
    bar.classList.toggle("m7-cookiebar--in-flow", inFlow);
    reserve(inFlow ? 0 : height);
    // A focused control moves to the end of the document along with the bar.
    var focused = document.activeElement;
    if (movingIntoFlow && bar.contains(focused)) {
      focused.scrollIntoView({ block: focused === bar ? "start" : "nearest" });
    }
    keepFocusVisible(bar);
  }

  function show(bar) {
    bar.hidden = false;
    syncLayout(bar);
  }

  /* Never leave focus on a bar that is going away: it would fall to the body. */
  function handBackFocus(bar) {
    var target = bar.returnTo || bar.enteredFrom;
    bar.returnTo = null;
    bar.enteredFrom = null;
    if (!bar.contains(document.activeElement)) return;
    if (target && target.isConnected && target.getClientRects().length) {
      target.focus();
      if (document.activeElement === target) return;
    }
    var main = document.querySelector("main");
    if (!main) return;
    if (!main.hasAttribute("tabindex")) main.setAttribute("tabindex", "-1");
    main.focus({ preventScroll: true });
  }

  function hide(bar) {
    reserve(0);
    handBackFocus(bar);
    bar.hidden = true;
  }

  function start() {
    var bar = build();
    addManageControl();
    // Instant navigation replaces a page's footer without rerunning this script.
    if (window.document$) window.document$.subscribe(addManageControl);
    function updateLayout() { syncLayout(bar); }
    if (window.ResizeObserver) new window.ResizeObserver(updateLayout).observe(bar);
    window.addEventListener("resize", updateLayout);
    document.addEventListener("focusin", function () { keepFocusVisible(bar); });
    if (!choiceMade()) show(bar);

    document.addEventListener("click", function (event) {
      var trigger = event.target.closest && event.target.closest("[data-consent-open]");
      if (!trigger) return;
      event.preventDefault();
      show(bar);
      // Asked for, so take focus there. Not on the first visit's own opening.
      bar.returnTo = trigger;
      bar.focus({ preventScroll: true });
      if (bar.classList.contains("m7-cookiebar--in-flow")) {
        bar.scrollIntoView({ block: "start" });
      }
    });
  }

  function boot() {
    // APIReady may already be true if Zaraz finished before this ran; the event
    // fires once and would never be seen in that case.
    if (window.zaraz && window.zaraz.consent && window.zaraz.consent.APIReady) {
      start();
    } else {
      document.addEventListener("zarazConsentAPIReady", start, { once: true });
    }
  }

  // Material loads this in <head> via the template, so the body may not exist
  // yet — build() appends to it. Zaraz's event can also arrive before DOM ready.
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot, { once: true });
  } else {
    boot();
  }
})();
