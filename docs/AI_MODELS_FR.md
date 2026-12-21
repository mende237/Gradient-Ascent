# Wouri Shield — Guide Technique Complet des Modèles IA, Données & Évaluation

> *Version anglaise : [`docs/AI_MODELS.md`](AI_MODELS.md)*  
> **Projet** : *Wouri Shield — Douala Flood Rescue*  
> **Équipe** : **Gradient Ascent** — Dimitri Tchaheu Tchaheu & Ngongbi Laison Chiabi  
> **Portée** : Spécification technique complète de l'environnement hydrologique, des jeux de données d'entraînement, de l'ingénierie des variables, des algorithmes de recherche de chemin, du modèle de Machine Learning, de l'optimisation multi-agents, de l'explicabilité et de la méthodologie d'évaluation.

---

## Table des Matières
1. [Vue d'Ensemble & Conception Progressive de l'IA](#1-vue-densemble--conception-progressive-de-lia)
2. [Environnement de Décision & Physique Hydrologique](#2-environnement-de-décision--physique-hydrologique)
3. [Interface IA Partagée & Primitives de Navigation sur Eau](#3-interface-ia-partagée--primitives-de-navigation-sur-eau)
4. [Spécification Technique Modèle par Modèle](#4-spécification-technique-modèle-par-modèle)
   - [4.1 Baseline Aléatoire (`RandomBaselineAI`, Tier -1)](#41-baseline-aléatoire-randombaselineai-tier--1)
   - [4.2 Tier 0 — Baseline Glouton (`GreedyBaselineAI`)](#42-tier-0--baseline-glouton-greedybaselineai)
   - [4.3 Tier 1 — Planificateur A\* Pondéré par le Risque (`RiskAStarPlannerAI`)](#43-tier-1--planificateur-a-pondéré-par-le-risque-riskastarplannerai)
   - [4.4 Tier 2 — ML Prédictif + Coordinateur Multi-Agents (`PredictiveMLCoordinatorAI`)](#44-tier-2--ml-prédictif--coordinateur-multi-agents-predictivemlcoordinatorai)
5. [Données d'Entraînement, Ingénierie des Variables & Analyse du Modèle ML](#5-données-dentraînement-ingénierie-des-variables--analyse-du-modèle-ml)
   - [5.1 Jeux de Données d'Entrée (Cartes de Douala & Paramètres Physiques)](#51-jeux-de-données-dentrée-cartes-de-douala--paramètres-physiques)
   - [5.2 Génération de Trajectoires Synthétiques & Distribution des Données](#52-génération-de-trajectoires-synthétiques--distribution-des-données)
   - [5.3 Les 13 Variables Spatiales-Hydrologiques & Importances Empiriques](#53-les-13-variables-spatiales-hydrologiques--importances-empiriques)
   - [5.4 Hyperparamètres, Erreur de Validation & Latence d'Exécution](#54-hyperparamètres-erreur-de-validation--latence-dexécution)
6. [Conseil Terrain Contrefactuel & IA Explicable (XAI)](#6-conseil-terrain-contrefactuel--ia-explicable-xai)
7. [Interaction Humain-dans-la-Boucle & Sémantique de Timing du Tour](#7-interaction-humain-dans-la-boucle--sémantique-de-timing-du-tour)
8. [Évaluation Quantitative & Analyse Comportementale](#8-évaluation-quantitative--analyse-comportementale)
9. [Ingénierie Temps Réel, Limites Honnêtes & Feuille de Route](#9-ingénierie-temps-réel-limites-honnêtes--feuille-de-route)

---

## 1. Vue d'Ensemble & Conception Progressive de l'IA

Dans **Wouri Shield**, l'intelligence artificielle n'est ni cachée dans une boîte noire ni réduite à des règles figées `if-else`. Au contraire, **la progression de l'IA est à la fois une mécanique de jeu centrale et une démonstration pédagogique en direct** de l'impact des algorithmes sur la gestion d'une crise urbaine.

Le joueur incarne le **Coordinateur des secours d'urgence de Douala** épaulé par un assistant IA de répartition de flotte. Il démarre la campagne avec le **Tier 0** (un planificateur glouton myope) et dépense les **Crédits de Résilience** gagnés dans l'**AI Lab** pour débloquer le **Tier 1** (`600 CR`) puis le **Tier 2** (`1 200 CR`). Une fois débloqués, il peut basculer à chaud entre `T0`, `T1` et `T2` en plein tour pour comparer visuellement en temps réel les trajets des bateaux, les scores d'urgence, la carte de chaleur `T+3` et les explications.

| Tier | Classe & Module | Paradigme IA | Recherche de Chemin | Coordination Multi-Bateaux | Prévision de Crue | Coût |
| :---: | :--- | :--- | :--- | :--- | :--- | :---: |
| **`-1`** | `RandomBaselineAI` (`ai/baseline.py`) | Borne inférieure stochastique (benchmark uniquement) | BFS eau non pondéré / marche aléatoire | Aucune | Aucune | N/A |
| **`0`** | `GreedyBaselineAI` (`ai/baseline.py`) | Heuristique gloutonne myope | BFS eau non pondéré (ignore courants `2 MP`) | Aucune (doublons possibles) | Aucune | Départ (Gratuit) |
| **`1`** | `RiskAStarPlannerAI` (`ai/risk_planner.py`) | Recherche informée + heuristique analytique de risque | A\* pondéré par le risque (`1 MP` calme vs `2 MP` profond) | Aucune (choix indépendants par score) | Estimation locale analytique de montée | `600 CR` |
| **`2`** | `PredictiveMLCoordinatorAI` (`ai/ml_coordinator.py`) | ML supervisé + Optimisation Combinatoire | A\* pondéré guidé par la carte ML `T+3` | **Algorithme Hongrois** (`linear_sum_assignment`) + créneaux conjoints | **`RandomForestRegressor`** prédisant l'eau à `T+3` (`R² = 0.9978`) + Conseil Terrain contrefactuel | `1 200 CR` |

```mermaid
flowchart TD
    GS["GameState (Grille 16x11 + Flotte + Tour)"] --> F["create_ai(tier)"]
    F --> T0["Tier 0 : GreedyBaselineAI\n(BFS Eau + Plus Proche Manhattan)"]
    F --> T1["Tier 1 : RiskAStarPlannerAI\n(A* Risque + Urgence TTF Analytique)"]
    F --> T2["Tier 2 : PredictiveMLCoordinatorAI"]
    T2 --> RF["FloodRiskPredictor\nRandomForestRegressor (13 variables -> eau T+3)"]
    RF --> HM["Carte de Chaleur Risque T+3 (11x16)"]
    RF --> CF["Simulateur Contrefactuel\n(Meilleur Drain / Digue)"]
    HM --> HUNG["Affectation Multi-Bateaux Hongroise\n(scipy linear_sum_assignment)"]
    T0 --> PLAN["AIPlan\n(BoatPlans + Explications + Heatmap & Conseil Optionnels)"]
    T1 --> PLAN
    HUNG --> PLAN
    CF --> PLAN
```

---

## 2. Environnement de Décision & Physique Hydrologique

Chaque agent IA observe et planifie exactement sur la même simulation hydrologique urbaine 2D déterministe (`wouri_shield/core/grid.py`, configurée via `wouri_shield/config/settings.json`).

### Grille Spatiale & Types de Terrain
- **Dimensions de la grille** : `16 colonnes × 11 lignes` (`176` cases au total).
- **Classes de terrain** :
  - `highground` (lignes `0–1`) : Hauteurs nord (`elevation ≈ 0.88–0.94`) restant en permanence au sec (`water = 0.0`). Accueillent les **Abris d'Urgence** secs.
  - `urban`, `park`, `road_h`, `road_v`, `road_cross` : Îlots urbains inondables inclinés vers l'estuaire du Wouri au sud (`elevation ∈ [0.10, 0.76]`).
  - `canal` : Canaux d'évacuation des eaux pluviales de Douala (*marigots*) formant des axes navigables permanents (`water >= 0.36`, `elevation ∈ [0.10, 0.26]`).
  - `shoreline` (ligne `9`) & `estuary` (ligne `10`) : Berge et estuaire du fleuve Wouri (`water >= 0.85` et `1.00`, respectivement).

### Seuils Critiques de Hauteur d'Eau
Toute la navigation, les pénalités de mouvement et les règles de survie reposent sur quatre constantes réglables dans `settings.json` :

| Paramètre | Valeur | Conséquence Gameplay & IA |
| :--- | :---: | :--- |
| `min_boat_water` | **`0.18` (`18 %`)** | **Seuil strict de navigabilité.** Les bateaux **ne peuvent pas** entrer sur une case sèche ou à flaques (`< 18 %`), sauf canaux/estuaire permanents. |
| `deep_water_threshold` | **`0.62` (`62 %`)** | **Ralentissement courants profonds.** Entrer dans une case à `water >= 62 %` (ou l'estuaire) coûte **`2 MP`** au lieu de `1 MP` (sur `4 MP/tour`). |
| `max_water_for_dike` | **`0.60` (`60 %`)** | Les digues de sacs de sable ne se posent que sur terrain urbain sec/peu profond hors canal (`water <= 60 %`). |
| `critical_water_level` | **`0.85` (`85 %`)** | **Seuil mortel de submersion.** Toute case (hors abri) atteignant `water >= 85 %` en fin de tour noie définitivement tous les habitants encore présents. |

### Équations de Mise à Jour Hydrologique (`FloodGrid.step_flood`)

> **Intuition** : Imaginez Douala comme une cuvette doucement inclinée depuis les collines nord (abris) vers le fleuve Wouri au sud. À chaque tour, la pluie tropicale tombe sur toute la ville, la marée montante du fleuve pousse l'eau vers l'intérieur depuis la berge sud, **les drains bouchés agissent comme des éviers obstrués** qui débordent sur les rues voisines, **les drains curés agissent comme des bondes ouvertes** qui aspirent l'eau, **les digues de sacs de sable forment des murets temporaires** bloquant 80 % des apports, et l'eau s'écoule naturellement des zones à niveau de surface élevé vers les zones plus basses.

À la fin de chaque tour `t`, la hauteur d'eau `w_{x,y}` évolue en quatre étapes physiques :

1. **Pluie Tropicale Stochastique & Marée du Wouri** :
   - **Impulsion de pluie** : `R_t = rain_rate × U(0.88, 1.16)` (générateur pseudo-aléatoire seedé par épisode pour une reproductibilité exacte).
   - **Accumulation pondérée par l'altitude** :
     $$\Delta_{\text{rain}}(x, y) = R_t \cdot (1.20 - 0.55 \cdot e_{x,y}) \cdot m_{\text{dike,rain}}$$
     avec $m_{\text{dike,rain}} = 0.55$ si une digue est active, sinon $1.0$.
   - **Courbe Gaussienne de Marée du Wouri** :
     $$T(t) = \text{tide\_strength} \cdot \left(0.35 + 0.65 \cdot \exp\left(-\frac{(t - t_{\text{peak}})^2}{2 \cdot 4.5^2}\right)\right)$$
     Pour les cases proches de la berge (`dist_shore = max(0, shoreline_row - y) <= 3`) :
     $$\Delta_{\text{tide}}(x, y) = T(t) \cdot 0.85^{\text{dist\_shore} - 1} \cdot \max(0.25, 1.0 - e_{x,y}) \cdot m_{\text{dike,inflow}}$$
     avec $m_{\text{dike,inflow}} = 0.20$ sous digue, sinon $1.0$.
2. **Mécanique Signature des Drains de Douala** :
   - **Drain bouché** : Ajoute `+0.10` d'eau sur sa case et `+0.042` à chacun de ses 4 voisins orthogonaux (réduit de `×0.20` sur les voisins protégés par digue).
   - **Drain curé** : Retire `-0.22` d'eau sur sa case et `-0.09` sur chacun de ses 4 voisins à chaque tour (en plus d'une baisse immédiate de `-0.24` / `-0.132` au moment du curage).
3. **Ruissellement Gravitaire par Charge Hydraulique** :
   - La charge de surface vaut $H(x,y) = e_{x,y} + w_{x,y}$.
   - Pour tout voisin tel que $\Delta H = H(x,y) - H(x',y') > 0.04$ :
     $$\text{transfer} = \min(0.25 \cdot w_{x,y},\; 0.25 \cdot 0.24 \cdot \Delta H) \cdot m_{\text{dike,inflow}}$$
     La case receveuse gagne `transfer` ; la source (hors estuaire) perd `0.65 × transfer`.
4. **Bornage & Contrôle des Pertes Humaines** :
   - Les cases urbaines sont bornées à `[0.0, 1.2]`, les canaux à `[0.36, 1.15]`, les hauteurs restent à `0.0`, l'estuaire à `1.0`.
   - Les digues actives décrémentent `dike_turns` (durée : `4` tours).
   - Toute case hors abri avec `residents > 0` et `water >= 0.85` convertit `residents` en `casualties`.

---

## 3. Interface IA Partagée & Primitives de Navigation sur Eau

Tous les modèles IA héritent de `BaseAI` (`wouri_shield/ai/base.py`) et respectent un contrat unique :

```python
class BaseAI(ABC):
    tier: int
    name_en: str
    name_fr: str

    @abstractmethod
    def plan_turn(self, state: GameState) -> AIPlan:
        """Calcule les trajets navigables des bateaux, explications et heatmap optionnelle."""
```

### Contrat Entrée / Sortie
- **Entrée (`GameState`)** : État complet observable — grille `16×11` `FloodGrid` (altitudes, hauteurs d'eau, drains, digues, bâtiments, nombre d'habitants, vulnérabilité, numéro du tour, marée), flotte `Boat` (positions, passagers, capacités, `moves_per_turn = 4`, éventuel `override_target`) et tours restants.
- **Sortie (`AIPlan`)** :
  - `boat_plans: Dict[int, BoatPlan]` — Pour chaque bateau : cible `target`, chemin strictement navigable `path`, score d'urgence `urgency_score ∈ [0, 100]`, type d'action (`rescue | shelter | override | idle`) et explications bilingues (`reason_en`, `reason_fr`).
  - `risk_heatmap_t3: Optional[List[List[float]]]` — Grille `11×16` des profondeurs d'eau prédites à `T+3` (fournie par le Tier 2).
  - `field_tip: Optional[FieldTip]` — Action d'infrastructure humaine à plus fort impact recommandée (`clear_drain | place_dike | none`) avec `%` estimé de réduction du risque (fournie par le Tier 2).

### Accès Strictement sur Eau & Primitives de Pathfinding (`wouri_shield/ai/base.py`)
1. **Embarquement en Bordure & Accostage aux Abris** :
   - **Intuition** : De vrais bateaux de secours flottent dans les rues inondées et les canaux — ils ne peuvent ni rouler sur du bitume sec ni grimper sur une colline. Le bateau accoste donc au bord d'un abri surélevé pour débarquer ses passagers, ou le long d'une maison inondée pour faire monter les habitants.
   - Comme les bateaux exigent `water >= 0.18` alors que les abris sont toujours secs (`water = 0.0`), un bateau peut embarquer des habitants sur **sa case actuelle OU toute case orthogonalement adjacente**, et débarquer depuis toute case navigable **adjacente à un Abri** (`grid.shelter_dock_tiles()`).
   - `best_water_path_to_tile(grid, start, target)` évalue chaque point d'accès valide dans `grid.rescue_access_tiles(tx, ty)` (la case cible si navigable + ses 4 voisins navigables) et renvoie le trajet navigable de coût minimal.
2. **BFS sur Eau Non Pondéré (`bfs_shortest_path`)** — Utilisé par Aléatoire & Tier 0 :
   - **Intuition** : Le parcours en largeur (BFS) se propage vague par vague sur l'eau en comptant chaque case comme égale (`1` saut). Il trouve le chemin le plus court en *nombre de cases*, mais ignore totalement les courants profonds — comme un GPS naïf qui ignore les embouteillages et vous envoie droit dedans.
   - File FIFO standard sur `grid.navigable_neighbors4(x, y)`. Minimise le nombre de cases traversées en ignorant le surcoût de `2 MP` en eau profonde.
3. **A\* Pondéré par le Risque (`astar_risk_path`)** — Utilisé par Tier 1 & Tier 2 :
   - **Intuition** : Voyez l'A\* pondéré comme un **GPS avec trafic en temps réel et alertes inondation**. Il utilise la distance de Manhattan comme boussole vers la destination, privilégie les canaux rapides (`1 MP`) plutôt que les courants forts (`2 MP`), et ajoute un léger facteur départageant (`+0.04 × risque`) afin qu'entre deux chemins aussi rapides, le bateau préfère naturellement le chenal le plus sûr sans faire de détours coûteux.
   - File de priorité minimisant $f(n) = g(n) + h(n)$ sur cases navigables uniquement, avec $h(n) = |x_n - x_g| + |y_n - y_g|$ (heuristique strictement admissible puisque chaque pas réel coûte $\ge 1\text{ MP}$).
   - Coût de transition d'arête :
     $$c(u \to v) = \text{movement\_cost}(v) + \begin{cases} 0.04 \cdot \text{risk\_map}[v] & \text{si carte de risque Tier 2 fournie et } v \neq \text{but} \\ 0 & \text{sinon} \end{cases}$$
   - **Détail d'ingénierie** : Une fois le chemin reconstruit, `astar_risk_path` retourne le **coût physique exact en MP** $\sum_{v \in \text{path}[1:]} \text{movement\_cost}(v)$ afin que les calculs de temps de trajet ne soient jamais faussés par le facteur de départage.

---

## 4. Spécification Technique Modèle par Modèle

### 4.1 Baseline Aléatoire (`RandomBaselineAI`, Tier -1)

> **Intuition** : Imaginez un répartiteur les yeux bandés qui lance des fléchettes sur la carte de Douala — envoyant une fois sur deux un bateau vers une maison ou un abri au hasard, et le laissant dériver aléatoirement le reste du temps. Cela fournit un **plancher scientifique** honnête : l'écart entre ce plancher et nos IA prouve qu'elles exploitent réellement la structure du problème au lieu d'avoir de la chance.

- **Rôle** : Référence plancher dans le banc d'évaluation (non jouable en campagne).
- **Comportement** :
  - Avec une probabilité de `0.55`, choisit uniformément au hasard un quai d'abri (si plein) ou une case occupée et calcule un chemin BFS sur eau.
  - Sinon (ou si aucun chemin n'existe), effectue une marche aléatoire jusqu'à `moves_per_turn` pas sur des voisins navigables aléatoires.
- **Utilité** : Prouve que le sauvetage sous contrainte d'eau stricte est non trivial (`42.2 %` de survie moyenne, `8.3 %` de victoires).

---

### 4.2 Tier 0 — Baseline Glouton (`GreedyBaselineAI`)

> **Intuition** : Imaginez un répartiteur débutant impatient qui ne regarde que sa règle graduée : *« Ne réfléchis pas, fonce sauver les gens les plus proches tout de suite ! »* Cette règle simple fonctionne sous une pluie faible, mais en pleine crise elle commet trois erreurs graves : elle évacue des maisons sans danger immédiat pendant qu'un dispensaire plus loin se noie à `85 %`, elle fonce tout droit dans les courants lents à `2 MP`, et avec 2 bateaux, les deux se précipitent sur la même maison.

- **Rôle** : IA de départ équipée gratuitement ; met volontairement en évidence les limites des heuristiques myopes.
- **Politique de décision** (évaluée indépendamment pour chaque bateau) :
  1. Si le coordinateur a donné un ordre manuel `override_target`, y aller directement par BFS.
  2. Lister toutes les cases occupées actuellement accessibles par eau via `best_water_path_to_tile(..., use_astar=False)`.
  3. Si `boat.is_full` ou (`boat.passengers > 0` et aucune case habitée accessible par eau), rentrer vers le quai d'abri le plus proche par BFS.
  4. Sinon, choisir gloutonnement la case accessible minimisant :
     $$\arg\min_{\text{case}} \big(\text{Manhattan}(\text{bateau}, \text{case}),\; -\text{habitants}\big)$$
- **Faiblesses volontaires (motivation pour améliorer l'IA)** :
  - **Aveugle au risque** : Ignore le seuil mortel de `85 %` et la vitesse de montée de l'eau.
  - **Aveugle aux courants** : Le BFS non pondéré gaspille la moitié de la vitesse dans les zones `>= 62 %` (`2 MP`).
  - **Non coordonné** : Plusieurs bateaux sélectionnent la même cible la plus proche en doublon.

---

### 4.3 Tier 1 — Planificateur A\* Pondéré par le Risque (`RiskAStarPlannerAI`)

> **Intuition** : Voyez le Tier 1 comme un **officier de terrain expérimenté équipé d'un chronomètre et d'une jauge d'eau**. Au lieu de viser le toit le plus proche, il pose trois questions concrètes pour chaque groupe : *(1) Dans combien de tours l'eau atteint-elle le seuil mortel de `85 %` ici ? (2) En combien de tours mon bateau peut-il arriver en contournant les courants lents `2 MP` grâce à A\* ? (3) Peut-on arriver avant la noyade, et s'agit-il d'un dispensaire prioritaire ?* Et il ne rentre à l'abri que lorsqu'il est plein, qu'il n'y a plus personne, ou juste avant la fin de l'orage.

- **Rôle** : Première IA débloquable (`600 CR`). Introduit le **routage sensible aux coûts de mouvement**, la **gestion intelligente du retour à l'abri** et le **triage analytique par urgence de submersion**.
- **Estimateur Analytique de Montée (`estimate_fill_rate`)** :
  - **Intuition** : Estime à quelle vitesse l'eau monte *à l'instant présent* sur une case en additionnant le « robinet » local (pluie + marée proche + drains bouchés) moins l'évacuation locale (drains curés + digues), puis divise la marge de sécurité restante (`0.85 - eau`) par ce débit pour obtenir un compte à rebours approximatif en tours.
  Calcule une estimation analytique $\hat{r}(x,y)$ sur 1 pas à partir de l'altitude locale, `rain_rate`, de la marée du tour suivant (`dist_shore <= 3`), de l'état des drains locaux/voisins et des digues actives (bornée à $\ge 0.015$). En déduit les **Tours Estimés avant Submersion Mortelle (TTF)** :
  $$\text{TTF}(x,y) = \min\!\left(20.0,\; \frac{\max(0,\; 0.85 - w_{x,y})}{\hat{r}(x,y)}\right)$$
- **Logique de Retour à l'Abri** :
  Rentre vers le quai d'abri le moins coûteux en MP (via A\*) uniquement si :
  - `boat.is_full`, **OU**
  - `boat.passengers > 0` et aucun habitant ne reste sur la carte, **OU**
  - `boat.passengers > 0` et `sh_turns >= turns_left - 0.5` (garantit le dépôt des passagers avant la fin de l'orage sans aller-retour prématuré).
- **Fonction d'Utilité des Cibles de Sauvetage** :
  Pour chaque case occupée accessible par eau, soit $\tau = \text{cost}_{\text{A*}} / \text{moves\_per\_turn}$ le temps de trajet en tours et $\tau_{\text{flood}} = \max(0,\; \tau - 0.85)$ le nombre de montées d'eau survenant avant l'arrivée (car les bateaux bougent *avant* `step_flood()`) :
  - Si $\text{TTF} < \tau_{\text{flood}}$ (noyade probable avant arrivée) :
    $$U_{\text{T1}} = -30.0 + \text{pickable} - 2.0 \cdot \tau$$
  - Sinon (sauvable) :
    $$U_{\text{T1}} = \frac{\text{pickable} \cdot m_{\text{vuln}} \cdot m_{\text{imminent}} \cdot \left(1.2 + \frac{3.0}{\max(0.8,\; \text{TTF})}\right)}{0.60 + 0.65 \cdot \tau}$$
    avec $\text{pickable} = \min(\text{residents}, \text{boat.free\_seats})$, $m_{\text{vuln}} = 1.35$ pour un dispensaire (`1.0` sinon), et $m_{\text{imminent}} = 2.2$ si $\text{TTF} \le 3.5$, $1.4$ si $\text{TTF} \le 6.0$, sinon $1.0$.
- **Limites restantes** :
  - `estimate_fill_rate` reste purement local et **ignore les cascades non linéaires de ruissellement** venant des cases en amont ainsi que les pics de marée sur plusieurs tours.
  - Planifie encore chaque bateau séparément (pas de déconfliction multi-bateaux).

---

### 4.4 Tier 2 — ML Prédictif + Coordinateur Multi-Agents (`PredictiveMLCoordinatorAI`)

> **Intuition** : Imaginez un **centre de commandement de crise moderne** qui réunit un météorologue et un contrôleur aérien de flotte. D'abord, au lieu d'estimer la crue à vue d'œil, un modèle de Machine Learning entraîné regarde **3 tours dans le futur** sur toute la ville — anticipant les cascades de ruissellement et la marée avant qu'elles ne frappent. Ensuite, au lieu de laisser chaque bateau choisir égoïstement dans son coin et créer des doublons, le coordinateur regarde toute la flotte en même temps et répartit les missions comme un puzzle pour couvrir chaque zone critique (tout en permettant à deux bateaux de s'entraider sur un dispensaire trop rempli pour un seul).

- **Rôle** : IA la plus avancée (`1 200 CR`). Combine **Machine Learning supervisé (prévision `T+3`)**, **optimisation combinatoire multi-agents (Algorithme Hongrois)** et **conseil terrain contrefactuel**.
- **Déroulement pas à pas dans `plan_turn(state)`** :
  1. **Prévision ML `T+3`** : Extrait la matrice de variables `176 × 13` de la grille actuelle et exécute `FloodRiskPredictor.predict_t3_water(grid)` pour produire la carte complète `11 × 16` `risk_heatmap_t3` (hauteur d'eau à `t + 3`, bornée à `[0.0, 1.2]` pour conserver la vitesse de crue au-delà de `100 %`).
  2. **Conseil Terrain Contrefactuel** : Lorsque activé (toujours actif en jeu interactif), exécute `_compute_field_tip` (Section 6) pour recommander le drain ou la digue au plus fort impact.
  3. **Filtrage des Rôles Fixes** : Les bateaux sous `override_target` manuel ou en retour obligatoire vers l'abri (`is_full`, carte vide ou `sh_turns >= turns_left - 0.5`) sont routés en premier via A\* pondéré avec `risk_map`. Les autres forment `free_boats`.
  4. **Créneaux Conjoints pour Sites Très Peuplés** :
     - Chaque case occupée crée un créneau candidat.
     - **Évacuation conjointe multi-bateaux** : Si une case très peuplée (ex. dispensaire de 4 personnes quand les places libres sont `< 4`) vérifie `tile.residents > max(b.free_seats for b in free_boats)` avec `len(free_boats) > 1`, un **second créneau** est ajouté pour que deux bateaux puissent l'évacuer conjointement en une seule vague coordonnée.
     - Si le nombre de créneaux est inférieur au nombre de bateaux libres, des créneaux de veille `idle` complètent la matrice.
  5. **Matrice d'Utilité Pilotée par le ML (`n_boats × n_cols`)** :
     Pour chaque bateau $i$ et créneau $j$, calcule la route A\* navigable avec `risk_map` ($\tau = \text{cost} / \text{moves\_per\_turn}$) et dérive la vitesse de montée et le compte à rebours ML :
     $$\hat{r}_{\text{ML}} = \max\!\left(0.02,\; \frac{\hat{w}_{t+3} - w_t}{3}\right), \qquad \text{TTF}_{\text{ML}} = \max\!\left(0.1,\; \frac{0.85 - w_t}{\hat{r}_{\text{ML}}}\right)$$
     Avec $\tau_{\text{flood}} = \max(0,\; \tau - 0.85)$ :
     - Si inaccessible par eau : $U_{i,j} = -10\,000$.
     - Si $\text{TTF}_{\text{ML}} < \tau_{\text{flood}} - 0.35$ :
       $$U_{i,j} = -25.0 + \text{pickable} - 2.0 \cdot \tau$$
     - Sinon :
       $$U_{i,j} = \frac{\text{pickable} \cdot m_{\text{vuln}} \cdot m_{\text{imminent,ML}} \cdot \left(1.2 + \frac{3.2}{\max(0.75,\; \text{TTF}_{\text{ML}})}\right)}{0.55 + 0.65 \cdot \tau}$$
       avec $m_{\text{vuln}} = 1.40$ pour un dispensaire, et $m_{\text{imminent,ML}} = 2.4$ si $\hat{w}_{t+3} \ge 0.85$, $1.55$ si $\hat{w}_{t+3} \ge 0.663$ (`0.78 × 0.85`), sinon $1.0$.
  6. **Affectation Optimale Globale par l'Algorithme Hongrois** :
     - **Intuition** : Supposons que le Bateau #1 soit très bien placé pour le Dispensaire A (`score 90`) et correct pour la Maison B (`score 60`), tandis que le Bateau #2 est très bien placé pour le Dispensaire A (`score 85`) mais très loin de la Maison B (`score 10`). Si chaque bateau décide seul, les deux foncent sur le Dispensaire A et la Maison B est abandonnée. L'**Algorithme Hongrois** examine tout le tableau en bloc et trouve la répartition optimale en équipe : Bateau #2 → Dispensaire A (`85`) et Bateau #1 → Maison B (`60`, total `145`), sauvant les *deux* groupes sans doublon.
     Résout le couplage biparti de poids maximal en temps polynomial $O(N^3)$ via `scipy.optimize.linear_sum_assignment(-util)` :
     $$\pi^* = \arg\max_{\pi} \sum_{i=1}^{|B_{\text{free}}|} U_{i,\pi(i)}$$
     Garantit **zéro doublon inutile** sur les cibles distinctes tout en maximisant globalement les vies sauvées par tour.

---

## 5. Données d'Entraînement, Ingénierie des Variables & Analyse du Modèle ML

### 5.1 Jeux de Données d'Entrée (Cartes de Douala & Paramètres Physiques)
Tous les scénarios de jeu et trajectoires d'entraînement proviennent de fichiers JSON propres séparés du code :
- **`wouri_shield/config/settings.json`** : Seuils physiques globaux, caractéristiques des bateaux, économie et tarifs d'amélioration.
- **Trois Cartes `16×11` de Quartiers de Douala (`wouri_shield/config/levels/*.json`)** :

| Niveau | Quartier | Profil de Menace | Tours Max | Objectif Survie | `rain_rate` base | `tide_strength` (Tour pic) | Drains Bouchés / Curés | Habitants (Dispensaires) |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **1** | **Makepe / Bepanda** | Pluie Saisonnière Intense | `15` | `>= 65 %` | `0.052` | `0.032` (`t=11`) | `2` / `1` | `18` (`1` disp., `4` vuln.) |
| **2** | **Ndogpassi / Mabanda** | Orage Violent + Drains Bouchés | `18` | `>= 70 %` | `0.062` | `0.052` (`t=13`) | `4` / `1` | `24` (`2` disp., `8` vuln.) |
| **3** | **Bonabéri / Estuaire du Wouri** | Grande Marée + Orage Extrême | `20` | `>= 75 %` | `0.068` | `0.115` (`t=12`) | `4` / `2` | `30` (`3` disp., `12` vuln.) |

### 5.2 Génération de Trajectoires Synthétiques & Distribution des Données

> **Intuition** : Pour apprendre à l'IA comment Douala s'inonde *3 tours à l'avance* — et comment les actions humaines modifient ce futur — nous faisons jouer au simulateur des dizaines de « répétitions » d'orages complets sur les trois quartiers tout en curant des drains et en posant des digues aléatoirement en cours de route. À chaque tour, on photographie l'état actuel (`X`), on avance de 3 tours pour observer ce qui s'est réellement passé (`y`), et l'on accumule des milliers de fiches d'entraînement `(aujourd'hui -> 3 tours plus tard)`.

En l'absence de télémétrie publique rue par rue à la minute pour Makepe, Ndogpassi et Bonabéri pendant un jam, `FloodRiskPredictor.train_and_cache()` génère un **jeu de données hydrologique synthétique ancré dans le domaine** directement depuis `FloodGrid` :

- **Protocole d'échantillonnage** :
  - Parcourt les **3 quartiers de Douala** × **6 seeds météo indépendantes** (`seeds 100..105`, strictement disjointes des seeds du benchmark `1000, 1017, ..., 1187` pour éviter toute mémorisation).
  - Pour chaque tour $t \in [0,\; \text{max\_turns} - 3)$ :
    - Aux tours $t \in \{2, 5, 8\}$, applique des **interventions aléatoires similaires à celles d'un joueur** (`45 %` de chance de curer un drain bouché au hasard, `45 %` de chance de poser une digue sur une case valide) afin que le modèle apprenne la *dynamique interventionnelle* et pas seulement la crue passive.
    - Extrait la matrice spatiale-hydrologique `176 × 13` au tour $t$.
    - Clone la grille et avance de **`HORIZON_TURNS = 3`** tours via `future.step_flood()` pour enregistrer la vraie hauteur d'eau cible $y = w_{x,y}(t + 3)$ sur les 176 cases.
- **Dimensions Exactes du Jeu de Données** :
  - Horizons par seed : `(15 - 3) + (18 - 3) + (20 - 3) = 12 + 15 + 17 = 44` instantanés.
  - Instantanés totaux : `44 × 6 seeds = 264` états de grille.
  - **Total d'échantillons supervisés** : `264 × 176 cases = 46 464` exemples case-tour.
  - **Découpage Entraînement / Validation** (`85 % / 15 %`, permutation déterministe avec `np.random.default_rng(42)`) :
    - **Jeu d'entraînement** : **`39 494`** échantillons
    - **Jeu de validation hors-échantillon** : **`6 970`** échantillons
  - **Distribution de la cible** : $y \in [0.000,\; 1.200]$, moyenne $= 0.687$.
  - **Présence des interventions dans le dataset** : `713` cases-tours avec drain bouché (`1.53 %`), `565` avec drain curé (`1.22 %`), `108` avec digue active (`0.23 %`).

### 5.3 Les 13 Variables Spatiales-Hydrologiques & Importances Empiriques

> **Intuition** : Connaître la hauteur d'eau actuelle d'une rue ne suffit pas pour savoir si elle sera noyée dans 3 tours. Il faut aussi savoir si elle se trouve dans une cuvette basse (`elevation`), près de la berge montante du Wouri (`dist_shore`, `tide_now`, `tide_t2`), si l'eau s'accumule juste à côté prête à déborder (`nb_mean_water`, `nb_max_water`), et si des drains locaux ou voisins sont bouchés, curés ou bloqués par une digue (`is_clogged`, `is_clear`, `near_clogged`, `near_clear`, `has_dike`). Ces 13 nombres donnent au modèle ML une vision spatiale complète autour de chaque case.

Chaque case `(x, y)` au tour `t` est encodée en un vecteur `float32` de **13 variables métier** (`extract_grid_features` dans `wouri_shield/ai/ml_coordinator.py`), listées ci-dessous avec leurs **importances Gini réellement mesurées** sur le Random Forest entraîné :

| # | Variable | Formule / Définition | Plage | Importance Mesurée | Rôle Hydrologique |
| :-: | :--- | :--- | :---: | :---: | :--- |
| 1 | `water` | Hauteur d'eau actuelle $w_{x,y}(t)$ | `[0.0, 1.2]` | **`0.9722`** | État autorégressif principal ($w_{t+3} = w_t + \Delta_{3}$) |
| 2 | `elevation` | Altitude topographique $e_{x,y}$ | `[0.0, 1.0]` | **`0.0078`** | Régit la rétention de pluie et les cuvettes d'écoulement |
| 3 | `dist_shore` | $\max(0,\; \text{shoreline\_row} - y)$ | `[0, 9]` | **`0.0059`** | Distance à la zone de marée du Wouri (`<= 3` cases) |
| 4 | `is_clear` | `1.0` si `tile.drain == "clear"` sinon `0.0` | `{0, 1}` | **`0.0031`** | Évacuation pluviale locale active (`-0.22/tour`) |
| 5 | `near_clear` | Nombre de 4-voisins avec `drain == "clear"` | `[0, 4]` | **`0.0031`** | Aspiration des eaux par un drain curé adjacent (`-0.09/tour`) |
| 6 | `near_clogged` | Nombre de 4-voisins avec `drain == "clogged"` | `[0, 4]` | **`0.0016`** | Débordement éclair depuis un drain bouché voisin |
| 7 | `is_clogged` | `1.0` si `tile.drain == "clogged"` sinon `0.0` | `{0, 1}` | **`0.0015`** | Épicentre direct de surpression de drain bouché (`+0.10/tour`) |
| 8 | `nb_mean_water` | Hauteur d'eau moyenne des 4 voisins orthogonaux | `[0.0, 1.2]` | **`0.0013`** | Pression hydraulique moyenne environnante |
| 9 | `nb_max_water` | Hauteur d'eau maximale parmi les 4 voisins | `[0.0, 1.2]` | **`0.0011`** | Détecte un canal ou front de crue adjacent |
| 10 | `rain_rate` | Intensité pluviométrique de base du quartier | `[0.052, 0.068]` | **`0.0010`** | Distingue pluie saisonnière et orage extrême |
| 11 | `tide_t2` | $\text{tide\_strength} \cdot \text{tide\_factor}(t + 3)$ | `[0.01, 0.12]` | **`0.0007`** | Pic de marée du Wouri anticipé à l'horizon `T+3` |
| 12 | `tide_now` | $\text{tide\_strength} \cdot \text{tide\_factor}(t + 1)$ | `[0.01, 0.12]` | **`0.0006`** | Poussée immédiate de la marée au prochain tour |
| 13 | `has_dike` | `1.0` si `tile.dike_turns > 0` sinon `0.0` | `{0, 1}` | **`< 0.0001`** | Présence de digue (voir analyse de rareté, Section 9) |

### 5.4 Hyperparamètres, Erreur de Validation & Latence d'Exécution

> **Intuition** : Une **Forêt Aléatoire (Random Forest)** fonctionne comme un comité de **28 spécialistes hydrologues indépendants** (arbres de décision). Chaque arbre apprend ses propres seuils simples `si/alors` sur un sous-échantillon différent d'orages passés (ex. : *« si eau > 45 % ET près d'un drain bouché ET proche de la berge → prévoir 89 % dans 3 tours »*). Au moment de prédire, les 28 arbres votent pour chaque case et l'on fait la moyenne de leurs avis — ce qui annule le bruit individuel et capture les interactions non linéaires entre pluie, drains, relief et marée en moins de 7 millisecondes.

- **Algorithme** : `sklearn.ensemble.RandomForestRegressor`
- **Hyperparamètres** :
  - `n_estimators = 28` — Taille d'ensemble équilibrée limitant la variance tout en restant ultra-rapide sur CPU.
  - `max_depth = 11` — Capture les interactions non linéaires (`elevation × tide × drain × voisinage`) sans sur-apprendre les variations aléatoires de pluie.
  - `min_samples_leaf = 3` — Lisse les prédictions de feuilles face au bruit météo de `±15 %`.
  - `random_state = 42` — Entraînement 100 % déterministe et reproductible.
  - `n_jobs = 1` — Exécution mono-thread évitant le surcoût de lancement de pool `joblib` sur de petites matrices de 176 lignes (**6× plus rapide** que `n_jobs=-1` en jeu et en benchmark).
- **Performances Mesurées en Validation (sur `6 970` échantillons hors-échantillon)** :
  - **Coefficient de détermination ($R^2$)** : **`0.9978`**
  - **Erreur Absolue Moyenne (MAE)** : **`0.0086`** (`< 0.9` point de pourcentage sur l'échelle `0–120 %`)
  - **Racine de l'Erreur Quadratique Moyenne (RMSE)** : **`0.0190`** (`1.9` point de pourcentage)
  - **Erreur Absolue Maximale** : `0.3545` (rares sauts limites lors d'une transition simultanée drain + impulsion pluie)
- **Empreinte Temps Réel & Stockage** :
  - **Temps d'entraînement au 1er lancement** : `~2 secondes` sur CPU ; mis en cache automatiquement dans `wouri_shield/ai/flood_predictor.joblib` (`~4.65 Mo`, ignoré par Git).
  - **Latence d'inférence live** : **`~6.91 ms`** pour une grille complète `16×11` (`176` cases), garantissant un rendu fluide à 60 FPS et plusieurs simulations contrefactuelles par tour sans latence perceptible.

---

## 6. Conseil Terrain Contrefactuel & IA Explicable (XAI)

Le Tier 2 ne se contente pas de déplacer les bateaux — il agit comme un **copilote transparent d'aide à la décision** pour le joueur humain :

1. **Conseil Terrain Contrefactuel par ML (`_compute_field_tip`)** :
   - **Intuition** : Avant que le joueur ne dépense un Point d'Action, le Tier 2 fait une **répétition mentale « et si ? »**. Il imagine curer chaque drain bouché un par un — puis poser des sacs de sable sur les 3 cases habitées les plus menacées — et demande au Random Forest entraîné : *« Dans 3 tours, quelle quantité de danger humain disparaît selon chaque scénario ? »* Il recommande ensuite l'action unique qui fait le plus chuter le risque prédit.
   - Définit un risque pondéré par la population occupée sur la carte ML `T+3` :
     $$R_{\text{pop}}(\hat{W}) = \sum_{t \in \text{occupées}} \hat{W}[t] \cdot \text{habitants}(t) \cdot \begin{cases} 1.8 & \text{si } t \text{ est un dispensaire vulnérable} \\ 1.0 & \text{sinon} \end{cases}$$
   - Simule sur grilles clonées :
     - **Chaque drain bouché** de la carte (`sim.clear_drain(x, y)`), et
     - **Les 3 cases occupées les plus menacées** éligibles à une digue (`sim.place_dike(x, y)`).
   - Exécute `predictor.predict_t3_water(sim)` sur chaque candidat et mesure la baisse $\Delta R = R_{\text{pop}}(\hat{W}_{\text{base}}) - R_{\text{pop}}(\hat{W}_{\text{sim}})$.
   - Recommande l'action maximisant $\Delta R$ avec coordonnées exactes et `%` estimé de réduction du risque dans le HUD.
2. **Panneau d'Explicabilité par Bateau** :
   - Chaque tier génère une justification bilingue (`FR / EN`) claire par bateau (`urgency_score`, coordonnées cibles, nombre d'habitants, statut dispensaire, risque ML `T+3` en `%` ou tours avant submersion, temps de trajet, déconfliction multi-bateaux).
3. **Inspection Visuelle Interactive (`0 AP`)** :
   - Calques activables en 1 touche : **`[M]` Carte de risque ML `T+3`**, **`[L]` Trajets IA**, **`[W]` Hauteur d'eau `%`**, **`[E]` Altitude**, plus infobulle de survol détaillant niveau d'eau, prédiction `T+3` et action recommandée.

---

## 7. Interaction Humain-dans-la-Boucle & Sémantique de Timing du Tour

Un détail subtil mais décisif pour la qualité de nos IA est l'**ordre exact d'exécution d'un tour** dans `GameState.execute_turn()` :

1. **Phase 1 — Planification & Inspection** : L'IA active produit un `AIPlan` sur la grille courante.
2. **Phase 2 — Actions Humaines de Terrain (`3–5 AP`)** : Le joueur peut curer des drains (`1 AP`), poser des digues (`1 AP`), ou **Rediriger (Override)** un bateau (`1 AP`). Chaque action rappelle immédiatement `state.refresh_ai_plan()`, forçant l'IA à se réadapter instantanément.
3. **Phase 3 — Mouvement des Bateaux *AVANT* la Montée des Eaux** : Les bateaux parcourent jusqu'à `4 MP`, embarquent les habitants et débarquent aux abris **avant** que `grid.step_flood()` ne fasse monter pluie/marée et ne déclenche les noyades à `>= 85 %`.
   - **Impact mathématique** : Un bateau à `1.0` tour de trajet arrive *avant* la crue de fin de tour (`0` crue subie avant embarquement, et non `1`). Modéliser cela par `flood_steps_before_arrival = max(0.0, travel_turns - 0.85)` empêche les Tiers 1 et 2 d'abandonner prématurément des dispensaires critiques pourtant encore sauvables.
4. **Comptabilisation de Fin d'Orage** : Les passagers déjà à bord d'un bateau lorsque `turn == max_turns` sont comptés comme sauvés ; les habitants restés bloqués sur la carte ne rapportent pas de crédits d'évacuation.

---

## 8. Évaluation Quantitative & Analyse Comportementale

### Protocole Expérimental (`wouri_shield/eval/benchmark.py`)

> **Intuition** : Pour prouver rigoureusement que chaque niveau d'IA surpasse le précédent — sans choisir une seule partie chanceuse — nous organisons un **tournoi automatisé à l'aveugle** sur 12 nouvelles séquences météo jamais vues pendant l'entraînement du ML, sur les 3 cartes de Douala, avec les mêmes bateaux et zéro aide humaine. Chaque modèle affronte exactement les mêmes orages afin que l'écart de survie reflète purement la qualité de l'IA.

- **Commande** : `python -m wouri_shield.eval.benchmark`
- **Protocole** : **12 seeds météo** (`1000, 1017, ..., 1187`, disjointes des seeds d'entraînement `100..105`) × **3 quartiers de Douala** = **36 épisodes autonomes par modèle** (`144` épisodes au total).
- **Conditions contrôlées** : Flotte de `2` bateaux (`capacité = 4`, `4 MP/tour`), navigation eau stricte (`>= 18 %`), seuil mortel `>= 85 %`, **zéro action humaine** (`use_ai_field_tip=False`).

### Résultats (`wouri_shield/eval/benchmark_results.json`)

| Modèle | Survie Moy. % | Niv. 1 : Makepe | Niv. 2 : Ndogpassi | Niv. 3 : Bonabéri | Taux Victoire % | Crédits Moy. |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Baseline Aléatoire** | `42.2 %` | `57.0 %` | `37.8 %` | `31.9 %` | `8.3 %` | `1 300` |
| **Tier 0 : Baseline Glouton** | `64.2 %` | `88.9 %` | `56.9 %` | `46.7 %` | `33.3 %` | `1 956` |
| **Tier 1 : A\* Pondéré Risque** | `71.3 %` | **`94.5 %`** | `70.1 %` | `49.4 %` | `63.9 %` | `2 408` |
| **Tier 2 : ML Prédictif + Multi-Agents** | **`71.6 %`** | `88.9 %` | **`75.0 %`** | **`50.9 %`** | **`66.7 %`** | **`2 508`** |

### Interprétation Diagnostique par Quartier
1. **Progression Monotone Globale** : La survie moyenne progresse à chaque niveau (`42.2 % < 64.2 % < 71.3 % < 71.6 %`), le taux de victoire **double** entre Tier 0 et Tier 2 (`33.3 %` → **`66.7 %`**) et les Crédits de Résilience augmentent de **`+552 CR` (`+28.2 %`)**.
2. **Niveau 1 (*Makepe / Bepanda* — Pluie modérée, 2 drains)** : Pourquoi le Tier 1 (`94.5 %`) dépasse-t-il légèrement le Tier 2 (`88.9 %`) sur la carte la plus simple ? Parce que Makepe a une pluie modérée (`0.052`) et seulement 18 habitants : presque tous sont sauvables. Le choix indépendant du Tier 1 permet parfois aux deux bateaux de converger vite sur le dispensaire central `(7, 7)`, alors que la déconfliction stricte du Tier 2 envoie un bateau plus tôt vers la périphérie. Cela illustre un compromis multi-agents classique : la coordination brille surtout sous **forte complexité et rareté des ressources**.
3. **Niveau 2 (*Ndogpassi / Mabanda* — 4 drains bouchés, 2 dispensaires)** : Ici, le Tier 2 réalise un bond spectaculaire de **`+18.1` points sur le Glouton** (`75.0 %` vs `56.9 %`) et **`+4.9` points sur le Tier 1** (`75.0 %` vs `70.1 %`). Le Random Forest anticipe 3 tours à l'avance les ruissellements cumulés des 4 drains bouchés tandis que l'algorithme Hongrois sépare les bateaux sur des foyers distincts sans doublon.
4. **Niveau 3 (*Bonabéri / Estuaire du Wouri* — Grande marée + 3 dispensaires)** : Le Tier 2 reste meilleur (`50.9 %`), mais **aucune IA seule n'atteint l'objectif de `75 %`**. Physiquement, la grande marée (`0.115`) combinée aux `4` drains bouchés submerge le front d'eau plus vite que 2 bateaux ne peuvent ramer. Cela prouve quantitativement le message civique du jeu : **l'optimisation IA des secours ne suffit pas face aux crues extrêmes — l'action humaine sur les infrastructures (curage des drains et digues guidés par l'IA) est indispensable.**

---

## 9. Ingénierie Temps Réel, Limites Honnêtes & Feuille de Route

### Optimisations Techniques Clés
- **Accélération d'inférence (`×6`)** : Passer `RandomForestRegressor` de `n_jobs=-1` à `n_jobs=1` avec `n_estimators=28` a supprimé le surcoût multiprocessing sur les petits lots live de `176` lignes, abaissant l'inférence à `~6.9 ms`.
- **Mode Benchmark Sans Interface** : `PredictiveMLCoordinatorAI(compute_field_tip=False)` évite les simulations contrefactuelles de drains/digues lorsque les actions humaines sont désactivées en benchmark, accélérant fortement les 36 épisodes sans altérer la trajectoire des bateaux.
- **Vitesse de Crue Non Tronquée** : Autoriser `predict_t3_water` jusqu'à `1.20` (au lieu de tronquer à `1.0`) permet de distinguer une crue modérée (`0.85 → 0.98`) d'une crue catastrophique (`0.85 → 1.20`).

### Limites Honnêtes & Auto-Critique Technique
1. **Dominance Autorégressive & Rareté de `has_dike`** :
   - Comme l'a révélé notre audit empirique d'importance des variables (Section 5.3), `water` capte `97.22 %` du gain de séparation car prédire la valeur absolue $w_{t+3}$ dépend d'abord de $w_t$, tandis que `has_dike` n'apparaît que dans `108 / 46 464` (`0.23 %`) lignes et obtient donc une importance `< 0.0001`.
   - **Conséquence pratique** : Le prédicteur capture très bien le curage des drains (`is_clear` + `near_clear` = `0.0062`), l'altitude, la marée et le ruissellement voisin, mais sous-estime l'effet protecteur d'une nouvelle digue dans `_compute_field_tip` (favorisant les conseils de curage, qui sont aussi les plus puissants dans l'hydrologie de Douala).
   - **Amélioration propre suivante** : Entraîner la forêt sur la **variation résiduelle d'eau** $\Delta w = w_{t+3} - w_t$ (au lieu de $w_{t+3}$ absolu) et sur-échantillonner (`3–5×`) les trajectoires avec digues actives.
2. **Affectation Multi-Bateaux Myope sur 1 Tour** :
   - L'algorithme Hongrois optimise l'appariement *du tour courant*, et non une tournée complète de ramassage-dépôt sur tout l'horizon (VRP / MCTS / RL profond).
3. **Domaine d'Entraînement Synthétique vs Hydrologie Réelle de Douala** :
   - Les trajectoires proviennent de notre simulateur de surface 2D simplifié et non d'un solveur hydrodynamique de Saint-Venant calibré sur les relevés historiques de la Météorologie Nationale du Cameroun (DMN).
4. **Dilemme Éthique de Triage** :
   - Accorder un multiplicateur d'urgence de `1.35×` (Tier 1) / `1.40×` (Tier 2) aux dispensaires sauve en priorité les patients vulnérables et double les crédits, mais peut retarder le sauvetage de petites maisons isolées lors du pic de crue. Rendre ce biais transparent dans l'explication et offrir au joueur un **Override (`1 AP`)** maintient la responsabilité éthique côté humain.

### Feuille de Route vers la Résilience Réelle de Douala
- **Ingestion de Données Géospatiales Réelles** : Remplacer les cartes JSON synthétiques par les emprises bâtiments & drains **OpenStreetMap** (*Tongo Bassa*, *Mboppi*, *Makepe Missoke*), les modèles numériques de terrain **SRTM / Copernicus 30m DEM** et les prévisions météo **Open-Meteo / DMN**.
- **Modèles Résiduels & Spatio-Temporels** : Passer à un modèle résiduel par arbres boostés (**LightGBM / XGBoost**) ou un réseau **GNN / ConvLSTM** léger pour modéliser la propagation sur plusieurs îlots du réseau de drainage.
- **Planification Multi-Étapes** : Coupler le prédicteur `T+3` avec une recherche **MCTS** ou du **RL Multi-Agents (MAPPO / QMIX)** planifiant conjointement ramassages, dépôts et curages sur toute la tempête.
