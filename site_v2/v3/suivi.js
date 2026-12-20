/* Suivi prospectif : registre V3 et tableau de bord (seules les previsions prospectives comptent). */
window.V3Suivi = function () {
  "use strict";
  var V = window.V3, tr = V.tr, R = window.V3S.registre, M = window.V3S.min_evaluations;
  var ST = { prospective: tr("prospective", "prospective"), retrospective: tr("rétrospective", "retrospective"), "horizon entame": tr("horizon entamé", "horizon already started") };
  var v3 = R.filter(function (r) { return r.registre === "V3 (site)"; });
  var h = '<table class="res"><thead><tr><th>' + [tr("Identifiant", "Identifier"), tr("Émise le (UTC)", "Issued (UTC)"), tr("Prix de référence", "Reference price"), "h", tr("Échéance", "Horizon date"), tr("Modèle", "Model"), tr("Version", "Version")].join("</th><th>") +
    '</th><th class="n">' + tr("Intervalle 80 %", "80% interval") + '</th><th class="n">' + tr("Intervalle 95 %", "95% interval") + '</th><th class="n">' + tr("P(|var.| > 5 %)", "P(|move| > 5%)") + '</th><th class="n">' + tr("P(forte vol.)", "P(high vol.)") +
    '</th><th class="n">' + tr("Prix observé", "Observed price") + '</th><th class="n">' + tr("Score", "Score") + "</th><th>" + tr("Statut", "Status") + "</th></tr></thead><tbody>";
  v3.forEach(function (r) {
    var ech = r.echeance_observee ? V.dfmt(r.echeance_observee) : V.dfmt(r.echeance_estimee) + tr(" (estimée)", " (estimated)");
    h += "<tr><td>" + r.id + "</td><td>" + r.emis_le_utc.replace("T", " ").replace("Z", "") + "</td><td>" + V.nf(r.prix_reference) + " (" + V.dfmt(r.date_reference) + ")</td><td>" + r.horizon + "</td><td>" + ech + "</td><td>" + r.modele + "</td><td>" + r.version +
      '</td><td class="n">' + V.nf(r["q0.100"]) + " – " + V.nf(r["q0.900"]) + '</td><td class="n">' + V.nf(r["q0.025"]) + " – " + V.nf(r["q0.975"]) + '</td><td class="n">' + (r["p_abs_0.05"] == null ? "–" : V.pc(r["p_abs_0.05"])) +
      '</td><td class="n">' + (r.p_volatilite_haute == null ? "–" : V.pc(r.p_volatilite_haute)) + '</td><td class="n">' + (r.prix_observe == null ? tr("en attente", "pending") : V.nf(r.prix_observe)) +
      '</td><td class="n">' + (r.perte_quantile_rel == null ? "–" : V.nf(r.perte_quantile_rel * 100, 2)) + '</td><td><span class="v3-statut ' + r.statut.replace(" ", "-") + '">' + (ST[r.statut] || r.statut) + "</span></td></tr>";
  });
  document.getElementById("v3-suivi-registre").innerHTML = h + "</tbody></table>";
  var ev = v3.filter(function (r) { return r.statut === "prospective" && r.prix_observe != null; });
  var P = document.getElementById("v3-suivi-perf");
  var html = '<div class="v3-tuiles"><div class="v3-tuile forte"><div class="t">' + tr("Prévisions prospectives émises", "Prospective forecasts issued") + '</div><div class="v">' + v3.filter(function (r) { return r.statut === "prospective"; }).length +
    '</div><div class="s">' + tr("modèle et benchmark, tous horizons", "model and benchmark, all horizons") + '</div></div><div class="v3-tuile"><div class="t">' + tr("Prévisions évaluées", "Forecasts evaluated") + '</div><div class="v">' + ev.length + '</div><div class="s">' + tr("échéance atteinte", "horizon reached") + "</div></div></div>";
  if (ev.length < M) {
    html += '<div class="v3-bandeau"><p>' + tr("Échantillon insuffisant : ", "Sample too small: ") + ev.length + tr(" prévision(s) évaluée(s). Les indicateurs (couverture des intervalles, erreur moyenne, CRPS, score de Brier, calibration, comparaison au benchmark, par horizon) s'afficheront à partir de ", " forecast(s) evaluated. The indicators (interval coverage, mean error, CRPS, Brier score, calibration, benchmark comparison, by horizon) will be shown from ") + M +
      tr(" prévisions évaluées par modèle et par horizon. Même alors, un an de suivi ne contient qu'environ 12 périodes indépendantes de 20 séances : aucune conclusion définitive ne sera possible avant longtemps.", " forecasts evaluated per model and horizon. Even then, one year of tracking contains only about 12 independent 20-session periods: no definitive conclusion will be possible for a long time.") + "</p></div>";
  } else {
    var lignes = [];
    [1, 5, 20].forEach(function (hh) {
      ["HAR public FHS", "EWMA normale (benchmark)"].forEach(function (m) {
        var x = ev.filter(function (r) { return r.horizon === hh && r.modele === m; }); if (!x.length) return;
        var moy = function (k) { return x.reduce(function (s, r) { return s + r[k]; }, 0) / x.length; };
        lignes.push("<tr><td>" + hh + "</td><td>" + m + '</td><td class="n">' + x.length + '</td><td class="n">' + V.pc(moy("dans_80")) + '</td><td class="n">' + V.pc(moy("dans_95")) + '</td><td class="n">' + V.nf(100 * moy("perte_quantile_rel"), 3) + "</td></tr>");
      });
    });
    html += '<table class="res"><thead><tr><th>h</th><th>' + tr("Modèle", "Model") + '</th><th class="n">n</th><th class="n">' + tr("Couv. 80 %", "Cov. 80%") + '</th><th class="n">' + tr("Couv. 95 %", "Cov. 95%") + '</th><th class="n">' + tr("Perte quantile (%)", "Quantile loss (%)") + "</th></tr></thead><tbody>" + lignes.join("") + "</tbody></table>";
  }
  P.innerHTML = html;
};
