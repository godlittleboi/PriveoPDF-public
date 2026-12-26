# Modifier PDF

## À quoi ça sert

Corrigez un passage de texte simple ou ajoutez des annotations dans une copie du PDF.

## Comment faire

Cliquez sur **Annoter PDF** en haut de l’accueil ou du lecteur. Le raccourci
reprend la page affichée et active **Fusionner les ajouts au PDF** pour un
nouveau travail. Décochez cette case pour garder les nouveaux éléments
modifiables. **Modifier PDF** ouvre aussi cet éditeur depuis le catalogue.

Cliquez sur **Texte**, puis sur la page pour écrire à cet endroit.
**Image** importe un PNG ou JPEG. **Lien** associe une zone à une page
ou une adresse HTTPS. **Supprimer** propose la sélection, un objet de la
page ou une annotation déjà présente. Un retrait ne garantit pas le caviardage.
Pour signer vos modifications, choisissez **Signer** puis **Signature
électronique visible avec certificat**. Enregistrez la copie proposée,
vérifiez la page et la position du cartouche puis confirmez la signature.
Une signature dessinée ou une image reste une marque visuelle.

### Corriger le texte d’origine

Pour corriger un mot, double-cliquez dessus avec **Texte**. La ligne s’ouvre
sur la page avec le mot sélectionné. Écrivez le nouveau mot, puis appuyez
sur **Ctrl+Entrée** pour vérifier le résultat. **Échap** annule la saisie
sur la page. Comparez **Voir l’original** et **Voir la correction** au même
zoom. Enregistrez une copie ou ajoutez cette correction à la liste.

**Changer le style d’un mot.** Double-cliquez par exemple sur le mois
d’un devis, puis choisissez une couleur et le gras. Étendez la sélection
pour modifier plusieurs mots. Utilisez **Ctrl+B**, **Ctrl+I** et **Ctrl+U**
pour le gras, l’italique et le soulignement. La police et la taille
s’appliquent aussi à la sélection. Revenez au réglage d’origine pour
retirer un choix. Sans sélection, les réglages portent sur le passage.

Vérifiez les mots voisins dans l’aperçu. Un brouillon activé conserve
jusqu’à 2 048 plages de style pour l’ensemble des corrections. Vous
pouvez aussi corriger plusieurs mots d’une même ligne, même après avoir
rouvert une copie ou si la police change au milieu d’un mot.

Sur « Forfait **octobre** 100 EUR », remplacez par exemple « Forfait
octobre » par « Circuit janvier ». Le montant reste à sa place. Vérifiez
le style du nouveau texte dans l’aperçu. Si la ligne est ambiguë, si les
mots sont dans des colonnes différentes ou si le texte est trop large,
l’éditeur peut refuser la correction.

**Supprimer une ligne de texte.** Double-cliquez sur la ligne ou utilisez
**Maj + double-clic** pour un paragraphe. Choisissez **Supprimer cette ligne**
ou **Supprimer ce paragraphe** pour voir le résultat. **Annuler la suppression**
rétablit le passage. Au clavier, faites **Ctrl+A** puis **Retour arrière**. **Ctrl+Z** rétablit le texte pendant
la saisie. Appuyez sur **Ctrl+Entrée**, vérifiez dans l’aperçu que seule la
bonne occurrence a disparu puis enregistrez la copie. La suppression laisse
les lignes suivantes à leur place. Une ligne peut contenir plusieurs polices.
Si le contenu est confidentiel, utilisez l’outil **Caviarder**.

**Corriger tout un paragraphe.** Maintenez **Maj** et double-cliquez sur
une ligne. Vérifiez que les lignes sélectionnées forment bien le passage
voulu. Remplacez-le puis appuyez sur **Ctrl+Entrée**. Le texte revient à
la ligne dans la largeur du paragraphe. Si la place manque avant le texte
suivant ou le bas de page, votre saisie reste disponible. Raccourcissez-la
ou sélectionnez un passage plus large. Vérifiez aussi les images et les
autres colonnes dans l’aperçu.

Si deux lignes entières sont identiques, double-cliquez sur celle à corriger.
La copie est refusée si le lecteur et l’éditeur ne repèrent pas les mêmes
occurrences. Avec les brouillons activés, la reprise conserve la ligne
choisie et la largeur du paragraphe. Relancez la vérification.

Pour choisir manuellement les limites du passage, utilisez **Ctrl+Maj+E**.

1. Ouvrez **Édition → Modifier le texte d’origine**. Sélectionnez un passage
   sur la page pour remplir le premier champ. Si vous le saisissez à la main,
   respectez les espaces, les majuscules et les retours à la ligne. Si le
   passage apparaît plusieurs fois, ajoutez quelques mots autour.
2. Saisissez le remplacement dans le second champ. Vous pouvez ajouter ou
   retirer des lignes, choisir une police locale et régler la taille (5 à
   72 pt) et la couleur. Pour changer uniquement le style, copiez le même
   texte dans les deux champs.
3. Cliquez sur **Vérifier la modification**. Relisez les mots voisins,
   contrôlez les marges et les chevauchements, puis cliquez sur
   **Enregistrer la copie** ou **Continuer à annoter**.

**Corriger et annoter dans la même copie.** Après vérification, choisissez
**Continuer à annoter** ou un outil de la barre. La page affiche vos
corrections. Écrivez une note, collez une image ou ajoutez un lien.
Vous pouvez aussi commencer par les annotations, puis corriger le texte
d’origine. Pour reprendre une ligne déjà corrigée, double-cliquez dessus.
**Échap** conserve la correction précédente. Pour sélectionner un nouveau
passage avec **Ctrl+Maj+E**, utilisez les mots de l’original.

Pour corriger plusieurs passages, cliquez sur **Ajouter à la liste** après
vérification. Sélectionnez le passage suivant dans l’original, même sur une
autre page. Vous pouvez reprendre ou retirer chaque correction. Chaque
aperçu vérifie toutes les pages modifiées. La limite est de 512 corrections
et 160 000 caractères au total. Si vous quittez ce mode avant d’enregistrer,
PriveoPDF vous demande confirmation.

Un mot peut être divisé en fragments dans le PDF. PriveoPDF réunit les
fragments de même police et de même taille, y compris certains décalages
entre les lettres. Les polices PDF courantes et les polices WinAnsi
aux largeurs connues sont prises en charge. Si vous corrigez un mot au
milieu d’une ligne ainsi positionnée sans changer son style, les mots
voisins gardent leur place. Un remplacement trop large peut être refusé.

Vous pouvez aussi sélectionner plusieurs lignes. Si vous les réunissez,
la fin de ligne non sélectionnée rejoint le nouveau texte lorsque le style
et l’alignement le permettent.
Les lignes suivantes restent à leur place. Les scans sans texte, les polices
complexes, les colonnes incompatibles et les passages ambigus ou impossibles
à vérifier peuvent être refusés. Corriger le texte ne caviarde pas le PDF.

Vous pouvez aussi corriger des lignes de certains PDF créés avec Qt ou
LibreOffice, y compris des mots accentués ou en cyrillique. La police
incorporée doit permettre de retrouver les caractères et leurs largeurs.
Une partie de ligature ne peut pas être corrigée séparément.

Un PDF n’emporte souvent que les lettres dont il se sert. Si votre correction
en demande une autre, le mot est redessiné avec une police de votre PC, d’aspect
proche. Si ce n’est pas possible, la correction est refusée.

### Ajouter du texte, des images et des annotations

- Cliquez dans la feuille pour écrire. Double-cliquez sur un ajout pour le
  reprendre. Sélectionnez quelques mots pour modifier leur police, taille,
  couleur, gras, italique ou soulignement. Sans sélection, le style concerne le
  bloc. Utilisez **Format** pour aligner, justifier, régler l’interligne ou
  activer les puces. Les polices et les caractères disponibles dépendent du PC.
  Le curseur passe à la page suivante pendant la saisie. Si vous manquez
  de place, des pages au format de la dernière feuille apparaissent dans la
  copie. Sur les pages existantes, vérifiez que le texte ne couvre rien.
- **Ctrl+G** sélectionne le numéro de page. Saisissez un numéro et validez avec
  **Entrée**. Double-cliquez sur un mot de la suite pour reprendre le même
  bloc. Vous pouvez coller une image sur une nouvelle page ou créer un lien
  vers elle. Si vous raccourcissez le texte, les feuilles finales devenues
  inutiles disparaissent. Celles qui portent un autre ajout ou qui sont
  visées par un lien restent dans la copie.
- **Tableau**, entre **Image** et **Lien**, permet d’insérer une grille vide.
  Choisissez le nombre de lignes et de colonnes dans la même fenêtre.
- Pour reprendre un tableau, copiez une plage de cellules dans votre tableur.
  Avec **Texte**, cliquez à l’endroit voulu sur le PDF et faites **Ctrl+V**.
  Pour une seule colonne, choisissez **Tableau → Coller des cellules**.
  Les valeurs restent modifiables. PriveoPDF lit le texte séparé par des
  tabulations, jusqu’à 100 lignes et 100 colonnes par collage. Il ne reprend
  pas la mise en forme du tableur et ne calcule aucune formule.
- Cliquez dans une cellule pour écrire. **Tab** sélectionne le contenu de la
  cellule suivante, **Maj+Tab** celui de la précédente. Utilisez **Tableau**
  ou faites un clic droit dans une cellule pour ajouter ou retirer une ligne
  ou une colonne.
- Coller une plage remplace les valeurs à partir de la cellule active et
  agrandit la grille si nécessaire. **Ctrl+Z** annule tout le collage.
- Pour un devis, cliquez dans la colonne des montants et choisissez
  **Tableau → Sélectionner la colonne**, puis **Format → Aligner à droite**.
  Pour mettre les titres en gras, cliquez dans la première ligne, choisissez
  **Tableau → Sélectionner la ligne** et activez le gras.
- Les colonnes s’adaptent au contenu. Si elles manquent de place, choisissez
  **Tableau → Ajuster le bloc à la largeur de la page**. Le bloc entier,
  texte compris, se centre entre les marges. Vérifiez qu’il ne recouvre
  rien. Si le tableau dépasse encore, réduisez la taille des caractères
  ou retirez des colonnes avant d’enregistrer.
- **Ctrl+V** colle du texte brut ou une image. Une image collée apparaît
  près du curseur ou dans la partie visible de la page. Vous pouvez la
  déplacer et la redimensionner. Coller du HTML ne télécharge rien.
- Avec **Image**, importez un PNG ou JPEG et tracez son cadre. Vous pouvez
  aussi importer une signature. Les images collées ou importées gardent
  leurs proportions et sont réduites si un côté dépasse 2 048 pixels.
  Ensemble, les images ajoutées sont limitées à 4 194 304 pixels par
  document. Si une image est refusée, réduisez sa résolution avant de la
  réimporter. Réduire son cadre ne change pas le nombre de pixels.
- Le filigrane image répète un logo à 35 % d’opacité sur chaque page
  (500 pages maximum).
- Pour dessiner, surligner, tracer une forme ou une flèche, choisissez
  l’outil et faites glisser sur la page. Utilisez **Ctrl + molette** pour zoomer.
- Pour déplacer un ajout, retrouvez-le dans la liste ou choisissez **Sélectionner
  et déplacer**. Tirez son coin inférieur droit pour le redimensionner.
  Vous pouvez changer sa couleur, son texte et sa taille selon le type choisi.
- **Retirer** supprime l’ajout choisi. **Annuler** et **Rétablir** parcourent
  les dernières modifications.
- Pour corriger une annotation déjà présente, affichez sa page et cliquez sur
  **Lire les annotations de la page**. Sélectionnez le numéro et le type.
  Ajustez son texte, sa couleur ou sa position. **Restaurer** annule son
  remplacement. La copie conserve une seule annotation à cet emplacement.

Les textes libres simples, rectangles, ovales, surlignages rectangulaires,
tracés simples et flèches ouvertes sont reconnus. Le style est adapté aux
polices et couleurs disponibles. Vérifiez l’aperçu. Les annotations
verrouillées, les discussions et les formats incompatibles restent intacts.
Les annotations modifiées restent éditables même si vous aplatissez vos ajouts.

### Lien cliquable

Choisissez **Lien cliquable**, puis **Adresse web HTTPS** ou **Page de ce PDF**.
Indiquez l’adresse complète ou le numéro de la page cible. Tracez un rectangle
sur le texte ou l’image à rendre cliquable. Vous pouvez aussi le placer au
centre puis le déplacer. Sélectionnez le cadre bleu pour changer sa destination,
le redimensionner ou le retirer. Évitez de recouvrir un autre lien ou un champ.

Le cadre bleu sert uniquement de repère. La copie conserve une zone cliquable
invisible, même si vous aplatissez les autres ajouts. Pour la tester, ouvrez
la copie dans le lecteur. Un lien interne saute à la page choisie. Le lecteur
demande confirmation avant de transmettre un lien web au navigateur.

Les adresses HTTPS sont limitées à 512 caractères ASCII, sans identifiant,
port ni adresse locale. L’adresse est inscrite dans la copie, y compris
dans les brouillons. N’y mettez aucun secret. L’éditeur ne consulte pas le site.

### Supprimer une annotation déjà présente

Cliquez sur **Lire les annotations de la page**, choisissez l’élément puis
**Supprimer de la copie** ou **Suppr** sur la page. Vérifiez l’aperçu avant
d’enregistrer. **Ctrl+Z** annule la dernière modification. **Restaurer**
remet l’annotation d’origine, même si vous l’aviez modifiée avant le retrait.

Le cadre d’un lien interne ou HTTPS simple ou d’un tampon image indique la
zone sélectionnée. Ces éléments peuvent seulement être retirés. Retirer un
lien conserve les mots imprimés sur la page. Les champs, signatures
électroniques et discussions restent protégés. Une dépendance vers
l’annotation peut empêcher la création de la copie. Ce retrait ne remplace
pas le caviardage.

### Modifier les objets du PDF

Ouvrez **Édition → Modifier les objets du PDF**. Indiquez la page,
cliquez sur un objet ou choisissez son numéro dans la liste. Le cadre
signale sa position approximative. Chaque occurrence est indépendante.

- Faites glisser l’objet ou indiquez le décalage en points. X positif va
  vers la droite, Y positif vers le bas.
- Pour ajuster la position, faites de nouveau glisser le cadre. Avec le focus
  sur la page, les flèches déplacent l’objet d’un point, **Maj + flèche** de
  dix points. Un clic droit ou **Maj + F10** ouvre le menu de l’objet.
  **Suppr** prépare la suppression sans enregistrer le fichier.
- Pour redimensionner une image, une forme, un groupe ou une ligne de texte
  simple, tirez la poignée en bas à droite ou choisissez **Redimensionner**.
  La taille part du coin supérieur gauche. Décochez **Garder les proportions**
  pour régler séparément la largeur et la hauteur, de 5 à 1 000 %.
- Pour retirer cette occurrence, choisissez **Supprimer cet objet**.
- Pour changer une image, choisissez **Remplacer cette image** et un PNG ou
  JPEG (64 Mo maximum). L’image est centrée dans le cadre, ses proportions
  sont conservées et les zones transparentes deviennent blanches.

Pour un seul objet, cliquez sur **Vérifier et prévisualiser**. Pour en modifier
plusieurs, cliquez sur **Ajouter à la liste** avant de sélectionner un autre
objet ou de changer de page. La liste conserve jusqu’à 64 changements,
un par objet. Vous continuez à sélectionner les objets dans l’original.

- Dans **Modifications**, choisissez une ligne pour revenir à l’objet. Corrigez
  les réglages puis cliquez sur **Actualiser la modification**, ou choisissez
  **Retirer de la liste**. Avant de supprimer un groupe, retirez de la liste les
  changements apportés à son contenu.
- Cliquez sur **Vérifier et prévisualiser**. L’aperçu inclut aussi le changement
  en cours. Utilisez la liste pour vérifier chaque page modifiée ou cliquez sur
  **Revoir l’original** pour reprendre les réglages.
- Cliquez sur **Enregistrer la copie**. En cas d’annulation ou d’échec de la
  vérification, aucune copie partielle n’est publiée. Fermer la fenêtre ou
  changer de PDF efface la liste.

Un groupe se modifie en bloc par défaut. Cochez **Voir dans les groupes**
pour sélectionner un élément à l’intérieur, jusqu’à quatre niveaux. Cliquez
sur l’élément ou choisissez son niveau dans la liste. Vous pouvez aussi
modifier les lignes de texte simples et les images au pochoir, y compris
dans les groupes inclinés ou avec transparence simple. Chaque élément doit
rester dans les limites des groupes et des découpes rectangulaires qui
l’entourent. Les masques de transparence et les découpes complexes peuvent
empêcher la sélection interne.

Limites de 500 pages, 500 objets reconnus par page et 2 Mio de tracés
décodés dans les groupes explorés sur la page. Les PDF signés,
chiffrés, balisés ou avec calques et les changements sans effet visible
vérifiable sont refusés. **Supprimer ou remplacer un objet ne caviarde pas
le fichier.** Les ressources d’origine peuvent rester dans le PDF.

## Résultat

**Enregistrer la copie** crée un PDF avec vos corrections et vos annotations. Enregistrez
avant de changer de document ou de fermer l’application.

Le bouton **Placer au centre** dépose un élément sur la page courante sans
souris, sauf pour le dessin à main levée. Déplacez la sélection avec les
flèches et redimensionnez-la avec **Maj + flèches**. Appuyez sur **Suppr**
pour la retirer quand la page est active.

**Fusionner les ajouts au PDF** intègre uniquement vos nouveaux éléments au contenu
des pages, sauf les liens. Les autres annotations et les formulaires sont conservés.
Un masque blanc aplati laisse toujours le contenu d’origine accessible.

## Limites

Une signature dessinée est une marque visuelle, sans certificat.
Le masque blanc peut être retiré et le contenu reste accessible. Pour retirer
des informations, utilisez [Caviarder un PDF](redact_pdf.md).
Les PDF signés numériquement sont refusés. Sur une copie de PDF à restrictions
sans mot de passe d’ouverture, les restrictions sont levées.

### Reprendre après une interruption

Ouvrez **Fichier → Brouillons et reprise automatique…** et choisissez un
dossier local pour ce document. **Choisissez un emplacement privé, sans
synchronisation.** PriveoPDF crée un sous-dossier qui contient deux types
de fichiers.

- Après une pause, l’application conserve les deux derniers brouillons PDF
  vérifiés. Les corrections du texte d’origine doivent passer la vérification
  avant de figurer dans ces copies.
- Un **fichier JSON non chiffré** enregistre régulièrement le travail en
  cours, y compris le chemin de l’original, le texte, les images, les liens
  et les corrections encore à vérifier.

Après une interruption, relancez **PriveoPDF sans ouvrir de fichier**.
Si l’original et la sauvegarde sont intacts, vous retrouvez la page, les
ajouts modifiables et la position du curseur. Les brouillons restent actifs.
Si vous aviez déjà ajouté des annotations, PriveoPDF revérifie les corrections
de la liste. Utilisez **Ctrl+Maj+E** pour vérifier une saisie inachevée. La toute
dernière frappe peut manquer. L’historique d’annulation ne revient pas.

Si la saisie est indisponible, PriveoPDF ouvre le dernier brouillon PDF
vérifié disponible. Réactivez les brouillons dans **Fichier** pour continuer.
Si rien ne s’ouvre, cherchez les copies dans le dossier choisi. Après plusieurs
interruptions, le travail le plus récent revient d’abord, puis un autre à
chaque démarrage.

Désactiver les brouillons, enregistrer la copie ou abandonner les modifications
supprime le fichier de saisie actif s’il est intact. Les PDF restent sur le
disque, y compris si vous annulez tous les ajouts. Les fichiers modifiés
ailleurs sont conservés. Supprimez vous-même les copies sensibles dont vous
n’avez plus besoin. Pour un autre document, activez à nouveau l’option.
