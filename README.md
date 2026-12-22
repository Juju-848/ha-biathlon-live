# Biathlon Live pour Home Assistant

Calendrier et classements de la **Coupe du monde de biathlon**, avec les dates des **Championnats du monde**. Les données viennent de [biathlonresults.com](https://biathlonresults.com), le site de résultats de l'IBU. Pas de clé, pas de compte.

> Ce service n'est pas documenté officiellement par l'IBU : il peut changer ou se fermer sans préavis. Dans ce cas, les entités deviennent indisponibles et l'erreur est écrite dans le journal.

## Installation (Marketplace)

1. Dans Home Assistant, ouvre le **Marketplace**, puis le menu ⋮ → **Ajouter grâce à un lien GitHub**.
2. Colle `https://github.com/Juju-848/ha-biathlon-live` et valide.
3. Ouvre **Biathlon Live** dans le Marketplace et clique sur **Télécharger**.
4. **Redémarre** Home Assistant.
5. **Paramètres → Appareils et services → Ajouter une intégration → Biathlon Live**.

<details><summary>Installation manuelle (sans Marketplace)</summary>

Copie le dossier `custom_components/biathlon_live` dans `/config/custom_components/`, redémarre, puis fais l'étape 5 ci-dessus.
</details>

## Entités créées

| Entité | État | Attributs utiles |
|---|---|---|
| `calendar.biathlon_etapes` | étape en cours/suivante | un évènement par étape, de la 1ʳᵉ à la dernière course |
| `calendar.biathlon_courses` | course suivante | un évènement par course |
| `sensor.biathlon_prochaine_etape` | ex. « Pokljuka » | type, manche, pays, debut, fin, en_cours, courses |
| `sensor.biathlon_prochaine_course` | horodatage | course, categorie, etape |
| `sensor.biathlon_etapes_restantes` | nombre | calendrier (liste complète) |
| `sensor.biathlon_classement_hommes` / `_femmes` | leader | saison, saison_precedente, classement (position, nom, pays, points, écart, photo) |
| `sensor.biathlon_classement_nations_hommes` / `_femmes` | nation en tête | classement |
| `select.biathlon_suivi_hommes_1` à `_3`, `select.biathlon_suivi_femmes_1` à `_3` | athlète choisi ou « Aucun » | athlètes ajoutés à la carte du classement |

### Bon à savoir
- Les Championnats du monde sont dans le calendrier (dates et horaires) ; leurs résultats ne sont pas récupérés.
- **Avant la 1ʳᵉ course de la saison**, les classements affichés sont ceux de la saison précédente (`saison_precedente: true`).
- Mise à jour toutes les heures, toutes les 10 min autour d'une course.
- L'IBU ne publie pas d'heure de fin : les durées des courses sont estimées.
- Les noms des athlètes sont ceux de l'IBU, donc sans accents. Quelques athlètes n'ont pas de photo.

## Cartes de tableau de bord

Deux cartes à coller (**Modifier le tableau de bord → Ajouter une carte → Manuel**), avec des cartes natives uniquement :

- [`carte_calendrier.yaml`](dashboard/carte_calendrier.yaml) : prochaine étape avec compte à rebours et horaires, puis les étapes suivantes.
- [`carte_classement.yaml`](dashboard/carte_classement.yaml) : podiums hommes et femmes avec photos, tous les Français classés et les athlètes suivis. Pour une autre nationalité, change `nationalites = ['FRA']`.

Les drapeaux viennent de flagcdn.com et les photos de l'IBU : le navigateur doit avoir accès à Internet.

## Tests

```bash
pip install -r requirements_test.txt
pytest
```
