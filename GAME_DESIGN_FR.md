# Wouri Shield — Douala Flood Rescue (Game Design & Concept Card)

> Jeu de stratégie 2D au tour par tour sur la résilience face aux inondations urbaines à **Douala (Cameroun)**.  
> Le joueur coordonne les secours, gère les infrastructures anti-crue et **débloque des modèles d'IA de plus en plus performants** grâce à son score pour affronter des crues de plus en plus extrêmes.

---

## 1. Concept Card (à rendre à 10h00)

- **Nom d'équipe / membres** : **Gradient Ascent** — Dimitri Tchaheu Tchaheu, Ngongbi Laison Chiabi
- **Scénario** : **A) Flood Rescue** — adapté au contexte réel de **Douala (Cameroun)** (pluies torrentielles saisonnières, drains bouchés et marée de l'estuaire du Wouri).
- **Idée du jeu en une phrase** : Un jeu tactique 2D au tour par tour où vous coordonnez les secours pendant les inondations à Douala en combinant actions terrain (digues, curage de drains) et modèles d'IA déblocables qui planifient les évacuations et prédisent la montée des eaux.
- **Objectif du joueur – comment gagner ou scorer ?** : Évacuer un maximum d'habitants vers les zones hautes (abris) avant la fin de la crue (15–20 tours par niveau). Chaque personne sauvée rapporte des **Crédits de Résilience** (bonus pour les sites vulnérables comme écoles/dispensaires) utilisés entre les niveaux pour acheter des modèles d'IA plus avancés et des renforts. Victoire si le taux de survie atteint le seuil requis (ex. ≥ 70 %) sur les 3 quartiers.
- **Composant IA et pourquoi cette technique** : Progression sur **3 paliers de modèles réels** qui pilotent/planifient les bateaux de secours :
  1. **Tier 0 (Baseline Glouton)** : cible le groupe le plus proche sans anticiper la crue.
  2. **Tier 1 (Planification A\* pondéré par risque)** : calcule des trajets sûrs évitant les forts courants et priorise selon `(habitants / tours avant submersion)`.
  3. **Tier 2 (IA Prédictive ML + Coordinateur Multi-Agents)** : un modèle ML léger (`scikit-learn` / régression entraînée sur des simulations de crue) prédit la carte de risque à `T+3` tours (pluie + marée + drains) et coordonne plusieurs bateaux sans doublon, tout en expliquant ses choix à l'écran (**S2**).
- **Baseline de comparaison** : Agent **Aléatoire** + **Tier 0 Glouton** (déjà intégré dans le jeu), comparés automatiquement aux **Tier 1** et **Tier 2** sur les 3 cartes de Douala (métrique : % moyen d'habitants sauvés sur plusieurs graines/scénarios météo).
- **Rôles (nom → rôle)** :
  - **Dimitri Tchaheu Tchaheu** → Moteur de jeu (`core/`), simulation d'inondation & cartes JSON de Douala, interface Pygame (`ui/`) & intégration
  - **Ngongbi Laison Chiabi** → Modèles IA (`ai/` : Baseline, A\* Risque, ML Prédictif + Explicabilité S2), script d'évaluation/benchmark (M3), tests unitaires & documentation (diagramme/README)
- **Plan de réutilisation (bibliothèques, assets, modèles)** : Python (`pygame` 2.6 pour le rendu 2D, `numpy` & `scikit-learn` pour le modèle prédictif, `unittest` de la stdlib pour les tests unitaires), assets CC0 1.0 de **Kenney** (*Interface Sounds*, *Topdown Shooter*, *Roguelike Modern City*) et **OpenGameArt** (*Rain on Window Loop*), icônes vectorielles PNG via Pillow, et assistant IA déclaré dans le README (liste complète dans `assets/LICENSES.md`).
- **Plus gros risque aujourd'hui** : Trop complexifier la simulation d'eau ou l'UI de boutique au détriment de la boucle jouable et de l'évaluation IA. **Parade** : garder une grille 12×12 simple au tour par tour, livrer un prototype jouable M1 à 11h30, puis ajouter l'IA Tier 1/2 et le benchmark avant le polish visuel.

---

## 2. Qui dirige le bateau ? & Actions en jeu

### Le principe : **Pilotage IA supervisé (Human-in-the-loop)**
Les **bateaux / pirogues de secours** suivent automatiquement le **modèle d'IA actuellement équipé**, mais le joueur garde le contrôle stratégique de la ville et peut **corriger (override)** l'IA à tout moment.

Ce système offre deux avantages majeurs :
1. Le joueur **ressent concrètement les limites du Tier 0** (qui fonce sur le plus proche au lieu du plus menacé) et le gain énorme quand il achète le **Tier 1** puis le **Tier 2**.
2. Les mêmes modèles IA peuvent tourner en **mode autonome** pour le benchmark automatique (**M3**).

### Déroulement d'un tour (3 phases claires)

#### Phase 1 — Plan de l'IA & Explicabilité (affichage avant action)
Au début du tour, le modèle IA équipé calcule et affiche sur la carte :
- Le **trajet prévu** de chaque bateau (ligne pointillée + cible).
- L'**explication de la décision (S2)** en survolant un bateau ou dans le panneau latéral :
  - *Tier 0* : « Cible la plus proche (distance = 3) »
  - *Tier 1* : « Priorité haute : 4 habitants, submergé dans 2 tours, trajet sûr »
  - *Tier 2* : « Risque prédit T+3 = 87 % (marée + drain bouché) ; Bateau #1 assigné à Nord, Bateau #2 à Sud » + **heatmap de risque T+3** sur la carte.

#### Phase 2 — Actions du Joueur (`3 Points d'Action` par tour)
Le joueur clique sur la carte pour agir avant de valider le tour :

| Action | Coût | Effet en jeu | Intérêt tactique |
| :--- | :---: | :--- | :--- |
| **1. Poser une digue (sacs de sable)** | 1 PA | Place une barrière temporaire sur une case sèche/peu inondée (bloque/ralentit l'entrée d'eau pendant 4 tours). | Protéger un quartier bas ou un dispensaire le temps que le bateau arrive. |
| **2. Curer un drain bouché** | 1 PA | Débouche une case *Drain obstrué* → l'eau s'écoule et baisse sur la case et ses voisines. | Mécanique emblématique de Douala : coupe net la montée locale de l'eau. |
| **3. Rediriger un bateau (Override)** | 1 PA | Force un bateau à changer de cible sur ce tour (ignore la décision de l'IA). | Indispensable quand on a encore le modèle Tier 0 (glouton) ou face à un imprévu. |
| **4. Inspecter / Basculer les calques** | 0 PA | Affiche l'altitude, la heatmap prédictive (Tier 2) ou le détail du score IA. | Comprendre *pourquoi* l'IA agit ainsi (**S2**). |

#### Phase 3 — Résolution (`Espace` / Bouton « Tour suivant »)
1. **Déplacement & sauvetage** : chaque bateau avance de `2–3` cases vers sa cible, embarque les habitants (jusqu'à sa capacité, ex. `4` personnes) et dépose ses passagers dès qu'il touche une case **Abri (zone haute)** → gain immédiat de **Crédits de Résilience**.
2. **Montée & propagation de l'eau** :
   - La pluie ajoute de l'eau sur toute la carte.
   - L'estuaire du Wouri fait monter l'eau depuis le bord rivière/mer (selon le cycle de marée au niveau 3).
   - L'eau s'écoule des cases hautes vers les cases basses, **sauf** derrière une digue (ralenti) et s'accumule autour des **drains bouchés**.
3. **Bilan du tour** : si l'eau dépasse le seuil critique (`≥ 1.0`) sur une case contenant encore des habitants, ceux-ci sont perdus. On passe au tour suivant jusqu'à la fin de la crue.

---

## 3. Progression dans le jeu (3 quartiers de Douala + Labo IA)

### Économie & Score
- **+100 Crédits** par habitant évacué vers un abri.
- **+200 Crédits** par personne évacuée d'un bâtiment vulnérable (école / dispensaire).
- **+300 Crédits** de bonus de fin de niveau si le taux de survie ≥ objectif du niveau.

### Boutique entre les niveaux (« Centre de Crise — Labo IA »)

| Catégorie | Amélioration | Coût suggéré | Effet concret |
| :--- | :--- | :---: | :--- |
| **Modèle IA** | **Tier 1 — Planificateur A\* Risque** | 600 | Remplace le glouton : évite les courants profonds, priorise par urgence de submersion, affiche les raisons. |
| **Modèle IA** | **Tier 2 — IA Prédictive ML + Multi-Agents** | 1200 | Ajoute la **heatmap d'inondation T+3** (modèle ML), coordonne plusieurs bateaux sans doublon et suggère où poser les digues. |
| **Flotte** | **+1 Pirogue / Bateau de secours** | 500 | Ajoute une unité sur la carte (utile dès le niveau 2, crucial au niveau 3). |
| **Flotte** | **Capacité embarquement +2** | 400 | Passe de 4 à 6 habitants par trajet (moins d'allers-retours vers l'abri). |
| **Terrain** | **Équipe d'intervention (+1 PA/tour)** | 500 | Passe de 3 à 4 Points d'Action par tour. |

### Les 3 niveaux (fichiers JSON séparés du code → **S1** & **S3**)

1. **Niveau 1 — Makepe / Bepanda *(Pluie de saison)***
   - *Défi* : 15 tours, pluie modérée, 1 bateau, modèle **Tier 0** imposé au départ.
   - *Objectif* : ≥ 65 % d'habitants sauvés. Permet d'apprendre les actions et de gagner ~700–1000 crédits pour acheter le **Tier 1**.
2. **Niveau 2 — Ndogpassi / Mabanda *(Orage + Drains bouchés)***
   - *Défi* : 18 tours, pluie forte + plusieurs **drains bouchés** qui créent des montées d'eau soudaines.
   - *Objectif* : ≥ 70 % sauvés. Le Tier 0 se fait vite piéger ; le **Tier 1** + curage des drains fait la différence. Permet d'économiser pour le **Tier 2**.
3. **Niveau 3 — Bonabéri / Deido *(Grande Marée du Wouri + Pluie extrême)***
   - *Défi* : 20 tours, double menace (pluie + marée montante par l'estuaire du Wouri) et plusieurs zones vulnérables éloignées.
   - *Objectif* : ≥ 75 % sauvés. L'IA **Tier 2** (heatmap prédictive T+3 + coordination multi-bateaux) devient déterminante.

---

## 4. Architecture modulaire prévue (pour M4 & S1–S3)

```text
wouri_shield/
├── config/
│   ├── settings.json          # Coûts, seuils d'eau, points d'action (S3)
│   └── levels/
│       ├── level1_makepe.json
│       ├── level2_ndogpassi.json
│       └── level3_bonaberi.json
├── core/
│   ├── grid.py                # Carte 2D, altitude, eau, drains, digues, propagation
│   ├── entities.py            # Bateaux, habitants, abris, bâtiments vulnérables
│   └── game_state.py          # Boucle de tour, score, victoire/défaite, actions joueur
├── ai/
│   ├── base.py                # Interface commune AgentIA (plan + explications)
│   ├── baseline.py            # Agent aléatoire + Tier 0 Glouton
│   ├── risk_planner.py        # Tier 1 : A* pondéré par risque + score d'urgence
│   └── ml_coordinator.py      # Tier 2 : Modèle ML prédiction crue T+3 + affectation multi-bateaux
├── ui/
│   ├── renderer.py            # Affichage Pygame (grille, eau, heatmap, trajets, HUD explicable)
│   └── shop.py                # Écran Labo IA & Upgrades entre niveaux
├── eval/
│   └── benchmark.py           # Évaluation M3 : Aléatoire vs Tier 0 vs Tier 1 vs Tier 2
├── tests/
│   └── test_core.py           # Tests unitaires logique cœur & physique d'eau (S1)
└── main.py                    # Point d'entrée du jeu
```

---

## 5. Planning d'exécution recommandé

- **09h15 – 09h55** : Finaliser la Concept Card + générer le squelette du projet et le moteur `core/` jouable minimal.
- **10h00** : Remise de la Concept Card.
- **10h00 – 11h30** : **M1 jouable** (grille Douala Niveau 1, eau qui monte, 1 bateau + actions joueur digue/drain/override, victoire/défaite).
- **11h30 – 13h00** : **M2 + S2** (Tier 0, Tier 1 A\* risque, Tier 2 ML prédictif + heatmap & explications + boutique d'upgrades).
- **13h00 – 14h00** : **M3 + S1** (niveaux 2 & 3 de Douala, benchmark automatique IA vs Baseline avec résultats chiffrés, tests `unittest`).
- **14h00 – 14h45** : Polish visuel, logs propres (**S3**), captures/vidéo de backup.
- **14h45 – 15h00** : Code freeze, diagramme d'architecture (**M4**), **README.md** (**M5**), répétition du pitch (4 min).
