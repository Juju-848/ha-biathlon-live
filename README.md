# Biathlon Live pour Home Assistant

Calendrier et podium du général de la **Coupe du monde de biathlon**, avec les dates des **Championnats du monde**. Sans clé ni compte.

**Source: IBU Datacenter**, d'après les pages publiques de l'IBU : [calendrier](https://www.biathlonworld.com/calendar) et [accueil](https://www.biathlonworld.com/). Projet personnel, gratuit et non commercial, sans lien avec l'IBU.

> **Classements : les trois premiers seulement.** Depuis fin décembre 2026, l'IBU réserve l'accès à son API. Ses pages publiques ne contiennent que le podium du général hommes et femmes. Le reste est sur la [page officielle](https://www.biathlonworld.com/standings).

*English: see [How this project uses IBU data](#how-this-project-uses-ibu-data-english).*

## Installation (Marketplace)

1. Dans Home Assistant, ouvre le **Marketplace**, puis le menu ⋮ → **Ajouter grâce à un lien GitHub**.
2. Colle `https://github.com/Juju-848/ha-biathlon-live` et valide.
3. Ouvre **Biathlon Live** dans le Marketplace et clique sur **Télécharger**.
4. **Redémarre** Home Assistant.
5. **Paramètres → Appareils et services → Ajouter une intégration → Biathlon Live**.

<details><summary>Installation manuelle (sans Marketplace)</summary>

Copie le dossier `custom_components/biathlon_live` dans `/config/custom_components/`, redémarre, puis fais l'étape 5 ci-dessus.
</details>

## How this project uses IBU data (English)

This is a free, non-commercial project for personal use at home. It is not affiliated with the IBU.

- It reads two public web pages, [biathlonworld.com/calendar](https://www.biathlonworld.com/calendar) and [the home page](https://www.biathlonworld.com/), every six hours and once after each race.
- It does not use the IBU Datacenter APIs or any API key.
- The cards show "Source: IBU Datacenter" with a link to the original page.
- No IBU data are shipped with the current code. Tests use a fictional season.

## Entités créées

| Entité | État | Attributs utiles |
|---|---|---|
| `calendar.biathlon_etapes` | étape en cours/suivante | un évènement par étape, de la 1ʳᵉ à la dernière course |
| `calendar.biathlon_courses` | course suivante | un évènement par course |
| `sensor.biathlon_prochaine_etape` | ex. « Pokljuka » | type, manche, pays, debut, fin, en_cours, courses |
| `sensor.biathlon_prochaine_course` | horodatage | course, categorie, etape |
| `sensor.biathlon_etapes_restantes` | nombre | calendrier (liste complète, avec les courses) |
| `sensor.biathlon_classement_hommes` / `_femmes` | leader | saison, saison_precedente, classement (les 3 premiers : position, nom, pays, points, écart, photo) |
| `sensor.biathlon_classement_nations_hommes` / `_femmes` | vide pour l'instant | classement |
| `select.biathlon_suivi_hommes_1` à `_3`, `select.biathlon_suivi_femmes_1` à `_3` | athlète choisi ou « Aucun » | athlètes ajoutés à la carte du classement |

### Bon à savoir
- Les Championnats du monde sont dans le calendrier (dates et horaires) ; leurs résultats ne sont pas récupérés.
- Les pages de l'IBU sont lues toutes les 6 heures, et une fois après chaque course. Si elles ne répondent pas, les dernières données lues sont gardées.
- La page ne donne que les horaires d'une étape à la fois, en général la prochaine. Pour les suivantes, seules les dates sont connues, et les horaires s'ajoutent au fil de la saison.
- L'IBU ne publie pas d'heure de fin : les durées des courses sont estimées.

## Cartes de tableau de bord

L'intégration installe elle-même 3 cartes (aucune ressource à ajouter) : **Modifier le tableau de bord → Ajouter une carte**, puis cherche « Biathlon ». Chacune a un éditeur visuel et s'adapte au thème clair ou sombre et à la largeur de l'écran.

| Carte | Contenu |
|---|---|
| `custom:biathlon-stage-card` | Étape à venir ou en cours : compte à rebours jusqu'à la prochaine course, une cible par course (blanche une fois courue), horaires dépliables |
| `custom:biathlon-standings-card` | Podium du général hommes / femmes, avec un lien vers le classement complet de l'IBU. Les options sur les athlètes suivis n'ont plus d'effet au-delà des 3 premiers |
| `custom:biathlon-calendar-card` | Étapes à venir, Championnats du monde compris ; clic sur une étape : horaires des courses |

```yaml
# Options communes
affichage: complet       # complet ou compact
on_click: deplier        # deplier, plus_d_infos (fiche de l'entité) ou aucun
# Étape
horaires: replie         # replie, deplie ou masque
# Classement
categorie: les_deux      # les_deux (onglets), hommes ou femmes
nationalites: [FRA]
athletes: [Campbell Wright, Elvira Oeberg]
podium: true
bouton_tout: true
# Calendrier
nombre: 5
afficher_passes: false
```

Les athlètes choisis dans les listes `select.biathlon_suivi_*` s'affichent aussi. Couleur d'accent : variable de thème `biathlon-accent-color`. Les drapeaux viennent de flagcdn.com et les photos du serveur de l'IBU (aucune n'est copiée ici) : le navigateur doit avoir accès à Internet.

Le dossier [`dashboard/`](dashboard/) contient aussi deux cartes Markdown, sans JavaScript.

## Tests

```bash
pip install -r requirements_test.txt
pytest
```
