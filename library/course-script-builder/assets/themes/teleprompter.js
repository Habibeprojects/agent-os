/* teleprompter behaviour. Inlined by build_doc.py when the theme is selected.
   No dependencies, no network. Everything degrades to a static page. */

(function () {
  "use strict";

  var content = document.querySelector(".content");
  if (!content) return;

  var body = document.body;
  var wpm = parseInt(body.getAttribute("data-wpm"), 10) || 140;
  var MIN_WPM = 60;
  var MAX_WPM = 260;

  var CUE = /^\[\s*(show|gap|needs verify|cut|b-roll|broll)\b/i;
  var MARK_ONLY = /^\[\s*(pause|slow|beat)\s*\]$/i;
  var EMPHASIS = /^\[\s*emphasis\s*:\s*([^\]]*?)\s*\]$/i;
  var INLINE = /\[\s*(?:show|gap|needs verify|cut|pause|slow|beat|emphasis)\b[^\]]*\]/gi;

  // ---------------------------------------------------------------- markers

  function markerNode(raw) {
    var em = raw.match(EMPHASIS);
    if (em) {
      var strong = document.createElement("span");
      strong.className = "tp-em";
      strong.textContent = em[1];
      return strong;
    }
    var span = document.createElement("span");
    if (MARK_ONLY.test(raw)) {
      span.className = "tp-mark";
      span.textContent = raw.replace(/[\[\]]/g, "").trim();
      return span;
    }
    if (CUE.test(raw)) {
      span.className = "tp-cue";
      span.textContent = raw.replace(/^\[\s*/, "").replace(/\s*\]$/, "");
      return span;
    }
    return null;
  }

  // markers written as `[pause]` arrive wrapped in <code>
  var codes = Array.prototype.slice.call(content.querySelectorAll("code"));
  codes.forEach(function (el) {
    if (el.parentNode && el.parentNode.tagName === "PRE") return;
    var node = markerNode(el.textContent.trim());
    if (node) el.parentNode.replaceChild(node, el);
  });

  // bare markers sitting in running text
  var walker = document.createTreeWalker(content, NodeFilter.SHOW_TEXT, null);
  var texts = [];
  while (walker.nextNode()) texts.push(walker.currentNode);
  texts.forEach(function (node) {
    var parent = node.parentNode;
    if (!parent || parent.tagName === "PRE" || parent.classList.contains("tp-cue")) return;
    var value = node.nodeValue;
    if (value.indexOf("[") === -1) return;
    INLINE.lastIndex = 0;
    if (!INLINE.test(value)) return;
    INLINE.lastIndex = 0;
    var frag = document.createDocumentFragment();
    var last = 0;
    var m;
    while ((m = INLINE.exec(value)) !== null) {
      var made = markerNode(m[0]);
      if (!made) continue;
      if (m.index > last) frag.appendChild(document.createTextNode(value.slice(last, m.index)));
      frag.appendChild(made);
      last = m.index + m[0].length;
    }
    if (!frag.childNodes.length) return;
    if (last < value.length) frag.appendChild(document.createTextNode(value.slice(last)));
    parent.replaceChild(frag, node);
  });

  // --------------------------------------------------------------- sections

  var sections = [];
  var children = Array.prototype.slice.call(content.children);
  var current = null;
  children.forEach(function (node) {
    if (!current || /^H[123]$/.test(node.tagName)) {
      current = document.createElement("section");
      current.className = "tp-section";
      content.insertBefore(current, node);
      sections.push(current);
    }
    current.appendChild(node);
  });

  sections.forEach(function (sec) {
    var head = sec.querySelector("h1, h2, h3, h4");
    var title = head ? head.textContent.toLowerCase().replace(/^[^a-z]+/, "") : "";
    var kind = "beats";
    // anchored: "against the gap" in a beat title must not read as the GAPS section
    if (/^(production sidebar|source ledger|gaps?\b|notes for the edit|references|repurpose|slides)/.test(title)) kind = "production";
    else if (/^(hook|recap)\b/.test(title) || /word-for-word|verbatim/.test(title)) kind = "verbatim";
    sec.setAttribute("data-kind", kind);
    sec.setAttribute("data-title", head ? head.textContent.trim() : "");
    Array.prototype.slice.call(sec.children).forEach(function (el) {
      el.classList.add("tp-block");
    });
  });

  var blocks = Array.prototype.slice.call(content.querySelectorAll(".tp-block"));

  function spokenWords(el) {
    var clone = el.cloneNode(true);
    Array.prototype.slice.call(clone.querySelectorAll(".tp-cue")).forEach(function (n) {
      n.parentNode.removeChild(n);
    });
    var found = clone.textContent.match(/[A-Za-z0-9][A-Za-z0-9'’-]*/g);
    return found ? found.length : 0;
  }

  var totalWords = 0;
  sections.forEach(function (sec) {
    if (sec.getAttribute("data-kind") === "production") return;
    totalWords += spokenWords(sec);
  });
  if (totalWords < 20) totalWords = 20;

  // -------------------------------------------------------------------- hud

  body.classList.add("tp-js", "tp-hide-production");

  var guide = document.createElement("div");
  guide.className = "tp-guide";
  body.appendChild(guide);

  var hud = document.createElement("div");
  hud.className = "tp-hud";
  hud.innerHTML =
    '<button type="button" data-act="play">Play</button>' +
    '<span class="tp-status" data-el="status">paused</span>' +
    '<span><b class="tp-big" data-el="wpm">140</b> wpm</span>' +
    '<span>elapsed <b data-el="elapsed">0:00</b></span>' +
    '<span>left <b data-el="left">0:00</b></span>' +
    '<span><b data-el="pct">0%</b> of <b data-el="words">0</b> words</span>' +
    '<button type="button" data-act="prod">Production: hidden</button>' +
    '<button type="button" data-act="mirror">Mirror</button>' +
    '<span class="tp-hint">space play/pause &middot; up/down speed &middot; left/right section &middot; R restart &middot; M mirror &middot; F fullscreen &middot; P production</span>' +
    '<div class="tp-bar"><i data-el="bar"></i></div>';
  body.appendChild(hud);

  var toast = document.createElement("div");
  toast.className = "tp-toast";
  body.appendChild(toast);

  function el(name) {
    return hud.querySelector('[data-el="' + name + '"]');
  }

  var ui = {
    status: el("status"),
    wpm: el("wpm"),
    elapsed: el("elapsed"),
    left: el("left"),
    pct: el("pct"),
    words: el("words"),
    bar: el("bar"),
    play: hud.querySelector('[data-act="play"]'),
    prod: hud.querySelector('[data-act="prod"]')
  };
  ui.words.textContent = String(totalWords);

  var toastTimer = null;
  function flash(text) {
    toast.textContent = text;
    toast.classList.add("is-on");
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(function () {
      toast.classList.remove("is-on");
    }, 850);
  }

  // ----------------------------------------------------------------- engine

  var playing = false;
  var pos = window.pageYOffset || 0;
  var lastTs = null;
  var raf = null;
  var lastPaint = 0;

  function maxScroll() {
    var doc = document.documentElement;
    return Math.max(1, doc.scrollHeight - window.innerHeight);
  }

  function totalSeconds() {
    return (totalWords / wpm) * 60;
  }

  function pxPerSecond() {
    return maxScroll() / totalSeconds();
  }

  function clock(seconds) {
    if (!isFinite(seconds) || seconds < 0) seconds = 0;
    var m = Math.floor(seconds / 60);
    var s = Math.floor(seconds % 60);
    return m + ":" + (s < 10 ? "0" : "") + s;
  }

  function readLine() {
    return window.innerHeight * 0.35;
  }

  function paint() {
    var progress = Math.min(1, Math.max(0, pos / maxScroll()));
    var total = totalSeconds();
    ui.wpm.textContent = String(wpm);
    ui.elapsed.textContent = clock(progress * total);
    ui.left.textContent = clock((1 - progress) * total);
    ui.pct.textContent = Math.round(progress * 100) + "%";
    ui.bar.style.width = (progress * 100).toFixed(2) + "%";
    ui.status.textContent = playing ? "rolling" : "paused";
    ui.play.textContent = playing ? "Pause" : "Play";
    highlight();
  }

  var currentBlock = null;
  function highlight() {
    var line = readLine();
    var found = null;
    for (var i = 0; i < blocks.length; i++) {
      var b = blocks[i];
      if (!b.offsetParent && b.offsetHeight === 0) continue;
      var r = b.getBoundingClientRect();
      if (r.top <= line) found = b;
      else break;
    }
    if (found === currentBlock) return;
    if (currentBlock) {
      currentBlock.classList.remove("is-current");
      if (currentBlock.parentNode) currentBlock.parentNode.classList.remove("is-current");
    }
    currentBlock = found;
    if (currentBlock) {
      currentBlock.classList.add("is-current");
      if (currentBlock.parentNode) currentBlock.parentNode.classList.add("is-current");
    }
  }

  function frame(ts) {
    if (!playing) return;
    if (lastTs === null) lastTs = ts;
    var dt = (ts - lastTs) / 1000;
    lastTs = ts;
    if (dt > 0.5) dt = 0;
    pos += pxPerSecond() * dt;
    var limit = maxScroll();
    if (pos >= limit) {
      pos = limit;
      window.scrollTo(0, pos);
      pause();
      flash("end");
      return;
    }
    window.scrollTo(0, pos);
    if (ts - lastPaint > 120) {
      lastPaint = ts;
      paint();
    }
    raf = window.requestAnimationFrame(frame);
  }

  function play() {
    if (playing) return;
    playing = true;
    lastTs = null;
    pos = window.pageYOffset || 0;
    raf = window.requestAnimationFrame(frame);
    paint();
  }

  function pause() {
    playing = false;
    if (raf) window.cancelAnimationFrame(raf);
    raf = null;
    paint();
  }

  function toggle() {
    if (playing) pause();
    else play();
  }

  function goTo(y) {
    pos = Math.min(maxScroll(), Math.max(0, y));
    window.scrollTo(0, pos);
    lastTs = null;
    paint();
  }

  function setWpm(next) {
    wpm = Math.min(MAX_WPM, Math.max(MIN_WPM, next));
    body.setAttribute("data-wpm", String(wpm));
    paint();
    flash(wpm + " wpm");
  }

  function visibleSections() {
    var hidden = body.classList.contains("tp-hide-production");
    return sections.filter(function (s) {
      return !(hidden && s.getAttribute("data-kind") === "production");
    });
  }

  function topOf(node) {
    return node.getBoundingClientRect().top + (window.pageYOffset || 0);
  }

  function jump(direction) {
    var list = visibleSections();
    if (!list.length) return;
    var line = (window.pageYOffset || 0) + readLine();
    var index = 0;
    for (var i = 0; i < list.length; i++) {
      if (topOf(list[i]) <= line + 4) index = i;
    }
    var next = Math.min(list.length - 1, Math.max(0, index + direction));
    goTo(topOf(list[next]) - readLine() + 8);
    var title = list[next].getAttribute("data-title");
    if (title) flash(title.length > 34 ? title.slice(0, 34) + "..." : title);
  }

  function toggleProduction() {
    var hidden = body.classList.toggle("tp-hide-production");
    ui.prod.textContent = "Production: " + (hidden ? "hidden" : "shown");
    flash(hidden ? "production hidden" : "production shown");
    paint();
  }

  function toggleMirror() {
    var on = body.classList.toggle("tp-mirror");
    flash(on ? "mirrored" : "normal");
  }

  function toggleFullscreen() {
    var root = document.documentElement;
    try {
      if (document.fullscreenElement) {
        var exit = document.exitFullscreen();
        if (exit && exit.catch) exit.catch(function () {});
      } else if (root.requestFullscreen) {
        var enter = root.requestFullscreen();
        if (enter && enter.catch) enter.catch(function () {});
      }
    } catch (err) {
      /* fullscreen can be blocked; the page still works */
    }
  }

  // ------------------------------------------------------------------ input

  hud.addEventListener("click", function (e) {
    var button = e.target.closest ? e.target.closest("button") : null;
    if (!button) return;
    var act = button.getAttribute("data-act");
    if (act === "play") toggle();
    else if (act === "prod") toggleProduction();
    else if (act === "mirror") toggleMirror();
  });

  document.addEventListener("keydown", function (e) {
    var tag = e.target && e.target.tagName;
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
    if (e.ctrlKey || e.altKey || e.metaKey) return;
    var k = e.key;
    if (k === " " || k === "Spacebar" || k === "Space") {
      e.preventDefault();
      toggle();
    } else if (k === "ArrowUp") {
      e.preventDefault();
      setWpm(wpm + 5);
    } else if (k === "ArrowDown") {
      e.preventDefault();
      setWpm(wpm - 5);
    } else if (k === "ArrowLeft" || k === "[") {
      e.preventDefault();
      jump(-1);
    } else if (k === "ArrowRight" || k === "]") {
      e.preventDefault();
      jump(1);
    } else if (k === "r" || k === "R") {
      e.preventDefault();
      pause();
      goTo(0);
      flash("restart");
    } else if (k === "m" || k === "M") {
      toggleMirror();
    } else if (k === "f" || k === "F") {
      toggleFullscreen();
    } else if (k === "p" || k === "P") {
      toggleProduction();
    }
  });

  window.addEventListener("scroll", function () {
    var y = window.pageYOffset || 0;
    if (Math.abs(y - pos) > 4) {
      pos = y;
      if (!playing) paint();
    }
  }, { passive: true });

  window.addEventListener("resize", function () {
    paint();
  });

  document.addEventListener("visibilitychange", function () {
    if (document.hidden && playing) pause();
  });

  ui.wpm.textContent = String(wpm);
  paint();
})();
