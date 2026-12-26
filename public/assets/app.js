(function () {
  var state = { data: null, cat: "全部", q: "" };
  var CAT_CLASSES = ["text-bg-primary", "text-bg-success", "text-bg-info", "text-bg-warning", "text-bg-danger", "text-bg-secondary"];

  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function catClass(cat) {
    var idx = (state.data.categories || []).indexOf(cat);
    return CAT_CLASSES[(idx < 0 ? 0 : idx) % CAT_CLASSES.length];
  }

  function renderChips() {
    var cats = ["全部"].concat(state.data.categories || []);
    var box = document.getElementById("chips");
    box.innerHTML = "";
    cats.forEach(function (c) {
      var b = document.createElement("button");
      b.type = "button";
      b.className = "btn btn-sm rounded-pill " + (c === state.cat ? "btn-warning" : "btn-outline-secondary");
      b.textContent = c;
      b.addEventListener("click", function () {
        state.cat = c;
        renderChips();
        renderList();
      });
      box.appendChild(b);
    });
  }

  function renderList() {
    var list = document.getElementById("list");
    var empty = document.getElementById("empty");
    var mods = state.data.mods || [];
    var q = state.q.trim().toLowerCase();

    var hit = mods.filter(function (m) {
      if (state.cat !== "全部" && m.category !== state.cat) return false;
      if (!q) return true;
      var hay = [m.name, m.author, m.desc, (m.tags || []).join(" "), m.category].join(" ").toLowerCase();
      return hay.indexOf(q) >= 0;
    });

    list.innerHTML = hit.map(function (m, i) {
      var tags = (m.tags || []).map(function (t) {
        return '<span class="mod-tag">#' + esc(t) + "</span>";
      }).join(" ");
      var dl = "";
      if (m.downloads) dl = (m.downloads >= 1e6 ? (m.downloads / 1e6).toFixed(1) + "M" : Math.round(m.downloads / 1e3) + "k") + " 下载";
      var meta = [m.author ? "by " + m.author : "", m.size || "", dl].filter(Boolean).join(" · ");
      var srcBtn = m.source_url ? '<a class="btn btn-outline-secondary btn-sm flex-shrink-0" href="' + esc(m.source_url) + '" target="_blank" rel="noopener nofollow" title="源码"><i class="bi bi-code-slash"></i></a>' : "";
      var btn = m.url
        ? '<a class="btn btn-warning btn-sm fw-semibold flex-shrink-0" href="' + esc(m.url) + '" target="_blank" rel="noopener nofollow"><i class="bi bi-box-arrow-up-right me-1"></i>下载</a>'
        : '<span class="btn btn-outline-secondary btn-sm flex-shrink-0 disabled"><i class="bi bi-hourglass-split me-1"></i>待补</span>';
      var delay = (i % 6) * 50;

      return '<div class="col-12 col-md-6 col-lg-4" data-aos="fade-up" data-aos-delay="' + delay + '">'
        + '<article class="card mod-card h-100">'
        + '<div class="card-body d-flex flex-column">'
        + '<div class="d-flex align-items-start gap-2 mb-2">'
        + (m.icon ? '<img class="mod-icon" src="' + esc(m.icon) + '" alt="" width="40" height="40" loading="lazy">' : "")
        + '<h2 class="h6 fw-semibold mb-0 card-title">' + esc(m.name) + "</h2>"
        + (m.version ? '<span class="badge text-bg-secondary ms-auto flex-shrink-0">' + esc(m.version) + "</span>" : "")
        + "</div>"
        + '<div class="d-flex flex-wrap align-items-center gap-1 mb-2">'
        + '<span class="badge ' + catClass(m.category) + '">' + esc(m.category || "其他") + "</span>"
        + tags
        + "</div>"
        + '<p class="card-text small text-secondary mb-3">' + esc(m.desc || "") + "</p>"
        + '<div class="mt-auto d-flex align-items-center gap-2 pt-1">'
        + '<span class="mod-meta small text-truncate">' + esc(meta) + "</span>"
        + srcBtn
        + btn
        + "</div>"
        + "</div></article></div>";
    }).join("");

    empty.hidden = hit.length > 0;
    if (window.AOS) window.AOS.refreshHard();
  }

  document.addEventListener("DOMContentLoaded", function () {
    if (window.AOS) {
      window.AOS.init({ once: true, duration: 500, easing: "ease-out-cubic", offset: 40 });
    }
  });

  fetch("/mods.json")
    .then(function (r) { return r.json(); })
    .then(function (d) {
      state.data = d;
      if (d.site && d.site.name) {
        document.title = d.site.name;
        var h1 = document.querySelector(".hero h1");
        if (h1) h1.textContent = d.site.name;
      }
      var mc = document.getElementById("mod-count");
      var cc = document.getElementById("cat-count");
      if (mc) mc.textContent = (d.mods || []).length;
      if (cc) cc.textContent = (d.categories || []).length;
      renderChips();
      renderList();
    })
    .catch(function () {
      var empty = document.getElementById("empty");
      empty.hidden = false;
      empty.querySelector("p").textContent = "模组列表加载失败";
    });

  document.getElementById("q").addEventListener("input", function (e) {
    state.q = e.target.value;
    if (state.data) renderList();
  });
})();
