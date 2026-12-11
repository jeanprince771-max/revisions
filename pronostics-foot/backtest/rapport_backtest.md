# Backtest du modèle (généré automatiquement, 11/12/2026 19:05)

- Matchs testés : 4161 (2425, 2526, 2627), 5 championnats, réentraînement hebdomadaire.
- Paramètre de décroissance choisi sur 2023-24 : xi = 0.0019 (log loss validation : 0.001: 0.9784, 0.0019: 0.9773, 0.0035: 0.9773).
- Poids du modèle dans la fusion choisi sur 2023-24 : **0.0**.
- Marché = cotes de clôture, marge retirée par la méthode de Shin. Plus le chiffre est bas, mieux c'est.
- Durée du calcul : 84 s.

## 1N2 : tous les matchs testés

| Probabilités | Matchs | Log loss | Brier | RPS |
|---|---|---|---|---|
| Modèle Dixon-Coles seul | 4161 | 0.9871 | 0.5879 | 0.2015 |
| Modèle + ajustements (forme, repos, derby, confrontations) | 4161 | 0.9878 | 0.5885 | 0.2018 |
| Marché : moyenne des bookmakers (clôture) | 4161 | 0.9671 | 0.5749 | 0.1956 |
| Fusion (poids modèle 0.0) | 4161 | 0.9671 | 0.5749 | 0.1956 |
| Fusion (poids modèle 0.2) | 4161 | 0.9688 | 0.5759 | 0.1961 |
| Fusion (poids modèle 0.5) | 4161 | 0.9736 | 0.5790 | 0.1975 |

## 1N2 : matchs avec cotes Pinnacle (2654 matchs)

| Probabilités | Matchs | Log loss | Brier | RPS |
|---|---|---|---|---|
| Modèle + ajustements | 2654 | 0.9835 | 0.5859 | 0.1999 |
| Pinnacle (clôture) | 2654 | 0.9614 | 0.5715 | 0.1933 |
| Moyenne des bookmakers (clôture) | 2654 | 0.9607 | 0.5711 | 0.1931 |
| Fusion (poids modèle 0.0) avec la moyenne | 2654 | 0.9607 | 0.5711 | 0.1931 |

## Plus / moins de 2,5 buts

| Probabilités | Matchs | Log loss | Brier |
|---|---|---|---|
| Modèle + ajustements | 4161 | 0.6806 | 0.4876 |
| Marché (moyenne, clôture) | 4161 | 0.6667 | 0.4743 |
| Fusion (poids modèle 0.0) | 4161 | 0.6667 | 0.4743 |

## Par championnat (1N2, log loss)

| Championnat | Matchs | Modèle | Marché | Fusion |
|---|---|---|---|---|
| Premier League | 900 | 1.0111 | 0.9981 | 0.9981 |
| Liga | 912 | 0.9749 | 0.9487 | 0.9487 |
| Serie A | 900 | 0.9743 | 0.9547 | 0.9547 |
| Bundesliga | 720 | 0.9941 | 0.9704 | 0.9704 |
| Ligue 1 | 729 | 0.9854 | 0.9639 | 0.9639 |

## Paris simulés (information seulement)

Mise fixe de 1 € chaque fois que le modèle estime un avantage de plus de 5 % face à la cote moyenne de clôture.
- Modèle + ajustements : 3521 paris, rendement -12.8 %
- Fusion : 3 paris, rendement -48.0 %

## Calibration du modèle (1N2, par tranches de probabilité)

| Probabilité annoncée | Nombre | Fréquence réelle |
|---|---|---|
| 0-10 % | 213 | 8.0 % |
| 10-20 % | 1563 | 13.9 % |
| 20-30 % | 5005 | 25.6 % |
| 30-40 % | 2276 | 33.0 % |
| 40-50 % | 1491 | 44.9 % |
| 50-60 % | 1042 | 54.3 % |
| 60-70 % | 601 | 70.2 % |
| 70-80 % | 236 | 80.9 % |
| 80-90 % | 55 | 85.5 % |

## Ce que ce backtest ne mesure pas

- Les absences, compositions, xG et changements d'entraîneur : pas d'historique gratuit. Leurs effets restent des estimations prudentes.
- La cote moyenne de clôture n'est pas la meilleure cote disponible : un rendement simulé n'est pas un gain réel.