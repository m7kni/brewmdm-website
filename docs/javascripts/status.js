/* Fills in the component states on the status page from /status.json.
 *
 * The page is built saying "Unknown". A state replaces that only while a read
 * from the last minute backs it; a failed read puts "Unknown" back.
 */
(function () {
  "use strict";

  var WORDS = {
    up: ["ok", "■", "Working"],
    degraded: ["warn", "◆", "Some checks failing"],
    down: ["fail", "●", "Not answering"],
    unknown: ["unknown", "–", "Unknown"],
  };
  var REFRESH_MS = 60000;
  var TIMEOUT_MS = 10000;

  var cells = document.querySelectorAll("[data-status-component]");
  var note = document.querySelector("[data-status-read]");
  if (!cells.length || !note) return;

  function show(components, text) {
    cells.forEach(function (cell) {
      var name = components[cell.getAttribute("data-status-component")];
      var word = Object.hasOwn(WORDS, name) ? WORDS[name] : WORDS.unknown;
      cell.className = "brew-status brew-status--" + word[0];
      cell.textContent = word[1] + " " + word[2];
    });
    note.textContent = text;
  }

  var latest = 0;
  var paused = false;
  function refresh() {
    var mine = ++latest;
    fetch("/status.json", { cache: "no-store", signal: AbortSignal.timeout(TIMEOUT_MS) })
      .then(function (response) {
        if (!response.ok) throw new Error("status " + response.status);
        return response.json();
      })
      .then(function (body) {
        var readAt = new Date(body.readAt);
        if (isNaN(readAt)) throw new Error("no time");
        if (mine === latest) show(body.components, "Last read at " + readAt.toLocaleTimeString() + ".");
      })
      .catch(function () {
        if (mine === latest) show({}, "The checks could not be read just now. This page tries again every minute.");
      });
  }

  // A page left in the background keeps no state for the reader who returns.
  function returned() {
    if (paused) return;
    show({}, "Reading the checks.");
    refresh();
  }

  document.addEventListener("visibilitychange", function () {
    if (document.visibilityState === "visible") returned();
  });
  window.addEventListener("pageshow", function (event) {
    if (event.persisted) returned();
  });
  setInterval(function () {
    if (!paused && document.visibilityState === "visible") refresh();
  }, REFRESH_MS);

  // Nothing changes while paused, so no state stays up to age. Discard a read already under way.
  var pause = document.querySelector("[data-status-pause]");
  if (pause) {
    pause.hidden = false;
    pause.addEventListener("click", function () {
      paused = !paused;
      pause.textContent = paused ? "Resume updates" : "Pause updates";
      if (!paused) return returned();
      latest++;
      show({}, "Updates are paused. Resume them to read the checks.");
    });
  }
  show({}, "Reading the checks.");
  refresh();
})();
