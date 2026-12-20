/* Laboratoire de recherche : tableau filtrable des experiences et cartes de chaleur homogenes. */
window.V3Lab = function () {
  "use strict";
  var V = window.V3, D = window.V3D, tr = V.tr, I = D.inventaire, LL = window.V3LabL || {};
  var en = document.documentElement.lang === "en";
  function X(e) { return String(e).replace(/volatilite/g, en ? "volatility" : "volatilité").replace(/rendement/g, en ? "return" : "rendement"); }
  function L(x) { if (x == null) return ""; var t = LL[x]; return t ? t[en ? 1 : 0] : String(x); }
  var ST = { retenu: tr("retenu", "retained"), negatif: tr("négatif", "negative"), "non robuste": tr("non robuste", "not robust"), remplace: tr("remplacé", "superseded"), "non realisable": tr("non réalisable", "not feasible") };
  var champs = [["programme", tr("Programme", "Programme")], ["famille_modele", tr("Famille de modèles", "Model family")], ["famille_donnees", tr("Famille de données", "Data family")],
    ["horizon", tr("Horizon", "Horizon")], ["cible", tr("Variable cible", "Target")], ["benchmark", tr("Benchmark", "Benchmark")], ["statut", tr("Statut", "Status")]];
  var F = document.getElementById("v3-lab-filtres"), etat = { page: 0, q: "" }, sel = {};
  champs.forEach(function (c) {
    var vals = Array.from(new Set(I.map(function (r) { return r[c[0]] == null ? "" : String(r[c[0]]); }))).filter(Boolean).sort(function (a, b) { return isNaN(a) || isNaN(b) ? a.localeCompare(b) : a - b; });
    var s = document.createElement("select"); s.setAttribute("aria-label", c[1]);
    s.innerHTML = '<option value="">' + c[1] + " : " + tr("tous", "all") + "</option>" + vals.map(function (v) { return '<option value="' + v.replace(/"/g, "&quot;") + '">' + (c[0] === "statut" ? ST[v] || v : L(v)) + "</option>"; }).join("");
    s.onchange = function () { sel[c[0]] = s.value; etat.page = 0; rendu(); };
    F.appendChild(s);
  });
  var sig = document.createElement("select"); sig.setAttribute("aria-label", tr("Significativité", "Significance"));
  sig.innerHTML = '<option value="">' + tr("Significativité : toutes", "Significance: all") + '</option><option value="s">' + tr("p corrigée < 0,05", "corrected p < 0.05") + '</option><option value="n">' + tr("p corrigée ≥ 0,05", "corrected p ≥ 0.05") + "</option>";
  sig.onchange = function () { sel.sig = sig.value; etat.page = 0; rendu(); }; F.appendChild(sig);
  var rob = document.createElement("select"); rob.setAttribute("aria-label", tr("Robustesse", "Robustness"));
  rob.innerHTML = '<option value="">' + tr("Robustesse : toutes", "Robustness: all") + '</option><option value="note">' + tr("avec contrôle de robustesse documenté", "with a documented robustness check") + "</option>";
  rob.onchange = function () { sel.rob = rob.value; etat.page = 0; rendu(); }; F.appendChild(rob);
  var q = document.createElement("input"); q.type = "search"; q.placeholder = tr("Rechercher (modèle, test…)", "Search (model, test…)"); q.setAttribute("aria-label", q.placeholder);
  q.oninput = function () { etat.q = q.value.toLowerCase(); etat.page = 0; rendu(); }; F.appendChild(q);
  function filtre() {
    return I.filter(function (r) {
      for (var k in sel) {
        if (!sel[k]) continue;
        if (k === "sig") { if (r.p_corrigee == null) return false; if (sel.sig === "s" ? r.p_corrigee >= .05 : r.p_corrigee < .05) return false; continue; }
        if (k === "rob") { if (!r.note) return false; continue; }
        if (String(r[k] == null ? "" : r[k]) !== sel[k]) return false;
      }
      return !etat.q || (r.experience + " " + L(r.etape) + " " + L(r.note) + " " + r.etape).toLowerCase().indexOf(etat.q) >= 0;
    });
  }
  function f(x, d) { return x == null ? "–" : V.nf(x, d); }
  function rendu() {
    var R = filtre(), N = 40, np = Math.max(1, Math.ceil(R.length / N)); etat.page = Math.min(etat.page, np - 1);
    document.getElementById("v3-lab-compte").textContent = R.length + tr(" expérience(s) sur ", " experiment(s) out of ") + I.length;
    var h = '<table class="res"><thead><tr><th>' + [tr("Programme", "Programme"), tr("Étape", "Stage"), tr("Expérience", "Experiment"), tr("Cible", "Target"), "h", tr("Benchmark", "Benchmark"), tr("Métrique", "Metric")].join("</th><th>") +
      '</th><th class="n">' + tr("Gain", "Gain") + '</th><th class="n">p</th><th class="n">' + tr("p corrigée", "corr. p") + "</th><th>" + tr("Statut", "Status") + "</th><th>" + tr("Note", "Note") + "</th></tr></thead><tbody>";
    R.slice(etat.page * N, etat.page * N + N).forEach(function (r) {
      var g = r.gain;
      h += "<tr><td>" + L(r.programme) + "</td><td>" + L(r.etape) + "</td><td>" + (r.statut === "non realisable" ? L(r.experience) : X(r.experience)) + "</td><td>" + L(r.cible) + "</td><td>" + (r.horizon == null ? "" : r.horizon) + "</td><td>" + L(r.benchmark) + "</td><td>" + L(r.metrique) +
        '</td><td class="n">' + (g == null ? "–" : (r.metrique && r.metrique.indexOf("rho") === 0 || r.metrique === "statistique du test" ? f(g, 3) : V.sg(g))) + '</td><td class="n">' + f(r.p, 3) + '</td><td class="n">' + f(r.p_corrigee, 3) +
        '</td><td><span class="v3-statut ' + r.statut.replace(" ", "-") + '">' + (ST[r.statut] || r.statut) + "</span></td><td>" + L(r.note) + "</td></tr>";
    });
    document.getElementById("v3-lab-table").innerHTML = h + "</tbody></table>";
    var P = document.getElementById("v3-lab-pages");
    P.innerHTML = '<button type="button" ' + (etat.page ? "" : "disabled") + ">‹</button><span>" + tr("page ", "page ") + (etat.page + 1) + " / " + np + '</span><button type="button" ' + (etat.page < np - 1 ? "" : "disabled") + ">›</button>";
    P.children[0].onclick = function () { etat.page--; rendu(); }; P.children[2].onclick = function () { etat.page++; rendu(); };
  }
  rendu();
  function chaleur(id, cible) {
    var L = D.comparaisons.lab.filter(function (r) { return r.cible === cible; }), hs = Array.from(new Set(L.map(function (r) { return r.horizon; }))).sort(function (a, b) { return a - b; });
    var ms = Array.from(new Set(L.map(function (r) { return r.modele; })));
    ms.sort(function (a, b) { var ga = L.filter(function (r) { return r.modele === a; }), gb = L.filter(function (r) { return r.modele === b; }); return gb.reduce(function (s, r) { return s + r.gain_2010_2026; }, 0) - ga.reduce(function (s, r) { return s + r.gain_2010_2026; }, 0); });
    var h = '<table class="res"><thead><tr><th>' + tr("Modèle", "Model") + "</th>" + hs.map(function (x) { return '<th class="n">' + x + tr(" séance", " session") + (x > 1 ? "s" : "") + "</th>"; }).join("") + "</tr></thead><tbody>";
    ms.forEach(function (m) {
      h += "<tr><td>" + m.replace(/_/g, " ") + "</td>" + hs.map(function (x) {
        var r = L.filter(function (z) { return z.modele === m && z.horizon === x; })[0]; if (!r) return '<td class="n">–</td>';
        var g = r.gain_2010_2026, c = g > .05 ? "c-pos2" : g > 0 ? "c-pos" : g < -.05 ? "c-neg2" : "c-neg";
        return '<td class="n ' + c + '"' + (r.ameliore ? ' style="outline:2px solid #3d7a4f;outline-offset:-2px"' : "") + ' title="' + tr("p corrigée ", "corrected p ") + V.nf(r.p_holm, 3) + '">' + V.sg(g) + "</td>";
      }).join("") + "</tr>";
    });
    document.getElementById(id).innerHTML = h + "</tbody></table>";
  }
  chaleur("v3-lab-heat-rendement", "rendement");
  chaleur("v3-lab-heat-volatilite", "volatilite");
};
