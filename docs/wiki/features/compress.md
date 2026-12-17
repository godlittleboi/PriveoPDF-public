# Compresser un PDF

## À quoi ça sert

Réduire la taille d'un PDF ou préparer une copie pour la lecture progressive
sur le Web. Le gain dépend du document. Un mode séparé permet de tenter de
réparer l'index interne d'un PDF endommagé.

## Comment faire

Ouvrez **Compresser un PDF** depuis l'accueil ou depuis un PDF ouvert avec
**Outils**. Déposez un seul PDF, puis choisissez :

- **Sans perte de qualité**, sélectionné par défaut : optimise le fichier sans
  dégrader les images ni changer leur résolution.
- **Réduction renforcée** permet de régler la **Qualité JPEG** de 40 à 95
  (85 par défaut). Une valeur basse favorise un fichier léger au risque de
  perdre des détails. Pour préserver les petites images, cochez **Uniquement
  les images d'au moins 1 mégapixel**. Le profil **Personnalisé** garde les dimensions d’origine par défaut.
- Les profils **Écran** (96 ppp, qualité 65), **Partage** (150 ppp, qualité 78) et **Impression** (300 ppp, qualité 92) règlent ensemble la résolution et la qualité. Modifiez une valeur pour revenir au profil personnalisé. Le choix **Taille originale** désactive le redimensionnement.
- La réduction vise les images simples en couleurs RVB et niveaux de gris placées directement sur la page. Elle tient compte de leur plus grande utilisation sur chaque page, sans les agrandir. Elle écarte les masques, les images de plus de 20 millions de pixels et les redimensionnements sans gain.

Utilisez **Enregistrer le profil** pour retrouver jusqu'à 20 réglages nommés sur cet ordinateur. Seuls le nom, la qualité, la résolution et le filtre des grandes images sont enregistrés. Sélectionnez le profil dans la liste pour le réutiliser ou le supprimer. Enregistrez sous le même nom pour le modifier après confirmation.

Avec l'un ou l'autre réglage, cochez **Optimiser pour la lecture sur le Web**
pour permettre aux lecteurs et serveurs compatibles d'afficher la première
page avant la fin du téléchargement. Cette option ne publie rien en ligne.
Elle autorise une copie plus volumineuse et se décoche au changement de PDF.

Un fichier de destination est proposé d'office dans le dossier du PDF, par
exemple `rapport_compressé.pdf` ; **CHANGER…** permet d'en choisir un autre.
Cliquez sur **COMPRESSER**. Vous pouvez annuler pendant le traitement.

### Réparer l'index sur une copie

Si un lecteur ne peut plus ouvrir votre PDF, choisissez **Réparer l'index**
puis **RÉPARER UNE COPIE**. Ce mode reste disponible quand le contrôle initial
signale un fichier illisible. Il ne s'active jamais automatiquement.

La réparation couvre certains index manquants, des adresses d’objets erronées et un nombre d’objets déclaré incorrect. Elle peut corriger le nombre de pages lorsque leur liste est simple et sans ambiguïté. La copie, par exemple `rapport_réparé.pdf`, est rouverte
sans récupération. La structure, les dimensions des pages et les données des
flux sont contrôlées avant l'enregistrement. La copie peut être plus grosse.
Vérifiez chaque page et conservez l'original. Un contenu perdu ne peut pas être
recréé.

En cas de dégâts importants, cochez **Récupération approfondie** (128 Mio maximum). Elle tente aussi de reconstruire une fin de fichier manquante, les longueurs de données et le nombre de pages de groupes imbriqués. Les données encore présentes doivent être lisibles. Certaines métadonnées peuvent déjà être perdues. Comparez le contenu à une copie de référence si possible.

Une page ou un groupe de pages peut aussi réapparaître si le fichier indique encore sa position exacte. Par exemple, si votre lecteur saute la page 2, PriveoPDF peut la rattacher entre les pages 1 et 3 lorsque son contenu est intact, que son emplacement est le seul vide du groupe et que les nombres de pages concordent. Si deux positions sont possibles, la récupération s’arrête.

Aucune copie n'est créée en l'absence de défaut détecté ou en cas de doute.
Ce mode exclut les PDF signés, chiffrés même sans mot de passe d'ouverture,
les formulaires et les documents pour lesquels d'autres erreurs subsistent.
Les réglages d'images et l'optimisation Web sont indisponibles dans ce mode.

## Résultat

Après un export, le résultat s'affiche sous le bouton : fichier créé, tailles
avant/après, variation et durée, avec **OUVRIR LE PDF**, **OUVRIR LE DOSSIER** et **CONTINUER AVEC…**. Vérifiez les pages, le texte et les images.
L'original reste inchangé et un fichier existant n'est jamais remplacé : la
destination suivante devient `-2`, `-3`, etc.

Par défaut, seul un fichier plus petit est créé. Avec l'option Web, la copie
est enregistrée après vérification de la lecture progressive (linéarisation),
même sans réduction. Un pourcentage positif signale une augmentation.

Un message de contrôle d'intégrité indique que l'export a été bloqué, même si
le PDF peut s'ouvrir dans un lecteur. Un défaut mineur connu de l'index interne
est accepté après vérification du résultat ; les autres avertissements bloquent
l'export. L'original reste inchangé dans tous les cas.

## Limites

En mode compression, les PDF qui demandent un mot de passe à l'ouverture et ceux portant une
signature numérique détectée sont refusés. Un champ de signature vide reste
accepté. Si seules des restrictions s'appliquent, la copie est déchiffrée. Aucun gain minimal n'est
promis. La compression ne retire pas les métadonnées et ne crée pas de couche OCR. Traitez un seul fichier à la fois.
La conformité PDF/A ou PDF/UA n'est pas certifiée par cette opération.
