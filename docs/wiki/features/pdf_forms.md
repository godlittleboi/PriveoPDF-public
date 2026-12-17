# Formulaires PDF

## À quoi ça sert

Remplissez un formulaire PDF existant ou placez de nouveaux champs sur
un document, y compris un scan. L'original reste intact. Un PDF qui s'ouvre sans mot de passe
peut être rempli et la copie ne conserve pas les restrictions d'usage.

## Comment faire

1. Ouvrez **Formulaires PDF** depuis l'accueil ou les outils du document.
2. Dans **Remplir les champs**, cliquez directement sur le champ de la
   page ou passez d'un champ à l'autre avec les flèches près de la liste.
   Tapez du texte, cochez une case ou choisissez une valeur dans une liste.
   Pour un groupe de boutons radio, le nouveau choix remplace le précédent.
3. Choisissez un champ texte, une zone multiligne, une case, une liste déroulante
   ou un groupe radio. Vous pouvez donner un nom unique au champ.
   Pour une liste ou un groupe, indiquez 2 à 32 options distinctes, une par ligne.
   Tracez un rectangle pour l'ensemble. Les boutons radio se placent verticalement.
   Sélectionnez une valeur ou laissez le champ vide. **Retirer le dernier ajout**
   retire tout le groupe en une fois.
4. Pour figer les réponses sur les pages, cochez **Aplatir la copie**.
   Vérifiez la destination et choisissez **Enregistrer la copie**.

Pour rendre un champ obligatoire, le verrouiller sur la copie ou réduire sa
longueur maximale, sélectionnez-le dans **Remplir les champs**. Remplissez les
champs obligatoires avant de les verrouiller ou d'aplatir le formulaire.
Une fois la copie enregistrée, vous ne pouvez plus assouplir ces contraintes.

### Vérifier les réponses sur plusieurs pages

Dans **Remplir les champs**, **À vérifier** indique le nombre de champs
obligatoires vides et de réponses à corriger, par exemple un nom trop long.
Un groupe radio compte une fois. Le nombre suit les conditions actives.

Cliquez sur **À vérifier** ou appuyez sur **F8** pour passer au champ suivant
dans l’ordre des pages. **Maj+F8** revient au précédent. La page s’affiche
et vous pouvez saisir votre réponse. Pour cocher une case ou choisir un
bouton radio, appuyez sur **Espace**. Le simple déplacement laisse la réponse
intacte. Après le dernier champ, le parcours reprend au premier.

Le bouton disparaît quand il ne reste plus de champ à corriger ou à remplir.
Vous pouvez conserver des champs obligatoires vides dans une copie interactive
si vous les laissez modifiables.

### Demander une adresse seulement en cas de livraison

1. Ajoutez une case nommée « Livraison » et un champ texte « Adresse ».
   Dans **Remplir les champs**, sélectionnez « Adresse ».
2. Cochez **Champ obligatoire**. Remplacez **Toujours** par **Si Livraison**
   et choisissez **Case cochée**. Vous pouvez aussi choisir **Case décochée**
   ou une réponse précise dans une liste déroulante ou un groupe radio.
   Le champ qui commande l’obligation peut se trouver sur une autre page.
3. Cochez puis décochez « Livraison ». Un astérisque dans la liste indique
   les champs actuellement obligatoires. La réponse reste présente même
   si le champ redevient facultatif. Effacez-la si vous ne voulez pas la partager.

Vous pouvez enregistrer un modèle interactif à remplir. Avant d’aplatir
la copie, remplissez les champs marqués d’un astérisque. Un champ soumis
à une condition reste modifiable. Pour enlever une condition avant
l’enregistrement, décochez **Champ obligatoire**.

Une seule condition par champ. PriveoPDF réévalue la règle sans JavaScript.
Les autres lecteurs voient le dernier état enregistré. Si un autre logiciel
modifie la réponse sans actualiser cet état, le formulaire peut être refusé
à la réouverture.

### Calculer une facture sur plusieurs pages

1. Créez des champs de texte pour les quantités, les prix et le taux de TVA.
2. Choisissez **Ajouter un champ calculé** puis **Multiplication (×)**. Sélectionnez
   la quantité et le prix, nommez la ligne et tracez le cadre de son montant.
   Répétez pour chaque ligne.
3. Pour le sous-total, choisissez **Somme de plusieurs champs**. Cochez les
   montants de 2 à 32 lignes, même sur différentes pages. Vérifiez l'aperçu
   puis tracez le cadre du sous-total.
4. Pour la TVA, choisissez **Pourcentage (%)** puis le sous-total et le taux,
   dans cet ordre. Tapez 20 dans le champ du taux pour appliquer 20 %.
   Pour le total, choisissez **Addition (+)** et additionnez le sous-total et la TVA.

Chaque nombre utilisé dans un calcul accepte jusqu'à 12 chiffres avant le point
ou la virgule et 6 après, sans séparateur de milliers. Les pourcentages sont
arrondis au centime, les autres résultats à 6 décimales. Une entrée vide laisse
les résultats qui en dépendent vides. Indiquez 0 pour une ligne inutilisée.
Une entrée non numérique ou une division par zéro bloque l'enregistrement.

PriveoPDF recalcule ces champs à chaque saisie, sans JavaScript. Les autres
lecteurs affichent le dernier résultat enregistré. Si vous modifiez les données
ailleurs, un résultat incohérent peut empêcher la réouverture du formulaire
dans cet outil.

## Résultat

Par défaut, la copie conserve les champs interactifs. Dans une copie aplatie,
les réponses restent visibles, les champs disparaissent et le texte reste
sélectionnable. PriveoPDF rouvre le fichier et vérifie les champs ou leur
présence dans le contenu des pages avant de livrer la copie.

## Limites

Le lecteur affiche les champs dont il reconnaît la mise en forme PriveoPDF.
Si un autre logiciel a modifié le formulaire ou si une valeur manque dans le
lecteur, ouvrez **Formulaires PDF** pour la vérifier. Une copie aplatie
facilite la lecture dans les logiciels qui ignorent les champs interactifs.

Les champs prennent un fond blanc et un cadre noir. Contrôlez le résultat,
surtout si le fond recouvre un élément imprimé. L'aplatissement ne protège
pas contre la modification du PDF et ne supprime pas les données sensibles.

Limites de 500 pages, 80 champs et 32 options par liste. Le texte latin
doit tenir dans le champ (120 caractères au total, retours à la ligne compris). Chaque rectangle
doit mesurer au moins 10 points de côté, sur une page sans rotation.
Les champs en lecture seule restent verrouillés. Les PDF signés ou nécessitant un mot de passe à l’ouverture,
les formulaires XFA, les mots de passe, les champs partagés entre plusieurs
emplacements et les formulaires avec scripts ou calculs externes ne sont pas pris en charge.
