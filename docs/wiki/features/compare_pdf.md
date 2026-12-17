# Comparer PDF

## À quoi ça sert

Affichez deux versions côte à côte avec une vérification distincte du texte sélectionnable.

## Comment faire

Ouvrez **Comparer PDF** et choisissez un PDF dans chaque colonne. Changez de
page pour avancer dans les deux versions. **Voir le texte** affiche le texte
extrait et place les deux vues au premier écart. Si les aperçus ont les mêmes
dimensions en pixels, **Voir les écarts** affiche à droite les différences
entre les deux images. Les zones identiques sont blanches.

En mode texte, **Écart suivant** et **Écart précédent** parcourent les ajouts, suppressions et remplacements de la page. Les numéros de ligne sont indiqués séparément. En mode visuel, le compteur indique le nombre exact de pixels modifiés dans l’aperçu. **Écart suivant** agrandit la même zone des deux côtés. La position en pixels part du coin supérieur gauche. Revenez avant la première zone pour retrouver la page entière.

Cochez **Structure** pour comparer les compteurs des documents entiers
(liens, commentaires, formulaires, etc.) et la présence de propriétés Info
ou XMP. Les écarts apparaissent en premier. Décochez pour revenir aux pages.

## Résultat

Le message sous les aperçus concerne la page affichée. Il compare les dimensions,
les pixels des aperçus et le texte extrait. Aucun fichier n’est créé.
Quitter l’outil efface la comparaison.

## Limites

Le grand côté de l’aperçu mesure 1 000 pixels. Des détails peuvent échapper à la
comparaison. Deux aperçus identiques ne prouvent pas que les fichiers sont identiques.
L’outil ne réaligne pas les pages et ne valide pas les signatures. Des nombres identiques ne garantissent pas que les objets ou les valeurs des métadonnées sont identiques. Il ne fait pas d’OCR. Déverrouillez les PDF protégés au préalable.
Le texte est limité à 100 000 caractères par page.
Les écarts proches peuvent être regroupés. La comparaison affiche jusqu’à 250 groupes de texte par page, en réunissant les écarts restants dans le dernier groupe.
