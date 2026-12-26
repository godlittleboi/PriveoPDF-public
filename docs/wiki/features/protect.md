# Protéger un PDF

## À quoi ça sert

Choisissez entre la protection par mot de passe, la signature par certificat
et la vérification de l'intégrité d'un PDF signé.

## Comment faire

Ouvrez **Protéger un PDF** depuis l'accueil ou le menu **Outils**. Choisissez
un PDF. Pour **Protéger par mot de passe**, saisissez un nouveau mot de passe et confirmez-le. Utilisez une phrase
longue et gardez-la : PriveoPDF ne peut pas la retrouver.
Une copie `<nom>_protégé.pdf` est proposée d'office dans le dossier du PDF
(**CHANGER…** pour une autre destination), puis cliquez sur **PROTÉGER LE PDF**.
Vous pouvez annuler pendant le traitement. **Afficher/Masquer**, à côté de chaque
champ, permet de vérifier ce que vous tapez.

Pour limiter les usages, cochez **Interdire l'impression**, **Interdire la
copie** ou **Interdire les modifications**. Vous pouvez combiner ces choix.
Saisissez et confirmez un **mot de passe propriétaire** différent du mot de
passe d'ouverture. Gardez-le pour vous et ne communiquez aux destinataires
que le mot de passe d'ouverture. Sans restriction, ce second mot de passe
est inutile. Les cases sont décochées au changement de PDF ou en quittant l'outil.

Pour conserver un seul fichier, cochez **Remplacer ce PDF**. La case est
décochée à chaque nouveau PDF et en quittant l'outil. Confirmez au lancement : après succès, le nom reste identique et la
version précédente n'est pas conservée. Une erreur ou une annulation avant
l'enregistrement laisse le fichier précédent intact.

Pour signer ou vérifier une copie, suivez la procédure de [Signer PDF](sign_pdf.md).
Le choix entre PAdES-B-B et CMS, l'accord avant signature et la comparaison
facultative de l'empreinte sont identiques. La vérification ne crée aucun fichier.

## Résultat

La signature ajoute une révision à une copie sans modifier les pages originales.
Le logiciel vérifie la copie et l'empreinte du certificat avant l'enregistrement.
Pour afficher un cadre signé, choisissez une page et une position comme dans [Signer PDF](sign_pdf.md). Pour ajouter un dessin,
utilisez **Modifier PDF** avant de signer.

La vérification indique si la signature couvre le fichier entier et si les
données signées sont intactes. Comparez l'empreinte SHA-256 affichée avec celle
obtenue du signataire par un autre canal fiable.

En mode mot de passe, le PDF est chiffré en AES-256. PriveoPDF rouvre la copie pour vérifier les
permissions et, si vous avez choisi des restrictions, les deux mots de passe. Le résultat s'affiche sous le bouton.
**OUVRIR LE PDF** ouvre son état protégé
dans PriveoPDF, avec un bouton **Déverrouiller le PDF**. Pour lire ses pages sans
retirer la protection, ouvrez-le dans votre lecteur PDF habituel.
Par défaut, une copie est créée et l'original reste inchangé. Seule la case
**Remplacer ce PDF**, suivie de la confirmation, permet de remplacer l'original.

## Limites

Le mot de passe est masqué et effacé du formulaire après lancement ou lorsque
vous quittez l'outil. Il n'est pas mémorisé dans les préférences ou les journaux.
Il circule uniquement en mémoire pendant le traitement ; l'effacement physique
immédiat de toutes les copies mémoire n'est pas garanti.
La limite est de 127 octets UTF-8 (les caractères accentués peuvent compter pour
plusieurs octets), sans caractère nul ni saut de ligne. Aucun espace n'est retiré.
Un mot de passe que certains lecteurs transformeraient ou refuseraient n'est pas accepté :
², µ, ½, emoji, espace insécable, hébreu ou arabe mêlé à d'autres caractères.
La protection et la signature refusent les PDF déjà chiffrés, déjà signés
ou dont l'intégrité ne peut être vérifiée. Déverrouillez d'abord une copie pour changer de mot
de passe.

Les permissions sont des consignes que certains lecteurs ignorent. Elles
ne bloquent pas les captures d'écran ni la création d'une copie déverrouillée
par une personne connaissant le mot de passe d'ouverture. La restriction de
modification couvre aussi les annotations, les formulaires et la réorganisation
des pages. L'accès pour les technologies d'assistance reste autorisé.
Le chiffrement ne retire pas les métadonnées et ne garantit pas la conformité PDF/A.

La signature accepte un PDF de 32 Mio au maximum et un PKCS#12 protégé par
mot de passe de 2 Mio au maximum. Le certificat doit être dans sa période
de validité aujourd'hui et autoriser la signature avec une clé RSA d'au moins
2 048 bits ou une clé EC d'au moins 256 bits. Une signature détachée SHA-256
est créée sur une nouvelle copie, sans horodatage externe ni chaîne intermédiaire.

La vérification hors ligne accepte un PDF non chiffré de 36 Mio au maximum
avec une seule signature détachée compatible (CMS ou CAdES, SHA-256, SHA-384
ou SHA-512). Un ajout après la signature empêche de confirmer l'intégrité
du fichier entier. Le contrôle simple ne valide ni l'identité du signataire, ni la
chaîne de confiance, ni la révocation du certificat, ni la date de signature.
Un certificat auto-signé peut correspondre à une signature intacte.

Le contrôle facultatif avec racine locale est décrit dans [Signer PDF](sign_pdf.md).
