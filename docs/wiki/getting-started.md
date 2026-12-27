# Bien démarrer

Le menu affiche **PriveoPDF** séparément de **PriveoPDF DEV** et de la bêta interne, avec le logo officiel inclus dans le paquet.

Si la colonne gauche est repliée, cliquez sur le logo ou sur la poignée à trois
traits pour retrouver le nom complet et le bloc de confidentialité.
DEV et le paquet public peuvent partager le thème et l'état replié de la colonne
sans exécuter la même version.

Au premier démarrage, choisissez le français, l’anglais ou l’espagnol. Pour changer de langue ensuite, ouvrez **Paramètres → Langue**, sélectionnez la langue souhaitée, appliquez le réglage puis redémarrez PriveoPDF.

En DEV Linux, activez le lecteur d’écran du bureau avant de lancer l’application. La lecture des commandes via AT-SPI nécessite le service d’accessibilité local et `xdg-dbus-proxy`. Utilisez **F6** pour changer de zone et **Tab** pour parcourir les commandes.

## Installation Linux

La première bêta `.deb` installable pour Ubuntu 24.04 / Linux Mint 22 (64 bits)
est encore en préparation. Les téléchargements officiels apparaîtront dans
[Releases](https://github.com/godlittleboi/PriveoPDF-public/releases), avec leurs
instructions de vérification. Les sources publiques et un paquet installable
sont deux distributions distinctes.

Pour un snapshot des sources publiques, suivez le guide d'installation inclus
sous `docs/INSTALL_DEV.md`. Depuis sa racine, lancez
`bash tools/launch_priveopdf.sh` après installation des dépendances. Les
installateurs de raccourcis DEV et outils de bêta internes n'en font pas partie.

Après installation d'un paquet validé, **PriveoPDF** apparaît dans le menu.
Dans une installation `.deb`, **Rechercher les mises à jour** consulte uniquement les Releases publiques de `PriveoPDF-public` après votre confirmation. Une nouvelle version détectée affiche ses notes et permet d'ouvrir directement sa Release exacte ; vous installez ensuite le nouveau `.deb` par-dessus l'ancien avec le gestionnaire de paquets. Si trop de demandes viennent de votre adresse internet, par exemple avec un VPN, la version peut être annoncée sans ses notes, ou le message indique quand réessayer et propose d'ouvrir la page de téléchargement. L'updater Git de développement ne s'applique jamais au paquet public.

La désinstallation du paquet conserve vos documents et préférences. Le lancement est refusé si l'isolation réseau obligatoire n'est pas disponible.

## Ouvrir un PDF

Sur l’accueil, déposez vos fichiers ou cliquez sur **Sélectionner des PDF**.
Ils apparaissent dans **Documents ouverts**. Vous pouvez aussi choisir un outil
avant de sélectionner vos fichiers.

Une session garde 100 documents ouverts au maximum. Un message compte les PDF
qui n’ont pas pu y entrer. Un outil travaille quand même sur ceux que vous lui
donnez.

Pour retrouver un outil, choisissez une catégorie au-dessus des cartes.
**Convertir** réunit les conversions vers et depuis le PDF. Sur grand écran,
un exemple sous chaque titre précise ce que fait l’outil.

**Ctrl+F** place le curseur dans la recherche. Dès que vous tapez un mot,
la recherche porte sur toutes les catégories. **Entrée** ouvre le premier
résultat. Cliquez sur la croix du champ ou sur **Tous** pour revoir tous les outils.

Dans un outil, vous pouvez déposer un PDF n’importe où sur la fenêtre : il
devient la source de l’outil affiché. **Changer PDF** et **Ajouter PDF** ouvrent
directement le sélecteur de fichiers, dans le dernier dossier utilisé.

## Modifier un PDF

1. Choisissez l’outil correspondant à votre besoin.
2. Sélectionnez le ou les PDF locaux.
3. Réglez les pages ou options utiles.
4. Vérifiez la sortie proposée : un nouveau fichier, jamais un fichier existant.
5. Lancez l’opération. L’outil reste affiché avec le résultat : fichier créé,
   taille, nombre de pages quand il est connu et dossier.
6. Choisissez la suite : **Ouvrir le PDF**, **Ouvrir le dossier** ou
   **Continuer avec…**, qui ouvre un autre outil sur le fichier créé. Le
   fichier créé n’entre dans **Documents ouverts** que par l’une de ces
   actions ; sinon, l’outil suivant travaille toujours sur votre fichier.

### Actions et aperçu

Le menu **Actions** reste en haut quand vous faites défiler la page. Un clic droit sur le fond ou **Alt+M** l’ouvre aussi. Dans le lecteur, utilisez ces mêmes gestes pour accéder au menu **Plus**.

- **Ctrl+O** ouvre le sélecteur de fichiers quand l’outil en propose un. **Ctrl+Maj+S** permet de choisir la destination.
- **Ctrl+Entrée** lance l’opération disponible. **Échap** ferme l’aperçu ou revient à la page précédente.
- **Ctrl+Maj+P** ouvre **Aperçu** pour lire l’original. Une fois les PDF ou les images créés, **Avant / Après** affiche les deux versions. Les flèches à côté du numéro de fichier permettent de passer d’un fichier à l’autre. **Ctrl+Page précédente** et **Ctrl+Page suivante** parcourent les résultats ou, si seule la colonne de gauche contient plusieurs fichiers, les originaux.
- Après une division, une extraction, une réorganisation ou une conversion en images ou en PDF/A, le résultat indique la page d’origine correspondante dans la colonne de gauche. Par exemple, la première page du deuxième fichier peut correspondre à la page 3 de l’original. Décochez **Lier les pages** pour examiner deux pages indépendamment.

L’aperçu lit les pages localement, sans ajouter la copie aux documents ouverts. Seuls les PDF lisibles apparaissent. Pour une création depuis un autre format ou après remplacement de l’original, vous voyez uniquement le PDF obtenu. Dans l’éditeur, **Ctrl+K** insère un lien. Dans les autres outils, il ouvre la liste des outils.

Avec un seul PDF lisible, l’accueil propose **Visualiser un PDF**. Avec deux
à quatre PDF lisibles, il propose **Fusionner des PDF**. Si le lecteur ou un
outil détecte un mot de passe, le fichier porte la mention **[protégé]** dans
**Documents ouverts**. Sélectionnez-le pour voir **Déverrouiller un PDF**.

Consultez [les outils disponibles](features/README.md) pour choisir le bon
parcours. En cas de blocage, ouvrez [Dépannage](troubleshooting.md).

## Menu Plus

Dans la barre du haut, **Plus** regroupe ces commandes.

- **Traitement par lot**. Préparez une action dans un outil compatible, puis choisissez **Ajouter l'action préparée** ou **Même action sur d'autres fichiers…**. Vérifiez les numéros de page et les destinations puis cliquez sur **Exécuter la file**. La file garde 50 actions au maximum en mémoire. Répéter peut réutiliser le même mot de passe après confirmation. Les tâches avec mot de passe disparaissent à la fermeture de la fenêtre. Une annulation conserve les copies terminées.
  - Pour [appliquer un scénario de Composer](features/create_from_pages.md) à plusieurs PDF, choisissez-le dans la liste. Après une erreur ou une annulation, **Remettre en file** reprend uniquement les tâches réutilisables inachevées sans mot de passe.
  - Pour ajouter la même annexe à plusieurs dossiers, préparez une fusion ou une insertion. Chaque fichier choisi remplace le premier PDF. Confirmez puis vérifiez les autres PDF dans la file. Une insertion reprend les pages choisies et la position indiquée.
  - La rotation de toutes les pages, l’ajout d’une page blanche à la fin et la division toutes les N pages s’adaptent à chaque document. Les numéros saisis restent fixes. La division garde le dernier groupe incomplet et ignore les documents trop courts pour créer deux fichiers.
  - Pour obtenir un fichier par page, choisissez **Diviser en PDF d'une page**, PNG ou JPG dans la liste. La file affiche le début des noms de sortie avant le lancement.
  - **Fichiers Office → PDF** accepte ensemble documents, classeurs et présentations. Confirmez l'export de toutes les feuilles visibles. Pour ne garder que certaines feuilles, préparez le premier classeur dans l'outil Excel puis répétez l'action.
  - Pour convertir plusieurs PDF, choisissez directement DOCX, XLSX, PPTX, ODT, ODS ou ODP dans la liste. Toutes les pages sont traitées. Les diapositives sont des images. Relisez les autres formats pour repérer le texte masqué qui aurait pu réapparaître.
- **Confidentialité et pièces jointes**. Analysez les textes potentiellement invisibles et les pièces jointes avant de nettoyer une copie. Le retrait XMP peut invalider une archive. Vous pouvez joindre un TXT, PDF, JPG ou PNG de 2 Mio maximum ou extraire un fichier de 16 Mio maximum en `.bin` sans l’ouvrir. Son contenu peut être dangereux. Le rapport distingue le texte invisible des indices à vérifier par page, dont le texte blanc, très petit ou hors cadre, les calques, les annotations masquées, les vignettes et les caviardages en attente. Il signale aussi des données de formulaire, des actions, des révisions possibles et des fichiers intégrés parfois absents de la liste. Un texte OCR peut être utile. Un contenu recouvert, une image ou une information sensible visible peut échapper à l’analyse. Seules les suppressions choisies sont appliquées. Relisez le rapport de la copie.
- **Chiffrer par certificat**. Vérifiez les empreintes avec les destinataires. Ajoutez votre propre certificat parmi les huit certificats RSA possibles pour rouvrir la copie avec votre clé P12 ou PFX. Le déchiffrement crée un fichier en clair.
- **Résumé et traduction hors ligne**. Cette entrée apparaît seulement si llama.cpp et le modèle Qwen sont installés. Le paquet `.deb` ne les contient pas. Sélectionnez une plage dans un PDF de 2 000 pages au maximum et choisissez l’une des six langues. Le texte extrait peut contenir jusqu’à 1 000 000 d’octets UTF-8, texte invisible compris. Lancez l’OCR si nécessaire. Qwen et llama.cpp traitent jusqu’à 1 500 passages sur ce PC. Un passage répété à l’identique réutilise le même résultat pendant la demande. Un long document peut prendre des heures. L’annulation écarte le résultat partiel.

  Pour traduire, indiquez par exemple `quarterly report=bulletin trimestriel, Qwen` dans le glossaire. Un terme seul demande de garder le nom tel quel. Séparez les entrées par des virgules, dans la limite de 16 termes distincts et 384 octets UTF-8 en tout. Le glossaire s’efface au changement de document. La seconde lecture grammaticale facultative prend plus de temps.

  Choisissez un passage pour comparer les deux textes. **Alerte suivante** mène aux passages marqués d’un point d’exclamation. Vérifiez les nombres, les devises, les références alphanumériques, les termes manquants et les traductions anormalement courtes ou inchangées. Relisez aussi les passages sans alerte. L’enregistrement TXT conserve tout le résultat, même si un seul passage est affiché. La sortie est limitée à 4 000 000 d’octets.

Dans le [lecteur](features/view.md), son propre menu **Plus** propose la double page, la rotation temporaire et la copie avec signets. Après **Ctrl+F**, appuyez sur la flèche bas pour lire les extraits. Un lien HTTPS ou un brouillon avec le PDF enregistré exige une confirmation séparée. La messagerie peut synchroniser la pièce jointe même sans envoi.

## Lecteur par défaut sous Linux en DEV locale

Ouvrez **Paramètres → Lecture PDF → Choisir PriveoPDF DEV**. Vérifiez le
lecteur actuel dans la fenêtre séparée puis confirmez. Le changement vaut
immédiatement pour votre compte Linux. Vous pouvez ouvrir plusieurs PDF
ensemble depuis le gestionnaire de fichiers.

Pour revenir en arrière, choisissez **Rétablir le lecteur précédent** au
même endroit et confirmez avant de désinstaller la DEV. Ce choix est
disponible si la DEV a enregistré l’ancien réglage et si l’association
n’a pas changé depuis. Si le raccourci ne correspond pas ou si le bureau
refuse le changement, vérifiez les applications par défaut de Linux.
