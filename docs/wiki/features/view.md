# Visualiser un PDF

## À quoi ça sert

Lire un PDF, parcourir ses pages et vérifier son contenu sans le modifier.

## Comment faire

Déposez un PDF ou cliquez sur **Parcourir**. La molette et le pavé tactile font
défiler le document en continu. Les flèches haut/bas défilent ; Page haut/bas
avance ou recule d'un écran. Utilisez les boutons de page ou le tiroir de
miniatures pour changer directement de page. **Ctrl + molette** règle le zoom,
centré sur le pointeur : l'endroit visé reste sous la souris. La page garde son
affichage pendant que le nouveau rendu arrive, sans passer par une page blanche ;
**Ajuster** adapte la page ou sa largeur à la fenêtre. Sur une nouvelle
installation, un PDF s'ouvre ajusté à la largeur ; une installation mise à jour
garde son réglage (**Paramètres → Lecture PDF**).
Le nom du fichier figure en haut de la fenêtre.
Les boutons **+** et **−** changent le zoom de 5 points de pourcentage par clic.
Le zoom manuel va de 1 % à 400 % ; **Ajuster** peut choisir une valeur différente
pour afficher une page de taille inhabituelle en entier.
Le mode lecture (**Plus**, ou **Ctrl+Maj+R** ; **Échap** pour en sortir) ajuste la largeur ; à sa sortie,
le zoom choisi auparavant revient.

Pour marquer la page affichée, appuyez sur **Ctrl+D** ou choisissez
**Plus → Ajouter un signet à cette page**. Retrouvez-la dans
**Plus → Signets de session**. **Ctrl+D** retire le signet de la page
affichée. **Effacer les signets de ce PDF** les retire tous pour ce document.
Chaque session a ses propres signets. Ils disparaissent quand vous retirez le
PDF des documents ouverts ou quittez l’application. Le PDF reste intact.

Pour exporter une copie locale du PDF ouvert, choisissez **Plus → Exporter
une copie…** ou **Ctrl+Maj+S**. Vérifiez la destination proposée et cliquez
sur **Changer…** pour choisir le nom et le dossier. **Exporter une copie**
crée un fichier séparé. Un nom déjà utilisé est numéroté. Aucun PDF existant
n'est remplacé. Si le fichier a changé depuis son ouverture, rouvrez-le.

La copie est vérifiée octet par octet. Elle garde les métadonnées, le texte
invisible, les pièces jointes et les éventuelles protections du fichier.
Les signets de session restent dans le lecteur. Pour préparer un document à
partager, consultez [Vérifier avant partage](share_check.md).

Pour copier du texte, glissez la souris sur les lignes voulues, comme dans un
lecteur PDF habituel : le glisser peut partir de la marge ou y finir, et le
surlignage suit le texte. **Ctrl+C** copie la sélection ; un clic ailleurs
l'efface. Au-dessus du texte, le curseur prend la forme d'une barre verticale.
Sur un scan incliné passé à l’OCR, suivez l’inclinaison en glissant du
début à la fin du mot, ou en sens inverse. Vérifiez le texte copié, surtout
si les lignes sont très rapprochées.

### Lire au clavier ou avec un lecteur d’écran

Dans **Plus → Texte de la page** (**Ctrl+Maj+T**), utilisez les flèches
pour lire et **Maj** avec les flèches pour sélectionner du texte.

- **Ctrl+Page suivante** et **Ctrl+Page précédente** changent de page.
  **Ctrl+G** permet de saisir un numéro, à valider avec **Entrée**.
- **Ctrl+F** recherche un mot dans le PDF. Validez avec **Entrée** pour
  atteindre le premier résultat à partir de la page affichée. Utilisez
  **F3** et **Maj+F3** pour parcourir les résultats dans les deux sens.
  La recherche retient jusqu’à 1 000 résultats.
- **Échap** revient au PDF sur la dernière page consultée.

Le texte se charge page par page, dans l’ordre fourni par le PDF. Une page
de plus de 100 000 caractères peut être indisponible. Sur un scan sans
texte, commencez par [Reconnaître le texte (OCR)](ocr_pdf.md).

### Rechercher sur le PDF affiché

Pour trouver un mot, appuyez sur **Ctrl+F** ou cliquez sur la loupe, puis
tapez le texte : la recherche porte sur tout le document. Les résultats sont
surlignés ; **Entrée** passe au suivant, **Maj+Entrée** au précédent, et le
compteur indique la position, par exemple `2 / 5`. **Échap** ferme la recherche.

## Résultat

Le PDF reste ouvert dans l’application et apparaît dans **Documents ouverts**.
La lecture seule ne crée aucun fichier. Après un export, le résultat s'affiche
dans le même dialogue. **Ouvrir le PDF** ajoute la copie aux documents ouverts.
**Continuer avec…** permet de l'utiliser dans un outil. PriveoPDF ne transmet
aucune copie à un destinataire.

## Limites

Un PDF protégé, endommagé ou inhabituel peut refuser de s’ouvrir ou s’afficher
partiellement. La lecture ne lance jamais automatiquement une reconnaissance de
texte : un PDF scanné, fait d'images, n'a pas de texte à sélectionner ni à
rechercher. [Reconnaître le texte (OCR)](ocr_pdf.md) en crée une copie dont le texte se sélectionne
et se recherche. La sélection reste sur une seule page. La recherche ignore les
majuscules mais pas les accents (« réunion » ne trouve pas « reunion ») et
s'arrête à 1 000 résultats (le compteur affiche alors « 1000+ »). Sur un
document très long ou endommagé, elle peut échouer : le message « Recherche
impossible dans ce document » s'affiche alors.

### Impression locale

Ouvrez **Plus → Imprimer** ou utilisez **Ctrl+P**. Choisissez les pages, le nombre de copies et une file locale déjà configurée dans CUPS. Seules les connexions directes USB, parallèle ou série reconnues sont proposées. Confirmez la destination dans la seconde fenêtre. Le travail est une copie en images à 200 ppp. La taille est limitée à 256 Mio de pixels et les documents signés, protégés ou les formulaires remplis sont refusés. Le service système peut garder des copies. Un travail accepté ne garantit pas la sortie papier. Vérifiez la file avant de réessayer après une interruption.

### Signets enregistrés

Marquez les pages avec **Ctrl+D** puis choisissez **Plus → Signets de session →
Créer une copie avec signets**. Les nouveaux signets portent le numéro de page
et suivent les entrées existantes. Rouvrez la copie et utilisez **Plus →
Signets enregistrés dans le PDF** pour les consulter. L’export à l’identique
reste disponible séparément. La copie avec signets garde les données privées
et refuse les fichiers signés ou chiffrés, les sommaires de plus de 1 000
entrées ou de plus de 32 niveaux.

### Affichage, recherche et clavier

Dans **Plus**, choisissez **Deux pages côte à côte** (**Ctrl+Maj+2**) ou
**Pivoter la vue à droite** (**Ctrl+Maj+→**). Chaque rotation ajoute un quart
de tour. Ces réglages disparaissent au changement de PDF. Ils ne modifient
aucune page du fichier.

Après **Ctrl+F**, utilisez la flèche bas pour ouvrir la liste des résultats,
avec numéros de page et extraits. Sélectionnez une ligne et validez avec
**Entrée**.

Dans toute l’application, **F6** et **Maj+F6** passent entre la barre latérale,
les commandes du haut et l’écran actif. **Tab** et **Maj+Tab** déplacent le
focus entre les commandes. Sur une session, **F2** permet de la renommer.

### Liens et courriel

Cliquez sur un lien du PDF ou choisissez **Plus → Liens de la page**
(**Ctrl+Maj+L**). Au clavier, choisissez la destination puis validez avec
**Entrée**. Les liens internes mènent à la page indiquée. Le lecteur examine
jusqu’à 256 liens par page. Il ignore les scripts, les fichiers locaux et les
adresses non prises en charge.

Pour un lien HTTPS, vérifiez le domaine et l’adresse complète. Elle peut
contenir un identifiant privé. **Demander confirmation** ouvre une fenêtre
séparée. Seule votre confirmation dans cette fenêtre autorise le bureau à
recevoir l’adresse. Le navigateur peut alors contacter le site.

Pour joindre le PDF, choisissez **Plus → Préparer un courriel avec ce PDF…**.
Vérifiez le nom puis confirmez dans la fenêtre séparée. PriveoPDF propose à
votre messagerie **document.pdf**, une copie exacte du fichier enregistré avec
ses données privées, sans destinataire ni envoi automatique. Thunderbird
installé en paquet .deb, comme sur Linux Mint, la joint au brouillon. Ses
versions snap et Flatpak et d’autres messageries peuvent l’ignorer. Si elle
n’apparaît pas dans les pièces jointes, ajoutez le PDF à la main. Votre
messagerie peut synchroniser les brouillons. Gardez PriveoPDF ouvert jusqu’à
l’envoi, car il supprime ses copies temporaires à la fermeture. Limites de
25 Mio par PDF et 100 Mio par session.

Ces deux actions requièrent le lanceur Linux, GTK 3, Python GI,
xdg-dbus-proxy et un portail de bureau compatible. Avant confirmation,
**Annuler** permet d’abandonner. Une fois la demande confiée au bureau, gérez
la suite dans le navigateur ou la messagerie.
