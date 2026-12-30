# Biathlon Live pour Home Assistant

Calendrier et classements de la **Coupe du monde de biathlon**, avec les dates des **Championnats du monde**. Les données viennent de [biathlonresults.com](https://biathlonresults.com), le site de résultats de l'IBU.

> L'IBU exige une clé pour accéder à ses données depuis fin décembre 2026. Chacun doit utiliser **sa propre clé, obtenue auprès de l'IBU** : ce dépôt n'en contient aucune. Sans clé, l'intégration affiche le calendrier complet de la saison et les classements relevés le 22 décembre 2026 (attribut `donnees_du`). Si l'accès rouvre, elle repasse seule en direct.

## Installation (Marketplace)

1. Dans Home Assistant, ouvre le **Marketplace**, puis le menu ⋮ → **Ajouter grâce à un lien GitHub**.
2. Colle `https://github.com/Juju-848/ha-biathlon-live` et valide.
3. Ouvre **Biathlon Live** dans le Marketplace et clique sur **Télécharger**.
4. **Redémarre** Home Assistant.
5. **Paramètres → Appareils et services → Ajouter une intégration → Biathlon Live**.

<details><summary>Installation manuelle (sans Marketplace)</summary>

Copie le dossier `custom_components/biathlon_live` dans `/config/custom_components/`, redémarre, puis fais l'étape 5 ci-dessus.
</details>

## Clé de l'IBU

Saisis-la à l'ajout de l'intégration, ou plus tard : **Paramètres → Appareils et services → Biathlon Live → ⋮ → Reconfigurer**.

- Le champ est masqué, et la clé enregistrée n'est jamais réaffichée. Elle est absente des entités, des journaux de l'intégration et des diagnostics.
- Elle n'est envoyée qu'à `biathlonresults.com`, en HTTPS, dans l'en-tête `apikey`.
- Elle est enregistrée dans la configuration de ton Home Assistant, comme celles des autres intégrations. Home Assistant ne la chiffre pas : protège l'accès à ta machine et à tes sauvegardes.
- Si l'IBU ne l'accepte plus, Home Assistant te demande d'en saisir une autre.

### Data access and API key (English)

This is a free, non-commercial project for personal use at home. It is not affiliated with the IBU.

- **No key is shipped with this code.** Each user has to enter their own key, obtained from the IBU.
- The key is typed in a masked field and stored only in the user's own Home Assistant. It never appears in entities, in the integration's logs or in diagnostics.
- It is sent only to `biathlonresults.com`, over HTTPS, in a request header. Redirects are not followed.
- One update takes about 25 requests: once per hour, and every ten minutes around a race.

## Entités créées

| Entité | État | Attributs utiles |
|---|---|---|
| `calendar.biathlon_etapes` | étape en cours/suivante | un évènement par étape, de la 1ʳᵉ à la dernière course |
| `calendar.biathlon_courses` | course suivante | un évènement par course |
| `sensor.biathlon_prochaine_etape` | ex. « Pokljuka » | type, manche, pays, debut, fin, en_cours, courses |
| `sensor.biathlon_prochaine_course` | horodatage | course, categorie, etape |
| `sensor.biathlon_etapes_restantes` | nombre | calendrier (liste complète, avec les courses) |
| `sensor.biathlon_classement_hommes` / `_femmes` | leader | saison, saison_precedente, classement (position, nom, pays, points, écart, photo, disciplines) |
| `sensor.biathlon_classement_nations_hommes` / `_femmes` | nation en tête | classement |
| `select.biathlon_suivi_hommes_1` à `_3`, `select.biathlon_suivi_femmes_1` à `_3` | athlète choisi ou « Aucun » | athlètes ajoutés à la carte du classement |

### Bon à savoir
- Les Championnats du monde sont dans le calendrier (dates et horaires) ; leurs résultats ne sont pas récupérés.
- **Avant la 1ʳᵉ course de la saison**, les classements affichés sont ceux de la saison précédente (`saison_precedente: true`).
- Mise à jour toutes les heures, toutes les 10 min autour d'une course.
- L'IBU ne publie pas d'heure de fin : les durées des courses sont estimées.
- Les noms des athlètes sont ceux de l'IBU, donc sans accents. Quelques athlètes n'ont pas de photo.

## Cartes de tableau de bord

L'intégration installe elle-même 3 cartes (aucune ressource à ajouter) : **Modifier le tableau de bord → Ajouter une carte**, puis cherche « Biathlon ». Chacune a un éditeur visuel et s'adapte au thème clair ou sombre et à la largeur de l'écran.

| Carte | Contenu |
|---|---|
| `custom:biathlon-stage-card` | Étape à venir ou en cours : compte à rebours jusqu'à la prochaine course, une cible par course (blanche une fois courue), horaires dépliables |
| `custom:biathlon-standings-card` | Classement général hommes / femmes : podium avec photos, athlètes des pays choisis (France par défaut) et athlètes suivis, classement complet. Clic sur un athlète : sprint, poursuite, individuel, mass start |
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

Les athlètes choisis dans les listes `select.biathlon_suivi_*` s'affichent aussi. Couleur d'accent : variable de thème `biathlon-accent-color`. Les drapeaux viennent de flagcdn.com et les photos de l'IBU : le navigateur doit avoir accès à Internet.

Le dossier [`dashboard/`](dashboard/) contient aussi deux cartes Markdown, sans JavaScript.

## Tests

```bash
pip install -r requirements_test.txt
pytest
```
