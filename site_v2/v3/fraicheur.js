/* Controle de fraicheur cote lecteur : si le dernier cours utilise a plus de N jours a la date de consultation,
   un avertissement s'affiche en tete de page (la page statique ne peut pas le savoir au moment de sa construction). */
(function () {
  var s = document.currentScript, d = s.getAttribute("data-derniere"), max = +s.getAttribute("data-max"), calc = s.getAttribute("data-calcul");
  var en = document.documentElement.lang === "en";
  document.addEventListener("DOMContentLoaded", function () {
    var p = d.split("-"), j = Math.floor((new Date() - new Date(+p[0], +p[1] - 1, +p[2])) / 864e5);
    if (j <= max || document.querySelector(".v3-fraicheur")) return;
    var b = document.createElement("div"); b.className = "v3-bandeau alerte v3-fraicheur";
    b.innerHTML = "<p><b>" + (en ? "Stale data" : "Données anciennes") + "</b> : " +
      (en ? "the latest price used is from " + d + " (" + j + " days ago) and the forecasts were computed on " + calc + ". They are not up to date."
          : "le dernier cours utilisé date du " + p[2] + "/" + p[1] + "/" + p[0] + " (il y a " + j + " jours) et les prévisions ont été calculées le " + calc + ". Elles ne sont pas à jour.") + "</p>";
    var m = document.querySelector("main") || document.querySelector("#quarto-content") || document.body;
    m.insertBefore(b, m.firstChild);
  });
})();
