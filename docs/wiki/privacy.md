# Confidentialité

## Traitement local

Les PDF, leurs pages, miniatures, mots de passe, noms et chemins restent sur
l’appareil. Les outils principaux ne demandent ni compte, ni cloud, ni envoi de
document.

**Reconnaître le texte (OCR)** reconnaît le texte sur l’appareil avec la bibliothèque Tesseract du
système. Le texte reconnu n’est ni journalisé ni envoyé : il est seulement
ajouté à la copie créée. Il y devient sélectionnable, copiable et repérable par
les outils de recherche de votre ordinateur.

## Avant de partager une copie

- **Exporter une copie** dans le [lecteur](features/view.md) conserve tout
  le fichier, y compris les pièces jointes et le texte invisible. Les signets
  temporaires restent dans le lecteur.
- [Créer un PDF](features/create_pdf.md) lit les documents bureautiques sans
  exécuter de macro, ouvrir de lien ni recalculer de formule. Vérifiez les
  valeurs enregistrées et les éléments que la mise en page cachait.
- Le masque blanc de [Modifier PDF](features/edit_pdf.md) laisse le contenu
  accessible. Une signature dessinée ou importée peut être copiée et réutilisée.
  Pour noircir une zone dans la copie, utilisez [Caviarder un PDF](features/redact_pdf.md).
- Aplatir un [formulaire](features/pdf_forms.md) laisse les réponses visibles
  et le texte sélectionnable. Le [nettoyage en profondeur](features/share_check.md)
  retire les champs interactifs et leurs réponses. Les réponses déjà intégrées
  aux pages restent. Enlever une annotation peut révéler ce qu’elle cachait.
- Dans [Protéger un PDF](features/protect.md), gardez le mot de passe propriétaire
  pour vous. Certains lecteurs ignorent les restrictions d’impression, de copie
  ou de modification.

## Réseau

La lecture et la modification des PDF ne nécessitent aucune connexion. Une
vérification de mise à jour demande une action ou un consentement distinct et
n’autorise jamais l’envoi d’un document.

## Données mémorisées

Si la restauration est activée, PriveoPDF peut conserver localement les chemins
des documents ouverts, les noms de sessions et la sélection courante. Le contenu
binaire des PDF n’est pas stocké dans la session. Le sélecteur de fichiers
retient le dernier dossier utilisé. **Effacer les données locales** oublie ce dossier.

Dans **Paramètres > Confidentialité locale**, deux cases indépendantes permettent
de mémoriser des listes. Chaque case est décochée par défaut et ajoute un menu
à l’accueil si vous l’activez.

- **PDF récents** conserve les chemins des dix derniers PDF ouverts dans le
  lecteur. Choisissez un nom pour rouvrir le fichier. S’il a été déplacé,
  ouvrez-le depuis son nouvel emplacement.
- **Opérations** indique pour les dix dernières opérations réussies l’outil,
  la date et l’heure à la minute près, sans nom ni chemin de fichier.

**Effacer la liste** vide le menu choisi. Pour arrêter la mémorisation et
effacer la liste, décochez sa case puis sélectionnez **Appliquer**.
**Effacer les données locales** vide et désactive les deux listes. Ces actions
laissent vos fichiers intacts. La restauration des documents reste indépendante.

## Noms de sortie neutres

Dans **Paramètres > Confidentialité locale**, cochez **Proposer des noms de
sortie neutres** puis sélectionnez **Appliquer**. Cette option est désactivée
par défaut. Les noms proposés ne reprennent ni le nom du fichier source ni
celui de l’outil. Par exemple, un export peut s’appeler `document.pdf`,
`document-2.pdf` si le premier nom est pris, ou `document.docx`.

Pour les images et les divisions, les numéros de page ou de partie restent
visibles. Si un nom prévu existe déjà, choisissez un autre dossier.
Le nom saisi avec **Changer…** est conservé. Un remplacement explicite garde
le nom du PDF original et demande toujours confirmation. Cette option ne
masque ni le dossier, ni le contenu, ni les métadonnées.

L’[aide incluse](index.md) fonctionne elle aussi hors ligne.

## Protection locale

Le décodage et le rendu des PDF utilisent des processus séparés, sans accès à
la session graphique. Le confinement Linux requis est appliqué à chaque worker,
même quand l'application est déjà sans réseau. Cela réduit les conséquences
d'une éventuelle faille de moteur PDF ; cela ne garantit pas l'absence de faille.
Hors du lanceur, certains outils de pages gardent accès au dossier de sortie. L'interface
conserve les accès nécessaires pour ouvrir et enregistrer vos documents.

### Isolation des moteurs sous Linux

Dans le lanceur, les moteurs utilisent Landlock (ABI 3 minimum) et la bibliothèque
système `libseccomp2`. Une protection indisponible empêche le traitement.
Ce mode évite les espaces de noms imbriqués que certains profils AppArmor
refusent. Les sorties sont préparées en privé. Le remplacement d’un original
exige un choix explicite et une confirmation. L’interface garde accès au dossier
personnel. Certaines métadonnées de fichiers peuvent rester visibles malgré
le refus de lecture.
