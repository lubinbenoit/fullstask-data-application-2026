# Fiche feature — Rechercher les objets libres sur un créneau

> Les sections 1 à 5 décrivent le **quoi** et le **pourquoi** ; les sections 6 à 8 le **coût** et
> les **décisions**. Rien sur le **comment** détaillé : c'est le rôle du plan d'implémentation.

**Statut** : validée (modifiée le 2026-12-12 après le plan : AC-04.3, question 2 du planificateur)
**Auteurs** : LB, avec l'agent `fiche-feature`
**Date** : 2026-12-12

## 1. Le problème

- Quelqu'un qui a besoin d'un objet à des dates précises ne peut pas savoir ce qui est libre : il
  doit ouvrir les annonces une par une et tenter de réserver jusqu'à ne plus être refusé.
- Depuis la feature *historique*, c'est la **seule** façon de le savoir : un utilisateur ne voit
  plus les réservations des autres, donc plus les créneaux occupés d'une annonce.
- La page des objets n'aide pas : elle n'offre aucune recherche (ni par dates, ni par mot-clé),
  elle s'intitule « Objets disponibles » mais affiche aussi les objets indisponibles, et son ordre
  n'est pas défini.
- **Signal** : en recette de la feature *historique*, il a fallu choisir des dates « au hasard »
  et réessayer après un refus pour réserver un objet déjà réservé par quelqu'un d'autre.

## 2. L'hypothèse et la métrique

> *Si un emprunteur peut chercher les objets libres sur ses dates, avec un mot-clé, puis réserver
> depuis un résultat sans ressaisir les dates, alors il réservera plus souvent du premier coup.*

- **Métrique** : la part des tentatives de réservation refusées pour « créneau déjà réservé », et
  le nombre de réservations créées depuis un résultat de recherche, comparés sur une même durée
  avant et après la mise en ligne.

## 3. Les utilisateurs concernés

- **Emprunteur** (connecté) : veut trouver, pour ses dates, un objet qu'il pourra réellement
  réserver, et réserver sans ressaisir les dates.
- **Visiteur non connecté** : veut voir ce qui serait libre sur ses dates avant de créer un compte.
- **Prêteur** : ne veut pas voir ses propres objets proposés quand il cherche à emprunter.

## 4. User stories et critères d'acceptation

Dans les exemples : on est le 12 décembre. Alice prête un vélo, Carol prête une perceuse et une
tente ; Bob cherche à emprunter. « Réservé du 10 au 15 » signifie que l'objet est rendu le 15
(la date de fin est le jour du retour, comme pour les réservations existantes).

### US-01 — Chercher les objets libres sur un créneau

En tant qu'emprunteur, je veux indiquer une date de début et une date de fin afin de ne voir que
les objets que je peux réserver sur ces dates.

```text
AC-01.1  Given le vélo est réservé (réservation active) du 13 au 15
               et la perceuse n'a aucune réservation
         When  Bob cherche du 12 au 14
         Then  la perceuse figure dans les résultats et le vélo n'y figure pas

AC-01.2  Given le vélo est réservé du 13 au 15
         When  Bob cherche du 15 au 18, puis du 12 au 13
         Then  le vélo figure dans les deux résultats (le jour du retour ou le jour du départ
               d'une autre réservation ne bloque pas)

AC-01.3  Given le vélo a une réservation annulée et une réservation terminée du 13 au 15
         When  Bob cherche du 12 au 14
         Then  le vélo figure dans les résultats

AC-01.4  Given la tente est marquée indisponible par Carol et n'a aucune réservation
         When  Bob cherche du 12 au 14
         Then  la tente ne figure pas dans les résultats

AC-01.5  Given le vélo d'Alice n'a aucune réservation
         When  Alice, connectée, cherche du 12 au 14
         Then  son vélo ne figure pas dans ses résultats
         And   le même vélo figure dans les résultats de Bob et d'un visiteur pour ce créneau
         And   Alice voit toujours son vélo dans la liste sans critère et avec un mot-clé seul
               (l'exclusion ne vaut que lorsqu'un créneau est saisi)

AC-01.6  Given un visiteur non connecté
         When  il cherche du 12 au 14
         Then  il obtient les objets libres sur ce créneau, sans avoir à se connecter

AC-01.7  Given tous les objets disponibles sont réservés du 12 au 14
         When  Bob cherche du 12 au 14
         Then  la page affiche « Aucun objet libre sur ce créneau. »

AC-01.8  Given Bob a cherché du 12 au 14
         When  la page de résultats s'affiche
         Then  les dates (et le mot-clé éventuel) restent affichées dans le formulaire

AC-01.9  Given Bob ne remplit que la date de début, ou que la date de fin
         When  il lance la recherche
         Then  la recherche est refusée avec le message « Indiquez une date de début et une
               date de fin. », et ce qu'il a saisi reste dans le formulaire

AC-01.10 Given Bob indique une date de fin égale ou antérieure à la date de début
         When  il lance la recherche
         Then  la recherche est refusée avec le message « La date de fin doit être après la
               date de début. »

AC-01.11 Given on est le 12
         When  Bob cherche du 10 au 14
         Then  la recherche est refusée avec le message « Le créneau ne peut pas commencer
               avant aujourd'hui. »
         And   une recherche du 12 au 14 est acceptée

AC-01.12 Given Alice a une session expirée (ou un jeton invalide)
         When  elle cherche du 12 au 14
         Then  la recherche fonctionne comme pour un visiteur : elle n'est pas renvoyée vers la
               connexion, et aucun objet n'est exclu
```

### US-02 — Chercher par mot-clé

En tant qu'emprunteur, je veux filtrer par un mot du titre, seul ou avec des dates, afin de
trouver plus vite l'objet dont j'ai besoin.

```text
AC-02.1  Given le vélo s'intitule « Vélo de ville » et la perceuse « Perceuse sans fil »
         When  Bob cherche le mot-clé « VÉLO », sans dates
         Then  seul le vélo figure dans les résultats (la casse est ignorée)

AC-02.2  Given le vélo est libre du 12 au 14 et un « Vélo de course » est réservé du 13 au 15
         When  Bob cherche « vélo » du 12 au 14
         Then  seul le « Vélo de ville » figure dans les résultats

AC-02.3  Given aucun titre ne contient « trottinette »
         When  Bob cherche le mot-clé « trottinette », sans dates
         Then  la page affiche « Aucun objet ne correspond à votre recherche. »
```

### US-03 — Réserver depuis un résultat

En tant qu'emprunteur, je veux réserver un objet trouvé sans ressaisir mes dates afin de réserver
en un clic.

```text
AC-03.1  Given Bob a cherché du 12 au 14 et la perceuse figure dans les résultats
         When  il ouvre la perceuse depuis les résultats
         Then  le formulaire de réservation de l'annonce est pré-rempli du 12 au 14
         And   un clic sur « Réserver » crée la réservation sur ces dates

AC-03.2  Given quelqu'un modifie l'adresse de l'annonce pour y mettre des dates invalides
               (date inexistante, fin avant début)
         When  l'annonce s'affiche
         Then  le formulaire de réservation est simplement vide, sans message d'erreur

AC-03.3  Given Bob a trouvé la perceuse libre du 12 au 14
               et Dave la réserve sur ces dates avant lui
         When  Bob clique sur « Réserver »
         Then  sa réservation est refusée avec le message existant « Ce créneau est déjà
               réservé », et aucune réservation n'est créée pour lui
```

### US-04 — Une liste des objets fiable

En tant que visiteur ou emprunteur, je veux que la liste des objets ne montre que ce qui est
disponible, dans un ordre stable, afin de ne pas perdre de temps sur des objets que je ne peux pas
emprunter.

```text
AC-04.1  Given la tente est indisponible, le vélo et la perceuse sont disponibles,
               et la perceuse a été publiée après le vélo
         When  un visiteur ouvre la liste des objets sans critère
         Then  il voit la perceuse puis le vélo, et pas la tente

AC-04.2  Given 60 objets disponibles
         When  un visiteur ouvre la liste sans critère, ou lance une recherche qui en trouve 60
         Then  seuls les 50 plus récemment publiés figurent
         And   la page indique que seuls les 50 objets les plus récents sont affichés

AC-04.3  Given la tente de Carol est indisponible
         When  Carol, connectée, ouvre la liste sans critère ou cherche « tente » sans dates
         Then  elle voit sa tente, marquée « Indisponible », et peut ouvrir son annonce
         And   Bob et un visiteur ne voient pas la tente
         And   dès qu'un créneau est saisi, la tente n'apparaît pour personne, Carol comprise
```

## 5. Hors périmètre

Cette version ne fait **pas**, volontairement :

- un calendrier de disponibilité par objet ;
- l'affichage des créneaux occupés d'un objet à un tiers (toujours exclu, comme dans *historique*) ;
- la recherche par catégorie, lieu ou prix ;
- le choix du tri des résultats par l'utilisateur ;
- la pagination : au-delà des 50 objets les plus récents, les autres ne sont pas affichés ;
- les alertes (« prévenez-moi quand c'est libre ») ;
- la recherche insensible aux accents (« velo » ne trouve pas « Vélo ») ;
- une durée maximale de créneau ;
- le refus de **réserver** un créneau qui commence dans le passé (aujourd'hui accepté par la
  réservation : incohérence notée en backlog, voir 6.2).

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données (tables, contraintes, migration) | **Aucune table ni migration.** La recherche lit les objets et leurs réservations actives ; un index existe déjà sur `reservations.item_id`. La date de publication des objets (`created_at`) existe et sert au tri. |
| Modèle métier (règles, où elles sont vérifiées) | Dans les services : « libre sur un créneau » = aucune réservation **active** qui chevauche le créneau, **avec exactement la règle de chevauchement déjà utilisée pour refuser une réservation** (le jour du retour ne bloque pas). Exclusion des objets indisponibles, et des objets de l'utilisateur connecté. Validation du créneau : deux dates, fin après début, début pas avant aujourd'hui. |
| API (routes, codes de statut) | La lecture publique des objets accepte un créneau (début, fin) en plus du mot-clé existant ; elle trie par date de publication décroissante, se limite à 50 résultats et signale la troncature. Un créneau incomplet, incohérent ou dans le passé est refusé (erreur de validation). |
| Autorisation (qui a le droit de quoi) | Recherche publique. Si l'utilisateur est connecté, ses propres objets sont exclus : l'identité vient du jeton, jamais d'un paramètre. |
| Frontend (écrans, formulaires) | Un formulaire de recherche (mot-clé, date de début, date de fin) sur la page des objets, en `GET` ; messages d'erreur et d'absence de résultat ; mention de la limite ; liens vers l'annonce qui transmettent les dates ; formulaire de réservation de l'annonce pré-rempli à partir de ces dates. |
| **Prérequis absents de l'existant** | **⚠️ La lecture des objets est publique et n'identifie jamais l'utilisateur** : le backend ne sait authentifier que de façon obligatoire (refus si pas de jeton). Exclure ses propres objets (AC-01.5) demande une identification **facultative** : un visiteur reste accepté, un utilisateur connecté est reconnu. Par ailleurs, la liste actuelle n'a **aucun ordre défini** et s'arrête à 20 objets. |

### 6.2. Risques

- **Sécurité** : l'exclusion de ses propres objets doit se fonder sur le jeton, jamais sur un
  paramètre de la requête ; un jeton absent, expiré ou trafiqué ne doit ni bloquer la recherche
  publique, ni faire passer quelqu'un pour un autre (voir 9). La recherche ne doit révéler aucune
  information sur les réservations elles-mêmes : un objet est présent ou absent, rien de plus.
- **Cohérence** : si la recherche et la réservation n'utilisent pas la même règle de chevauchement,
  un objet annoncé libre serait refusé à la réservation (ou l'inverse). La règle doit être écrite
  une seule fois. Une réservation concurrente entre la recherche et le clic reste possible :
  elle est refusée par la règle existante (AC-03.3).
- **Données existantes** : aucune reprise. Changement visible : la liste sans critère ne montre plus
  les objets indisponibles des autres. Un propriétaire connecté y voit toujours les siens, marqués
  « Indisponible » (AC-04.3) : sans cela, il n'aurait plus aucun moyen d'atteindre leur annonce
  pour les remettre en disponible, faute de page « mes objets ». *(Correction après le plan : la
  version validée affirmait à tort qu'il les retrouvait « depuis leur annonce ».)* Des tests existants
  sur la liste des objets supposent peut-être l'ancien comportement (ordre, limite de 20, objets
  indisponibles) : à relire.
- **Incohérence existante, hors périmètre** : la réservation accepte aujourd'hui un créneau qui
  commence dans le passé, alors que la recherche le refusera.
- **Performance** : la recherche filtre les objets par l'absence de réservation active qui
  chevauche le créneau ; négligeable aux volumes actuels grâce à l'index sur `item_id`.

### 6.3. Taille estimée

**M** : aucune table, mais une identification facultative nouvelle côté backend, une règle de
chevauchement à partager entre recherche et réservation, un changement de comportement de la liste
existante, et deux écrans modifiés (liste et annonce).

## 7. Options et compromis

Une ligne par choix structurant. La colonne « Décision » est remplie par vous, pas par l'agent.

| Question | Option A | Option B | Décision et raison |
|---|---|---|---|
| Où chercher ? | Formulaire sur la page des objets | Page de recherche dédiée || **A** : la recherche est un filtre de la liste existante ; une seule page à maintenir. |
| Mot-clé | Combinable avec les dates | Dates seulement || **A** : le filtre par titre existe déjà côté backend ; « vélo du 12 au 14 » est le besoin réel. |
| Ses propres objets | Exclus des résultats | Gardés, réservation refusée comme aujourd'hui || **A** : on ne peut pas réserver son propre objet ; seulement quand un créneau est saisi (section 9). |
| Créneau qui commence dans le passé | Recherche refusée | Recherche acceptée || **A** : on ne peut pas emprunter hier. |
| Durée maximale d'un créneau | Aucune dans le MVP | Une limite (ex. un an) || **A** : aucun besoin constaté ; backlog. |
| Liste sans critère | Seulement les disponibles, les plus récents d'abord | Inchangée || **A** : le titre « Objets disponibles » devient vrai et l'ordre devient stable. |
| Accents dans le mot-clé | Ignorés hors MVP (backlog) | Pris en compte (extension PostgreSQL, migration) || **A** : une migration et une extension pour un confort secondaire ; V2. |
| Nombre de résultats | 50 au plus, avec mention | Pagination || **A** : même compromis que l'historique. |
| Dates transmises à l'annonce | Dans l'adresse ; invalides → formulaire vide | Mémorisées côté serveur || **A** : sans état côté serveur ; une adresse trafiquée ne casse rien. |

## 8. MVP et itérations suivantes

- **MVP** : US-01 (chercher sur un créneau), US-02 (mot-clé), US-03 (réserver depuis un résultat),
  US-04 (liste fiable).
- **V2** : pagination ; recherche insensible aux accents ; refus de réserver un créneau passé.
- **Plus tard / backlog** : calendrier de disponibilité ; recherche par catégorie, lieu, prix ;
  choix du tri ; alertes de disponibilité ; durée maximale de créneau.

## 9. Questions ouvertes

Toutes tranchées le 2026-12-12 :

- **Exclusion de ses propres objets** : seulement quand un créneau est saisi ; la liste sans
  critère et le mot-clé seul montrent aussi les objets de l'utilisateur (AC-01.5).
- **Jeton invalide ou expiré pendant une recherche** : traitée comme celle d'un visiteur, sans
  renvoi vers la connexion et sans exclusion (AC-01.12).

Tranchées le 2026-12-12, sur les questions du planificateur :

- **Mot-clé et créneau sans résultat** : « Aucun objet libre sur ce créneau. » l'emporte.
- **Objets indisponibles de leur propriétaire** : visibles par lui seul dans la liste sans créneau
  (AC-04.3).
- **Mention de limite** : « Seuls les 50 objets les plus récents sont affichés. »
- **Plusieurs erreurs à la fois** : un seul message, dans l'ordre : dates incomplètes, puis
  incohérentes, puis dans le passé.
- **Date mal formée tapée dans l'adresse de la recherche** : laissée au message de validation par
  défaut (le formulaire ne peut pas la produire).
- **Dates passées mais cohérentes dans l'adresse de l'annonce** : pré-remplies ; c'est la
  réservation qui tranche.
- **Critères purement frontend** (AC-01.8, AC-03.2, messages) : couverts par la recette manuelle et
  des appels `curl`, comme pour *historique* (pas de suite de tests frontend).
