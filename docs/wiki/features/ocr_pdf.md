# Reconnaître le texte (OCR)

## À quoi ça sert

Rendre un PDF scanné recherchable : le texte des pages scannées est reconnu sur
cet ordinateur, puis ajouté de façon invisible. Vous pouvez ensuite chercher,
sélectionner et copier ce texte dans un lecteur PDF.

## Comment faire

Ouvrez **Reconnaître le texte (OCR)** depuis **Accueil → Optimiser** ou
depuis un PDF ouvert avec **Outils**. Pour traiter un seul PDF, déposez-le
dans la zone prévue.

Vérifiez la langue cochée. À l’ouverture du document, l’outil cherche une
page sans texte parmi les trois premières et en lit une seule en local.
PriveoPDF peut proposer le français, l’anglais, l’allemand,
l’espagnol, l’italien, le portugais, le néerlandais, le polonais, le roumain,
le russe, l’ukrainien, l’arabe, le japonais et le chinois simplifié si les
modèles correspondants sont installés. Sur une page courte ou multilingue,
vérifiez vous-même les langues. La détection s’arrête au bout de huit secondes.
Si le résultat est incertain, la sélection reste inchangée. Cliquez sur
**ANNULER** pendant la détection ou cochez vos langues directement pour
garder la main.

Cochez la ou les langues du document, trois au plus. **Anglais**, **Français**
et **Espagnol** sont toujours affichés ; toute autre langue dont le modèle est
installé s'ajoute à la liste. La langue de l'interface est cochée d'office si
son modèle est installé. Une langue grisée n'est pas installée ; son infobulle
donne la commande à saisir dans un terminal, par exemple :

```bash
sudo apt install tesseract-ocr tesseract-ocr-fra
```

Pour ajouter une langue, cliquez sur **AJOUTER UNE LANGUE…**, choisissez-la
dans la liste (recherche par nom) et cliquez sur **INSTALLER** : le programme
d'installation du système demande votre mot de passe et installe le modèle ;
PriveoPDF ne télécharge rien lui-même. La langue est cochée dès que le modèle
est présent. Sans programme d'installation graphique, **COPIER LA COMMANDE**
donne la commande à coller dans un terminal (`sudo apt install
tesseract-ocr-<code>`). Codes des langues courantes : `deu` allemand, `ita` italien,
`por` portugais, `nld` néerlandais, `pol` polonais, `ron` roumain, `rus` russe,
`ara` arabe, `tur` turc, `ell` grec, `swe` suédois, `dan` danois, `nor`
norvégien, `fin` finnois, `ces` tchèque, `hun` hongrois, `ukr` ukrainien, `heb`
hébreu, `jpn` japonais, `kor` coréen, `chi_sim` chinois simplifié, `chi_tra`
chinois traditionnel, `hin` hindi, `vie` vietnamien, `cat` catalan, `eus`
basque, `bre` breton, `lat` latin. La liste complète : `apt search
tesseract-ocr-`. Une langue inconnue de PriveoPDF s'affiche par son code.

Si aucun modèle n'est installé, le bouton reste désactivé et la même commande
s'affiche dessous. Un fichier de destination est proposé d'office dans le
dossier du PDF, par exemple `facture_recherchable.pdf` ; **CHANGER…** permet
d'en choisir un autre. Cliquez sur **RECONNAÎTRE LE TEXTE**. La progression
s'affiche page par page et vous pouvez annuler.

Pour ne traiter que certaines pages (une photo ou une page manuscrite à laisser
de côté, ou un document de plus de 50 pages scannées), ouvrez
**OPTIONS AVANCÉES** et saisissez les pages à reconnaître, par exemple
`1-50, 52`. Vide, le champ traite toutes les pages scannées. Les autres pages
restent telles quelles ; un long document se traite en plusieurs passes, en
relançant l'outil sur le fichier produit avec les pages suivantes.

### Traiter plusieurs PDF

Cliquez sur **Choisir un lot de 2 à 50 PDF…** et sélectionnez les fichiers
ensemble. Vérifiez les noms des copies dans la liste et le dossier commun.
Si un nom existe déjà, l’outil propose un numéro libre. Vous pouvez changer
le dossier avant de commencer. Dans ce mode, déposer un nouveau lot remplace la liste. Les noms sont fixés au départ du traitement. Le réglage des noms neutres s’appliquera au prochain lot choisi.

Cochez une à trois langues pour le lot, puis cliquez sur **RECONNAÎTRE LE TEXTE
DU LOT**. Chaque PDF est traité séparément dans l’ordre affiché. Toutes les
pages scannées sont prises en compte. Les limites ci-dessous s’appliquent à
chaque PDF. Pour choisir des pages, détecter une langue ou traiter un PDF
signé, revenez à **Un seul PDF**. Retirez les fichiers signés, protégés ou
endommagés avant de lancer le lot.

Si un fichier échoue pendant le traitement, les suivants passent à leur tour.
**ANNULER** arrête le traitement en cours et empêche le lancement des suivants.
Les copies déjà créées restent dans le dossier. Le bilan numéroté indique
les copies enregistrées, les erreurs et les fichiers non traités.

## Résultat

Chaque copie indique la confiance moyenne des pages reconnues sur 100 et le nombre de pages sous 70. Cet indice aide à choisir les textes à relire. Même un score élevé ne garantit pas l’exactitude du texte. Sur un scan pâle, sombre ou partiellement dans l’ombre, une seconde lecture peut améliorer le résultat. PriveoPDF renforce le contraste sur une image temporaire en tenant compte de l’éclairage autour du texte. L’aspect du PDF est conservé.

Le résultat s'affiche sous le bouton : fichier créé, puis le nombre de pages
rendues recherchables, de pages laissées intactes (déjà textuelles, ou non
choisies) et de pages sans texte détecté. **OUVRIR LE PDF** et **OUVRIR LE
DOSSIER** sont proposés.

Les pages qui contiennent déjà du texte restent intactes. PriveoPDF peut
repérer une page sur le côté ou à l’envers, même avec une seule ligne
en caractères latins bien contrastés. Si les lignes sont inclinées d’environ
2 à 15°, il peut redresser une image temporaire pour suggérer une langue
et reconnaître les mots. La sélection suit l’inclinaison du texte d’origine.

La copie garde l’orientation de la page. Sur une page à l’envers ou de
travers, certains lecteurs peuvent inverser l’ordre des mots ou séparer
les lettres au copier-coller. Vérifiez les références importantes.
Utilisez [Faire pivoter des pages](rotate.md) avant l’OCR pour corriger
un quart de tour ou un demi-tour. L’original reste intact et aucun fichier
existant n’est remplacé.

Aucun fichier n'est créé si toutes les pages (ou toutes les pages choisies)
contiennent déjà du texte ou si aucun texte n'est reconnu. Vérifiez alors la
langue cochée et la netteté du scan.

## Limites

La reconnaissance peut se tromper, surtout sur un scan flou, une écriture
manuscrite, un tableau complexe ou une petite police : relisez le texte
important. Une page qui mélange déjà du texte et une image scannée est
laissée telle quelle. Trois langues au plus par passe.

Un document est limité à 500 pages, dont 50 pages scannées au format A4 au plus
(25 en A3 ; format maximal A2) par passe, et à trente minutes de traitement.
Au-delà, choisissez les pages dans **OPTIONS AVANCÉES** et procédez en plusieurs
passes, ou divisez le document avec [Diviser un PDF](split.md). Les PDF
chiffrés ou endommagés sont refusés, comme une page scannée qui porte
une annotation, un champ de formulaire ou un recadrage. La conversion PDF/A n’est pas prise en charge.

Un PDF qui porte une signature numérique est signalé dès son chargement :
l'OCR la rendrait invalide. Cochez **Produire une copie sans signature** pour
continuer ; la copie ne contient plus la signature numérique, l'original n'est
pas modifié et une signature visible reste une simple image. La case est
décochée à chaque nouveau fichier. Si la signature est posée sur une page
scannée, cette page reste refusée comme toute annotation.

Les modèles Tesseract viennent des paquets du système (Linux Mint 22, Ubuntu
24.04) ; PriveoPDF ne les télécharge jamais. La DEV Linux accepte aussi des modèles privés vérifiés, en lecture seule et sans remplacer ceux du système.
