"""Traduction anglaise des textes du dictionnaire des variables (outputs/metriques/dictionnaire_variables.csv).

Deux mecanismes :
- EXACT : correspondance texte francais -> texte anglais pour les libelles uniques ;
- REGLES : expressions regulieres pour les libelles repetes par pays, horizon ou variable.
Un texte non couvert reste en francais et est compte par `non_traduits()` (controle au rendu).
"""
from __future__ import annotations

import re

PAYS = {"Brésil": "Brazil", "Côte d'Ivoire": "Côte d'Ivoire", "Cameroun": "Cameroon", "Rép. dominicaine": "Dominican Rep.",
        "Équateur": "Ecuador", "Ghana": "Ghana", "Indonésie": "Indonesia", "Nigeria": "Nigeria", "Pérou": "Peru",
        "indice mondial (pays pondérés par la production FAOSTAT N-2)": "world index (countries weighted by FAOSTAT production, year N-2)"}

EXACT = {
    # Unites
    "$/t": "$/t", "contrats": "contracts", "0 ou 1": "0 or 1", "booléen": "boolean", "indice": "index", "% par an": "% per year",
    "$/baril": "$/barrel", "$/MMBtu": "$/MMBtu", "$ pour 1 €": "$ per €1", "GHS pour 1 $": "GHS per $1", "IDR pour 1 $": "IDR per $1",
    "NGN pour 1 $": "NGN per $1", "BRL pour 1 $": "BRL per $1", "PEN pour 1 $": "PEN per $1", "CHF": "CHF", "$": "$",
    "log-rendement": "log return", "volatilité annualisée": "annualised volatility", "°C": "°C", "%": "%", "fraction 0 à 1": "fraction 0 to 1",
    "mm/jour": "mm/day", "m/s": "m/s", "kWh/m²/jour": "kWh/m²/day", "écart-type": "standard deviations", "détections/jour": "detections/day",
    "part de l'intérêt ouvert": "share of open interest", "indice (100 = moyenne de référence des auteurs)": "index (100 = authors' reference average)",
    "score de ton (négatif = défavorable)": "tone score (negative = unfavourable)", "% des articles": "% of articles",
    "différence de log": "log difference", "pour mille": "per thousand", "fraction": "fraction", "log($/t)": "log($/t)", "kg/ha": "kg/ha", "t": "t",
    # Frequences
    "Quotidienne": "Daily", "Événementielle (environ 5 par an)": "Event-based (about 5 per year)", "Mensuelle": "Monthly",
    "Quotidienne (émission 00 UTC)": "Daily (00 UTC run)", "Mensuelle (saisons glissantes)": "Monthly (rolling seasons)",
    "Hebdomadaire (positions du mardi)": "Weekly (Tuesday positions)", "Annuelle": "Annual", "Quotidienne (séances CC=F)": "Daily (CC=F sessions)",
    "Hebdomadaire": "Weekly", "Quasi constante": "Almost constant",
    # Sources
    "Yahoo Finance (ICE Futures US)": "Yahoo Finance (ICE Futures US)", "Yahoo Finance": "Yahoo Finance",
    "Calculé depuis Yahoo Finance": "Computed from Yahoo Finance", "Calculé depuis cacao_close": "Computed from cacao_close", "Calculé": "Computed",
    "NASA POWER (points de scripts/13)": "NASA POWER (points from scripts/13)", "NASA POWER": "NASA POWER",
    "ERA5 via Open-Meteo (models=era5)": "ERA5 via Open-Meteo (models=era5)",
    "CHIRPS v2.0 (Climate Hazards Center), fichier mondial": "CHIRPS v2.0 (Climate Hazards Center), global file",
    "NOAA GEFS : reprévisions v12 (2005-2019), opérationnel (depuis le 23/09/2020), membre de contrôle":
        "NOAA GEFS: v12 reforecasts (2005-2019), operational (since 23/09/2020), control member",
    "NOAA Climate Prediction Center": "NOAA Climate Prediction Center", "NASA FIRMS, MODIS (archive 2005-2025)": "NASA FIRMS, MODIS (2005-2025 archive)",
    "CFTC, Commitments of Traders (API publique)": "CFTC, Commitments of Traders (public API)",
    "Caldara et Iacoviello, matteoiacoviello.com": "Caldara and Iacoviello, matteoiacoviello.com", "Caldara et Iacoviello": "Caldara and Iacoviello",
    "GDELT DOC 2.0": "GDELT DOC 2.0", "Google Trends (pytrends), monde, depuis 2004": "Google Trends (pytrends), worldwide, since 2004",
    "Fichiers bruts d'événements GDELT 1.0 (scripts/32)": "GDELT 1.0 raw event files (scripts/32)",
    "Banque mondiale, Commodity Markets (Pink Sheet)": "World Bank, Commodity Markets (Pink Sheet)", "FAOSTAT": "FAOSTAT",
    # Formes courtes utilisees dans les filtres de la page dictionnaire
    "Banque mondiale": "World Bank", "CFTC": "CFTC", "CHIRPS v2.0": "CHIRPS v2.0", "ERA5": "ERA5",
    "Fichiers bruts d'événements GDELT 1.0": "GDELT 1.0 raw event files", "Google Trends": "Google Trends", "NASA FIRMS": "NASA FIRMS",
    "NOAA GEFS : reprévisions v12": "NOAA GEFS: v12 reforecasts", "Événementielle": "Event-based",
    # Valeurs manquantes
    "Axe du dataset : aucune séance manquante par construction": "Dataset axis: no missing session by construction",
    "Aucun ; volume nul possible les jours de passage d'échéance": "None; zero volume possible on contract roll days", "Aucun": "None",
    "Dernière clôture strictement antérieure, 10 jours au plus ; au-delà vide. Aucune interpolation.":
        "Last strictly earlier close, 10 days at most; empty beyond that. No interpolation.",
    "Dernière valeur publiée strictement avant la séance (aligner_disponible) ; 10 jours de tolérance":
        "Last value published strictly before the session (aligner_disponible); 10-day tolerance",
    "Dernière valeur publiée strictement avant la séance (aligner_disponible) ; 10 jours":
        "Last value published strictly before the session (aligner_disponible); 10 days",
    "Dernière valeur publiée strictement avant la séance (aligner_disponible) ; 10 jours ; vide de 2005 à 2007 (pas encore 3 ans de passé)":
        "Last value published strictly before the session (aligner_disponible); 10 days; empty from 2005 to 2007 (less than 3 years of history)",
    "Dernière valeur publiée strictement avant la séance (aligner_disponible) ; 45 jours":
        "Last value published strictly before the session (aligner_disponible); 45 days",
    "Janvier à septembre 2020 écartés (ancien modèle) ; date manquante : dernière prévision, 3 jours au plus ; vide avant avril 2008":
        "January to September 2020 excluded (old model); missing date: last forecast, 3 days at most; empty before April 2008",
    "Jour sans détection = 0 ; 2026 vide (clé d'accès gratuite non créée)": "Day without detection = 0; 2026 empty (free access key not created)",
    "Dernière valeur publiée strictement avant la séance (aligner_disponible) ; 10 jours ; commence en 2017":
        "Last value published strictly before the session (aligner_disponible); 10 days; starts in 2017",
    "Dernière valeur publiée strictement avant la séance (aligner_disponible) ; 10 jours ; ton écarté (échelle cassée en 2013)":
        "Last value published strictly before the session (aligner_disponible); 10 days; tone excluded (scale break in 2013)",
    "Dernière valeur publiée strictement avant la séance (aligner_disponible) ; 400 jours":
        "Last value published strictly before the session (aligner_disponible); 400 days",
    # Transformations
    "Aucune dans le dataset ; rendements et volatilités dans les modèles": "None in the dataset; returns and volatilities in the models",
    "Moyenne sur 21 séances rapportée à sa moyenne de l'année passée (cacao_volume_ecart)":
        "21-session average relative to its average over the past year (cacao_volume_ecart)",
    "Aucune": "None", "Aucune dans le dataset": "None in the dataset",
    "Erreurs de cotation du change retirées (allers-retours > 15 %, scripts/06)": "FX quote errors removed (round trips > 15%, scripts/06)",
    "Anomalie passée (cacao.meteo.anomalie_passee)": "Past anomaly (cacao.meteo.anomalie_passee)",
    "Anomalie de référence (cacao.meteo.anomalie_reference)": "Reference anomaly (cacao.meteo.anomalie_reference)",
    "scripts/36 : correction de niveau, puis anomalie passée": "scripts/36: level correction, then past anomaly",
    "Aucune ; variation sur 63 séances dans les modèles": "None; 63-session change in the models",
    "Aucune ; log dans les modèles": "None; log in the models",
    "Aucune ; moyenne mobile sur la fenêtre longue dans les modèles": "None; moving average over the long window in the models",
    "Seules les variations sont gardées : l'échelle de Trends dépend de toute la période téléchargée":
        "Only changes are kept: the Trends scale depends on the whole downloaded period",
    "Part : écart à la moyenne de l'année passée dans les modèles": "Share: deviation from the past year's average in the models",
    "Logarithme ; différences sur 21 et 63 séances dans les modèles": "Logarithm; 21- and 63-session differences in the models",
    "Variation annuelle du log dans les modèles": "Annual log change in the models",
    # Decalages et publication
    "Aucun : définit l'axe": "None: defines the axis", "Repéré après coup : utilise le rendement du lendemain": "Detected after the fact: uses the next day's return",
    "Clôture strictement antérieure à la séance du cacao": "Close strictly before the cocoa session",
    "3 jours (retard observé sur l'API en novembre 2026)": "3 days (delay observed on the API in November 2026)", "3 jours": "3 days",
    "6 jours (retard observé sur l'API en novembre 2026)": "6 days (delay observed on the API in November 2026)",
    "7 jours (retard observé de l'API)": "7 days (observed API delay)",
    "Le 25 du mois suivant (marge au-dessus de la 3e semaine annoncée)": "The 25th of the following month (margin above the announced 3rd week)",
    "Utilisée dès la séance suivant l'émission": "Used from the session after the forecast run",
    "45 jours après la fin de la saison (hypothèse prudente, à confirmer)": "45 days after the end of the season (cautious assumption, to be confirmed)",
    "1 jour (hypothèse : quasi temps réel)": "1 day (assumption: near real time)",
    "Mardi + 3 jours : publiée le vendredi après la clôture, utilisée à la séance suivante":
        "Tuesday + 3 days: published on Friday after the close, used at the next session",
    "7 jours (retard observé)": "7 days (observed delay)", "10 jours après la fin du mois (hypothèse)": "10 days after month end (assumption)",
    "1 jour": "1 day", "5 jours après la fin du mois (hypothèse)": "5 days after month end (assumption)",
    "5 jours après la fin du mois (hypothèse soutenue par la publication début de mois)":
        "5 days after month end (assumption supported by early-month publication)",
    "Année N utilisée à partir du 1er janvier N+2": "Year N used from 1 January of year N+2",
    "Fin de séance, données retardées": "End of session, delayed data", "Fin de séance": "End of session",
    "Non publiable en temps réel": "Not publishable in real time", "Fin de séance de son propre marché": "End of session on its own market",
    "Non applicable": "Not applicable", "Environ 3 jours après la mesure": "About 3 days after measurement", "Environ 3 jours": "About 3 days",
    "Environ 6 jours après la mesure": "About 6 days after measurement", "Environ 7 jours": "About 7 days",
    "Vers la 3e semaine du mois suivant": "Around the 3rd week of the following month", "Quelques heures après l'émission": "A few hours after the run",
    "Vers le milieu du mois suivant la saison (hypothèse)": "Around the middle of the month after the season (assumption)",
    "Quelques heures (produit temps réel)": "A few hours (real-time product)", "Vendredi 15 h 30 heure de New York": "Friday 3:30 pm New York time",
    "Mise à jour régulière des auteurs": "Regular updates by the authors", "Début du mois suivant (hypothèse)": "Start of the following month (assumption)",
    "Quasi temps réel": "Near real time", "Disponible quelques jours après le mois": "Available a few days after the month",
    "Fichier quotidien du lendemain": "Daily file on the next day", "Début du mois suivant": "Start of the following month",
    "Environ 1 an et demi après l'année ; valeurs révisées ensuite": "About a year and a half after the year; values revised later",
    # Utilisation
    "Base des cibles ; variables cacao_close_r, cacao_vol (modèle principal)": "Basis of the targets; variables cacao_close_r, cacao_vol (main model)",
    "Modèle principal (cacao_volume_ecart)": "Main model (cacao_volume_ecart)",
    "Contrôle qualité, jamais une variable de modèle": "Quality control, never a model variable",
    "Cibles sans sauts et lecture de contrôle seulement ; jamais une variable": "Jump-free targets and control reading only; never a variable",
    "Modèle principal : différence de taux (tnx_d)": "Main model: rate difference (tnx_d)",
    "Modèle principal : différence de taux (irx_d)": "Main model: rate difference (irx_d)",
    "Modèle principal : variation relative (cl_f_v), valable même si le prix passe sous zéro (avril 2020)":
        "Main model: relative change (cl_f_v), valid even when the price falls below zero (April 2020)",
    "Collectée, non utilisée par les modèles": "Collected, not used by the models", "Cible à prévoir : jamais une variable": "Target to forecast: never a variable",
    "Lecture de contrôle (exclusion des fenêtres) ; jamais une variable": "Control reading (window exclusion); never a variable",
    "Test de robustesse 1 seulement (pluie NASA suspecte en 2020-2023, remplacée par ERA5 et CHIRPS)":
        "Robustness test 1 only (NASA rainfall suspect in 2020-2023, replaced by ERA5 and CHIRPS)",
    "Modèle principal, telle quelle": "Main model, as is", "Test de robustesse 5 seulement": "Robustness test 5 only",
    "Modèle principal (ONI et ONI_d63)": "Main model (ONI and ONI_d63)",
    "Modèle principal : log-variation sur la fenêtre longue": "Main model: log change over the long window",
    "Modèle principal : niveau et variation sur la fenêtre longue": "Main model: level and change over the long window",
    "Modèle principal : moyenne mobile du log sur les fenêtres courte et longue": "Main model: moving average of the log over the short and long windows",
    "Modèle principal (log)": "Main model (log)", "Modèle principal (moyenne mobile)": "Main model (moving average)", "Modèle principal": "Main model",
    "Modèle principal (variations sur 1 et 3 mois)": "Main model (1- and 3-month changes)",
    "Modèle principal (variation annuelle)": "Main model (annual change)",
    "Hypothèse à tester. Mesuré : aucune famille ne permet de battre le benchmark ; voir le rang SHAP et la perte au retrait":
        "Hypothesis to test. Measured: no family beats the benchmark; see the SHAP rank and the loss on removal",
    "Sans objet": "Not applicable",
    # Formules
    "Colonne Close de Yahoo Finance, sans ajustement": "Yahoo Finance Close column, unadjusted", "Colonne Volume de Yahoo Finance": "Yahoo Finance Volume column",
    "1 si Volume = 0, sinon 0 (scripts/06)": "1 if Volume = 0, else 0 (scripts/06)",
    "1 si Volume < 100 contrats, sinon 0 (scripts/06)": "1 if Volume < 100 contracts, else 0 (scripts/06)",
    "Pour chaque passage repéré par le volume (scripts/03), jour du plus grand |rendement| entre ce jour et le suivant (grille.jours_de_saut)":
        "For each roll detected from volume (scripts/03), day of the largest |return| between that day and the next (grille.jours_de_saut)",
    "Clôture Yahoo Finance (Adj Close pour les actions)": "Yahoo Finance close (Adj Close for equities)",
    "Moyenne des points météo du pays pondérée par MapSPAM 2010 (point vide ignoré)":
        "Average of the country's weather points weighted by MapSPAM 2010 (empty point ignored)",
    "Moyenne des points météo du pays pondérée par MapSPAM 2010 (point vide ignoré) ; monde : pays pondérés par la production FAOSTAT N-2":
        "Average of the country's weather points weighted by MapSPAM 2010 (empty point ignored); world: countries weighted by FAOSTAT production N-2",
    "Moyenne pondérée MapSPAM des points du pays": "MapSPAM-weighted average of the country's points",
    "Valeur publiée par la NOAA (fichier oni.txt)": "Value published by NOAA (oni.txt file)",
    "Détections de type 0 (végétation) et de confiance ≥ 30, comptées par jour": "Type 0 detections (vegetation) with confidence ≥ 30, counted per day",
    "Intérêt ouvert publié": "Published open interest", "(positions longues − courtes) / intérêt ouvert": "(long − short positions) / open interest",
    "Part des articles de grands journaux évoquant des tensions, normalisée (méthode des auteurs)":
        "Share of articles in major newspapers mentioning tensions, normalised (authors' method)",
    "Méthode des auteurs": "Authors' method",
    "API GDELT DOC 2.0, mode timelinetone : ton moyen des articles": "GDELT DOC 2.0 API, timelinetone mode: average article tone",
    "API GDELT DOC 2.0, mode timelinevol : part des articles suivis par GDELT": "GDELT DOC 2.0 API, timelinevol mode: share of articles tracked by GDELT",
    "log(1 + indice Trends) du mois − celui de 1 mois avant": "log(1 + Trends index) of the month − that of 1 month before",
    "log(1 + indice Trends) du mois − celui de 12 mois avant": "log(1 + Trends index) of the month − that of 12 months before",
    "événements du pays sur 30 jours / événements mondiaux sur 30 jours × 1 000": "country events over 30 days / world events over 30 days × 1,000",
    "événements de conflit (classes 3 et 4 de GDELT) sur 30 jours / événements du pays sur 30 jours":
        "conflict events (GDELT classes 3 and 4) over 30 days / country events over 30 days",
    "événements de protestation (code racine 14) sur 30 jours / événements du pays sur 30 jours":
        "protest events (root code 14) over 30 days / country events over 30 days",
    "log(prix moyen du mois), Pink Sheet de la Banque mondiale": "log(average monthly price), World Bank Pink Sheet",
    "Valeur annuelle FAOSTAT (souvent estimée par la FAO, code E)": "Annual FAOSTAT value (often estimated by FAO, code E)",
    "Valeur annuelle FAOSTAT": "Annual FAOSTAT value",
    # Significations sans pays
    "Prix de règlement du contrat à terme de cacao continu (ICE US, CC=F)": "Settlement price of the continuous cocoa futures contract (ICE US, CC=F)",
    "Nombre de contrats CC=F échangés dans la séance": "Number of CC=F contracts traded in the session",
    "Indicateur de séance au volume = 0": "Flag for sessions with volume = 0", "Indicateur de séance au volume < 100 contrats": "Flag for sessions with volume < 100 contracts",
    "Jour de saut de prix dû à un passage d'échéance de CC=F": "Price jump day caused by a CC=F contract roll",
    "Indice du dollar américain (DXY)": "US dollar index (DXY)", "Taux de l'État américain à 10 ans": "US 10-year Treasury yield",
    "Taux de l'État américain à 13 semaines": "US 13-week Treasury bill rate", "Pétrole brut WTI, contrat continu": "WTI crude oil, continuous contract",
    "Gaz naturel Henry Hub, contrat continu": "Henry Hub natural gas, continuous contract", "Taux de change euro / dollar": "Euro / dollar exchange rate",
    "Taux de change dollar / cedi ghanéen": "Dollar / Ghanaian cedi exchange rate", "Taux de change dollar / roupie indonésienne": "Dollar / Indonesian rupiah exchange rate",
    "Taux de change dollar / naira nigérian": "Dollar / Nigerian naira exchange rate", "Taux de change dollar / réal brésilien": "Dollar / Brazilian real exchange rate",
    "Taux de change dollar / sol péruvien": "Dollar / Peruvian sol exchange rate", "Action Barry Callebaut (SIX)": "Barry Callebaut share (SIX)",
    "Action Hershey (NYSE)": "Hershey share (NYSE)", "Action Mondelez (Nasdaq)": "Mondelez share (Nasdaq)", "Action Nestlé (SIX)": "Nestlé share (SIX)",
    "Action nominative Lindt & Sprüngli (SIX)": "Lindt & Sprüngli registered share (SIX)",
    "Bon de participation Lindt & Sprüngli (SIX)": "Lindt & Sprüngli participation certificate (SIX)",
    "Indice océanique El Niño (anomalie de température du Pacifique tropical, saison de 3 mois)":
        "Oceanic Niño Index (tropical Pacific temperature anomaly, 3-month season)",
    "Intérêt ouvert total sur le cacao ICE US": "Total open interest in ICE US cocoa",
    "Position nette des non-commerciaux (rapport historique)": "Net position of non-commercials (legacy report)",
    "Position nette des commerciaux (rapport historique)": "Net position of commercials (legacy report)",
    "Position nette des fonds gérés (managed money, rapport désagrégé)": "Net position of managed money (disaggregated report)",
    "Position nette des producteurs, négociants et transformateurs": "Net position of producers, merchants and processors",
    "Indice quotidien de risque géopolitique (Caldara et Iacoviello)": "Daily geopolitical risk index (Caldara and Iacoviello)",
    "Indice quotidien des actes géopolitiques (Caldara et Iacoviello)": "Daily geopolitical acts index (Caldara and Iacoviello)",
    "Indice quotidien des menaces géopolitiques (Caldara et Iacoviello)": "Daily geopolitical threats index (Caldara and Iacoviello)",
    "Indice mensuel de risque géopolitique mondial (Caldara et Iacoviello)": "Monthly global geopolitical risk index (Caldara and Iacoviello)",
    "Ton moyen des articles de presse en ligne sur la requête « cocoa (Ghana OR \"Ivory Coast\") »":
        "Average tone of online news articles for the query “cocoa (Ghana OR \"Ivory Coast\")”",
    "Volume des articles de presse en ligne sur la requête « cocoa (Ghana OR \"Ivory Coast\") »":
        "Volume of online news articles for the query “cocoa (Ghana OR \"Ivory Coast\")”",
    "Ton moyen des articles de presse en ligne sur la requête « cocoa »": "Average tone of online news articles for the query “cocoa”",
    "Volume des articles de presse en ligne sur la requête « cocoa »": "Volume of online news articles for the query “cocoa”",
    "Urée, prix mondial mensuel (logarithme)": "Urea, monthly world price (logarithm)",
    "Phosphate diammonique (DAP), prix mondial mensuel (logarithme)": "Diammonium phosphate (DAP), monthly world price (logarithm)",
    "Superphosphate triple (TSP), prix mondial mensuel (logarithme)": "Triple superphosphate (TSP), monthly world price (logarithm)",
    "Chlorure de potassium, prix mondial mensuel (logarithme)": "Potassium chloride, monthly world price (logarithm)",
    "Sucre, prix mondial, prix mondial mensuel (logarithme)": "Sugar, monthly world price (logarithm)",
    "Huile de palme, prix mondial mensuel (logarithme)": "Palm oil, monthly world price (logarithm)",
    "Café robusta, prix mondial mensuel (logarithme)": "Robusta coffee, monthly world price (logarithm)",
}

_P = "(?P<p>" + "|".join(re.escape(k) for k in sorted(PAYS, key=len, reverse=True)) + ")"
_REMP = [
    (r"Vide sur les (\d+) dernières séances \(futur inconnu\)", r"Empty over the last \1 sessions (unknown future)"),
    (r"Regarde (\d+) séances dans le futur", r"Looks \1 sessions into the future"),
    (r"Modèle principal : rendement logarithmique sur les fenêtres courte et longue \((\w+)\)", r"Main model: log return over the short and long windows (\1)"),
    (r"Modèle principal : écart à la normale passée de la moyenne sur 30 jours \((\w+)\)", r"Main model: deviation of the 30-day average from its past normal (\1)"),
    (r"Modèle principal : log\(1 \+ cumul 30 jours\) en écart à la normale passée \((\w+)\)", r"Main model: log(1 + 30-day total) as a deviation from its past normal (\1)"),
    (r"1 si log\(P\[t\+(\d+)\] / P\[t\]\) > 0", r"1 if log(P[t+\1] / P[t]) > 0"),
    (r"écart-type des rendements journaliers de t\+1 à t\+(\d+) × √252", r"standard deviation of daily returns from t+1 to t+\1 × √252"),
    (r"1 si la somme des rendements de t\+1 à t\+(\d+), jours de saut mis à zéro, est > 0", r"1 if the sum of returns from t+1 to t+\1, jump days set to zero, is > 0"),
    (r"1 si saut_echeance est vrai sur l'une des (\d+) séances suivantes", r"1 if saut_echeance is true on any of the next \1 sessions"),
    (r"Somme glissante de (\d+) jours par point, écart à la moyenne du même mois des années strictement passées divisé par leur écart-type \(3 ans minimum\), puis moyenne pondérée",
     r"Rolling \1-day total per point, deviation from the same month's average over strictly past years divided by their standard deviation (3 years minimum), then weighted average"),
    (r"Cumul de (\d+) mois par point, écart à la normale fixe 1991-2004 du même mois divisé par son écart-type, puis moyenne pondérée",
     r"\1-month total per point, deviation from the fixed 1991-2004 normal of the same month divided by its standard deviation, then weighted average"),
    (r"Cumul prévu des jours 2 à (\d+), niveau corrigé par pays et régime face à CHIRPS \(rapport\) sur le passé, puis anomalie passée",
     r"Forecast total for days 2 to \1, level corrected by country and regime against CHIRPS (ratio) on past data, then past anomaly"),
    (r"Moyenne prévue des jours 2 à (\d+), niveau corrigé par pays et régime face à NASA T2M_MAX \(écart\) sur le passé, puis anomalie passée",
     r"Forecast average for days 2 to \1, level corrected by country and regime against NASA T2M_MAX (difference) on past data, then past anomaly"),
    (r"Cible : rendement du cacao à (\d+) séances", r"Target: cocoa return over \1 sessions"),
    (r"Cible : sens du cacao à (\d+) séances", r"Target: cocoa direction over \1 sessions"),
    (r"Cible : vol du cacao à (\d+) séances", r"Target: cocoa volatility over \1 sessions"),
    (r"Un saut d'échéance tombe entre t\+1 et t\+(\d+)", r"A contract roll jump falls between t+1 and t+\1"),
    (r"log\(P\[t\+(\d+)\] / P\[t\]\)", r"log(P[t+\1] / P[t])"),
    (r"Variation des recherches Google sur « (.+) » sur 1 mois", r"Change in Google searches for “\1” over 1 month"),
    (r"Variation des recherches Google sur « (.+) » sur 12 mois", r"Change in Google searches for “\1” over 12 months"),
]
_PAYS_REMP = [
    ("Température moyenne à 2 m, ", "Mean temperature at 2 m, "), ("Température maximale à 2 m, ", "Maximum temperature at 2 m, "),
    ("Température minimale à 2 m, ", "Minimum temperature at 2 m, "), ("Humidité relative de l'air à 2 m, ", "Relative air humidity at 2 m, "),
    ("Humidité du sol dans la zone racinaire, ", "Root-zone soil moisture, "), ("Humidité du sol en surface, ", "Surface soil moisture, "),
    ("Pluie NASA POWER, ", "NASA POWER rainfall, "), ("Vitesse du vent à 2 m, ", "Wind speed at 2 m, "),
    ("Rayonnement solaire reçu au sol, ", "Surface solar radiation, "),
    ("Pluie des 7 derniers jours, écart à la normale, ", "Rainfall over the last 7 days, deviation from normal, "),
    ("Pluie des 30 derniers jours, écart à la normale, ", "Rainfall over the last 30 days, deviation from normal, "),
    ("Pluie des 1 derniers mois, écart à la normale, ", "Rainfall over the last month, deviation from normal, "),
    ("Pluie des 3 derniers mois, écart à la normale, ", "Rainfall over the last 3 months, deviation from normal, "),
    ("Pluie des 6 derniers mois, écart à la normale, ", "Rainfall over the last 6 months, deviation from normal, "),
    ("Pluie prévue pour les jours 2 à 6, écart à la normale, ", "Forecast rainfall for days 2 to 6, deviation from normal, "),
    ("Pluie prévue pour les jours 2 à 10, écart à la normale, ", "Forecast rainfall for days 2 to 10, deviation from normal, "),
    ("Température maximale prévue pour les jours 2 à 6, écart à la normale, ", "Forecast maximum temperature for days 2 to 6, deviation from normal, "),
    ("Température maximale prévue pour les jours 2 à 10, écart à la normale, ", "Forecast maximum temperature for days 2 to 10, deviation from normal, "),
    ("Nombre quotidien de feux de végétation détectés dans les zones de cacao, ", "Daily number of vegetation fires detected in cocoa areas, "),
    ("Indice mensuel de risque géopolitique, ", "Monthly geopolitical risk index, "),
    ("Part du pays dans l'actualité mondiale, ", "Country's share of world news, "), ("Part des événements de conflit, ", "Share of conflict events, "),
    ("Part des manifestations, ", "Share of protests, "), ("Rendement du cacao, ", "Cocoa yield, "),
    ("Production de fèves de cacao, ", "Cocoa bean production, "), ("Pesticides utilisés par hectare cultivé, ", "Pesticides used per cultivated hectare, "),
    ("Azote utilisé par hectare cultivé, ", "Nitrogen used per cultivated hectare, "),
]
_NON_TRADUITS: set[str] = set()


def traduire(texte):
    """Texte francais du dictionnaire -> anglais ; le texte d'origine est rendu s'il n'est pas couvert."""
    if not isinstance(texte, str):
        return texte
    if texte in EXACT:
        return EXACT[texte]
    for motif, rempl in _REMP:
        if re.fullmatch(motif, texte):
            return re.sub(motif, rempl, texte)
    for debut, en in _PAYS_REMP:
        m = re.fullmatch(re.escape(debut) + _P + r"(?P<suite>.*)", texte)
        if m:
            suite = m.group("suite").replace(" (Caldara et Iacoviello)", " (Caldara and Iacoviello)")
            return en + PAYS[m.group("p")] + suite
    _NON_TRADUITS.add(texte)
    return texte


def traduire_mesures(texte):
    """'sens 20 : 12/142 ; vol. 5 : ...' -> 'direction 20: 12/142; vol. 5: ...'."""
    if not isinstance(texte, str):
        return texte
    return texte.replace("sens ", "direction ").replace(" : ", ": ").replace(" ; ", "; ")


def non_traduits() -> set[str]:
    return set(_NON_TRADUITS)
