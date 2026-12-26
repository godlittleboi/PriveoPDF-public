# Confidentialite

PriveoPDF traite les fichiers sur la machine de l'utilisateur.

Les PDF et leur contenu sont traités localement et ne sont pas téléversés par PriveoPDF.
Dans la DEV locale, une confirmation distincte permet au lecteur de remettre
une adresse au navigateur ou une copie du PDF à la messagerie. Ces applications
peuvent communiquer avec leurs propres services, y compris pour les brouillons.
Aucune télémétrie n'est activée par défaut. Les vérifications de mise à jour
facultatives peuvent contacter GitHub après une action ou un consentement
explicite. Elles n'envoient ni document, ni contenu de document, ni chemin de
document. L'inventaire détaillé et ses limites figurent dans
`docs/compliance/NETWORK_ACTIVITY.md`.

## Traitement local

- Les PDF, documents bureautiques, textes et images sélectionnés sont lus localement.
- Les opérations créent de nouveaux fichiers de sortie par défaut.
- Les brouillons de l’éditeur sont facultatifs et propres au document. Choisissez un dossier local privé, hors des dossiers synchronisés. Le sous-dossier créé contient des PDF complets et un fichier JSON **non chiffré** de reprise. Ce fichier peut contenir le chemin du document, le texte original et les corrections en cours, les images, les liens et les annotations. Seuls les chemins des brouillons, leurs identifiants et la page de reprise du PDF sont inscrits dans les paramètres de cette fonction.
- Après une interruption, un lancement sans document permet de reprendre la saisie si le fichier de reprise et l’original sont intacts. Les brouillons restent actifs dans cette session. Une correction retrouvée doit repasser par l’aperçu. Si seule une copie PDF vérifiée est récupérable, elle est rouverte avec les brouillons désactivés.
- Enregistrer la copie, désactiver les brouillons ou confirmer l’abandon retire le fichier de saisie actif s’il est inchangé et accessible. Les deux dernières copies PDF restent sur disque. D’autres fichiers peuvent subsister après une interruption ou si un fichier a changé ou n’a pas pu être retiré. Effacer les réglages supprime les références, sans effacer les fichiers. Les aperçus des corrections sont des copies temporaires distinctes.
- Le service d’impression séparé accède à la seule interface locale de CUPS et à un dossier temporaire privé. Le lecteur transmet une photocopie de tout le document, même en cas de plage partielle. Le service confirme la destination directe avant de confier la copie à CUPS, qui peut conserver le travail. Le nom d’origine ne lui est pas transmis. Un document signé ou chiffré est refusé.
- Le certificat PKCS#12 et son mot de passe restent locaux. Les clés privées ne sont pas écrites dans le PDF. Une signature inclut le certificat public et peut donc révéler l’identité du signataire. Le contrôle d’intégrité ne consulte aucun service de confiance. La conversion PDF/A utilise des fichiers privés et le validateur local isolé. Aucun PDF ne part sur un service de validation.
- Convertir un PDF écrit localement des images, du texte ou des documents bureautiques. Le texte extrait reste local et ne figure pas dans les journaux.
- Créer un PDF lit le HTML et les formats DOCX, ODT, XLSX, ODS, PPTX et ODP dans le processus isolé, sans navigateur ni suite bureautique pour cet outil. Aucun lien n’est suivi, aucune macro exécutée ni formule recalculée. Les valeurs enregistrées peuvent être anciennes. La nouvelle disposition peut révéler des éléments masqués.
- Exporter une copie depuis le lecteur vérifie l’identité du fichier ouvert puis tous les octets copiés. Le PDF conserve ses métadonnées, pièces jointes et informations invisibles. Seule l’option de copie avec signets ajoute au PDF les numéros de page marqués. Les réglages d’affichage restent temporaires.
- Modifier PDF et Formulaires PDF échangent en mémoire avec le processus isolé les ajouts, les pixels nécessaires à l’aperçu et les valeurs de champs. Ces contenus ne figurent pas dans l’historique des opérations. Les copies exportées peuvent contenir des signatures visuelles réutilisables et des réponses personnelles. L’aplatissement des champs conserve les réponses dans la page, avec du texte sélectionnable.
- Comparer PDF affiche en mémoire le texte sélectionnable et les aperçus demandés, sans historique de comparaison.
- Deux historiques facultatifs et indépendants conservent jusqu’à dix chemins complets de PDF ouverts ou dix couples heure et outil terminé. Ils sont désactivés par défaut. Décocher une option efface sa liste. Effacer les données locales supprime les deux.
- Le recadrage et le masque blanc laissent le contenu sous-jacent accessible. Utilisez Caviarder un PDF pour noircir les zones dans une photocopie vérifiée.
- Les noms neutres facultatifs changent les suggestions de noms, sans effacer le contenu ni les propriétés des documents.
- Les sources sont préservées par défaut ; tout remplacement proposé exige un choix explicite.
- Par defaut, aucun chemin de document ouvert n'est persiste. La memorisation locale est un
  consentement explicite, distinct de la reouverture automatique au demarrage.
- Si ce consentement est active, seules les sessions bornees, chemins PDF et selection
  courante sont serialises. Le desactiver ou utiliser `Effacer les donnees locales` supprime
  cet etat sans toucher aux PDF.
- Les selections visuelles, groupes de sortie, inspections et empreintes de fichiers restent
  uniquement en memoire. Les identifiants documentaires de session sont aleatoires.
- Le lecteur et les miniatures demandent le rendu QtPdf à un processus séparé. L'interface reçoit des pixels bruts et des métadonnées bornés ; les miniatures restent en mémoire dans un cache limité.
- Le dernier dossier utilisé par le sélecteur de sources est mémorisé dans les préférences
  locales (`input/last_dir`) pour que le prochain sélecteur y reparte. Seul le chemin du
  dossier est conservé, jamais le nom ni le contenu d'un document. `Effacer les données
  locales` le supprime avec les autres préférences.
- Le fichier des préférences est réservé à votre compte (droits 0600, dossier
  0700), y compris si d'autres comptes existent sur la machine.
- Retirer un PDF des documents ouverts ne supprime jamais le fichier disque.
- Aucun compte utilisateur n'est requis.
- Aucune telemetrie n'est activee par defaut.
- Le traitement documentaire ne dispose pas d’accès réseau. Les confirmations de partage restent distinctes de celles des mises à jour.

En DEV Linux, avec un lecteur d’écran activé, Qt peut exposer le contenu visible
et les commandes aux clients d’accessibilité locaux via le bus AT-SPI filtré.
Le bus général de session n’est pas transmis à la fenêtre de document.

## Commandes propres à la DEV locale

- **Traitement par lot** garde au plus 50 actions en mémoire. Les tâches contenant un mot de passe sont retirées à la fermeture de la fenêtre. Répéter une protection ou un déverrouillage peut réutiliser le même mot de passe après confirmation. Une annulation laisse les copies déjà terminées sur disque. **Composer un PDF** permet séparément de mémoriser des scénarios nommés, sans fichiers ni chemins.
- **Confidentialité et pièces jointes** recherche certains textes invisibles, dont des couches OCR utiles. L’inspection peut manquer du texte masqué. Retirer les flux XMP sur copie peut invalider une archive ou une facture et laisse les propriétés Info. Les pièces jointes protégées par d’autres références restent dans le PDF. Ajouter un TXT, PDF, JPG ou PNG de 2 Mio au plus inclut son nom et ses octets. Une extraction écrit un fichier `.bin` de 16 Mio au plus sans l’ouvrir. Ce fichier peut être dangereux.
- **Chiffrer par certificat** permet de confier la lecture de la copie à huit certificats RSA au maximum. Les informations de destinataire peuvent rester visibles. Comparez les empreintes SHA-256 avec les destinataires par un canal indépendant et incluez votre certificat si vous voulez rouvrir la copie. L’identité et la révocation ne sont pas validées. Le déchiffrement local avec la clé P12 ou PFX produit une copie lisible en clair.
- **Résumé et traduction hors ligne** utilise llama.cpp et le modèle Qwen présent sur ce PC. Le texte extrait, y compris le texte invisible ou OCR, passe par un fichier temporaire local. Le PDF peut contenir 2 000 pages et la sélection jusqu’à 1 000 000 d’octets de texte, vers six langues. Le glossaire est transmis au modèle local pour les passages concernés. Il reste en mémoire dans la fenêtre et s’efface au changement de document. La réutilisation des passages identiques est limitée à la demande en cours. Aucun repli en ligne. Vérifiez les faits et les omissions avant de conserver ou de partager une réponse.
- Les outils dédiés aux documents bureautiques utilisent LibreOffice isolé, macros et actualisation des liens désactivées. Vérifiez les zones d’impression. La conservation facultative du texte dans un PDF/A peut rendre du texte masqué accessible. Le scanner local USB passe par un service Linux séparé, avec confirmation pour chaque page.

## Liens et brouillons du lecteur

Un lien interne déplace la vue. Pour une adresse HTTPS admissible ou un
brouillon, **Demander confirmation** appelle un service distinct, isolé sans
réseau. Vérifiez l’adresse complète ou le nom du PDF dans sa fenêtre. Un refus
interrompt la demande. Le processus documentaire n’a pas accès au bus de
session. Le service dédié utilise un accès filtré au portail Linux. Seul
Thunderbird installé en paquet .deb est ouvert directement, par le lanceur.

- Le navigateur reçoit l’adresse complète, qui peut inclure des identifiants. Le site et le navigateur peuvent conserver une trace de la visite. Aucune page du PDF n’est jointe à la requête.
- PriveoPDF propose à la messagerie une copie exacte du PDF enregistré, nommée `document.pdf`, avec ses métadonnées et pièces jointes. PriveoPDF ne saisit aucun destinataire et n’envoie aucun message. Une messagerie peut synchroniser automatiquement le brouillon et sa pièce jointe. Limites de 25 Mio par PDF et 100 Mio par session. Le relais retire ses copies temporaires à la fermeture normale. Vérifiez les pièces jointes et gardez PriveoPDF ouvert jusqu’à l’envoi. Les copies prises en charge par le bureau et la messagerie suivent leurs propres règles de conservation.

## Wiki et communauté

Le bouton `Aide` lit uniquement les fichiers Markdown FR/EN/ES livrés avec
la version et les rend dans un composant Qt natif. Il ne résout aucune URL,
n'exécute aucun JavaScript et n'ouvre aucune connexion.

Le futur portail public sera un complément distinct. Son ouverture dans le
navigateur nécessitera une action explicite et ne transmettra jamais le PDF
courant, son chemin, ses miniatures, son contenu, ses métadonnées ou les
préférences de l'application. Consulter le portail et installer un addon resteront
deux consentements séparés.

## Verification de mises a jour

La verification automatique des mises a jour est desactivee par defaut. Le
premier lancement presente une case non cochee et une annulation n'ouvre aucune
connexion. Ce consentement persistant couvre uniquement le manifeste public
configure. Une verification manuelle reste disponible sans donner un
consentement permanent. Si elle est confirmee pendant un controle automatique,
elle attend la fin de celui-ci puis lance sa propre verification ; le resultat
automatique n'est pas reutilise comme resultat manuel.

Dans une installation distribuee, la verification contacte uniquement une URL
HTTPS configuree sur un hote exact autorise. Le manifeste est borne, strict et
signe Ed25519 ; les cles inconnues, les downgrades et URLs non autorisees sont
refuses. Le canal production reste non configure tant qu'une vraie cle publique
mainteneur n'est pas provisionnee. Aucun artefact distant n'est auto-installe.

Le téléchargement facultatif du paquet Linux requiert une seconde autorisation.
Il est désactivé sans canal signé. Le paquet reste dans un répertoire privé
jusqu’au choix d’un dossier à la fermeture. Aucun PDF ne participe à la requête.
Pour rétablir le lecteur choisi avant la DEV, utilisez Paramètres avant de la
retirer. Seul son identifiant de bureau est conservé pour cette restauration.

Dans la copie Git officielle privée, le consentement automatique existant n'autorise
pas Git. Seule la confirmation manuelle affichee pour chaque clic permet la
recuperation de `origin/main` dans un stockage Git temporaire prive, apres
controle local de la branche, de la proprete et du remote. Le clone ouvert
reste en lecture seule et le stockage isole est supprime apres la verification.
Les resultats de cette verification Git ne sont jamais stockes ni relus comme
cache du manifeste public.
Git peut transmettre au serveur les donnees techniques normales de sa connexion.
Le broker n'herite ni proxy, ni credential, ni askpass, ni configuration Git/SSH
utilisateur ; PriveoPDF n'ajoute
aucun document, chemin PDF, preference ni journal a cet echange. L'installation
est executee dans un helper separe sans log persistant. Un marqueur d'etat vide
peut rester dans le repertoire Git uniquement apres une interruption
dangereuse afin de bloquer le redemarrage ; il ne contient aucun document,
chemin, preference, identifiant ni sortie de processus.

Cette fonction n'envoie aucun PDF, chemin de fichier, nom de fichier,
metadonnee de document, contenu extrait, miniature, mot de passe ni log
sensible. Hors copie Git officielle, si aucun manifest public n'est configure,
PriveoPDF affiche simplement que la verification des mises a jour n'est pas
configuree et reste utilisable.

## Fichiers temporaires

Pour Compresser, le worker écrit la copie dans le répertoire privé du superviseur.
Celui-ci publie la copie vérifiée sans remplacement, uniquement si elle est plus
petite ou si l'option Web a été demandée et la linéarisation vérifiée localement.
Il nettoie le répertoire même après l'arrêt forcé du worker. Un arrêt brutal de
toute l'application ne garantit pas ce nettoyage. Les métadonnées et la couche OCR
sont conservées. Un mot de passe à l'ouverture ou une signature détectée empêche
la compression. Si seules des restrictions s'appliquent, la copie est déchiffrée.

Le moteur écrit dans un temporaire privé `0600`, anonyme si sa création et sa publication
sont supportées, sinon nommé aléatoirement. Il synchronise les données puis publie atomiquement
sans remplacement ; les temporaires nommés sont nettoyés dans un bloc `finally`. Le processus
PDF dispose en outre d'un répertoire temporaire privé et de limites de ressources.

## Logs

L'application et le lanceur n'ecrivent aucun journal persistant par defaut : stdout/stderr sont
herites. Un journal de diagnostic est cree uniquement avec `--debug-log` ou
`PRIVEOPDF_DEBUG_LOG=1`, sous `${XDG_STATE_HOME:-$HOME/.local/state}/priveopdf`, avec dossier
`0700`, fichiers `0600`, rotation 512 Kio et cinq fichiers au maximum. Une redaction centrale
retire chemins complets, noms documentaires et secrets connus ; un log de debug doit malgre
tout etre traite comme sensible et partage seulement apres revue.

Dans le runtime Beta uniquement, `Options > Diagnostic Beta` peut redemarrer explicitement
le meme PR/SHA sous un superviseur local. Cette session opt-in conserve au maximum 512 Kio de
sortie nettoyee, 100 evenements techniques sans chemin documentaire et cinq sessions dans le
profil XDG isole de l'artefact. L'export ZIP est local, prive (`0600`), refuse d'ecraser un
fichier existant et applique une seconde redaction. Il contient uniquement provenance de
l'artefact, versions techniques, controles locaux, statut de sortie, journaux nettoyes et
empreintes des membres. Aucun PDF, miniature, texte extrait, preference, mot de passe, nom ou
chemin documentaire n'est volontairement inclus. L'utilisateur doit relire l'archive avant de
la partager, car une redaction automatique ne peut pas garantir qu'un texte technique
inattendu est sans sensibilite.

## Telemeterie et crash reporting

Aucune telemetrie ni transmission de crash n'est activee. Le rapport de diagnostic Beta reste
sur l'appareil jusqu'a un export manuel et n'est envoye ni a GitHub, ni a PriveoPDF, ni a un
tiers. Toute collecte distante future devra etre optionnelle, documentee et sans document joint.

## Limites

Le confinement réseau ne suffit pas à protéger les fichiers locaux après une
compromission native. Dans le lanceur, les workers appliquent Landlock et seccomp.
Hors lanceur, ils utilisent le profil Bubblewrap complet. Le rendu et l'inspection n'ont
accès qu'aux entrées demandées, au runtime en lecture seule et à leur temporaire
privé ; ils ne reçoivent ni socket graphique, ni broker de mise à jour, ni session
utilisateur sous `/run`. La réponse de rendu n'est pas un PDF ou une image
compressée à décoder dans l'interface.

La compression et les outils de mot de passe utilisent une sortie privée publiée
par le superviseur. Dans le lanceur, cette préparation privée couvre aussi les
opérations structurelles. Hors lanceur, ces dernières conservent encore un accès
au dossier de sortie choisi : un worker compromis pourrait y altérer ses autres
fichiers. L'interface de confiance garde accès aux dossiers personnels pour
ouvrir et publier les documents, ainsi qu'au socket graphique nécessaire et au
broker à commandes limitées. Sous X11, ce socket ne constitue pas une isolation
de la session graphique. Ces limites interdisent une promesse de confinement
absolu aux seuls documents sélectionnés pour toute l'application.

Ces garanties dépendent des protections réellement disponibles sur le système ;
un démarrage réussi ne démontre pas à lui seul le confinement de chaque opération.

Si l'utilisateur ouvre ou ecrit un PDF dans un dossier synchronise par un service cloud installe sur sa machine, la synchronisation depend de ce service et du systeme de l'utilisateur, pas de PriveoPDF.

Les futures fonctions d'IA ou de rendu plus avance devront etre requalifiees avant implementation et conserver la meme promesse locale : pas d'upload de document, pas de compte obligatoire et pas de telemetrie activee par defaut.

## B4 — OCR PDF

En lot, chaque document est traité successivement. Les copies déjà produites restent dans le dossier choisi, y compris après annulation.

La reconnaissance s'exécute dans le worker documentaire isolé (sans réseau,
budget mémoire de rendu, seccomp, Landlock ou bubblewrap), avec la bibliothèque
Tesseract et les modèles du système, lus en lecture seule et jamais
téléchargés. Les images de page et les couches de texte intermédiaires restent
dans le répertoire privé du superviseur, supprimé à la fin de l'échange. Le
texte reconnu n'est ni journalisé ni renvoyé à l'interface. À l'ouverture
de l'outil, la détection de langue lit au plus une page scannée dans ce même
environnement et renvoie uniquement un code de langue ou une réponse vide.
Elle ne crée aucun fichier de texte. Une fois la reconnaissance lancée, son
bilan transmet trois compteurs de pages. La copie créée contient ce texte, désormais
extractible et indexable par les outils de recherche de l'ordinateur ; le
remplacement de la source n'est pas proposé. Un arrêt brutal de toute
l'application ne garantit pas le nettoyage des temporaires.

## Mots de passe PDF (B2)

Les mots de passe d’ouverture et de propriétaire (SEC01 à SEC03) ne sont
stockés ni dans les préférences, ni dans les journaux, ni dans les fichiers
de tâches, ni dans les arguments de la commande ou l’environnement.
Ils transitent par le pipe stdin privé du worker. Les champs sont vidés au
lancement et à la sortie de l'outil ; les références du job sont libérées après
traitement. Python/Qt ne garantissent pas l'effacement physique de toute copie
mémoire. Un poste compromis reste hors du périmètre. Les boutons Afficher/Masquer
rendent le secret visible uniquement à la demande et reviennent à l'état masqué
quand les champs sont vidés. Le PDF déverrouillé est lisible sans mot de passe :
copie par défaut, ou remplacement du PDF courant après choix et confirmation.
Ce dernier choix n'est pas mémorisé dans les préférences.

Une restriction d’impression, de copie ou de modification exige un mot de
passe propriétaire distinct de celui d’ouverture. L’outil vérifie les deux mots
de passe et les permissions sur la sortie. Un lecteur peut ignorer les restrictions.
Une personne qui connaît le mot de passe d’ouverture peut déverrouiller une copie.

## B3 — contrôle avant partage

L'inspection approfondie retourne un rapport en mémoire sans cache partagé,
export ni création d'un PDF. Les valeurs sont affichées en texte brut, sans
liens actifs ni résolution XML externe. Le rapport est recalculé après traitement
et effacé à la sortie de la page. Le retrait standard cible seulement Info et
le XMP global ; commentaires, formulaires, pièces jointes et informations
visibles restent. La modification sélective ne change que les propriétés
Info demandées dans une copie. Le contenu XMP reste identique et peut donc
révéler des valeurs antérieures. Les saisies ne sont ni journalisées ni
enregistrées dans les réglages. La photocopie reconstruit l'apparence en images, sans OCR.
Elle ne promet ni anonymat, ni disparition des marques visibles ou du nom,
ni effacement physique sécurisé du disque, du swap ou des sauvegardes.

En DEV, **Nettoyer en profondeur** retire sur copie les métadonnées globales,
annotations, liens, formulaires et réponses interactives, actions, signets et
balises d’accessibilité. Les pièces jointes détectées demandent un deuxième
accord. L’outil compare les instructions brutes des pages et contrôle les
structures restantes avant publication. Le bilan avant/après porte sur les
catégories inspectées. Le texte OCR, les réponses déjà aplaties et les pixels
des images peuvent subsister. Retirer une annotation peut dévoiler du contenu.

L’aperçu de photocopie est un PDF reconstruit privé, supprimé après usage.
L’export reprend le même moteur et profil et exige une source inchangée depuis
l'aperçu. Une annulation ou erreur avant publication conserve l'original.
La photocopie utilise un scope systemd local sans description documentaire.
Dans le lanceur, un relais séparé sans réseau ni documents identifie le worker
connecté par SO_PEERPIDFD et lui impose les limites fixes. Il ne lit aucun corps
de requête. Le worker vérifie les cgroups en lecture seule, ferme le socket puis
active Landlock/seccomp avant lecture PDF et imports natifs. Le namespace du
lanceur reste conservé, sans bus utilisateur ni vue des processus hôtes.
Hors lanceur, le chemin scope puis bubblewrap reste utilisé. Ce contrôle de ressources ne constitue pas une garantie générale de
confinement de tous les composants de l'application. Le lecteur principal et
l'aperçu B3 utilisent le client de rendu isolé, sans QtPdf dans l'interface.

Correctif candidat #284 : seul le relais mémoire isolé accède au bus utilisateur.
Son socket dédié reste distinct de celui du broker de mise à jour. Les lanceurs
source et installé le préparent ; son absence refuse seulement la photocopie.
Linux 6.5+, systemd utilisateur 255+ et libsystemd0 sont requis. Le parcours réel
et le nettoyage à l'arrêt restent à qualifier sur Linux Mint.
Confinement compatible AppArmor (candidat PR276) : namespace du lanceur conservé,
Landlock ABI >= 3 et seccomp dans les workers avant import natif ; sorties privées
puis publication sans écrasement. Dépendance système `libseccomp2`. Aucune
relaxation AppArmor ni repli de production sans protection. Les métadonnées
`stat`/`readlink` ne sont pas masquées ; les limites de confinement sont décrites
dans la section « Limites » ci-dessus.
