# Pronostics des 5 grands championnats de football

Application locale qui estime, pour chaque match de Premier League, Liga, Serie A, Bundesliga et Ligue 1 :
1N2, double chance, plus/moins de 1,5 / 2,5 / 3,5 buts, « les deux équipes marquent » et les 5 scores exacts
les plus probables. Elle compare ces probabilités aux cotes des bookmakers et met en évidence les écarts.

> ⚠️ Les probabilités sont des **estimations**, pas des certitudes. Ce n'est pas un conseil de pari.
> Le backtest (plus bas) montre que **le modèle seul ne bat pas le marché**.

## 1. Installer et lancer (5 minutes)

1. Installez **Python 3.11 ou plus récent** depuis https://www.python.org/downloads/
   (sous Windows, cochez **« Add Python to PATH »** pendant l'installation).
2. Téléchargez ce dossier `pronostics-foot` sur votre ordinateur.
3. Double-cliquez sur :
   - **Windows** : `lancer.bat`
   - **Mac / Linux** : `lancer.sh` (ou dans un terminal : `./lancer.sh`)
4. La première fois, l'installation prend quelques minutes. Ensuite, l'application s'ouvre dans votre
   navigateur à l'adresse http://localhost:8501.
5. Cliquez sur **« Mettre à jour les données »** dans la barre de gauche.

Sans aucune clé, l'application fonctionne déjà : résultats, calendrier et cotes moyennes viennent des fichiers
gratuits de football-data.co.uk. Les clés ajoutent les cotes en direct, les absences et les compositions.

## 2. Ajouter les clés gratuites (recommandé)

Ouvrez le fichier `.env` (créé au premier lancement, à côté de `lancer.bat`) avec le Bloc-notes et collez vos clés
après le signe `=`. **Ne partagez jamais ce fichier.**

| Clé | Où l'obtenir | Ce qu'elle apporte | Limite gratuite |
|---|---|---|---|
| `API_FOOTBALL_KEY` | https://dashboard.api-football.com/register | absences, blessés, compositions officielles, effectifs, entraîneurs, matchs européens | 100 appels / jour |
| `ODDS_API_KEY` | https://the-odds-api.com | cotes en direct de nombreux bookmakers | 500 crédits / mois |
| `FOOTBALL_DATA_ORG_KEY` | https://www.football-data.org/client/register | calendrier de secours | 10 appels / minute |

L'application garde tout en mémoire (fichier `data/pronos.sqlite`) et compte les appels pour ne jamais dépasser
les quotas. Quand un quota est épuisé, elle utilise les dernières données en mémoire.

## 3. Utiliser l'application

- **Barre de gauche** : championnats, poids du modèle face au marché, seuil des écarts signalés, ajustements
  à activer, bouton de mise à jour, quotas restants et heure des dernières mises à jour.
- **Une carte par match** : probabilités en %, cote « juste » (= 1 / probabilité) à côté de la meilleure cote du marché,
  écart en vert quand il dépasse le seuil. L'écart vaut probabilité × cote − 1 : +5 % signifie que la cote est 5 %
  plus généreuse que notre estimation.
- **Indice de confiance** (faible / moyen / élevé) : baisse quand une équipe a peu d'historique (promu), quand les
  absences sont inconnues, quand le modèle et le marché divergent fortement, ou sans cotes.
- **Fiche détaillée** : explication en français des facteurs, tous les marchés, scores exacts, forme, repos,
  absences, composition officielle si publiée, confrontations directes.
- Environ 90 minutes avant un match, l'application va chercher la composition officielle (toutes les 15 min)
  et recalcule automatiquement si elle est publiée.

## 4. Comment le modèle fonctionne

1. **Dixon-Coles** : chaque équipe a une force d'attaque et de défense, estimée sur les résultats des saisons
   passées, les matchs récents pesant davantage. Avantage du terrain propre à chaque championnat.
2. **Ajustements** : absences pondérées par l'importance du joueur (gardien titulaire et buteurs pèsent plus),
   fatigue (moins de 5 jours de repos, coupes d'Europe), derby, enjeu de fin de saison, nouvel entraîneur.
   Forme récente et confrontations directes sont disponibles mais désactivées par défaut (voir backtest).
3. **Matrice des scores** de 0-0 à 10-10, d'où l'on tire tous les marchés.
4. **Marché** : la marge des bookmakers est retirée par la méthode de Shin.
5. **Fusion** : probabilité finale = poids × modèle + (1 − poids) × marché.

## 5. Backtest : le modèle bat-il les bookmakers ?

Relancer : `python -m backtest.backtest` (environ 2 minutes). Rapport complet : `backtest/rapport_backtest.md`.

Sur 4161 matchs (2024-25, 2025-26 et début 2026-27), modèle réentraîné chaque semaine :

| 1N2 | Log loss (plus bas = mieux) |
|---|---|
| Modèle seul | 0,987 |
| Cotes de clôture des bookmakers | **0,967** |

**Verdict honnête : non.** Le modèle est correctement calibré mais moins précis que les cotes de clôture,
y compris sur les plus/moins de 2,5 buts. Le poids optimal du modèle dans la fusion, choisi sur 2023-24, est **0** :
c'est donc le réglage par défaut. Parier sur les écarts du modèle seul aurait perdu environ 13 % des mises.
L'intérêt de l'application est d'expliquer un match et de repérer des informations récentes (absence de dernière
minute, composition) que les cotes n'ont peut-être pas encore intégrées, pas de « battre » le marché à coup sûr.

## 6. Limites (données non disponibles gratuitement)

- **Groupe convoqué** : aucune API gratuite ne le fournit. Seules les compositions officielles (environ 1 h avant)
  et les blessures/suspensions déclarées sont utilisées.
- **Absences et compositions dans le backtest** : pas d'historique gratuit, leur effet n'a donc pas été mesuré.
- **xG** : non collectés pour l'instant (le quota API-Football est réservé aux absences et compositions).
- **API-Football gratuit** : l'accès à la saison en cours n'est pas garanti sur l'offre gratuite. Si l'application
  affiche « saison non incluse dans votre offre », les absences restent indisponibles.
- **Pas d'historique de cotes gratuit chez The Odds API** : le backtest utilise les cotes de football-data.co.uk.
- FBref n'est pas utilisé (conditions d'utilisation). Understat est désactivé par défaut.

## 7. Pour les curieux

- Tests : `python -m pytest`
- Mise à jour sans interface : `python -m collecte.mise_a_jour`
- Structure : `collecte/` (sources et cache), `modele/` (calculs), `backtest/`, `app/` (interface), `config.py`.
