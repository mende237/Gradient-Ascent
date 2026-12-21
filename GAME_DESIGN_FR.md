# Wouri Shield — Douala Flood Rescue (Game Design & Concept Card)

> Jeu tactique 2D bilingue (**FR / EN**) sur la résilience face aux inondations urbaines à **Douala (Cameroun)**.  
> Le joueur coordonne les évacuations sur les canaux et rues inondées, gère les infrastructures anti-crue sous pression d'une montée des eaux automatique, et **débloque des modèles d'IA de plus en plus performants** avec ses Crédits de Résilience.

---

## 1. Concept Card

- **Nom d'équipe / membres** : **Gradient Ascent** — Dimitri Tchaheu Tchaheu, Ngongbi Laison Chiabi
- **Scénario** : **A) Flood Rescue** — ancré dans l'hydrologie réelle de **Douala (Cameroun)** : pluies torrentielles saisonnières, canaux de drainage (*marigots*) en crue, drains obstrués et marée montante de l'estuaire du Wouri.
- **Idée du jeu en une phrase** : Un jeu tactique 2D sur carte panoramique 16×11 de Douala où les bateaux de secours ne naviguent que sur les zones suffisamment inondées (`>= 18 %` d'eau) pour évacuer les habitants avant le seuil mortel de `85 %`, pilotés par des modèles d'IA déblocables grâce au score.
- **Objectif du joueur – comment gagner ou scorer ?** : Évacuer un maximum d'habitants vers les embarcadères des abris en zone haute avant la fin de la crue (15–20 tours par quartier). Chaque habitant sauvé rapporte des **Crédits de Résilience** (`+100 CR` standard, `+200 CR` pour les dispensaires vulnérables, `+300 CR` de bonus de victoire), dépensés au **Labo IA** entre les quartiers pour débloquer des modèles d'IA supérieurs et renforcer la flotte. Victoire si le taux de survie atteint l'objectif (`65 % / 70 % / 75 %`).
- **Composant IA et pourquoi cette technique** : Progression sur **3 paliers de modèles d'IA réels respectant la navigation sur eau** :
  1. **Tier 0 — Baseline Glouton** : BFS non pondéré vers le groupe accessible par eau le plus proche ; ignore la montée des eaux, les courants profonds (`2 MP`) et les doublons entre bateaux.
  2. **Tier 1 — Planificateur A\* Pondéré Risque** : calcule des trajets sûrs minimisant le coût réel en évitant les courants forts et priorise par temps restant avant submersion mortelle (`85 %`) et vulnérabilité.
  3. **Tier 2 — IA Prédictive ML + Coordinateur Multi-Agents** : un modèle **`scikit-learn` `RandomForestRegressor`** (28 arbres, 13 variables hydro-spatiales, **`R² = 0,9978`** hors échantillon) prédit la heatmap de risque à `T+3` tours, répartit plusieurs bateaux sans doublon via l'**algorithme hongrois (`scipy.optimize.linear_sum_assignment`)**, et affiche un **Conseil Terrain IA** en temps réel (**S2**).
- **Baseline de comparaison** : **Agent Aléatoire** + **Tier 0 Glouton** évalués en mode autonome sur les 3 quartiers de Douala × 12 graines météo (`wouri_shield/eval/benchmark.py`).
- **Rôles (nom → rôle)** :
  - **Dimitri Tchaheu Tchaheu** → Moteur de simulation (`core/`), cartes JSON 16×11 de Douala, assets vectoriels SVG/PNG, animations d'eau 60 FPS, interface Pygame bilingue (`ui/`) & intégration
  - **Ngongbi Laison Chiabi** → Modèles IA (`ai/` : Aléatoire, Glouton, A\* Risque, ML Prédictif + Multi-Agents Hongrois + Explicabilité S2), benchmark M3 (`eval/`), tests unitaires (`tests/`) & documentation
- **Plan de réutilisation (bibliothèques, assets, modèles)** : Python (`pygame` 2.6 avec chargement SVG natif, `numpy`, `scikit-learn`, `scipy`, `joblib`, `pillow`, `unittest` stdlib), audio CC0 1.0 de **Kenney** (*Interface Sounds*) et **OpenGameArt** (4 musiques de fond CC0 + *Rain on Window Loop*), pack SVG original et badges compteurs bateaux PNG haute définition générés par scripts (`tools/`), ainsi que l'illustration de menu IA et l'assistant de code déclarés dans `assets/LICENSES.md` et le README.
- **Plus gros risque & parade** : Concilier navigation stricte sur eau uniquement et lisibilité/urgence du gameplay. **Parade** : des canaux de drainage typiques de Douala (*marigots*) relient dès le Tour 1 l'estuaire du Wouri aux embarcadères des abris en zone haute, complétés par le *Clic Malin* et une auto-crue pausable (`6,5 s`).

---

## 2. Règles, Physique de l'Eau & Ergonomie

### Navigation stricte sur l'eau & Seuil mortel
- **Règle d'eau navigable (`eau >= 18 %`)** : les bateaux ne peuvent **se déplacer que sur les cases disposant d'un niveau d'eau suffisant** (canaux de drainage, estuaire du Wouri et rues inondées). Le terrain sec (`< 18 %`) est strictement inaccessible aux bateaux ; tenter d'y rediriger un bateau affiche une alerte explicite.
- **Embarquement & Accostage aux abris** : les bateaux embarquent les habitants sur leur case ou sur une rive adjacente, et débarquent automatiquement dès qu'ils accostent à côté d'un **Abri en zone haute**.
- **Courants profonds (`>= 62 %`)** : traverser des eaux profondes coûte `2 MP` au lieu de `1 MP`, ce qui rend la planification A\* Risque réellement plus rapide que le modèle glouton.
- **Seuil mortel de submersion (`>= 85 %`)** :
  - À partir de `60 %` d'eau, les cases occupées affichent un cadre rouge clignotant et une jauge de danger critique.
  - À **`>= 85 %` d'eau**, les habitants encore présents **meurent** : la case affiche un marqueur rouge de perte (`X -N`), déclenche une alerte sonore et incrémente le compteur **`MORTS`** dans la barre supérieure.

### Pilotage IA supervisé & Auto-Crue pausable (`6,5 s`)
1. **Phase 1 — Plan IA & Explicabilité (S2)** : chaque tour, le modèle équipé affiche les trajets navigables en pointillés, les crochets de ciblage, l'explication détaillée par bateau et (au Tier 2) la **heatmap ML `T+3`** + un **Conseil Terrain IA** pulsant en turquoise. Un sélecteur **`T0 / T1 / T2`** permet de comparer en direct les modèles débloqués sur le même tour.
2. **Phase 2 — Actions Terrain ergonomiques (`3 PA` / tour + Clic Malin)** :
   - **Clic Malin (`[S]`, actif par défaut)** : un seul clic suffit — cliquer un **drain bouché** le cure (`1 PA`), cliquer un **bateau** puis une zone navigable le redirige (`1 PA`), cliquer une **case urbaine sèche/peu inondée** pose une digue (`1 PA`). **Clic droit** annule la sélection.
   - Boutons dédiés avec icônes SVG (`[1] Digue`, `[2] Drain`, `[3] Rediriger`) + prévisualisation de l'action sous la carte au survol.
   - Calques `0 PA` (`[M]` Heatmap ML `T+3`, `[L]` Routes IA, `[E]` Altitude) + bascule bilingue **`FR / EN`** + Plein écran **`F11`**.
3. **Phase 3 — Auto-Crue temps réel & Résolution (`ESPACE` / `[P]` Pause)** :
   - Une **jauge de compte à rebours de 6,5 secondes** fait avancer automatiquement la crue et les bateaux pour maintenir une vraie pression temporelle.
   - Appuyer sur **`[P]`** (ou cliquer **`PAUSE`**) fige instantanément la crue pour analyser le plan IA ou présenter calmement au jury.

---

## 3. Progression dans le jeu (3 Quartiers de Douala + Labo IA)

### Économie & Score
- **`+100 CR`** par habitant standard déposé à un embarcadère d'abri.
- **`+200 CR`** par patient évacué d'un dispensaire vulnérable.
- **`+300 CR`** de bonus de quartier sécurisé si l'objectif de survie est atteint.

### Boutique entre les niveaux (« Centre de Crise — Labo IA »)

| Catégorie | Amélioration | Coût | Effet concret |
| :--- | :--- | :---: | :--- |
| **Modèle IA** | **Tier 1 — Planificateur A\* Risque** | 600 CR | Évite les courants profonds (`2 MP`), priorise avant le seuil mortel 85 %, explique ses choix. |
| **Modèle IA** | **Tier 2 — ML Prédictif + Multi-Agents** | 1 200 CR | Heatmap de risque `T+3` (`scikit-learn`), coordination multi-bateaux hongroise et Conseils Terrain IA. |
| **Flotte** | **+1 Bateau de secours** (jusqu'à 3) | 500 CR | Déploie une unité supplémentaire ; synergie maximale avec l'IA Tier 2 Multi-Agents. |
| **Flotte** | **Capacité Bateau +2** (jusqu'à 8) | 400 CR | Passe de 4 → 6 → 8 places par bateau (moins d'allers-retours aux abris). |
| **Terrain** | **Équipe Terrain (+1 PA)** (jusqu'à 5) | 500 CR | Permet davantage de digues, curages de drains et redirections chaque tour. |

### Les 3 Quartiers de Douala (Cartes JSON panoramiques `16×11` — S1 & S3)
1. **Niveau 1 — Makepe / Bepanda *(Pluie Saisonnière Intense)*** : 15 tours, 18 habitants, 1 dispensaire, 2 drains bouchés, objectif `>= 65 %`.
2. **Niveau 2 — Ndogpassi / Mabanda *(Orage Violent + Drains Bouchés)*** : 18 tours, 24 habitants, 2 dispensaires, 4 drains bouchés créant des montées mortelles rapides, objectif `>= 70 %`.
3. **Niveau 3 — Bonabéri / Estuaire du Wouri *(Grande Marée + Orage Extrême)*** : 20 tours, 30 habitants, 3 dispensaires, 4 drains bouchés + forte poussée de marée depuis le Wouri, objectif `>= 75 %`.

---

## 4. Résultats Quantitatifs du Benchmark M3

Évaluation autonome sur **12 graines météo × 3 quartiers de Douala** (2 bateaux, navigation stricte sur eau, sans action humaine ; **`R² = 0,9978`** hors échantillon pour le `RandomForestRegressor`) :

| Modèle | Survie Moy. % | Niv. 1 (Makepe) | Niv. 2 (Ndogpassi) | Niv. 3 (Bonabéri) | Victoires | Crédits Moy. |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Baseline Aléatoire | 42,2 % | 57,0 % | 37,8 % | 31,9 % | 8,3 % | 1 300 |
| Tier 0 : Baseline Glouton | 64,2 % | 88,9 % | 56,9 % | 46,7 % | 33,3 % | 1 956 |
| Tier 1 : A\* Pondéré Risque | 71,3 % | 94,5 % | 70,1 % | 49,4 % | 63,9 % | 2 408 |
| **Tier 2 : ML Prédictif + Multi-Agents** | **71,6 %** | **88,9 %** | **75,0 %** | **50,9 %** | **66,7 %** | **2 508** |

> **Enseignement clé** : le Tier 2 double le taux de victoire autonome face au Glouton (`66,7 %` contre `33,3 %`) et gagne `+18,1` points de survie sur les crues par drains bouchés de Ndogpassi. Sur la grande marée de Bonabéri, les bateaux seuls plafonnent autour de `~51 %`, illustrant concrètement pourquoi **l'action humaine sur les infrastructures urbaines** (curage des drains et digues guidés par les conseils de l'IA) reste indispensable pour une ville résiliente.

---

## 5. Structure Réelle du Projet

```text
Gradient-Ascent/
├── main.py                              # Point d'entrée du jeu
├── requirements.txt                     # Dépendances Python
├── GAME_DESIGN.md / GAME_DESIGN_FR.md   # Documentation de design bilingue & Concept Card
├── assets/
│   ├── LICENSES.md                      # Registre complet des licences CC0 & outils IA
│   ├── audio/                           # 4 musiques CC0, boucle pluie, 11 SFX Kenney
│   ├── images/
│   │   ├── menu_bg_douala.png           # Illustration du menu (Douala / Pont sur le Wouri)
│   │   └── boat_badges/                 # 7 badges compteurs bateaux PNG haute def + LEDs
│   └── svg/                             # 19 tuiles & entités vectorielles SVG originales
├── tools/
│   ├── build_svg_assets.py              # Script reproductible de génération SVG (S4)
│   └── build_boat_badges.py             # Script reproductible des badges bateaux PNG (S4)
├── tests/
│   ├── test_core.py                     # Tests unitaires hydrologie, navigation eau, seuil mortel & IA
│   └── test_ui_smoke.py                 # Tests UI 5 écrans, FR/EN et auto-crue pausable
└── wouri_shield/
    ├── i18n.py                          # Dictionnaire complet bilingue EN / FR
    ├── config/
    │   ├── settings.json                # Paramètres physique, économie & upgrades (S3)
    │   └── levels/                      # 3 cartes JSON 16x11 de Douala (S1, S3)
    ├── core/
    │   ├── entities.py                  # Tile, Boat, AIPlan, FieldTip, CampaignState
    │   ├── grid.py                      # FloodGrid hydrologie, canaux, navigation eau & pertes
    │   └── game_state.py                # Boucle de tour, actions joueur, score & logs
    ├── ai/
    │   ├── base.py                      # Interface BaseAI, BFS eau & A* Risque
    │   ├── baseline.py                  # RandomBaselineAI + Tier 0 GreedyBaselineAI
    │   ├── risk_planner.py              # Tier 1 RiskAStarPlannerAI
    │   ├── ml_coordinator.py            # Tier 2 RandomForest T+3 + Multi-Agents hongrois
    │   └── factory.py                   # Fabrique des paliers d'IA
    ├── eval/
    │   ├── benchmark.py                 # Script d'évaluation M3 multi-graines
    │   └── benchmark_results.json       # Résultats M3 affichés dans le jeu
    └── ui/
        ├── app.py                       # App Pygame 5 écrans (carte 16x11, Clic Malin, F11)
        ├── assets.py                    # Chargeur SVG/PNG avec cache
        ├── audio.py                     # Gestionnaire musiques, pluie & SFX
        └── water_fx.py                  # Vagues 60 FPS, écume, sillages & pluie tropicale
```
