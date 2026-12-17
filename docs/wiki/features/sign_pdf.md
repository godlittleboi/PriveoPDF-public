# Signer PDF

## À quoi ça sert

Signez une copie avec votre certificat ou vérifiez une signature existante hors ligne.

## Comment faire

1. Relisez le PDF final. Pour ajouter un dessin, passez d'abord par [Modifier PDF](edit_pdf.md). Un dessin seul ne signe pas les données.
2. Choisissez **Signer avec un certificat**. Gardez **PAdES-B-B** pour lier le certificat à la signature ou sélectionnez **CMS** si votre destinataire demande ce format.
3. Cochez **Afficher la signature du certificat sur une page** si vous souhaitez une marque visible. Choisissez la page et l'une des six positions. L'aperçu montre l'emplacement du cadre blanc. Vérifiez qu'il ne couvre aucun contenu utile.
4. Sélectionnez votre fichier PKCS#12 (.p12 ou .pfx), saisissez son mot de passe et vérifiez la destination. Cochez votre accord puis cliquez sur **Signer la copie**.

Pour contrôler la copie, ouvrez-la puis choisissez **Vérifier une signature**. Si vous connaissez l'empreinte SHA-256 du certificat obtenue par un canal indépendant, saisissez ses 64 chiffres hexadécimaux avant de lancer le contrôle. Les espaces et les deux-points sont acceptés. Aucun mot de passe n'est nécessaire.

## Résultat

Par défaut, la signature reste invisible. Le cadre facultatif fait partie des données signées. Il indique le nom commun du certificat, le format, les 16 premiers caractères de l'empreinte SHA-256 et la date UTC de cet ordinateur. Vérifiez toujours la signature et l'empreinte complète dans l'outil.

Le PDF contient votre certificat public, qui peut révéler votre identité. La clé privée reste locale. L'original reste intact. PriveoPDF contrôle l'intégrité de la copie et le certificat avant l'enregistrement.

La vérification affiche l'empreinte, la clé publique utilisée et les dates du certificat en UTC. Si l'empreinte diffère, contactez le signataire avant de vous fier au document. La comparaison porte sur le certificat précis, même en traitement par lot.

### Vérifier avec des preuves locales

Dans **Vérifier une signature**, choisissez **Vérifier avec des preuves locales…**. Le contrôle simple et le traitement par lot restent limités à l’intégrité, aux dates du certificat et à la comparaison d’empreinte.

1. Choisissez une racine publique autosignée et valide que vous reconnaissez par un canal indépendant. Le logiciel ne se fie automatiquement ni au système ni aux certificats du PDF.
2. Pour identifier le certificat du signataire, fournissez son certificat public attendu ou son empreinte SHA-256. Une correspondance identifie ce certificat précis. Elle ne prouve pas l’identité civile de son détenteur.
3. Ajoutez la racine de l’autorité d’horodatage (TSA) si elle diffère. Sélectionnez ensemble les certificats intermédiaires et les preuves de révocation des deux chaînes. Limite de huit fichiers de 2 Mio chacun, racines comprises. Utilisez un certificat X.509 public par fichier PEM ou DER. Gardez vos clés privées à part.
4. Choisissez une liste de révocation à jour par autorité (CRL, fichier .crl PEM ou DER) ou une réponse OCSP à jour par certificat (.ocsp ou .ors DER). Ne mélangez pas les deux méthodes. Le contrôle OCSP exige un certificat qui indique ce service. Les preuves doivent indiquer une prochaine mise à jour.
5. Cliquez sur **Vérifier les preuves**. Lisez séparément la correspondance, le chemin vers la racine, la révocation et le jeton d’horodatage de la signature. Un chemin établi peut comporter un certificat révoqué. Un résultat indéterminé reste à vérifier auprès de l’autorité.

Ce contrôle hors ligne utilise l’heure actuelle du PC. Il exige des certificats en cours de validité et ne reconstitue pas une validation historique. Il peut vérifier un jeton RFC 3161 intégré à la signature, avec la preuve de révocation TSA correspondante. Il ne demande aucun nouvel horodatage et ne télécharge aucune preuve.

## Limites

Une seule signature couvrant tout le fichier est prise en charge. Les marqueurs PAdES détectés ne prouvent aucune conformité juridique. L'heure vient de l'ordinateur. Le contrôle simple ne valide ni l'identité, ni la chaîne de confiance, ni la révocation, ni l'horodatage. Un certificat auto-signé peut passer le contrôle d'intégrité. Voir les [limites de taille et de clé](protect.md).

Le nom peut être abrégé ou remplacé par X.509 s'il est absent ou incompatible avec la police. Une page trop petite ou atypique peut empêcher l'affichage du cadre. Les lecteurs qui masquent les champs de formulaire peuvent aussi le cacher. En lot, le choix de page et l'accord s'appliquent au seul PDF sélectionné.
