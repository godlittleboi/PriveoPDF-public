# Vérifier avant partage

## À quoi ça sert

Consulter les propriétés Info et XMP, modifier certains champs dans une copie,
retirer les métadonnées globales, nettoyer une copie en profondeur ou reconstruire les pages en images.
Les deux valeurs restent affichées quand Info et XMP divergent.

## Comment faire

Ouvrez **Vérifier avant partage** depuis l'accueil ou **Outils**, puis choisissez
un PDF. Une phrase résume le bilan, puis un tableau **Élément · Dans ce PDF ·
À faire** liste les métadonnées trouvées (titre, auteur, dates…) et les
éléments à relire (liens, commentaires, pièces jointes…), avec l'action
utile. **Détails techniques** (replié) montre Info, XMP et toutes les
propriétés brutes. Une analyse
incomplète affiche des minimums : zéro ne prouve alors pas une absence. Sa cause
s’affiche sur la ligne suivante (fichier illisible, limite d’analyse atteinte,
délai dépassé…).

Depuis un document déjà ouvert, **Outils → Vérifier avant partage** lance
automatiquement l'analyse. Si vous changez rapidement de document, le bilan
porte sur le dernier document sélectionné. **Annuler** ou quitter la page
interrompt l'analyse et sa reprise éventuelle ; revenir dans l'outil la relance.

**Supprimer les métadonnées** est sélectionné par défaut. Une copie
`<nom>_sans-métadonnées.pdf` est proposée d'office (**CHANGER…** pour une autre
destination) ; lancez l'action. Si aucun conteneur global n'est
présent, aucun fichier n'est créé ; la photocopie reste possible.

**Modifier les métadonnées** crée uniquement une copie, nommée par défaut
`<nom>_métadonnées.pdf`. Renseignez le titre, l'auteur, le sujet ou les mots-clés
(256 caractères imprimables par champ). Un champ vide garde sa valeur actuelle.
Cochez **Retirer** pour supprimer ce champ. Cliquez sur **MODIFIER LES MÉTADONNÉES**.
Si les valeurs sont déjà identiques, aucun fichier n'est créé.

Seules les propriétés classiques (Info) sont modifiées. Les propriétés XMP
restent intactes et peuvent encore afficher les anciennes valeurs dans certains
lecteurs. Comparez les deux dans **Détails techniques**. Pour retirer les deux
ensembles de propriétés, utilisez **Supprimer les métadonnées**.

**Quelles pages relire ?** Le bilan indique où il détecte du texte invisible,
très clair ou minuscule, des annotations masquées ou une ligne qui débute
hors de la page visible ou d’une découpe rectangulaire simple. Ces indices
incluent parfois du texte utile, comme une couche OCR. Le nettoyage conserve
le texte de la page. Relisez les pages encore signalées dans **Après**.
Pour retirer une couche de texte invisible, vérifiez l’aperçu de la photocopie
avant de l’exporter.

**Texte sous un rectangle ?** Cette ligne signale les pages où un rectangle
plein ou une annotation simple semble recouvrir le début d’une ligne. Un
masque blanc peut laisser un nom ou un numéro accessible par recherche,
même après fusion avec la page. Le bilan indique les pages sans reproduire
le texte. Les images, formes complexes et masques au milieu d’une ligne
peuvent passer inaperçus. Vérifiez chaque zone et utilisez
[Caviarder un PDF](redact_pdf.md) pour retirer les informations sensibles
d’une copie. Le nettoyage peut retirer une annotation et révéler le texte.

**Photos JPEG.** Seul le nettoyage en profondeur retire les balises APP1
(EXIF, XMP), APP13 et les commentaires repérés dans les en-têtes des images
JPEG séparées. Il retire aussi la seconde image ou la vidéo qu’un téléphone
range après la photo affichée ; l’image visible ne change pas. Il conserve le
profil couleur ICC et vérifie les pixels décodés.
D’autres données peuvent subsister, notamment dans les images intégrées
directement aux instructions de la page. Le bilan examine jusqu’à 500 pages
et 64 Mio de JPEG à filtre unique. Les photos à nettoyer sont limitées à
20 millions de pixels chacune et 50 millions au total. Des filtres JPEG
combinés ou une limite dépassée rendent le bilan incomplet et bloquent
le nettoyage en profondeur.

**Nettoyer en profondeur** propose une copie séparée `<nom>_nettoyé.pdf`.
Lisez la colonne **Avant**, puis confirmez la suppression des métadonnées
globales, annotations, liens, formulaires et réponses, actions, signets et
balises d'accessibilité. Si des pièces jointes sont détectées, leur nombre
s'affiche et une seconde case vous demande de confirmer leur retrait.
Aucun fichier joint n'est ouvert. L'original reste intact.

Après vérification de la copie, la colonne **Après** indique le nombre de pages,
l'état d'Info et de XMP et les résultats des catégories contrôlées.
Un tiret signale une mesure indisponible. Une analyse incomplète, une source
modifiée, un PDF protégé par mot de passe, des calques, une marque de caviardage en attente ou
des résidus détectés bloquent la création de la copie. Le contrôle parcourt
au plus 50 000 éléments et compare jusqu'à 64 Mio d'instructions de page brutes.

**Relisez les pages.** Retirer une annotation peut révéler ce qu'elle masquait.
Le texte invisible, y compris l'OCR, les images et leurs données intégrées
peuvent rester. Le nettoyage ne caviarde pas le contenu et ne garantit
aucun anonymat. Vérifiez aussi le nom proposé avant de partager le PDF.

Pour **Photocopier le PDF — images uniquement**, lisez l'avertissement puis
préparez l'aperçu. Parcourez les pages et zoomez pour vérifier les petits textes.
L'aperçu montre le PDF reconstruit, avec les mêmes réglages que l'export.
Tant que l'aperçu n'est pas prêt, le bouton reste grisé et la raison s'affiche
dessous. Une copie `<nom>_photocopie.pdf` est proposée ; cliquez sur
**CRÉER LA PHOTOCOPIE**.
Vous pouvez annuler le rendu ou la vérification. Un document modifié exige
un nouvel aperçu. Un formulaire rempli est refusé : créez d'abord une
copie aplatie avec [Formulaires PDF](pdf_forms.md) ou, s'il le refuse,
imprimez-le en PDF depuis votre lecteur habituel.

Seules la suppression globale et la photocopie proposent **Remplacer ce PDF**.
Vous devez confirmer à chaque traitement. Pour la photocopie, la confirmation
rappelle la perte du texte et des fonctions interactives.

## Résultat

Le résultat s'affiche sous le bouton, avec les tailles avant et après. Le bilan
est recalculé sur le résultat. **OUVRIR LE PDF** ouvre le PDF, **OUVRIR LE
DOSSIER** son dossier.
Le mode standard retire Info et XMP globaux en conservant texte, annotations,
liens, formulaires et pièces jointes. La photocopie conserve seulement les
images des pages : ni texte sélectionnable, ni OCR, ni anciens objets cachés.
Le nom et les informations visibles ne sont pas anonymisés.

## Limites

Le correctif candidat #284 adapte la protection mémoire au lanceur Beta.
La photocopie reste à valider sur Linux Mint : aperçu, export, annulation et
limite mémoire. Ne cochez que les contrôles réellement effectués dans Beta.

La photocopie exige Linux 6.5+, systemd utilisateur 255+, libsystemd0, cgroups v2,
bubblewrap et les protections Landlock/seccomp du lanceur. Si la protection mémoire est indisponible ou le budget atteint,
aucune sortie n'est publiée. Windows n'est pas qualifié.
Le profil est couleur, 200 dpi, compression sans perte ; la taille peut augmenter
et la netteté diminuer au zoom. Limites : 500 pages, 20 millions de pixels par
page, 256 Mio de pixels cumulés, 1,5 Gio de mémoire du groupe, swap interdit et
120 secondes par opération. Une limite dépassée ne réduit jamais silencieusement
la qualité. Les signatures apposées interdisent les transformations ; l'inspection
reste possible. Déverrouillez d'abord un PDF protégé par mot de passe.
Aucune conformité PDF/A ou PDF/UA, sûreté générale ou anonymat n'est certifié.
Les temporaires privés sont nettoyés ; cela ne promet pas un effacement physique
sécurisé sur le disque ou dans les sauvegardes.
