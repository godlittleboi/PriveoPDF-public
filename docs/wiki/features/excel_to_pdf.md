# Excel vers PDF (XLS, XLSX, ODS)

## À quoi ça sert

Exportez le document en conservant sa mise en page d’impression.

## Comment faire

Choisissez le fichier ou déposez-le sur la carte. Sélectionnez les feuilles visibles à inclure. Vérifiez les zones d’impression du classeur. Choisissez la destination et lancez la conversion. Cochez **Colonnes sur une page en largeur** pour réduire un tableau large dans sa zone d’impression. Les lignes peuvent continuer sur d’autres pages. Vérifiez que le texte reste lisible.

Pour répéter cette action, ouvrez **Plus** puis **Traitement par lot** et
choisissez **Même action sur d'autres fichiers…**. Confirmez la sélection.
Si vous avez coché toutes les feuilles, la file exporte toutes les feuilles
visibles de chaque classeur. Pour une sélection partielle, elle recherche les
mêmes noms exacts parmi les feuilles visibles, même si leur ordre change. Si
une feuille manque, le classeur concerné est ignoré. La file conserve le réglage
de largeur. Vérifiez les détails et le dossier avant de lancer la file.

## Résultat

Un PDF local. Le document source est conservé. Les liens et annotations PDF sont retirés.

## Limites

LibreOffice, python3-uno, Bubblewrap et prlimit sont nécessaires sous Linux. Les macros et la mise à jour des liens sont désactivées. La pagination et les polices peuvent varier. Une date ou un montant sans format précis dans le classeur suit la langue de votre session, comme dans LibreOffice : le 12 mars s’écrit 12/03 en France et 3/12 aux États-Unis. La monnaie non précisée et les calculs sur des dates ou des nombres saisis comme du texte la suivent aussi. Sans mise en page enregistrée, le papier est celui de cette région : A4 en France, Letter aux États-Unis. Jusqu’à 64 Mio en entrée.
