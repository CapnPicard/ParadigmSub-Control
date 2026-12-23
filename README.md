# ParadigmSub Control

> [!WARNING]
> **Ne pas installer. L’intégration est en développement et n’est pas encore fonctionnelle pour un usage normal.** La version actuelle sert aux essais de développement.
>
> **Do not install. The integration is still in development and is not ready for regular use.**

<img src="custom_components/paradigm_sub_control/brand/icon.png" width="88" height="88" alt="Icône ParadigmSub Control">

Intégration Home Assistant indépendante pour piloter le caisson **Paradigm Defiance V10** en Bluetooth local. Home Assistant détecte les caissons à portée. L’installation se fait en sélectionnant le caisson par son nom, sans saisir d’adresse MAC.

## Distribution et mises à jour

Le circuit de distribution est préparé pour le **Marketplace de Home Assistant** (Core 2026.11 ou plus récent). Quand l’intégration sera prête, le dépôt pourra être suivi dans **Paramètres → Marketplace → Ajouter à partir d’un lien** avec l’URL de ce dépôt.

Les installations gérées par le Marketplace reçoivent une entité de mise à jour. Les nouvelles versions publiées dans [GitHub Releases](https://github.com/CapnPicard/ParadigmSub-Control/releases) apparaissent dans **Paramètres → Mises à jour** après la vérification du Marketplace. Un redémarrage applique la mise à jour. Les fichiers copiés manuellement ne sont pas suivis automatiquement. [Documentation du Marketplace](https://www.home-assistant.io/integrations/marketplace/#keeping-installations-up-to-date)

Pour publier une nouvelle version, augmenter la version dans `manifest.json`, mettre à jour `CHANGELOG.md`, puis publier une release GitHub avec le tag correspondant, par exemple `v0.1.1`. Le Marketplace récupère le dossier `custom_components/paradigm_sub_control` de la version publiée.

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

Chaque caisson est ajouté comme appareil distinct. Home Assistant relit les réglages environ toutes les 60 secondes. Après une modification, il relit le réglage visé et les réglages associés. La connexion Bluetooth est ouverte pour l’échange, puis fermée aussitôt. Chaque requête de lecture attend une réponse jusqu’à deux secondes.

## Compatibilité

Le **Defiance V10** est le modèle utilisé pour les essais. Les lectures des onze réglages ont été vérifiées sur le matériel avec le micrologiciel `0.2.7268`. Les écritures et la découverte ont été testées avec du Bluetooth simulé. La validation complète sur une installation réelle reste à faire.

Les profils de modèles permettent d’ajouter les Defiance V12, X10, X12, X15, S10, S12, XR 11 et XR 13 au fil des validations. Les profils MartinLogan Dynamo et Abyss relevés dans la bibliothèque de l’application constituent des cibles de compatibilité supplémentaires. Chaque ajout reçoit une nouvelle version et une entrée dans le [journal des changements](CHANGELOG.md).

[Documentation Paradigm Defiance V10](https://www.paradigm.com/en/ported/defiance-v10) · [Bluetooth dans Home Assistant](https://www.home-assistant.io/integrations/bluetooth/)
