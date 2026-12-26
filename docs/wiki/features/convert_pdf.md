# Convertir un PDF

## À quoi ça sert

Exporter les pages d'un PDF en images **JPG**, **PNG** en **texte (.txt)** ou en **ODT, ODS, ODP, DOCX, XLSX, PPTX**
depuis un seul outil. Tout est traité localement ; le PDF reste inchangé.

**PDF/A-2b** crée une archive en images avec un profil couleur sRGB. La résolution choisie détermine la netteté. Les liens sont inactifs. Par défaut, la copie ne contient que les images. Pour retrouver le texte existant, cochez **Conserver le texte sélectionnable**. Ce choix se désactive à chaque changement de PDF. Attention, du texte masqué peut redevenir lisible. Les pages scannées sans texte restent des images. Si aucune page choisie ne contient de texte, effectuez d’abord une reconnaissance de texte. Les mots sont comptés et comparés page par page après réouverture. Toute différence bloque la copie. L’ordre de lecture et la position des sélections peuvent varier. Aplatissez les formulaires avant l'export. Chaque page est contrôlée puis veraPDF vérifie la copie complète hors ligne. Un échec empêche la création du fichier. Cette vérification concerne le profil PDF/A-2b, sans authentifier le contenu. Ce format apparaît dans la liste seulement si le vérificateur est installé. Le paquet `.deb` ne le contient pas. Avec le code source, placez OpenJDK 21 dans `.venv/opt/archival/jre` et le fichier CLI de veraPDF 1.30.4 dans `.venv/opt/archival/vera/bin/cli.jar`.

## Comment faire

Ouvrez **Convertir un PDF** depuis l'accueil, **Outils** ou un PDF ouvert.
Déposez le PDF et choisissez le **Format de sortie** :

- **JPG** ou **PNG** : une image par page. Choisissez la résolution, de 72 à
  300 ppp (150 par défaut), puis le dossier de destination.
- **TXT** : extrait le texte sélectionnable dans un fichier UTF-8. Le réglage
  de résolution est masqué. Un nom comme `rapport_texte.txt` est proposé.
- **ODT** et **DOCX** fournissent du texte modifiable avec des sauts de page. DOCX estime l’orientation et le format de la première page, les tailles de texte, les retraits et les largeurs des colonnes.
- **ODS** et **XLSX** produisent une feuille par page. ODS sépare les colonnes aux tabulations. XLSX utilise aussi les espacements et les alignements, y compris pour retrouver des cellules vides. Les valeurs restent du texte, même si elles commencent par un signe égal. DOCX et XLSX repèrent aussi des cellules vides grâce aux alignements répétés, même quand aucune ligne du tableau n’est complète.
- **ODP** et **PPTX** affichent une image par diapositive. PPTX adopte les proportions de la première page. Cochez **Blocs de texte modifiables sans images** pour placer uniquement le texte sélectionnable sur des diapositives blanches. Les lignes proches avec le même retrait peuvent former un bloc modifiable commun.

Dans un tableau aux bordures nettes, **DOCX**, **XLSX** et **PPTX** en mode texte modifiable peuvent retrouver les cellules fusionnées sur plusieurs lignes ou colonnes. Les retours à la ligne restent dans la même cellule. Vous pouvez modifier chaque tableau dans votre suite bureautique.

Si deux tableaux côte à côte ont le même bord supérieur, Word les place dans deux cellules voisines et Excel les sépare par une colonne vide. Une note en marge peut passer sous les tableaux. Pour conserver sa position sur la page, choisissez **PPTX** avec le texte modifiable.

Laissez **Pages à convertir** vide pour toutes les pages, ou indiquez une
sélection comme `1-3,5`. Les pages sont traitées dans l'ordre du document.
Cliquez sur **CONVERTIR LE PDF**. Vous pouvez annuler pendant le traitement.

## Résultat

Pour les images JPG et PNG, ouvrez **Avant / Après** avec **Ctrl+Maj+P**.
Si vous avez choisi `2,4`, la première image s’affiche en face de la page 2,
la seconde en face de la page 4. Les pages non exportées n’ont pas d’image
correspondante. L’aperçu réduit les grandes images pour l’affichage.
Si une image est remplacée ou supprimée, son aperçu disparaît.

Le résultat reste dans la page avec les fichiers créés et **OUVRIR LE DOSSIER**.
Par défaut, les images portent le nom du PDF suivi du numéro de page source,
par exemple `rapport_page-1.jpg`. Avec les [noms de sortie neutres](../privacy.md),
la première image devient `document_page-1.jpg`. Si un de ces noms existe, choisissez un autre dossier :
aucun fichier existant n'est remplacé. Le fichier texte proposé prend `-2`,
`-3`, etc. si nécessaire. Une erreur ou une annulation ne publie pas de sortie
partielle.

## Limites

Le PDF source peut contenir jusqu’à 2 000 pages pour le TXT et 500 pour les
autres formats. La sortie totale est limitée à 256 Mio et chaque page à
20 millions de pixels. Une résolution plus
basse réduit la taille et la netteté. Les annotations visibles sont incluses
dans les images ; les liens, formulaires interactifs et signatures numériques
ne deviennent pas des fonctions interactives dans le résultat.

Vérifiez les cellules fusionnées avant de réutiliser les données. Si les traits sont pâles ou interrompus, ou si des tableaux sont imbriqués, le résultat peut se limiter à des blocs de texte ou des colonnes estimées. La détection des bordures s’applique aux tableaux de 64 colonnes, 256 lignes et 5 000 cellules au maximum, sur des pages de 1 800 points de côté et 900 000 points carrés au plus.

Les exports de texte peuvent révéler du contenu masqué. Relisez les colonnes, les tableaux et l’ordre des mots. La disposition est estimée pour les pages jusqu’à 5 000 mots et 100 000 caractères. Si elle manque, DOCX et XLSX reprennent les lignes brutes. Pour PPTX, utilisez alors les diapositives en images. Le XML du contenu est limité à 16 Mio.

TXT est limité à 16 Mio au total et un million de caractères par page.
Il ne conserve pas la mise en page ni les images et ne reconnaît pas le texte
des scans. Si aucun texte sélectionnable n'est trouvé, aucun fichier n'est
créé : utilisez [Reconnaître le texte (OCR)](ocr_pdf.md), puis convertissez la
copie obtenue. Déverrouillez d’abord les PDF qui demandent un mot de passe à l’ouverture.
Les documents portant une signature numérique détectée et les contenus
interactifs dont l’apparence ne peut être conservée sont refusés. Pour un
formulaire rempli, créez d’abord une copie aplatie avec
[Formulaires PDF](pdf_forms.md) ou, s'il le refuse, imprimez-le en PDF depuis
votre lecteur habituel.
