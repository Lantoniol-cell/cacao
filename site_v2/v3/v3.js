/* V3 : graphiques et outils interactifs (SVG, sans bibliotheque externe).
   Donnees : window.V3P (prevision courante, assets/donnees_prevision.js), window.V3D (resultats, assets/donnees_*.js). */
(function () {
  "use strict";
  var EN = (document.documentElement.lang || "fr").slice(0, 2) === "en";
  var tr = function (fr, en) { return EN ? en : fr; };
  var LOC = EN ? "en-US" : "fr-FR";
  var NS = "http://www.w3.org/2000/svg";
  var C = { brun: "#9a5528", clair: "#c69a78", encre: "#22201d", gris: "#5f5a52", ligne: "#e3dfd8", bleu: "#2f6690", vert: "#3d7a4f", rouge: "#a23b2a" };
  var HC = { "1": "#c69a78", "5": "#9a5528", "20": "#2f6690" };

  function nf(x, d) { return x == null || isNaN(x) ? "–" : Number(x).toLocaleString(LOC, { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0 }); }
  function pc(x, d) { return x == null || isNaN(x) ? "–" : (100 * x).toLocaleString(LOC, { minimumFractionDigits: d == null ? 1 : d, maximumFractionDigits: d == null ? 1 : d }) + (EN ? "%" : "\u202f%"); }
  function sg(x, d) { return (x > 0 ? "+" : x < 0 ? "\u2212" : "") + pc(Math.abs(x), d); }
  function dt(s) { var p = s.split("-"); return new Date(+p[0], +p[1] - 1, +p[2]); }
  function dfmt(s) { if (s == null || s === "") return "–"; var d = typeof s === "string" ? dt(s) : s; return d.toLocaleDateString(LOC, { day: "numeric", month: "short", year: "numeric" }); }
  function el(tag, at, parent) {
    var e = document.createElementNS(NS, tag);
    for (var k in at) e.setAttribute(k, at[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  function txt(parent, x, y, s, at) { var t = el("text", Object.assign({ x: x, y: y }, at || {}), parent); t.textContent = s; return t; }
  function lin(d0, d1, r0, r1) { var f = function (v) { return r0 + (v - d0) / (d1 - d0 || 1) * (r1 - r0); }; f.inv = function (p) { return d0 + (p - r0) / (r1 - r0) * (d1 - d0); }; return f; }
  function ticks(a, b, n) {
    var st = Math.pow(10, Math.floor(Math.log10((b - a) / n))), e = (b - a) / n / st;
    st *= e > 5 ? 10 : e > 2 ? 5 : e > 1 ? 2 : 1;
    var t = [], v = Math.ceil(a / st) * st;
    for (; v <= b + 1e-9; v += st) t.push(+v.toFixed(10));
    return t;
  }
  function svgBox(host, w, h, titre) {
    host.innerHTML = "";
    var s = el("svg", { viewBox: "0 0 " + w + " " + h, role: "img", "aria-label": titre || "" }, host);
    var tip = document.createElement("div"); tip.className = "v3-tip"; host.appendChild(tip);
    return { svg: s, tip: tip };
  }
  function montrerTip(host, tip, html, x, y) {
    tip.innerHTML = html; tip.style.display = "block";
    var r = host.getBoundingClientRect(), w = tip.offsetWidth;
    var px = x * r.width / host.firstChild.viewBox.baseVal.width, py = y * r.height / host.firstChild.viewBox.baseVal.height;
    tip.style.left = Math.max(0, Math.min(r.width - w, px + 12)) + "px"; tip.style.top = Math.max(0, py - 10) + "px";
  }
  function cacher(tip) { tip.style.display = "none"; }
  function axeY(g, y, t, x0, x1, f) { t.forEach(function (v) { el("line", { x1: x0, x2: x1, y1: y(v), y2: y(v), stroke: C.ligne }, g); txt(g, x0 - 6, y(v) + 4, f(v), { "text-anchor": "end" }); }); }
  function segmente(host, choix, actif, cb) {
    var d = document.createElement("div"); d.className = "v3-seg"; d.setAttribute("role", "group");
    choix.forEach(function (c) {
      var b = document.createElement("button"); b.type = "button"; b.textContent = c[1]; b.setAttribute("aria-pressed", c[0] === actif);
      b.onclick = function () { d.querySelectorAll("button").forEach(function (x) { x.setAttribute("aria-pressed", "false"); }); b.setAttribute("aria-pressed", "true"); cb(c[0]); };
      d.appendChild(b);
    });
    host.appendChild(d); return d;
  }

  /* ---------- outils sur la distribution prevue ---------- */
  var TAUS = []; for (var i = 1; i < 200; i++) TAUS.push(i / 200);
  function cdf(q, v) { // P(X <= v) a partir de 199 quantiles
    if (v <= q[0]) return 0.005 * Math.max(0, 1 - (q[0] - v) / Math.abs(q[0] || 1));
    if (v >= q[q.length - 1]) return 1 - 0.005 * Math.max(0, 1 - (v - q[q.length - 1]) / Math.abs(q[q.length - 1] || 1));
    for (var k = 1; k < q.length; k++) if (v <= q[k]) return TAUS[k - 1] + (v - q[k - 1]) / (q[k] - q[k - 1] || 1e-12) * (TAUS[k] - TAUS[k - 1]);
    return 1;
  }
  function densite(q, p0, pas) { // densite du prix : differences finies sur la grille de quantiles, puis lissage
    var pts = []; pas = pas || 10;
    for (var k = pas; k < q.length; k += 2) {
      var a = p0 * Math.exp(q[k - pas]), b = p0 * Math.exp(q[k]);
      pts.push([(a + b) / 2, (TAUS[k] - TAUS[k - pas]) / Math.max(b - a, 1e-9)]);
    }
    return pts.map(function (p, i) { var s = 0, n = 0; for (var j = Math.max(0, i - 3); j <= Math.min(pts.length - 1, i + 3); j++) { s += pts[j][1]; n++; } return [p[0], s / n]; });
  }

  /* ---------- 1. eventail des prix ---------- */
  function eventail(host) {
    var P = window.V3P; if (!P) return;
    var ctrl = document.createElement("div"); ctrl.className = "v3-controles"; host.before(ctrl);
    var etat = { hist: 130, hmax: 20 };
    var l1 = document.createElement("label"); l1.textContent = tr("Historique :", "History:"); ctrl.appendChild(l1);
    segmente(ctrl, [[65, tr("3 mois", "3 months")], [130, tr("6 mois", "6 months")], [260, tr("1 an", "1 year")], [780, tr("3 ans", "3 years")]], 130, function (v) { etat.hist = v; dessin(); });
    var l2 = document.createElement("label"); l2.textContent = tr("Horizons affichés :", "Horizons shown:"); ctrl.appendChild(l2);
    segmente(ctrl, [[1, tr("1 séance", "1 session")], [5, tr("jusqu'à 5", "up to 5")], [20, tr("jusqu'à 20", "up to 20")]], 20, function (v) { etat.hmax = v; dessin(); });
    function dessin() {
      var W = 760, H = 360, m = { g: 58, d: 70, h: 14, b: 34 };
      var o = svgBox(host, W, H, tr("Éventail des prix futurs du cacao", "Fan chart of future cocoa prices")), s = o.svg;
      var n = P.historique.prix.length, d0 = Math.max(0, n - etat.hist);
      var hd = P.historique.dates.slice(d0), hp = P.historique.prix.slice(d0);
      var hs = ["1", "5", "20"].filter(function (h) { return +h <= etat.hmax; });
      var xs = hd.map(dt), ref = dt(P.date_reference);
      var fins = hs.map(function (h) { return dt(P.horizons[h].echeance_estimee); });
      var xmax = new Date(Math.max.apply(null, fins.concat([ref]))); xmax = new Date(xmax.getTime() + (xmax - xs[0]) * .02);
      var lo = Math.min.apply(null, hp), hi = Math.max.apply(null, hp);
      hs.forEach(function (h) { lo = Math.min(lo, P.horizons[h].prix_quantiles["0.025"]); hi = Math.max(hi, P.horizons[h].prix_quantiles["0.975"]); });
      var pad = (hi - lo) * .06; lo -= pad; hi += pad;
      var x = lin(xs[0].getTime(), xmax.getTime(), m.g, W - m.d), y = lin(lo, hi, H - m.b, m.h);
      var g = el("g", {}, s);
      axeY(g, y, ticks(lo, hi, 5), m.g, W - m.d, function (v) { return nf(v); });
      var nb = 6, t0 = xs[0].getTime(), t1 = xmax.getTime();
      for (var k = 0; k <= nb; k++) { var tt = new Date(t0 + (t1 - t0) * k / nb); txt(g, x(tt.getTime()), H - m.b + 18, tt.toLocaleDateString(LOC, { month: "short", year: "2-digit" }), { "text-anchor": "middle" }); }
      txt(g, 4, m.h + 2, "$/t", { "font-size": 10 });
      // bandes : relient le prix de reference aux quantiles des horizons evalues (aucune valeur entre deux horizons n'est calculee)
      var px = [x(ref.getTime())].concat(fins.map(function (f) { return x(f.getTime()); }));
      var P0 = P.prix_reference;
      [["0.025", "0.975", "var(--v3-fan1)"], ["0.100", "0.900", "var(--v3-fan2)"], ["0.250", "0.750", "var(--v3-fan3)"]].forEach(function (b) {
        var haut = [P0].concat(hs.map(function (h) { return P.horizons[h].prix_quantiles[b[1]]; }));
        var bas = [P0].concat(hs.map(function (h) { return P.horizons[h].prix_quantiles[b[0]]; }));
        var dpath = px.map(function (v, i) { return (i ? "L" : "M") + v + "," + y(haut[i]); }).join("") + px.slice().reverse().map(function (v, i) { return "L" + v + "," + y(bas[bas.length - 1 - i]); }).join("") + "Z";
        el("path", { d: dpath, fill: b[2], stroke: "none" }, g);
      });
      el("path", { d: px.map(function (v, i) { return (i ? "L" : "M") + v + "," + y(P0); }).join(""), stroke: C.brun, "stroke-dasharray": "4 3", "stroke-width": 1.5, fill: "none" }, g);
      el("path", { d: xs.map(function (d, i) { return (i ? "L" : "M") + x(d.getTime()).toFixed(1) + "," + y(hp[i]).toFixed(1); }).join(""), stroke: C.encre, "stroke-width": 1.6, fill: "none" }, g);
      el("circle", { cx: x(ref.getTime()), cy: y(P0), r: 4, fill: C.brun }, g);
      hs.forEach(function (h, i) {
        var q = P.horizons[h].prix_quantiles, xv = px[i + 1];
        el("line", { x1: xv, x2: xv, y1: y(q["0.025"]), y2: y(q["0.975"]), stroke: C.brun, "stroke-width": 1 }, g);
        el("circle", { cx: xv, cy: y(q["0.500"]), r: 3.5, fill: "#fff", stroke: C.brun, "stroke-width": 1.5 }, g);
        txt(g, xv + 5, y(q["0.975"]) - 4, "+" + h, { "font-size": 10.5, fill: C.brun });
      });
      // interaction
      var curs = el("line", { y1: m.h, y2: H - m.b, stroke: "#b9b2a6", "stroke-dasharray": "2 2", visibility: "hidden" }, g);
      var zone = el("rect", { x: m.g, y: m.h, width: W - m.g - m.d, height: H - m.h - m.b, fill: "transparent" }, s);
      function survol(ev) {
        var r = s.getBoundingClientRect(), vx = (ev.clientX - r.left) * W / r.width;
        var best = null, bd = 1e9;
        hs.forEach(function (h, i) { var dd = Math.abs(px[i + 1] - vx); if (dd < bd && dd < 18) { bd = dd; best = h; } });
        if (best) {
          var q = P.horizons[best].prix_quantiles;
          curs.setAttribute("x1", px[hs.indexOf(best) + 1]); curs.setAttribute("x2", px[hs.indexOf(best) + 1]); curs.setAttribute("visibility", "visible");
          montrerTip(host, o.tip, "<b>" + tr("Horizon ", "Horizon ") + best + tr(" séance(s)", " session(s)") + "</b> · " + dfmt(P.horizons[best].echeance_estimee) + tr(" (estimée)", " (estimated)") +
            "<br>" + tr("Médiane ", "Median ") + nf(q["0.500"]) + " $/t<br>50 % : " + nf(q["0.250"]) + " – " + nf(q["0.750"]) + "<br>80 % : " + nf(q["0.100"]) + " – " + nf(q["0.900"]) +
            "<br>95 % : " + nf(q["0.025"]) + " – " + nf(q["0.975"]), vx, y(q["0.900"]));
          return;
        }
        var t = x.inv(vx), j = 0, bt = 1e15;
        xs.forEach(function (d, i) { var e = Math.abs(d.getTime() - t); if (e < bt) { bt = e; j = i; } });
        if (vx > x(ref.getTime()) + 3) { cacher(o.tip); curs.setAttribute("visibility", "hidden"); return; }
        curs.setAttribute("x1", x(xs[j].getTime())); curs.setAttribute("x2", x(xs[j].getTime())); curs.setAttribute("visibility", "visible");
        montrerTip(host, o.tip, "<b>" + dfmt(hd[j]) + "</b><br>" + tr("Clôture ", "Close ") + nf(hp[j]) + " $/t", vx, y(hp[j]));
      }
      zone.addEventListener("mousemove", survol); zone.addEventListener("mouseleave", function () { cacher(o.tip); curs.setAttribute("visibility", "hidden"); });
    }
    dessin();
  }

  /* ---------- 2. distributions comparees ---------- */
  function distributions(host) {
    var P = window.V3P; if (!P) return;
    var ctrl = document.createElement("div"); ctrl.className = "v3-controles"; host.before(ctrl);
    var etat = { hs: { "1": true, "5": true, "20": true }, mode: "dep" };
    var lm = document.createElement("label"); lm.textContent = tr("Afficher :", "Show:"); ctrl.appendChild(lm);
    segmente(ctrl, [["dep", tr("probabilité de dépassement", "exceedance probability")], ["dens", tr("densité", "density")]], "dep", function (v) { etat.mode = v; dessin(); });
    var lab = document.createElement("label"); lab.textContent = tr("Comparer :", "Compare:"); ctrl.appendChild(lab);
    ["1", "5", "20"].forEach(function (h) {
      var l = document.createElement("label"); l.style.color = C.encre;
      var c = document.createElement("input"); c.type = "checkbox"; c.checked = true; c.onchange = function () { etat.hs[h] = c.checked; dessin(); };
      l.appendChild(c); l.appendChild(document.createTextNode(" " + h + tr(" séance", " session") + (h === "1" ? "" : "s"))); ctrl.appendChild(l);
    });
    function dessin() {
      var W = 760, H = 300, m = { g: 50, d: 20, h: 14, b: 34 }, P0 = P.prix_reference;
      var o = svgBox(host, W, H, tr("Distributions des prix prévus", "Forecast price distributions")), s = o.svg, g = el("g", {}, s);
      var hs = ["1", "5", "20"].filter(function (h) { return etat.hs[h]; }); if (!hs.length) return;
      var lo = 1e9, hi = 0, dm = 0, D = {}, dep = etat.mode === "dep";
      hs.forEach(function (h) {
        var q = P.horizons[h].quantiles_log; lo = Math.min(lo, P0 * Math.exp(q[4])); hi = Math.max(hi, P0 * Math.exp(q[194]));
        D[h] = dep ? q.map(function (v, i) { return [P0 * Math.exp(v), 1 - TAUS[i]]; }) : densite(q, P0);
        if (!dep) D[h].forEach(function (p) { dm = Math.max(dm, p[1]); });
      });
      var x = lin(lo, hi, m.g, W - m.d), y = dep ? lin(0, 1, H - m.b, m.h) : lin(0, dm * 1.08, H - m.b, m.h);
      ticks(lo, hi, 7).forEach(function (v) { el("line", { x1: x(v), x2: x(v), y1: m.h, y2: H - m.b, stroke: C.ligne }, g); txt(g, x(v), H - m.b + 16, nf(v), { "text-anchor": "middle" }); });
      if (dep) axeY(g, y, [0, .25, .5, .75, 1], m.g, W - m.d, function (v) { return pc(v, 0); });
      txt(g, W - m.d, H - 4, tr("prix à l'échéance ($/t)", "price at the horizon ($/t)"), { "text-anchor": "end", "font-size": 10 });
      if (dep) txt(g, m.g, m.h - 2, tr("probabilité que le prix finisse au-dessus", "probability that the price ends above"), { "font-size": 10 });
      el("line", { x1: x(P0), x2: x(P0), y1: m.h, y2: H - m.b, stroke: C.encre, "stroke-dasharray": "3 3" }, g);
      txt(g, x(P0) + 4, m.h + 10, tr("prix de référence ", "reference price ") + nf(P0), { "font-size": 10.5, fill: C.encre });
      hs.forEach(function (h) {
        var pts = D[h].filter(function (p) { return p[0] >= lo && p[0] <= hi; }), col = HC[h];
        if (dep) el("path", { d: "M" + pts.map(function (p) { return x(p[0]).toFixed(1) + "," + y(p[1]).toFixed(1); }).join("L"), fill: "none", stroke: col, "stroke-width": 2.2 }, g);
        else el("path", { d: "M" + x(pts[0][0]) + "," + y(0) + pts.map(function (p) { return "L" + x(p[0]).toFixed(1) + "," + y(p[1]).toFixed(1); }).join("") + "L" + x(pts[pts.length - 1][0]) + "," + y(0) + "Z", fill: col, "fill-opacity": .12, stroke: col, "stroke-width": 2 }, g);
        var q = P.horizons[h].prix_quantiles;
        [["0.100", .5], ["0.900", .5], ["0.500", 1]].forEach(function (z) { el("line", { x1: x(q[z[0]]), x2: x(q[z[0]]), y1: H - m.b, y2: H - m.b - 8, stroke: col, "stroke-width": 2, opacity: z[1] }, g); });
      });
      var zone = el("rect", { x: m.g, y: m.h, width: W - m.g - m.d, height: H - m.h - m.b, fill: "transparent" }, s);
      zone.addEventListener("mousemove", function (ev) {
        var r = s.getBoundingClientRect(), vx = (ev.clientX - r.left) * W / r.width, v = x.inv(vx), lv = Math.log(v / P0);
        var html = "<b>" + nf(v) + " $/t</b> (" + sg(v / P0 - 1) + ")";
        hs.forEach(function (h) { var F = cdf(P.horizons[h].quantiles_log, lv); html += "<br>" + h + tr(" s. : P(prix > seuil) ", " s.: P(price > level) ") + pc(1 - F) + tr(", P(prix < seuil) ", ", P(price < level) ") + pc(F); });
        montrerTip(host, o.tip, html, vx, 40);
      });
      zone.addEventListener("mouseleave", function () { cacher(o.tip); });
    }
    dessin();
  }

  /* ---------- 3. calculateur ---------- */
  function calculateur(host) {
    var P = window.V3P; if (!P) return;
    var P0 = P.prix_reference;
    host.innerHTML = '<div class="v3-controles">' +
      '<label for="v3c-h">' + tr("Horizon", "Horizon") + '</label><select id="v3c-h"><option value="1">1 ' + tr("séance", "session") + '</option><option value="5">5 ' + tr("séances", "sessions") + '</option><option value="20" selected>20 ' + tr("séances", "sessions") + '</option></select>' +
      '<label for="v3c-k">' + tr("Prix cible ($/t)", "Target price ($/t)") + '</label><input id="v3c-k" type="number" step="10" min="100">' +
      '<label for="v3c-p">' + tr("ou variation (%)", "or change (%)") + '</label><input id="v3c-p" type="number" step="0.5">' +
      '<span class="v3-seg" role="group"><button type="button" id="v3c-up" aria-pressed="true">' + tr("Seuil au-dessus", "Level above") + '</button><button type="button" id="v3c-dn" aria-pressed="false">' + tr("Seuil en dessous", "Level below") + '</button></span></div>' +
      '<div class="v3-resultats" aria-live="polite"></div><div class="v3-graph" id="v3c-g"></div><p class="v3-source" id="v3c-note"></p>';
    var H = host.querySelector("#v3c-h"), K = host.querySelector("#v3c-k"), Pc = host.querySelector("#v3c-p"), out = host.querySelector(".v3-resultats");
    var bu = host.querySelector("#v3c-up"), bd = host.querySelector("#v3c-dn");
    var pct = 10;
    function sens(up) { bu.setAttribute("aria-pressed", up); bd.setAttribute("aria-pressed", !up); }
    function majK() { K.value = Math.round(P0 * (1 + pct / 100)); Pc.value = pct; sens(pct >= 0); calc(); }
    K.oninput = function () { var k = +K.value; if (k > 0) { pct = (k / P0 - 1) * 100; Pc.value = pct.toFixed(1); sens(pct >= 0); calc(); } };
    Pc.oninput = function () { if (Pc.value !== "") { pct = +Pc.value; K.value = Math.round(P0 * (1 + pct / 100)); sens(pct >= 0); calc(); } };
    bu.onclick = function () { pct = Math.abs(pct) || 5; majK(); };
    bd.onclick = function () { pct = -(Math.abs(pct) || 5); majK(); };
    H.onchange = calc;
    function calc() {
      var h = H.value, z = P.horizons[h], k = +K.value, lk = Math.log(k / P0), F = cdf(z.quantiles_log, lk);
      var a = Math.abs(lk), pAbs = (1 - cdf(z.quantiles_log, a)) + cdf(z.quantiles_log, -a);
      var touche = lk >= 0 ? 1 - cdf(z.max_sim, lk) : cdf(z.min_sim, lk);
      touche = Math.max(touche, lk >= 0 ? 1 - F : F);
      out.innerHTML =
        "<div><b>" + pc(1 - F) + "</b><span>" + tr("terminer au-dessus de ", "end above ") + nf(k) + tr(" $/t à l'échéance", " $/t at the horizon") + "</span></div>" +
        "<div><b>" + pc(F) + "</b><span>" + tr("terminer en dessous de ", "end below ") + nf(k) + tr(" $/t à l'échéance", " $/t at the horizon") + "</span></div>" +
        "<div><b>" + pc(touche) + "</b><span>" + tr("toucher ", "touch ") + nf(k) + tr(" $/t au moins une fois pendant les ", " $/t at least once during the next ") + h + tr(" séance(s) (expérimental)", " session(s) (experimental)") + "</span></div>" +
        "<div><b>" + pc(pAbs) + "</b><span>" + tr("variation de plus de ", "move of more than ") + pc(a < 1e-9 ? 0 : Math.exp(a) - 1) + tr(" dans un sens ou dans l'autre, à l'échéance", " in either direction, at the horizon") + "</span></div>";
      host.querySelector("#v3c-note").innerHTML = tr("Échéance estimée : ", "Estimated horizon date: ") + dfmt(z.echeance_estimee) + tr(". Prix de référence : ", ". Reference price: ") + nf(P0) + " $/t (" + dfmt(P.date_reference) + "). " +
        tr("Probabilités issues de la distribution prévue (moteur HAR, forme FHS), centrée sur le prix de référence : aucune tendance n'est supposée. La probabilité de toucher le seuil vient d'une simulation de séances (hauts et bas) dont l'échelle a été corrigée après observation des résultats : à lire comme un ordre de grandeur expérimental. Loin du prix actuel, cette simulation de chocs journaliers a des queues plus fines que la distribution du moteur : la probabilité de toucher est alors ramenée au minimum logique, celle de finir au-delà, et elle est probablement sous-estimée.",
          "Probabilities come from the forecast distribution (HAR engine, FHS shape), centred on the reference price: no trend is assumed. The touch probability comes from a simulation of sessions (highs and lows) whose scale was corrected after the results were seen: read it as an experimental order of magnitude. Far from the current price, this simulation of daily shocks has thinner tails than the engine's distribution: the touch probability is then raised to its logical minimum, the probability of ending beyond, and is probably underestimated.");
      // graphique
      var W = 760, Hh = 230, m = { g: 40, d: 20, h: 10, b: 30 }, q = z.quantiles_log;
      var gh = host.querySelector("#v3c-g"), o = svgBox(gh, W, Hh, tr("Distribution et seuil choisi", "Distribution and chosen level")), s = o.svg, g = el("g", {}, s);
      var pts = densite(q, P0), lo = Math.min(pts[0][0], k * .98), hi = Math.max(pts[pts.length - 1][0], k * 1.02), dm = 0;
      pts.forEach(function (p) { dm = Math.max(dm, p[1]); });
      var x = lin(lo, hi, m.g, W - m.d), y = lin(0, dm * 1.1, Hh - m.b, m.h);
      ticks(lo, hi, 7).forEach(function (v) { el("line", { x1: x(v), x2: x(v), y1: m.h, y2: Hh - m.b, stroke: C.ligne }, g); txt(g, x(v), Hh - m.b + 16, nf(v), { "text-anchor": "middle" }); });
      var cote = pts.filter(function (p) { return lk >= 0 ? p[0] >= k : p[0] <= k; });
      if (cote.length) el("path", { d: "M" + x(cote[0][0]) + "," + y(0) + cote.map(function (p) { return "L" + x(p[0]) + "," + y(p[1]); }).join("") + "L" + x(cote[cote.length - 1][0]) + "," + y(0) + "Z", fill: C.brun, "fill-opacity": .28 }, g);
      el("path", { d: "M" + pts.map(function (p) { return x(p[0]).toFixed(1) + "," + y(p[1]).toFixed(1); }).join("L"), fill: "none", stroke: C.brun, "stroke-width": 2 }, g);
      el("line", { x1: x(k), x2: x(k), y1: m.h, y2: Hh - m.b, stroke: C.rouge, "stroke-width": 2 }, g);
      txt(g, x(k) + (lk >= 0 ? 5 : -5), m.h + 12, tr("seuil ", "level ") + nf(k), { "text-anchor": lk >= 0 ? "start" : "end", fill: C.rouge, "font-size": 11 });
      el("line", { x1: x(P0), x2: x(P0), y1: m.h, y2: Hh - m.b, stroke: C.encre, "stroke-dasharray": "3 3" }, g);
    }
    majK();
  }

  /* ---------- 4. courbes generiques (series de probabilite) ---------- */
  function courbe(host, series, opt) {
    var W = 760, H = opt.h || 280, m = { g: 46, d: 16, h: 12, b: 30 };
    var o = svgBox(host, W, H, opt.titre), s = o.svg, g = el("g", {}, s);
    var dates = series[0].x.map(dt), t0 = dates[0].getTime(), t1 = dates[dates.length - 1].getTime();
    var x = lin(t0, t1, m.g, W - m.d), y = lin(opt.ymin || 0, opt.ymax || 1, H - m.b, m.h);
    axeY(g, y, ticks(opt.ymin || 0, opt.ymax || 1, 5), m.g, W - m.d, opt.fy || function (v) { return pc(v, 0); });
    for (var a = dates[0].getFullYear(); a <= dates[dates.length - 1].getFullYear(); a += opt.pasAn || 2) { var tt = new Date(a, 0, 1).getTime(); if (tt >= t0) txt(g, x(tt), H - m.b + 16, a, { "text-anchor": "middle" }); }
    if (opt.fond) { opt.fond.forEach(function (v, i) { if (v && i < dates.length - 1) el("rect", { x: x(dates[i].getTime()), width: Math.max(1, x(dates[i + 1].getTime()) - x(dates[i].getTime())), y: m.h, height: H - m.h - m.b, fill: "#ece5da" }, g); }); }
    series.forEach(function (se) { el("path", { d: se.y.map(function (v, i) { return (i ? "L" : "M") + x(dates[i].getTime()).toFixed(1) + "," + y(v).toFixed(1); }).join(""), fill: "none", stroke: se.c, "stroke-width": se.w || 1.6, "stroke-dasharray": se.dash || "" }, g); });
    var curs = el("line", { y1: m.h, y2: H - m.b, stroke: "#b9b2a6", visibility: "hidden" }, g);
    var zone = el("rect", { x: m.g, y: m.h, width: W - m.g - m.d, height: H - m.h - m.b, fill: "transparent" }, s);
    zone.addEventListener("mousemove", function (ev) {
      var r = s.getBoundingClientRect(), vx = (ev.clientX - r.left) * W / r.width, t = x.inv(vx), j = 0, bt = 1e15;
      dates.forEach(function (d, i) { var e = Math.abs(d.getTime() - t); if (e < bt) { bt = e; j = i; } });
      curs.setAttribute("x1", x(dates[j].getTime())); curs.setAttribute("x2", x(dates[j].getTime())); curs.setAttribute("visibility", "visible");
      montrerTip(host, o.tip, "<b>" + dfmt(series[0].x[j]) + "</b>" + series.map(function (se) { return "<br>" + se.n + " : " + (opt.fy || function (v) { return pc(v); })(se.y[j]); }).join("") + (opt.fond ? "<br>" + (opt.fond[j] ? tr("épisode observé ensuite", "episode observed afterwards") : tr("pas d'épisode ensuite", "no episode afterwards")) : ""), vx, 30);
    });
    zone.addEventListener("mouseleave", function () { cacher(o.tip); curs.setAttribute("visibility", "hidden"); });
  }

  function calibration(host, groupes) {
    var W = 420, H = 340, m = { g: 46, d: 14, h: 12, b: 40 };
    var o = svgBox(host, W, H, tr("Calibration", "Calibration")), s = o.svg, g = el("g", {}, s);
    var x = lin(0, 1, m.g, W - m.d), y = lin(0, 1, H - m.b, m.h);
    axeY(g, y, [0, .2, .4, .6, .8, 1], m.g, W - m.d, function (v) { return pc(v, 0); });
    [0, .2, .4, .6, .8, 1].forEach(function (v) { txt(g, x(v), H - m.b + 16, pc(v, 0), { "text-anchor": "middle" }); });
    txt(g, (m.g + W - m.d) / 2, H - 6, tr("probabilité prévue (déciles)", "forecast probability (deciles)"), { "text-anchor": "middle", "font-size": 10.5 });
    el("line", { x1: x(0), y1: y(0), x2: x(1), y2: y(1), stroke: "#b9b2a6", "stroke-dasharray": "4 3" }, g);
    groupes.forEach(function (gr) {
      el("path", { d: gr.p.map(function (p, i) { return (i ? "L" : "M") + x(p[0]) + "," + y(p[1]); }).join(""), fill: "none", stroke: gr.c, "stroke-width": 2 }, g);
      gr.p.forEach(function (p) {
        var c = el("circle", { cx: x(p[0]), cy: y(p[1]), r: 4.5, fill: gr.c, stroke: "#fff", "stroke-width": 1.5 }, g);
        c.addEventListener("mouseenter", function () { montrerTip(host, o.tip, "<b>" + gr.n + "</b><br>" + tr("prévu ", "forecast ") + pc(p[0]) + "<br>" + tr("observé ", "observed ") + pc(p[1]) + "<br>n = " + nf(p[2]), x(p[0]), y(p[1])); });
        c.addEventListener("mouseleave", function () { cacher(o.tip); });
      });
    });
  }

  function barres(host, items, opt) { // items: {n, v, c, info}
    var W = 760, lh = 26, m = { g: opt.marge || 250, d: 70, h: 8, b: 26 }, H = m.h + m.b + lh * items.length;
    if (opt.f === "nb") opt.f = function (v, d) { return nf(v, 2); };
    var o = svgBox(host, W, H, opt.titre), s = o.svg, g = el("g", {}, s);
    var lo = Math.min(0, opt.min != null ? opt.min : Math.min.apply(null, items.map(function (i) { return i.v; })));
    var hi = Math.max(0, opt.max != null ? opt.max : Math.max.apply(null, items.map(function (i) { return i.v; })));
    var x = lin(lo, hi, m.g, W - m.d);
    ticks(lo, hi, 5).forEach(function (v) { el("line", { x1: x(v), x2: x(v), y1: m.h, y2: H - m.b, stroke: C.ligne }, g); txt(g, x(v), H - m.b + 16, (opt.f || pc)(v, 0), { "text-anchor": "middle" }); });
    el("line", { x1: x(0), x2: x(0), y1: m.h, y2: H - m.b, stroke: C.encre }, g);
    items.forEach(function (it, i) {
      var yy = m.h + i * lh;
      txt(g, m.g - 8, yy + lh / 2 + 4, it.n, { "text-anchor": "end", fill: C.encre, "font-size": 11.5 });
      var r = el("rect", { x: Math.min(x(0), x(it.v)), y: yy + 5, width: Math.max(1, Math.abs(x(it.v) - x(0))), height: lh - 10, fill: it.c || C.brun, rx: 2 }, g);
      txt(g, it.v >= 0 ? x(it.v) + 5 : x(it.v) - 5, yy + lh / 2 + 4, (opt.f || pc)(it.v, 1), { "text-anchor": it.v >= 0 ? "start" : "end", "font-size": 11 });
      if (it.info) { r.addEventListener("mouseenter", function () { montrerTip(host, o.tip, it.info, x(it.v), yy); }); r.addEventListener("mouseleave", function () { cacher(o.tip); }); }
    });
  }

  function nuage(host, pts, opt) { // pts: [x, y, label]
    var W = 560, H = 360, m = { g: 50, d: 16, h: 12, b: 42 };
    var o = svgBox(host, W, H, opt.titre), s = o.svg, g = el("g", {}, s);
    var xs = pts.map(function (p) { return p[0]; }), ys = pts.map(function (p) { return p[1]; });
    var x0 = Math.min.apply(null, xs), x1 = Math.max.apply(null, xs), y0 = Math.min.apply(null, ys), y1 = Math.max.apply(null, ys);
    var px = (x1 - x0) * .06, py = (y1 - y0) * .06;
    var x = lin(x0 - px, x1 + px, m.g, W - m.d), y = lin(y0 - py, y1 + py, H - m.b, m.h);
    axeY(g, y, ticks(y0 - py, y1 + py, 5), m.g, W - m.d, function (v) { return nf(v, 1); });
    ticks(x0 - px, x1 + px, 6).forEach(function (v) { txt(g, x(v), H - m.b + 16, opt.fx(v), { "text-anchor": "middle" }); });
    el("line", { x1: x(0), x2: x(0), y1: m.h, y2: H - m.b, stroke: "#b9b2a6" }, g); el("line", { x1: m.g, x2: W - m.d, y1: y(0), y2: y(0), stroke: "#b9b2a6" }, g);
    txt(g, (m.g + W - m.d) / 2, H - 6, opt.lx, { "text-anchor": "middle", "font-size": 10.5 });
    txt(g, m.g, m.h - 2, opt.ly, { "font-size": 10.5 });
    pts.forEach(function (p) {
      var c = el("circle", { cx: x(p[0]), cy: y(p[1]), r: 5, fill: C.brun, "fill-opacity": .75, stroke: "#fff", "stroke-width": 1.5 }, g);
      c.addEventListener("mouseenter", function () { montrerTip(host, o.tip, p[2], x(p[0]), y(p[1])); }); c.addEventListener("mouseleave", function () { cacher(o.tip); });
    });
  }

  /* ---------- initialisations par page ---------- */
  function q(sel) { return document.querySelector(sel); }
  function init() {
    var D = window.V3D || {};
    if (q("#v3-eventail")) eventail(q("#v3-eventail"));
    if (q("#v3-distributions")) distributions(q("#v3-distributions"));
    if (q("#v3-calculateur")) calculateur(q("#v3-calculateur"));
    if (q("#v3-p7-historique") && D.p7) {
      var h = D.p7.historique_public;
      courbe(q("#v3-p7-historique"), [
        { x: h.map(function (r) { return r.date; }), y: h.map(function (r) { return r.mot_volhaute20; }), c: C.brun, w: 1.8, n: tr("Moteur HAR", "HAR engine") },
        { x: h.map(function (r) { return r.date; }), y: h.map(function (r) { return r.pers_volhaute20; }), c: C.bleu, w: 1.2, dash: "4 3", n: tr("Persistance", "Persistence") },
        { x: h.map(function (r) { return r.date; }), y: h.map(function (r) { return r.freq3_volhaute20; }), c: C.gris, w: 1.2, n: tr("Fréquence 3 ans", "3-year frequency") }],
        { titre: tr("Probabilité estimée d'un épisode de forte volatilité", "Estimated probability of a high-volatility episode"), fond: h.map(function (r) { return r.obs_volhaute20 > .5; }) });
    }
    if (q("#v3-p7-calibration") && D.p7) {
      var cal = function (sr) { return D.p7.calibration.filter(function (r) { return r.serie === sr; }).map(function (r) { return [r.proba_moyenne, r.frequence, r.n]; }); };
      calibration(q("#v3-p7-calibration"), [{ n: tr("Série négociable (calculs locaux)", "Tradable series (local computation)"), c: C.brun, p: cal("negociable") }, { n: tr("CC=F (public)", "CC=F (public)"), c: C.bleu, p: cal("public") }]);
    }
    document.querySelectorAll("[data-v3-calib]").forEach(function (e) {
      var ev = e.getAttribute("data-v3-calib");
      var cal = function (sr) { return D.extremes.calibration.filter(function (r) { return r.serie === sr && r.evenement === ev; }).map(function (r) { return [r.proba_moyenne, r.frequence, r.n]; }); };
      calibration(e, [{ n: tr("Série négociable", "Tradable series"), c: C.brun, p: cal("negociable") }, { n: "CC=F", c: C.bleu, p: cal("public") }]);
    });
    if (q("#v3-icco-nuage") && D.icco) {
      var sel = q("#v3-icco-choix"), des = function () {
        var k = sel ? sel.value : "rev_solde";
        nuage(q("#v3-icco-nuage"), D.icco.points.filter(function (p) { return p.rend_cc_f != null && p[k] != null; }).map(function (p) { return [p.rend_cc_f * 100, p[k], "<b>" + dfmt(p.date) + "</b> (" + p.campagne + ")<br>" + tr("rendement CC=F ", "CC=F return ") + sg(p.rend_cc_f) + "<br>" + tr("révision ", "revision ") + nf(p[k], 2) + tr(" pt", " pt")]; }),
          { titre: "ICCO", fx: function (v) { return nf(v, 0) + " %"; }, lx: tr("rendement de CC=F entre deux éditions (%)", "CC=F return between two editions (%)"), ly: tr("révision suivante (points de % des broyages)", "next revision (percentage points of grindings)") });
      };
      if (sel) sel.onchange = des; des();
    }
    document.querySelectorAll("[data-v3-barres]").forEach(function (e) {
      try { var cfg = JSON.parse(e.getAttribute("data-v3-barres")); barres(e, cfg.items, cfg); } catch (err) { e.textContent = "?"; }
    });
    try { if (window.V3Lab) window.V3Lab(); } catch (err) { console.error("V3Lab", err); }
    try { if (window.V3Suivi) window.V3Suivi(); } catch (err) { console.error("V3Suivi", err); }
  }
  window.V3 = { tr: tr, nf: nf, pc: pc, sg: sg, dfmt: dfmt, segmente: segmente, barres: barres, C: C };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
