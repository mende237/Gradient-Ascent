# Wouri Shield — Script de Présentation & Démo Live (4 min + 6 min Q&A)

> *English version: [`docs/DEMO_SCRIPT_EN.md`](DEMO_SCRIPT_EN.md)*  
> **Équipe** : **Gradient Ascent** — **Dimitri Tchaheu Tchaheu** & **Ngongbi Laison Chiabi**  
> **Format** : **4 minutes** de présentation / démo live + **6 minutes** de questions-réponses avec le jury  
> **Objectif** : Couvrir de manière fluide, vivante et équilibrée les 5 axes attendus (problème local, démo live, composant IA & benchmark, architecture/README/rôles, réutilisation/limites/risques/suite) tout en montrant que **les deux membres maîtrisent le code et l'IA**.

---

## 0. Préparation 5 Minutes Avant de Passer (Checklist Pré-Vol)

1. **Fenêtres déjà prêtes sur le PC (Alt+Tab instantané)** :
   - **Fenêtre 1** : Le jeu lancé (`python main.py`), sur le **Menu Principal**, en plein écran (`F11`) ou `1280×720` bien centré. *(Le modèle ML `flood_predictor.joblib` est déjà en cache : zéro temps d'attente, **100 % hors-ligne**).*
   - **Fenêtre 2** : L'image [docs/architecture.png](architecture.png) ouverte en plein écran.
   - **Fenêtre 3** : [README.md](../README.md) et [docs/AI_MODELS.md](AI_MODELS.md) ouverts dans l'éditeur ou le navigateur (pour montrer la doc + répondre vite aux questions techniques).
   - **Fenêtre 4 (optionnelle)** : Un terminal dans le dossier du projet prêt à exécuter `.\.venv\Scripts\python.exe -m unittest discover -s tests -v` si un juré demande à voir les 13 tests tourner en direct.
2. **Audio** : Volume du PC à ~35–40 % (assez audible pour l'ambiance pluie + SFX de curage/alerte, sans jamais couvrir vos voix ; bouton `AUDIO` en haut à droite pour couper en 1 clic si besoin).
3. **Mode Démo Live (Tout Débloqué en 1 clic ou 1 commande)** :
   - Lancez directement `python main.py --demo` (ou cliquez sur le bouton violet **`MODE DEMO (TOUT DEBLOQUER)`** sur le Menu Principal) pour débloquer instantanément **les 3 niveaux d'IA (`T0 / T1 / T2`), les 3 bateaux, la capacité maximale (`8` places), `5 PA/tour` et `2 500 CR`** !
   - Vous pouvez même lancer `python main.py --demo --level 2` pour ouvrir directement **Ndogpassi / Mabanda** prêt à comparer `T0` vs `T1` vs `T2` + la heatmap ML `T+3` (`[M]`) en direct devant le jury. Un second clic sur le bouton vert réinitialise en mode campagne normal (`Tier 0`).

---

## 1. Fil Conducteur Minute par Minute (4:00 Exactes)

| Chrono | Durée | Orateur | Écran affiché | Sujet clé |
| :---: | :---: | :--- | :--- | :--- |
| **`0:00 – 0:35`** | 35 s | **Dimitri** | Menu Principal (pluie animée + pont sur le Wouri) | Accroche, problème réel à Douala, public cible |
| **`0:35 – 2:00`** | 85 s | **Dimitri** | Sélection Quartier → Jeu Live (`16×11`) | Démo jouable : Smart Click, physique de l'eau, survol, `FR/EN`, tours live |
| **`2:00 – 2:55`** | 55 s | **Ngongbi** | AI Lab → Écran Benchmark IA | Progression IA (`T0 → T1 → T2`), intuition ML + Hongrois, chiffres comparés |
| **`2:55 – 3:25`** | 30 s | **Dimitri & Ngongbi** | `docs/architecture.png` + `README.md` | Architecture modulaire, tests/logs, qui a fait quoi |
| **`3:25 – 4:00`** | 35 s | **Ngongbi** | `README.md` / `docs/AI_MODELS.md` | Réutilisation & licences, limites honnêtes, risques éthiques, suite |

---

## 2. Script Détaillé & Chorégraphie à l'Écran

### `0:00 – 0:35` · Le Problème Local & Le Concept — **Dimitri Tchaheu Tchaheu**
*(Écran : **Menu Principal** de Wouri Shield, pluie tropicale animée en arrière-plan)*

> **Ce que tu dis (EN ou FR selon le jury)** :
> « Bonjour à tous, nous sommes l'équipe **Gradient Ascent** — Dimitri Tchaheu Tchaheu et Ngongbi Laison Chiabi — et nous présentons **Wouri Shield**.
> À **Douala**, chaque saison des pluies provoque des inondations éclair aggravées par deux réalités locales : **des canaux et drains obstrués** qui débordent dans des quartiers comme Makepe ou Ndogpassi, et la **marée montante de l'estuaire du Wouri** à Bonabéri.
> Notre jeu s'adresse aux citoyens, étudiants et futurs gestionnaires urbains : vous incarnez le **Coordinateur des secours de Douala**. Vous pilotez les infrastructures de terrain pendant qu'un **assistant IA** — que vous pouvez améliorer au fil de la partie — dirige les bateaux de sauvetage. »

---

### `0:35 – 2:00` · Démo Live du Jeu — **Dimitri Tchaheu Tchaheu**
*(Chorégraphie exacte à la souris & clavier)*

1. **`0:35` — Cliquer sur `PLAY / JOUER`** → Écran **District Select** :
   - Montrer les **3 quartiers réels de Douala** avec leurs **mini-cartes générées directement depuis les fichiers JSON** (*Makepe/Bepanda*, *Ndogpassi/Mabanda*, *Bonabéri/Wouri*).
   - Cliquer sur **Niveau 2 — Ndogpassi / Mabanda** *(ou Niveau 1 Makepe si vous voulez un rythme plus calme ; Ndogpassi est très visuel grâce aux 4 drains bouchés et 2 dispensaires)*.
2. **`0:45` — Appuyer sur `[P]` (Pause auto-crue)** pour parler tranquillement 15 secondes :
   - **Basculer `FR / EN`** en haut à droite *(1 clic — montre l'interface bilingue instantanée)*.
   - **Survoler 3 objets avec la souris** pour afficher les infobulles contextuelles :
     - un **Dispensaire** (prioritaire, `×2` crédits),
     - un **Drain bouché rouge**,
     - un **Abri en hauteur** (sec, au nord).
   - **Appuyer sur `[W]`** (calque `H2O%`) :
     > « L'eau suit une vraie physique hydrologique : un bateau **ne peut naviguer qu'à partir de 18 % d'eau** (il ne roule jamais sur terre sèche), il ralentit dans les courants profonds (`>= 62 %`, 2 points de mouvement), et **à 85 % d'eau, les habitants encore piégés meurent**. »
   - Rappuyer sur `[W]` pour garder la carte lisible.
3. **`1:10` — Jouer 2 actions terrain en *Smart Click*** (`3 AP/tour`) :
   - **Clic gauche sur un drain bouché rouge** (`1 AP`) → baisse immédiate de l'eau + tourbillon animé + le plan IA se recalcule instantanément !
   - **Clic gauche sur une maison menacée** (`1 AP`) → pose d'une digue de sacs de sable (bloque 80 % des apports).
   - *(Optionnel, 5s)* **Clic sur un bateau puis sur une case navigable** (`1 AP`) → **Override humain** (*Human-in-the-loop* : le joueur garde toujours le dernier mot sur l'IA).
4. **`1:25` — Relancer `[P]` ou appuyer sur `[SPACE]` (2 à 3 tours)** :
   - Laisser le jury voir la **jauge d'auto-inondation en temps réel (`6.5s`)**, les **bateaux qui glissent sur l'eau avec sillages**, la **ligne d'eau qui monte physiquement sur les bâtiments**, les **sauvetages aux abris (`+CR`)**, et si une maison atteint 85 %, l'effet d'alerte/onde de choc de perte humaine.
   - **Passation naturelle à Ngongbi (`1:55`)** :
     > « Mais vous voyez le problème avec l'IA de départ (Tier 0) : elle va simplement vers la maison la plus proche, en ignorant quels dispensaires vont être submergés dans 3 tours. Je passe la main à Ngongbi pour vous montrer comment nos modèles IA résolvent ce problème. »

---

### `2:00 – 2:55` · Composant IA, Intuition & Benchmark — **Ngongbi Laison Chiabi**
*(Écran : `[ESC]` → **AI Lab**, puis **AI Evaluation / Benchmark**)*

1. **`2:00` — Ouvrir l'`AI LAB` (15 s)** :
   - Montrer la progression achetable avec les **Crédits de Résilience** :
     - **Tier 0 — Greedy BFS** *(gratuit)* : *Intuition* = « le répartiteur débutant qui fonce vers le toit le plus proche, sans voir les courants `2 MP` ni les zones prêtes à se noyer. »
     - **Tier 1 — Risk-Weighted A\*** (`600 CR`) : *Intuition* = « un GPS qui évite les courants profonds + un chronomètre local qui estime dans combien de tours chaque maison atteint 85 %. »
     - **Tier 2 — Predictive ML + Multi-Agents** (`1 200 CR`) : *Intuition* = « un centre de crise combinant **un Random Forest** (28 arbres entraînés sur **46 464 échantillons** et **13 variables hydrologiques** pour prédire le niveau d'eau à **`T+3` tours** avec **`R² = 0.9978`** en `6.9 ms`), **l'algorithme Hongrois** (`scipy`) qui répartit les bateaux sans doublon, et un **conseil terrain contrefactuel** qui simule *"et si on curait ce drain ?"* pour guider le joueur. »
   - *(Si Tier 2 est débloqué en session pré-chargée : basculer 10 s sur la partie, activer `[M]` pour montrer la **heatmap ML `T+3`** + le **Conseil IA**, et cliquer sur `T0` vs `T2` pour voir les routes changer en direct !)*
2. **`2:30` — Ouvrir l'écran `EVALUATION` (25 s)** :
   - Montrer les résultats mesurés sur **12 tempêtes inédites × 3 quartiers = 36 épisodes autonomes par modèle** (2 bateaux, 0 aide humaine) :
     - **Aléatoire** : `42.2 %` survie (`8.3 %` victoires)
     - **Tier 0 Glouton** : `64.2 %` survie (`33.3 %` victoires)
     - **Tier 1 A\* Risque** : `71.3 %` survie (`63.9 %` victoires)
     - **Tier 2 ML + Multi-Agents** : **`71.6 %` survie**, **`66.7 %` victoires (×2 par rapport au Glouton)**, **`+18.1` points sur Ndogpassi** (`75.0 %` vs `56.9 %`), et **`+552 CR`** en moyenne.
   - **Phrase d'impact (très appréciée du jury)** :
     > « Fait marquant sur le Niveau 3 (*Bonabéri*) : même notre meilleure IA autonome plafonne à `50.9 %` face à la grande marée du Wouri. Cela prouve quantitativement le message du jeu : **l'IA optimise les secours, mais sans action humaine sur les drains et digues, Douala ne peut pas être sauvée**. »

---

### `2:55 – 3:25` · Architecture, README & Rôles — **Dimitri & Ngongbi**
*(Alt+Tab vers `docs/architecture.png`, puis rapide aperçu de `README.md`)*

- **Dimitri (`2:55 – 3:10`)** :
  > « Voici notre architecture en 5 couches découplées : **Présentation Pygame** (`ui/`, `water_fx.py`, `i18n.py`), **Moteur hydrologique & règles** (`core/`), **Couche IA** partageant une interface unique `BaseAI.plan_turn()` (`ai/`), **Configuration & assets séparés du code** (`config/*.json`, 21 SVG, audio CC0), et **Benchmark + 13 tests automatisés `unittest`** (`eval/`, `tests/`).
  > De mon côté, j'ai construit le moteur hydrologique et la boucle de jeu, les 3 cartes `16×11` de Douala, les générateurs d'assets SVG/PNG/SFX, le rendu eau/victimes 60 FPS et l'interface bilingue. »
- **Ngongbi (`3:10 – 3:25`)** :
  > « De mon côté, j'ai conçu l'architecture IA (baselines, Risk A\*, prédicteur `RandomForest` `T+3`, coordination Hongroise et conseils contrefactuels), le banc d'évaluation multi-seeds, les tests unitaires/smoke UI et la documentation technique dans `README.md` et `docs/AI_MODELS.md`. »

---

### `3:25 – 4:00` · Réutilisation, Limites, Risques & Suite — **Ngongbi Laison Chiabi**
*(Écran : `README.md` section Reuse & Limits)*

> « En matière de **réutilisation**, nous nous sommes appuyés sur `pygame`, `scikit-learn`, `scipy`, `numpy`, `pillow`, ainsi que des packs audio **CC0 1.0** (Kenney et OpenGameArt), tous crédités avec leurs licences dans `assets/LICENSES.md`. Nous déclarons aussi en toute transparence l'usage d'un assistant de code IA pour accélérer l'implémentation/tests et d'une image générée purement décorative pour le fond du menu principal.
>
> Sur les **limites et risques** :
> 1. Notre hydrologie `16×11` reste une approximation de surface (pas d'équations de Saint-Venant) et le modèle ML est entraîné sur données simulées — notre audit d'importance des features a d'ailleurs révélé que `has_dike` est trop rare (`0.23 %`) ; la prochaine étape est d'entraîner sur la **variation résiduelle `Δwater`**.
> 2. **Risque éthique de triage** : prioriser les dispensaires (`×1.4`) peut retarder le sauvetage de maisons isolées — c'est pourquoi nous affichons explicitement le raisonnement de l'IA et laissons toujours l'**Override humain**.
>
> Pour la **suite**, nous voulons brancher de vraies données **OpenStreetMap + DEM + Open-Meteo** sur Douala, exposer un **bot d'alerte Telegram** connecté aux prédictions `T+3`, et ouvrir un mode **coopératif multijoueur** (un joueur gère les drains, l'autre la flotte). Merci — nous sommes prêts pour vos questions ! »

---

## 3. Antisèche Q&A Jury (6 Minutes — 10 Questions Fréquentes & Réponses Prêtes)

| # | Question probable du jury | Réponse courte et percutante | Fichier à montrer si demandé |
| :-: | :--- | :--- | :--- |
| **1** | *« Pourquoi un Random Forest + Algorithme Hongrois plutôt que du Deep RL ? »* | En 6h de jam, un `RandomForestRegressor` s'entraîne en **2 secondes**, s'exécute en **6.9 ms/grille**, atteint **`R² = 0.9978`** et reste **100 % explicable** (heatmap `T+3` + importances des features + simulations contrefactuelles *"et si ?"*), là où un agent RL boîte noire serait opaque et fragile aux changements de carte. | [ml_coordinator.py](../wouri_shield/ai/ml_coordinator.py) |
| **2** | *« Pourquoi Tier 1 (`94.5%`) bat légèrement Tier 2 (`88.9%`) sur le Niveau 1 (Makepe) ? »* | Makepe a une pluie douce (`0.052`) et seulement 18 habitants : presque tout le monde est sauvable. Tier 1 laisse parfois 2 bateaux converger rapidement vers le centre, alors que l'affectation Hongroise stricte de Tier 2 répartit les bateaux plus tôt vers la périphérie. Dès que la complexité explose (Niveau 2 Ndogpassi, 4 drains bouchés), Tier 2 passe devant de **`+4.9 pts` sur Tier 1** et **`+18.1 pts` sur Greedy**. | [benchmark_results.json](../wouri_shield/eval/benchmark_results.json) |
| **3** | *« Comment évitez-vous la fuite de données (data leakage) dans l'évaluation ? »* | Le `RandomForest` s'entraîne sur les seeds météo `100..105` (split `85/15` hors-échantillon = `6 970` échantillons de validation, `MAE = 0.0086`), tandis que le benchmark tourne sur **12 seeds totalement disjointes** (`1000, 1017, ..., 1187`). | [ml_coordinator.py](../wouri_shield/ai/ml_coordinator.py#L93-L139) & [benchmark.py](../wouri_shield/eval/benchmark.py#L90) |
| **4** | *« Qu'est-ce qui prouve que votre IA change vraiment le gameplay ? »* | On peut basculer en direct entre `T0`, `T1` et `T2` sur le même tour : les trajectoires pointillées, les cibles choisies, les explications textuelles, la heatmap `T+3` et le conseil terrain changent immédiatement, et le taux de victoire autonome **double** (`33.3 %` → `66.7 %`). | [app.py](../wouri_shield/ui/app.py) |
| **5** | *« Comment l'algorithme Hongrois gère-t-il un dispensaire de 4 personnes si un bateau n'a que 2 places libres ? »* | Quand `tile.residents > max(free_seats)` avec plusieurs bateaux libres, on **duplique le créneau cible** dans la matrice d'utilité (`ml_coordinator.py`, ligne 319) pour permettre à deux bateaux de s'entraider sur le même dispensaire, tout en interdisant les doublons inutiles ailleurs. | [ml_coordinator.py](../wouri_shield/ai/ml_coordinator.py#L316-L321) |
| **6** | *« Que se passe-t-il si le modèle ML se trompe ou si un joueur n'est pas d'accord ? »* | C'est du *Human-in-the-loop* : chaque décision IA est justifiée en texte clair (FR/EN) et le joueur peut rediriger n'importe quel bateau pour `1 AP` (**Override**), forçant l'IA à replanifier instantanément les autres bateaux autour de cet ordre. | [game_state.py](../wouri_shield/core/game_state.py#L153-L181) |
| **7** | *« Pourquoi avez-vous remarqué que `has_dike` a une faible importance dans le Random Forest ? »* | En inspectant réellement `model.feature_importances_`, on a vu que les digues aléatoires n'apparaissent que dans `108 / 46 464` lignes (`0.23 %`) et que `water(t)` capte `97.2 %` de la variance de `water(t+3)`. En prédisant la **variation résiduelle `Δwater`** et en sur-échantillonnant les digues, l'effet des digues sera parfaitement capté. | [AI_MODELS.md](AI_MODELS.md#53-the-13-spatial-hydrological-features--empirical-importances) |
| **8** | *« Comment avez-vous utilisé les outils IA de codage tout en gardant la maîtrise du code ? »* | Nous avons conçu l'architecture, les règles hydrologiques de Douala et les critères de validation, puis utilisé l'assistant pour accélérer le boilerplate, les scripts SVG/PNG et les tests. Nous avons audité et corrigé des bugs réels (ex. timing `bateaux avant crue`, latence `n_jobs=-1` → `n_jobs=1` accélérée `×6`, décalages visuels HUD) et validé le tout par **13 tests automatisés**. | [tests/test_core.py](../tests/test_core.py) & [tests/test_ui_smoke.py](../tests/test_ui_smoke.py) |
| **9** | *« Où sont séparées les données de configuration du code ? »* | Tous les seuils physiques (`18 %`, `62 %`, `85 %`), coûts, crédits et prix d'upgrades sont dans `settings.json`, et les 3 quartiers de Douala sont des fichiers JSON indépendants dans `config/levels/`. Ajouter un 4e quartier (ex. *Akwa* ou *Deido*) ne demande aucune ligne de Python. | [settings.json](../wouri_shield/config/settings.json) & [level2_ndogpassi.json](../wouri_shield/config/levels/level2_ndogpassi.json) |
| **10** | *« Comment connecter ce prototype à un vrai système d'alerte ? »* | `FloodRiskPredictor.predict_t3_water()` et `GameState` sont découplés de Pygame : on peut brancher un webhook **Telegram / SMS** déclenché dès qu'un bloc dépasse `70 %` de risque prédit `T+3`, et remplacer `FloodGrid` par des données Open-Meteo + OpenStreetMap + DEM. | [AI_MODELS.md](AI_MODELS.md#9-runtime-engineering-honest-limitations--future-roadmap) |

---

## 4. Plan de Secours (Fallback)

- **Aucune connexion Internet requise** : le jeu, les assets SVG/PNG/audio, le cache ML (`flood_predictor.joblib`) et le benchmark (`benchmark_results.json`) tournent 100 % en local.
- **Si le projecteur coupe la fenêtre** : appuyer sur **`F11`** (plein écran adaptatif avec letterbox propre) ou redimensionner la fenêtre à la souris (scaling proportionnel intégré).
- **Si une question porte sur les tests** : lancer en 2.5 secondes :
  ```powershell
  .\.venv\Scripts\python.exe -m unittest discover -s tests -v
  ```
