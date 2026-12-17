# HTML vers PDF

## À quoi ça sert

Imprimez un fichier HTML local avec titres, listes, tableaux et images intégrées. Le texte reste sélectionnable.

## Comment faire

Choisissez un fichier HTML ou HTM en UTF-8, réglez le papier, les marges et l’orientation, puis créez le PDF. Pour inclure une image, intégrez ses données PNG ou JPEG en Base64 dans la balise image du fichier.

Pour imprimer un catalogue sur plusieurs colonnes, essayez le format paysage. Les grilles qui adaptent le nombre de colonnes à la largeur disponible tiennent compte du papier et des marges. Vérifiez l’aperçu du PDF avant de l’envoyer.

Les conteneurs simples comme `div`, `section` et `main` peuvent disposer les éléments en grille CSS ou en rangée Flexbox. Le moteur reprend les largeurs fixes ou proportionnelles, les espacements, les fonds, les bordures et les images intégrées. Il prend aussi en charge les règles simples de `@media print` et les sauts de page avec `break-before: page` ou `break-after: page`.

### Composer un catalogue qui s’adapte au papier

Avec des marges de 10 mm sur une feuille A4, ces trois fiches se placent sur une ligne en paysage. En portrait, la troisième passe à la ligne et reste centrée. Ajoutez une image intégrée dans chaque fiche pour illustrer le catalogue.

```html
<style>
  main { display: flex; flex-wrap: wrap; justify-content: center; gap: 12pt 16pt }
  article { flex: 0 0 216pt; padding: 8px; background-color: #e5f2f3 }
  article img { width: 100% }
</style>
<main>
  <article>Aster</article>
  <article>Cobalt</article>
  <article>Delta</article>
</main>
```

La première valeur de `gap` sépare les lignes, la seconde les colonnes. Vous pouvez aussi utiliser `row-gap` et `column-gap`. Pour répartir la place libre entre les fiches de chaque ligne, remplacez `flex: 0 0 216pt` par `flex: 1 1 216pt`.

## Résultat

Les liens deviennent du texte. Les images conservent leurs proportions et sont réduites si nécessaire. Les métadonnées des images sont retirées et la transparence est remplacée par du blanc.

## Limites

Les grilles et rangées sont limitées à 12 colonnes et ne peuvent pas être imbriquées entre elles ou avec des tableaux. Le retour automatique concerne les rangées horizontales. Indiquez une largeur ou une base avec `width` ou `flex-basis` pour maîtriser les coupures. Le moteur conserve l’ordre des éléments et ne reproduit pas le rétrécissement automatique ni les positions imposées du navigateur. Vérifiez les sauts de page des grandes fiches, qui peuvent s’étendre sur deux pages.

Jusqu’à 1 Mio au total, 500 pages et 32 images fixes cumulant 10 millions de pixels. Aucun script, téléchargement, fichier image séparé ou SVG. Le moteur accepte notamment les couleurs RVB, bordures, marges, alignements et sauts de page. Les styles intégrés peuvent cibler un élément, une classe, un identifiant et un parent ou ancêtre. Les feuilles de style sont limitées à 32 Kio et 128 sélecteurs. Vérifiez les tableaux et le contenu masqué avant de partager la copie.
