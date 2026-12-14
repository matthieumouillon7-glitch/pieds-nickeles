Prompt 1 # Contexte & Objectif du Projet
# Contexte & Objectif du Projet
Agis en tant que développeur Senior Python spécialisé en data applications et UI/UX avec **Streamlit**.
Je souhaite créer le front-end d'un **ERP logistique et service client** dédié au traitement, à l'évaluation et au reclassement rapide des retours de chaussures.

À ce stade, nous développons la couche front-end (Streamlit)** alimentée par le fichier local `inventaire_chaussures.csv`. 

Les prédictions d'un modèle de classification d'images de retours seront simulées via des placeholders structurés prêts à être connectés au back-end.


---


# Source de Données (`inventaire_chaussures.csv`)
Le fichier CSV contient **5 000 lignes** avec les colonnes exactes suivantes :
- `ID` (str, ex: `CHA-0001`)
- `Etat` (int : note d'état de 1 à 5)
- `Cout_moyen_achat` (float)
- `Cout_moyen_vente` (float)
- `Modele` (str, ex: `La Rando Urbaine`, `La Sprint`, `L'Intemporelle`, `La Sportive`, etc.)
- `Genre` (str : `Homme`, `Femme`)
- `Couleur` (str)
- `Pointure` (int)
- `Date_reception` (date)
- `Date_vente` (date, nullable)
- `Date_retour` (date, nullable — permet d'identifier les colis retournés)
- `Prix_vente_avec_decote` (float)

---

# Architecture Visuelle & Cahier des Charges UI (Basé sur la maquette)

Utilise `st.set_page_config(layout="wide", page_title="ERP Logistique - Retours Chaussures")` et injecte du CSS personnalisé (`st.markdown(..., unsafe_allow_html=True)`) pour reproduire fidèlement la charte graphique de la maquette :

## 1. Barre Latérale (Sidebar - Fond Noir `#000000`, texte blanc)
- **Navigation principale** (via `st.radio` stylisé ou boutons de navigation) :
  - `DASHBOARD` (vue principale active par défaut)
  - `EVALUATION DES PHOTOS REÇUES`
  - `ACCÈS À LA BASE DE DONNÉES`
- **Bas de la sidebar** :
  - Bouton / section `Paramétrages` (avec icône engrenage).

## 2. En-tête (Header)
- Icône maison bleue + texte d'accueil :
  - Titre : **Bienvenu**
  - Sous-titre : *Bonjour et bienvenue sur votre interface d'ERP logistique*
- Icône profil utilisateur à droite.
- Barre de recherche horizontale pleine largeur (`st.text_input` permettant de filtrer par `ID` ou `Modele`).

## 3. Section 1 : « Réception retours » (3 cartes KPI côte à côte sur fond blanc avec ombre légère)
1. **Carte 1** : Grande valeur chiffrée centrée (ex: nombre de retours récents issus de `Date_retour` non nul ou valeur simulée `5`) + légende bleue en bas : *Nouvelles photos reçues*.
2. **Carte 2** : Grande valeur chiffrée centrée (ex: colis réceptionnés récemment) + légende bleue en bas : *Nouvelle arrivée à l'entrepôt – dépôt camion*.
3. **Carte 3 (« Volume des Modèles reçus à classer »)** :
   - Titre bleu en haut à gauche : `Volume des Modèles reçus à classer`.
   - Affichage en 5 colonnes numérotées (`1`, `2`, `3`, `4`, `5` soulignés en bleu, correspondant aux 5 niveaux de `Etat` ou aux 5 top modèles retournés) avec les volumes calculés dynamiquement depuis le CSV en dessous.
   - Légende bleue centrée en bas : *Volume des Modèles reçus à classer*.

## 4. Section 2 : « Evaluation des retours » (2 blocs asymétriques : ~60% gauche / ~40% droite)
Sous-titre bleu au-dessus du bloc gauche : *Nouvelle livraison arrivée en magasin*.

### Bloc Gauche : Scoring simulation statique & Probabilité de revente
- **Bandeau supérieur** :
  - Texte rouge à gauche : `Evaluation réalisée`
  - Statut dynamique au centre (via `st.session_state`) : **`non`** en rouge par défaut, qui passe à **`oui`** en vert après clic sur le bouton.
  - **Bouton rouge cliquable** à droite (`#C8102E`, texte blanc gras) : **`SCORER LES NOUVELLES PAIRES`**.
- **Tableau de résultats (Placeholder statique)** :
  - En-tête violet/gris (`#A6A6C8`) avec 2 colonnes : `[Modèle]` | `Probabilité de les revendre rapidement`.
  - 3 lignes affichant les modèles prioritaires évalués (issus des données de retours ou simulés par le modèle en cours) avec le niveau de probabilité : `Forte`, `Moyenne`, `Faible`.
  - *Comportement au clic sur le bouton rouge* : déclenche un `st.spinner("Analyse des images par le modèle en cours...")`, met à jour le statut à `oui` et actualise/affiche les scores de probabilité de revente.

### Bloc Droit : « Information sur les meilleures ventes »
- Titre bleu souligné : `Information sur les meilleures ventes`.
- Affichage côte à côte des **2 meilleurs modèles** (calculés dynamiquement depuis les ventes du CSV) avec :
  - Nom du modèle (ex: `Modèle [Nom]`).
  - Placeholder image produit (ou visuel générique de chaussure).
  - Comparatif des volumes : `Vente année n-1` (valeur) et `Vente année n` (valeur + indicateur visuel flèche verte ▲ si hausse, flèche rouge/verte ▼ si baisse).
  En cas d'erreur, laisser le champ vide

## 5. Section 3 : Tableau d'inventaire détaillé (« Titre 1 » / Inventaire des retours)
- Titre souligné au-dessus du tableau.
- Tableau stylisé (en-tête gris-violet `#A6A6C8`, lignes alternées gris clair/blanc) affichant les données issues de `inventaire_chaussures.csv` avec les colonnes mappées et calculées suivantes :
  - `Id - produit` -> colonne `ID`#une ligne = un produit matérialisé par son ID
  - `Modèle` -> colonne `Modele`
  - `Quantité` -> agrégation ou `1` par unité
  - `Disponible` -> statut calculé (si `Date_vente` est vide ou `Date_retour` renseignée)
  - `Réservée` -> statut calculé
  - `Etat` -> colonne `Etat` (1 à 5)
  - `Prix de vente TTC` -> `Cout_moyen_vente` formaté en `€`
  - `Prix de vente H.T` -> calculé (`Cout_moyen_vente / 1.20`) formaté en `€`#le taux de tva est fixe
  - `Prix Décôté` -> `Prix_vente_avec_decote` formaté en `€`
  - `Marge` -> calculée (`Prix_vente_avec_decote - Cout_moyen_achat`) formatée en `€`
  - `Pointure` -> colonne `Pointure`

---

# Contraintes Techniques & Livrables Attendus
1. **Structure du code** : Génère un fichier principal `app.py` propre, modulaire et bien commenté, accompagné d'un fichier `requirements.txt` (`streamlit`, `pandas`, `numpy`).
2. **Performance** : Utilise `@st.cache_data` pour le chargement et le prétraitement de `inventaire_chaussures.csv`.
3. **Gestion d'état** : Utilise `st.session_state` pour gérer l'état du bouton `SCORER LES NOUVELLES PAIRES` et la navigation de la sidebar (prévois des vues de placeholder propres pour les onglets *Evaluation des photos reçues* et *Accès à la base de données*).


# conclusion
« Compare le rendu avec maquette_fidele.png et reproduis ses proportions, espacements, couleurs et hiérarchie. »
Utiliser maquette_fidele.png comme source principale pour les dimensions, pas uniquement les descriptions textuelles.
Ne pas restituer la barre supérieure du navigateur visible dans la capture.
Préciser les couleurs principales :
Fond sidebar : #000000
Rouge des actions : #C8102E
Violet des tableaux : #A6A6C8
Bleu des titres : environ #2878D0
Préciser que les surfaces ont des coins arrondis très légers et une ombre grise discrète.
Demander une mise en page responsive au-delà de 1280 px, sans déformer les proportions.
Sur la maquette, la carte des volumes reçus contient des valeurs fixes : à remplacer par les données issues du CSV
AJouter la bannière