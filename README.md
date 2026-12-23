# ParadigmSub Control

<img src="custom_components/paradigm_sub_control/brand/icon.png" width="88" height="88" alt="Icône ParadigmSub Control">

Intégration Home Assistant indépendante pour piloter le caisson **Paradigm Defiance V10** en Bluetooth local. Home Assistant détecte les caissons à portée. L’installation se fait en sélectionnant le caisson par son nom, sans saisir d’adresse MAC.

## Installation depuis ce dépôt privé

1. Connectez-vous à GitHub avec un compte ayant accès au dépôt et téléchargez l’archive d’installation depuis les [releases](https://github.com/CapnPicard/ParadigmSub-Control/releases).
2. Extrayez l’archive et copiez son dossier `custom_components/paradigm_sub_control` dans le répertoire de configuration de Home Assistant. Sur Home Assistant OS, le manifeste doit se retrouver à `/config/custom_components/paradigm_sub_control/manifest.json`.
3. Redémarrez Home Assistant et ouvrez **Paramètres → Appareils et services**. Acceptez le caisson détecté ou ouvrez **Ajouter une intégration → ParadigmSub Control** pour voir les caissons à portée.
4. Pour les mises à jour, remplacez le dossier de l’intégration par celui de la nouvelle version, puis redémarrez Home Assistant.

Le dépôt peut rester privé. L’accès GitHub sert au téléchargement de l’archive. Home Assistant communique ensuite directement avec le caisson. [HACS ne prend pas en charge les dépôts privés](https://www.hacs.xyz/docs/faq/private_repositories/).

Il faut un adaptateur Bluetooth utilisable par Home Assistant ou un proxy Bluetooth avec connexions actives. Placez le sélecteur **Setting Control** du V10 sur **App** pour contrôler le caisson. Si la connexion est occupée, quittez l’application mobile avant de réessayer.

## Réglages du V10

| Réglage | Commandes Home Assistant |
| --- | --- |
| Volume | Niveau en dB |
| Préréglages | Musique, Cinéma et Nuit |
| Balayage de fréquences | Arrêt, balayage, maintien à une fréquence choisie |
| Anthem Room Correction | Activation ou désactivation de la correction enregistrée |
| Phase et polarité | Angle en degrés, polarité normale ou inversée |
| Graves profonds | Niveau en dB |
| Filtre passe-bas | Activation, fréquence et ordre du filtre |

Chaque caisson est ajouté comme appareil distinct. Les réglages sont relus une fois par minute et après un changement envoyé par Home Assistant. L’intégration libère la connexion Bluetooth après chaque échange.

## Compatibilité

La version 0.1.0 propose le **Defiance V10**. Les requêtes de lecture des onze réglages ont été vérifiées sur un V10 avec le micrologiciel `0.2.7268`. Les écritures et la découverte sont testées avec des réponses simulées.

Les profils de modèles permettent d’ajouter les Defiance V12, X10, X12, X15, S10, S12, XR 11 et XR 13 au fil des validations. Les profils MartinLogan Dynamo et Abyss relevés dans la bibliothèque de l’application constituent des cibles de compatibilité supplémentaires. Chaque ajout reçoit une nouvelle version et une entrée dans le [journal des changements](CHANGELOG.md).

[Documentation Paradigm Defiance V10](https://www.paradigm.com/en/ported/defiance-v10) · [Bluetooth dans Home Assistant](https://www.home-assistant.io/integrations/bluetooth/)
