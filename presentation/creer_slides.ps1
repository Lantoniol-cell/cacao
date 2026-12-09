# Crée les 3 diapositives de l'oral (puis les mêmes sur fond noir, slides 4 à 6) avec PowerPoint (automatisation COM), version sobre :
# thème Office par défaut, mise en page « Titre seul », texte, tableau et images natifs, tout modifiable.
# Contenu repris de « Consignes du projet/EXPLICATION PROJET/SLIDES PROJET CACAO.docx » (version du 15/11/2026).
# Usage : powershell -ExecutionPolicy Bypass -File presentation\creer_slides.ps1
$ErrorActionPreference = "Stop"
$dossier = Split-Path -Parent $MyInvocation.MyCommand.Path
$images = Join-Path $dossier "images"
$sortie = Join-Path $dossier "oral_cacao.pptx"

$ppt = New-Object -ComObject PowerPoint.Application
$pres = $ppt.Presentations.Add(0)
$layout = $pres.SlideMaster.CustomLayouts.Item(6)   # « Titre seul » du thème par défaut

function Nouvelle($titre, $notes) {
    $s = $pres.Slides.AddSlide($pres.Slides.Count + 1, $layout)
    $t = $s.Shapes.Placeholders.Item(1)
    $t.Top = 18; $t.Height = 70; $t.Left = 36; $t.Width = 888
    $t.TextFrame.TextRange.Text = $titre
    $t.TextFrame.TextRange.Font.Size = 32
    $s.NotesPage.Shapes.Placeholders.Item(2).TextFrame.TextRange.Text = $notes
    if ($script:sombre) {
        $s.FollowMasterBackground = 0
        $s.Background.Fill.Solid()
        $s.Background.Fill.ForeColor.RGB = 0
        $t.TextFrame.TextRange.Font.Color.RGB = 16777215
    }
    return $s
}

function Texte($s, $x, $y, $l, $h, [string[]]$lignes, $taille, [bool]$puces = $true) {
    $b = $s.Shapes.AddTextbox(1, $x, $y, $l, $h)
    $b.TextFrame.WordWrap = -1
    $r = $b.TextFrame.TextRange
    $r.Text = ($lignes -join "`r")
    $r.Font.Size = $taille
    $r.ParagraphFormat.SpaceAfter = 6
    if ($script:sombre) { $r.Font.Color.RGB = $(if ($taille -le 11) { 12566463 } else { 16777215 }) }   # BFBFBF / blanc
    if ($puces) {
        $r.ParagraphFormat.Bullet.Visible = -1
        $r.ParagraphFormat.Bullet.Character = 8226
        $r.IndentLevel = 1
        $b.TextFrame.Ruler.Levels(1).FirstMargin = 0
        $b.TextFrame.Ruler.Levels(1).LeftMargin = 16
    }
    return $b
}

function Image($s, $fichier, $x, $y, $largeur) {
    $p = $s.Shapes.AddPicture((Join-Path $images $fichier), 0, -1, $x, $y)
    $p.LockAspectRatio = -1
    $p.Width = $largeur
    return $p
}

function Construire {
# ---------- Slide 1 ----------
$s = Nouvelle "Quel facteur a le plus d'impact sur le prix du cacao ?" (
    "Mon idée de départ : voir quel facteur pèse le plus sur le cours du cacao, et s'il permet d'anticiper le sens du cours. " +
    "J'ai fixé deux types de cibles : le sens du prix, de 1 séance à 120 séances (environ 6 mois), et sa volatilité. " +
    "J'ai regroupé les facteurs en 8 familles. Une seule information manque vraiment : les maladies des arbres, comme le swollen shoot, " +
    "pour lesquelles il n'existe pas de série publique.")
Texte $s 36 92 888 50 @("Objectif : prévoir le sens du prix (1, 5, 20, 60, 120 séances) et sa volatilité (5, 20, 60, 120 séances), et voir quels facteurs y contribuent") 18 $false | Out-Null
$familles = @(
    @("Famille", "Ce qu'elle mesure"),
    @("Climat", "Météo observée et prévue dans les zones de culture"),
    @("Production et offre", "Quantités récoltées par les grands producteurs"),
    @("Coûts de production", "Énergie, prix des engrais, monnaies"),
    @("Biodiversité", "Incendies, pesticides et engrais utilisés, rendement (maladies des arbres : pas de données)"),
    @("Géopolitique", "Tensions politiques, conflits et manifestations"),
    @("Marché et finance", "Prix passé du cacao et contexte financier"),
    @("Investisseurs et biais", "Paris des spéculateurs et attention du public"),
    @("Demande et substituts", "Acheteurs de cacao (Lindt, Nestlé…) et produits proches")
)
$tab = $s.Shapes.AddTable($familles.Count, 2, 36, 150, 610, 360).Table
$tab.Columns.Item(1).Width = 175; $tab.Columns.Item(2).Width = 435
for ($i = 0; $i -lt $familles.Count; $i++) {
    for ($j = 0; $j -lt 2; $j++) {
        $c = $tab.Cell($i + 1, $j + 1).Shape.TextFrame
        $c.TextRange.Text = $familles[$i][$j]
        $c.TextRange.Font.Size = 14
        $c.MarginTop = 3; $c.MarginBottom = 3
        # En-tête noir à texte blanc, puis lignes alternées blanc / gris très clair, texte noir.
        $cellule = $tab.Cell($i + 1, $j + 1).Shape
        if ($i -eq 0) {
            $cellule.Fill.ForeColor.RGB = $(if ($script:sombre) { 4210752 } else { 0 })   # 404040 sur fond noir
            $c.TextRange.Font.Color.RGB = 16777215
            $c.TextRange.Font.Bold = -1
        } else {
            if ($script:sombre) {
                $cellule.Fill.ForeColor.RGB = $(if ($i % 2 -eq 1) { 2500134 } else { 1710618 })   # 262626 / 1A1A1A
                $c.TextRange.Font.Color.RGB = 16777215
            } else {
                $cellule.Fill.ForeColor.RGB = $(if ($i % 2 -eq 1) { 15921906 } else { 16777215 })   # F2F2F2 / blanc
                $c.TextRange.Font.Color.RGB = 0
            }
        }
    }
}
Image $s "cabosses_cacao.webp" 670 150 254 | Out-Null

# ---------- Slide 2 ----------
$s = Nouvelle "Ce que j'ai fait" (
    "J'ai collecté 28 sources, dont la météo sur 349 points situés dans les zones de culture, repérés grâce à la carte MapSPAM. " +
    "J'ai écrit les règles de test avant de lancer les modèles. Les années 2005 à 2009 servent seulement à l'entraînement ; " +
    "ensuite chaque année de 2010 à 2026 est prévue avec un modèle entraîné sur le seul passé. " +
    "Résultat : aucun modèle à facteurs ne bat la prévision simple, et pour le rendement il fait même moins bien que le prix de la veille. " +
    "En revanche, la volatilité se prévoit bien par son propre passé. " +
    "SHAP montre sur quoi le modèle s'appuie, pas si cela l'aide : le climat pèse beaucoup dans SHAP, mais le retirer ne dégrade pas la prévision.")
Texte $s 36 95 888 230 @(
    "Données : 28 sources, 328 variables, quotidiennes de 2005 à 2026",
    "Règles de test fixées avant les résultats",
    "Gradient Boosting (Random Forest en contrôle), testé année par année de 2010 à 2026, sans information future",
    "Résultat : les facteurs ne battent la prévision simple sur aucune des 9 cibles ; pour le rendement, le modèle fait moins bien que le prix de la veille",
    "La volatilité se prévoit bien par son propre passé (modèle HAR)",
    "SHAP attribue 18 à 27 % au climat, alors que retirer le climat ne dégrade pas la prévision",
    "Site : lantoniol-cell.github.io/cacao"
) 16 | Out-Null
$carte = Image $s "carte_mapspam_monde.webp" 0 330 720
$carte.Left = (960 - $carte.Width) / 2
Texte $s $carte.Left ($carte.Top + $carte.Height + 2) 720 24 @("Zones de culture du cacao (MapSPAM), utilisées pour placer les 349 points météo") 11 $false | Out-Null

# ---------- Slide 3 ----------
$s = Nouvelle "Limites et améliorations" (
    "Les limites principales : les changements de contrat créent de faux sauts de prix, et on a peu d'observations indépendantes à long terme. " +
    "Pendant la crise 2024-2026, l'intervalle de volatilité est trop étroit : il couvre 76 à 84 % des cas au lieu des 90 % prévus. " +
    "Pour décembre, la priorité est la courbe des futures de New York et Londres, avec Bloomberg, pour construire un outil d'aide à la décision. " +
    "Ensuite : ne garder que les épisodes météo extrêmes, réduire le nombre de variables pour les longs horizons, " +
    "et mieux décrire les saisons pour prévoir la production. Si vous avez des idées pour la suite, je suis preneuse.")
$h1 = Texte $s 36 100 432 30 @("Limites") 20 $false
$h1.TextFrame.TextRange.Font.Bold = -1
$h2 = Texte $s 492 100 432 30 @("Améliorations pour décembre") 20 $false
$h2.TextFrame.TextRange.Font.Bold = -1
Texte $s 36 140 432 380 @(
    "Faux sauts de prix aux changements de contrat (CC=F)",
    "Peu d'observations indépendantes à long terme (environ 35 fenêtres à 120 séances)",
    "Pas de données de stocks ni de maladies des arbres",
    "Données FAOSTAT révisées après coup",
    "Crise 2024-2026 : l'intervalle de volatilité ne couvre que 76 à 84 % des cas au lieu de 90 %"
) 16 | Out-Null
Texte $s 492 140 432 380 @(
    "Courbe des futures New York et Londres (Bloomberg) et outil d'aide à la décision",
    "Météo : ne garder que les épisodes extrêmes",
    "Moins de variables pour les longs horizons (surapprentissage)",
    "Production : indicateurs de saison (pluie de la saison sèche, jours de déficit)",
    "Piste plus longue : repérer les plantations par image satellite"
) 16 | Out-Null

}

# Slides 1 a 3 : theme clair ; slides 4 a 6 : memes slides sur fond noir, pour comparer.
$script:sombre = $false; Construire
$script:sombre = $true; Construire

$pres.SaveAs($sortie, 24)
$apercu = Join-Path $dossier "apercu"
New-Item -ItemType Directory -Force $apercu | Out-Null
for ($i = 1; $i -le $pres.Slides.Count; $i++) { $pres.Slides.Item($i).Export((Join-Path $apercu "slide$i.png"), "PNG", 1600, 900) }
$pres.Close()
if ($ppt.Presentations.Count -eq 0) { $ppt.Quit() }
"Écrit : $sortie"
