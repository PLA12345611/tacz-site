(function () {
  var state = { data: null, cat: "全部", q: "" };

  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function renderChips() {
    var cats = ["全部"].concat(state.data.categories || []);
    var box = document.getElementById("chips");
    box.innerHTML = "";
    cats.forEach(function (c) {
      var b = document.createElement("button");
      b.className = "chip" + (c === state.cat ? " on" : "");
      b.type = "button";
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

    list.innerHTML = hit.map(function (m) {
      var tags = (m.tags || []).map(function (t) { return '<span class="tag">#' + esc(t) + "</span>"; }).join("");
      var meta = [m.author ? "by " + m.author : "", m.size || ""].filter(Boolean).join(" · ");
      var btn = m.url
        ? '<a class="btn" href="' + esc(m.url) + '" target="_blank" rel="noopener nofollow">下载 ↗</a>'
        : '<span class="btn pending">待补</span>';
      return '<article class="card">'
        + '<div class="card-head"><h2>' + esc(m.name) + "</h2>"
        + (m.version ? '<span class="ver">' + esc(m.version) + "</span>" : "") + "</div>"
        + '<p class="desc">' + esc(m.desc || "") + "</p>"
        + '<div class="tags">' + tags + "</div>"
        + '<div class="card-foot"><span class="meta">' + esc(meta) + "</span>" + btn + "</div>"
        + "</article>";
    }).join("");

    empty.hidden = hit.length > 0;
  }

  fetch("/mods.json")
    .then(function (r) { return r.json(); })
    .then(function (d) {
      state.data = d;
      document.title = d.site && d.site.name ? d.site.name : document.title;
      if (d.site && d.site.name) {
        var h1 = document.querySelector(".brand-text h1");
        if (h1) h1.textContent = d.site.name;
      }
      renderChips();
      renderList();
    })
    .catch(function () {
      document.getElementById("empty").hidden = false;
      document.getElementById("empty").textContent = "模组列表加载失败";
    });

  document.getElementById("q").addEventListener("input", function (e) {
    state.q = e.target.value;
    if (state.data) renderList();
  });
})();
