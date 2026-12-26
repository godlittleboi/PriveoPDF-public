# Créer un PDF

## À quoi ça sert

Rassemblez des photos et des images, une par page, ou transformez un fichier
texte, un classeur ou une présentation en PDF. Les fichiers restent sur cet ordinateur.

## Comment faire

Ouvrez **Créer un PDF** depuis l’accueil ou **Outils**. Déposez des images JPG,
JPEG ou PNG, ou un seul fichier TXT, DOCX, ODT, HTML, XLSX, ODS, PPTX ou ODP. Vous pouvez aussi parcourir vos fichiers.
Pour les images, sélectionnez une ligne puis utilisez **Monter** et **Descendre**
ou faites-la glisser. **Retirer** enlève la ligne sans supprimer le fichier.

Choisissez A4, A5 ou Letter et des marges de 0 à 50 mm. En mode automatique,
chaque page suit l’orientation de son image. Le texte utilise le format portrait.
Vérifiez la destination proposée à partir du premier fichier puis cliquez sur
**Créer le PDF**. Vous pouvez annuler le traitement.

## Résultat

Les images gardent leurs proportions. Les zones transparentes deviennent blanches.
Le texte revient à la ligne et se répartit sur les pages. Un fichier existant
est préservé. Vous pouvez ouvrir le PDF, son dossier ou continuer avec un autre outil.

Pour les documents **DOCX ou ODT**, les paragraphes, les titres reconnus et
les tableaux simples restent dans l’ordre du document. Les lignes longues
passent à la ligne dans leur cellule. Le PDF reprend les sauts de page
explicites dans les paragraphes et ceux entre pages d’un document exporté
par PriveoPDF. Les images JPG et PNG insérées comme caractères dans le corps
du document sont centrées sous leur paragraphe et gardent leurs proportions.

Un classeur **XLSX ou ODS** donne une grille par feuille visible et non vide.
Les colonnes et les lignes gardent leurs repères. Les grands tableaux se
répartissent sur plusieurs pages. À partir de cinq colonnes, l’orientation
automatique passe au paysage.

Pour les présentations **PPTX ou ODP**, chaque diapositive visible devient une
page, en paysage par défaut. Le texte des zones simples et les images JPG ou PNG
intégrées sont réorganisés. Les notes, les animations et les masques ne sont
pas reproduits. Relisez le PDF avant partage. Des éléments recouverts par
d’autres objets peuvent réapparaître.

## Limites

Jusqu’à 100 images fixes, 64 Mio et 20 millions de pixels par image, 256 Mio
de pixels RVB décodés au total. Les images ne sont pas rendues recherchables
automatiquement. Pour cela, utilisez [Reconnaître le texte (OCR)](ocr_pdf.md).
Le TXT doit être en UTF-8 et utiliser des caractères occidentaux, accents
et euro compris. La limite est de 1 Mio et 500 pages. En cas de caractère
incompatible, la création est refusée.

Le [HTML](html_to_pdf.md) (UTF-8, 1 Mio) accepte listes, styles, tableaux et images PNG ou JPEG intégrées en Base64. Les fichiers
DOCX et ODT sont limités à 16 Mio, avec un XML principal de 2 Mio et 12 cellules
par ligne de tableau. Les colonnes ont une largeur uniforme. Les images
flottantes, celles des tableaux, les styles d’origine, les en-têtes, les notes
et les numéros de liste ne sont pas repris. Un graphique est ignoré dans un
DOCX et bloque un ODT. Une zone de texte, un objet inséré, une liste ou une
case de formulaire, un tableau imbriqué, un SmartArt ou une équation bloque
la création : utilisez [Word vers PDF](word_to_pdf.md). Jusqu’à
100 images intégrées, avec les mêmes limites de pixels. Les images liées
ou recadrées peuvent bloquer la création. La pagination peut changer et du
contenu masqué peut apparaître. Relisez le PDF avant partage. Aucune ressource
externe n’est téléchargée.

Les classeurs utilisent les valeurs enregistrées sans ouvrir de lien ni
recalculer les formules. Les résultats peuvent être anciens. Les dates et les
montants peuvent apparaître en chiffres bruts. Graphiques, styles et images
sont ignorés. Une formule sans résultat enregistré peut bloquer l’import.
Vérifiez les valeurs avant partage, notamment celles masquées par le format.
Limites par feuille : 52 colonnes, 10 000 lignes non vides, 100 000 cases
au total, dont environ 35 000 remplies dans un XLSX ou 12 000 dans un ODS,
moins avec des formules. Le fichier est limité à 16 Mio et chaque partie XML à 2 Mio.

Jusqu’à 100 diapositives et quatre images par page. Le texte des tableaux et
des groupes est repris. Un SmartArt, une équation ou un objet inséré bloque
la création. Un graphique est ignoré dans un PPTX et bloque un ODP. Dans un
PPTX, les modèles 3D et les contrôles de formulaire sont ignorés. Le numéro de
diapositive n’est repris que si le fichier l’enregistre. Une diapositive trop
dense, vide ou sans contenu reconnu bloque la création. Les mêmes limites de taille de
fichier, de XML et de pixels s’appliquent. Le texte doit utiliser des caractères
occidentaux. Les macros et les liens ne sont jamais exécutés.
