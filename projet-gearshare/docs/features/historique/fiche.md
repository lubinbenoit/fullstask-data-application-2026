# Fiche feature — Historique : mes prêts et mes emprunts

> Les sections 1 à 5 décrivent le **quoi** et le **pourquoi** ; les sections 6 à 8 le **coût** et
> les **décisions**. Rien sur le **comment** détaillé : c'est le rôle du plan d'implémentation.

**Statut** : brouillon
**Auteurs** : LB, avec l'agent `fiche-feature`
**Date** : 2026-12-11

## 1. Le problème

- Un utilisateur n'a aucun endroit où voir l'ensemble de ses prêts et de ses emprunts : il doit se
  souvenir des annonces concernées et les ouvrir une par une.
- Il ne sait pas ce qui attend une action de sa part : un prêt à clôturer quand l'objet lui a été
  rendu, un avis à laisser après un emprunt terminé. Depuis l'ajout des avis, un prêt oublié est
  un avis qui ne sera jamais déposé.
- À l'inverse, les réservations sont **trop** visibles : tout utilisateur connecté peut
  aujourd'hui consulter toutes les réservations de tout le monde (qui emprunte quoi, et quand),
  y compris celles qui ne le concernent pas.
- **Signal** : la seule façon de retrouver ses réservations est de parcourir les annonces ; en
  recette de la feature *avis*, il a fallu retrouver chaque prêt à la main pour le clôturer puis
  le noter.

## 2. L'hypothèse et la métrique

> *Si chaque utilisateur dispose d'une page qui rassemble ses prêts et ses emprunts et signale ce
> qui attend une action de sa part, alors les prêteurs clôtureront leurs prêts et les emprunteurs
> laisseront leur avis plus souvent et plus tôt.*

- **Métrique** : la part des prêts terminés qui ont reçu un avis, et le délai moyen entre la date
  de fin d'un prêt et sa clôture, comparés sur une même durée avant et après la mise en ligne.

## 3. Les utilisateurs concernés

- **Emprunteur** : veut retrouver ce qu'il a emprunté, à qui, quand, et savoir s'il lui reste un
  avis à laisser.
- **Prêteur** (propriétaire du matériel) : veut voir qui emprunte ses objets et quand, et savoir
  quels prêts il doit clôturer.
- **Tout utilisateur** : ne veut pas que ses emprunts soient visibles par des personnes qui n'y
  sont pas mêlées.
- **Visiteur non connecté** : n'a pas d'historique ; il ne voit aucune réservation.

## 4. User stories et critères d'acceptation

Dans les exemples : Alice prête un vélo ; Bob et Carol sont deux autres utilisateurs. Carol prête
aussi une perceuse. « Mes réservations » est la page de l'historique.

### US-01 — Voir mes emprunts

En tant qu'emprunteur, je veux voir la liste de tout ce que j'ai emprunté afin de retrouver mes
prêts et de savoir s'il me reste un avis à laisser.

```text
AC-01.1  Given Bob a réservé le vélo d'Alice et la perceuse de Carol
         When  Bob ouvre « Mes réservations »
         Then  la liste « Mes emprunts » contient ces deux réservations, chacune avec le nom
               de l'objet (lien vers son annonce), les dates, le statut et le nom du prêteur

AC-01.2  Given Bob a une réservation active, une terminée et une annulée
         When  Bob ouvre « Mes réservations »
         Then  les trois figurent dans « Mes emprunts », de la plus récente à la plus ancienne
               selon leur date de début

AC-01.3  Given Bob a un emprunt terminé sans avis, un emprunt terminé avec avis
               et un emprunt actif
         When  Bob ouvre « Mes réservations »
         Then  seul l'emprunt terminé sans avis est signalé « avis à laisser »

AC-01.4  Given Carol a réservé le vélo d'Alice et Bob n'a rien réservé
         When  Bob ouvre « Mes réservations »
         Then  la réservation de Carol n'apparaît nulle part sur la page
         And   « Mes emprunts » affiche « Vous n'avez encore rien emprunté. »

AC-01.5  Given un visiteur non connecté
         When  il ouvre « Mes réservations »
         Then  il est redirigé vers la page de connexion
         And   après s'être connecté, il arrive sur « Mes réservations »

AC-01.6  Given un utilisateur connecté
         When  il affiche n'importe quelle page
         Then  la barre de navigation propose un lien « Mes réservations »
         And   ce lien n'est pas proposé à un visiteur non connecté
```

### US-02 — Voir mes prêts

En tant que prêteur, je veux voir toutes les réservations faites sur mes objets afin de savoir
qui les emprunte, quand, et quels prêts je dois clôturer.

```text
AC-02.1  Given Bob et Carol ont chacun réservé le vélo d'Alice
         When  Alice ouvre « Mes réservations »
         Then  la liste « Mes prêts » contient ces deux réservations, chacune avec le nom de
               l'objet (lien vers son annonce), les dates, le statut et le nom de l'emprunteur

AC-02.2  Given le vélo d'Alice a une réservation active, une terminée et une annulée
         When  Alice ouvre « Mes réservations »
         Then  les trois figurent dans « Mes prêts », de la plus récente à la plus ancienne
               selon leur date de début

AC-02.3  Given le vélo d'Alice a un prêt actif commencé (date de début aujourd'hui ou passée)
               et un prêt actif qui commence dans le futur
         When  Alice ouvre « Mes réservations »
         Then  seul le prêt commencé est signalé « à clôturer »

AC-02.4  Given Bob a réservé la perceuse de Carol
         When  Alice ouvre « Mes réservations »
         Then  cette réservation n'apparaît pas dans « Mes prêts » d'Alice

AC-02.5  Given personne n'a jamais réservé les objets de Bob
         When  Bob ouvre « Mes réservations »
         Then  « Mes prêts » affiche « Personne n'a encore emprunté vos objets. »
```

### US-03 — Protéger la confidentialité des réservations

En tant qu'utilisateur, je veux que mes réservations ne soient visibles que par les personnes
concernées afin que des inconnus ne sachent pas ce que j'emprunte ni quand.

```text
AC-03.1  Given Bob a réservé le vélo d'Alice
         When  Carol demande à consulter cette réservation
         Then  l'accès lui est refusé avec le message « vous n'avez pas accès à cette
               réservation », et aucune information de la réservation n'est donnée

AC-03.2  Given Bob a réservé le vélo d'Alice
         When  Bob (l'emprunteur) ou Alice (la propriétaire) consulte cette réservation
         Then  ils la voient

AC-03.3  Given Bob et Carol ont chacun réservé le vélo d'Alice
         When  quelqu'un demande la liste des réservations, avec ou sans précision d'objet
         Then  il n'obtient que les réservations dont il est l'emprunteur ou le propriétaire
               de l'objet

AC-03.4  Given Bob et Carol ont chacun réservé le vélo d'Alice
         When  Alice ouvre l'annonce du vélo
         Then  elle voit les deux réservations, avec les actions qu'elle a déjà
               (annuler, clôturer)

AC-03.5  Given Bob et Carol ont chacun réservé le vélo d'Alice
         When  Bob ouvre l'annonce du vélo
         Then  il ne voit que sa propre réservation, pas celle de Carol

AC-03.6  Given Bob a réservé le vélo d'Alice et Carol n'a aucune réservation dessus
         When  Carol ouvre l'annonce du vélo
         Then  aucune réservation n'y est affichée

AC-03.7  Given un visiteur non connecté
         When  il demande à consulter une réservation ou la liste des réservations
         Then  il lui est demandé de se connecter, et aucune réservation n'est donnée
```

### US-04 — Filtrer mon historique

En tant qu'utilisateur, je veux filtrer mon historique par statut afin de retrouver vite les
prêts en cours, terminés ou annulés quand la liste s'allonge.

```text
AC-04.1  Given un utilisateur ouvre « Mes réservations » sans choisir de filtre
         When  la page s'affiche
         Then  le filtre est sur « Toutes » et les réservations de tous les statuts figurent

AC-04.2  Given Bob a des emprunts actifs, terminés et annulés, et des prêts dans les trois statuts
         When  Bob choisit le filtre « Terminées »
         Then  seules les réservations terminées figurent, dans « Mes emprunts » comme dans
               « Mes prêts », toujours de la plus récente à la plus ancienne
         And   le filtre choisi reste affiché comme sélectionné

AC-04.3  Given Bob n'a aucune réservation annulée
         When  Bob choisit le filtre « Annulées »
         Then  chaque liste affiche « Aucune réservation avec ce statut. »

AC-04.4  Given Bob a fait 60 emprunts
         When  Bob ouvre « Mes réservations »
         Then  seuls ses 50 emprunts les plus récents figurent dans « Mes emprunts »
         And   la page indique que seules les 50 plus récentes sont affichées
         (la même limite s'applique à « Mes prêts », et après un filtre, aux 50 plus récentes
         parmi les réservations filtrées)

AC-04.5  Given un utilisateur modifie l'adresse de la page pour demander un statut qui
               n'existe pas
         When  la page s'affiche
         Then  le filtre est refusé avec le message « Filtre inconnu », et aucune
               réservation d'un autre utilisateur n'est donnée
```

## 5. Hors périmètre

Cette version ne fait **pas**, volontairement :

- les actions directement depuis l'historique (annuler, clôturer, laisser un avis) : la page est
  en lecture seule, chaque ligne renvoie vers l'annonce où se trouvent les boutons ;
- la recherche dans l'historique (par objet, par personne, par date) ;
- la pagination : au-delà des 50 réservations les plus récentes de chaque liste, les plus
  anciennes ne sont pas consultables dans cette version ;
- l'export (CSV, PDF) ;
- les statistiques (nombre de prêts, montants) ;
- les notifications (prêt à clôturer, avis à laisser) ;
- l'affichage des créneaux occupés d'un objet à un tiers, même sans nom : la recherche par
  créneau fera l'objet d'une feature distincte.

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données (tables, contraintes, migration) | **Aucune table ni migration.** Les réservations portent déjà l'emprunteur et l'objet, l'objet porte son propriétaire, et les index sur `reservations.borrower_id`, `reservations.item_id` et `items.owner_id` existent déjà. |
| Modèle métier (règles, où elles sont vérifiées) | Une règle de visibilité, dans les services : une réservation n'est visible que par son emprunteur et par le propriétaire de l'objet. Deux indicateurs calculés à la lecture : « à clôturer » (active et commencée, même règle que la clôture des avis) et « avis à laisser » (terminée, sans avis). |
| API (routes, codes de statut) | Une lecture « mes réservations » de l'utilisateur connecté, séparant emprunts et prêts, enrichie de ce que la lecture actuelle ne renvoie pas : le titre de l'objet et le nom de l'autre partie ; filtrable par statut, limitée aux 50 plus récentes de chaque liste. La consultation d'une réservation par un tiers devient un refus (accès refusé). La liste existante, filtrée ou non par objet, ne renvoie plus que les réservations de l'utilisateur. |
| Autorisation (qui a le droit de quoi) | Historique : utilisateur connecté, sur ses seules réservations. Consultation d'une réservation : emprunteur ou propriétaire de l'objet. L'identité vient toujours du jeton. Les actions existantes (annuler, clôturer, avis) ne changent pas. |
| Frontend (écrans, formulaires) | Une nouvelle page « Mes réservations » avec un filtre par statut (Toutes, Actives, Terminées, Annulées), deux listes, des messages de liste vide et la mention de la limite de 50 ; un lien dans la barre de navigation, pour les seuls utilisateurs connectés ; redirection vers la connexion pour un visiteur. La page d'une annonce n'affiche plus que les réservations que le backend renvoie, avec un texte adapté pour un tiers. |
| Prérequis absents de l'existant | Aucun bloquant. À noter : la lecture actuelle d'une réservation ne renvoie ni le titre de l'objet ni le nom de l'emprunteur ou du prêteur, et rien ne permet de lister les réservations d'un utilisateur ; ces deux manques font partie de la feature. |

### 6.2. Risques

- **Sécurité** : c'est le cœur de la feature. Il faut fermer **toutes** les lectures de
  réservations, pas seulement la nouvelle page : la consultation par identifiant et la liste,
  avec ou sans filtre par objet. Un oubli laisserait la fuite ouverte par un autre chemin. Le
  nom de l'autre partie n'est montré qu'aux deux personnes du prêt ; aucune adresse e-mail n'est
  exposée.
- **Données existantes** : aucune reprise. Le changement de visibilité s'applique immédiatement
  à toutes les réservations existantes. Des tests existants supposent qu'un utilisateur connecté
  voit toutes les réservations : ils devront être relus et adaptés si leur hypothèse change.
- **Performance** : l'historique lit les réservations d'un utilisateur avec l'objet, l'autre
  partie et l'éventuel avis ; risque de requêtes en cascade (N+1) si ces liens sont chargés un
  par un. Volumes faibles, mais à surveiller.

### 6.3. Taille estimée

**M** : aucune table, mais une règle d'autorisation qui touche toutes les lectures existantes
(risque de régression), une nouvelle lecture enrichie, une nouvelle page et une modification de
la page d'annonce.

## 7. Options et compromis

Une ligne par choix structurant. La colonne « Décision » est remplie par vous, pas par l'agent.

| Question | Option A | Option B | Décision et raison |
|---|---|---|---|
| Comment présenter l'historique ? | Deux listes : « Mes emprunts » et « Mes prêts » | Une seule liste, avec mon rôle sur chaque ligne | **A** : les deux rôles n'appellent pas les mêmes actions (clôturer d'un côté, noter de l'autre). |
| Peut-on agir depuis l'historique ? | Non, lecture seule ; chaque ligne renvoie vers l'annonce | Oui, annuler / clôturer / laisser un avis sur la ligne | **A** : les boutons existent déjà sur l'annonce ; pas de deuxième chemin d'écriture à sécuriser. |
| Quelles réservations afficher ? | Toutes, triées de la plus récente à la plus ancienne | Toutes, avec un filtre par statut | **A et B** : tri du plus récent au plus ancien, et filtre Toutes / Actives / Terminées / Annulées (US-04). |
| Que voit un tiers qui demande la réservation d'un autre ? | Un refus explicite (« vous n'avez pas accès ») | Rien, comme si elle n'existait pas | **A** : cohérent avec les autres refus du projet (accès refusé). |
| Que voit un tiers sur l'annonce d'un objet ? | Aucune réservation | Les créneaux occupés, sans le nom de l'emprunteur | **A** : la disponibilité sur un créneau sera couverte par la feature « recherche par créneau ». |
| Signaler ce qui attend une action ? | Oui : « à clôturer », « avis à laisser » | Non, la page liste seulement | **A** : c'est la moitié du problème posé en section 1. |
| Indicateurs « à clôturer » / « avis à laisser » | Calculés à la lecture | Stockés et mis à jour | **A** : aucune donnée dupliquée à maintenir. |

## 8. MVP et itérations suivantes

- **MVP** : US-01 (voir mes emprunts), US-02 (voir mes prêts), US-03 (protéger la confidentialité
  des réservations), US-04 (filtrer mon historique, limité aux 50 plus récentes).
- **V2** : pagination ; actions directement depuis l'historique ; recherche dans l'historique.
- **Plus tard / backlog** : export ; statistiques ; notifications de prêts à clôturer et d'avis à
  laisser ; créneaux occupés visibles par un tiers (selon ce que donnera la recherche par
  créneau).

## 9. Questions ouvertes

Toutes tranchées le 2026-12-11 :

- **Nombre de lignes** : tant que la pagination est hors périmètre, les 50 plus récentes de
  chaque liste (AC-04.4).
- **Nom affiché de l'autre partie** : le nom d'affichage (`display_name`), jamais l'adresse
  e-mail.
- **Retour après connexion** (AC-01.5) : on réutilise le mécanisme de redirection existant de la
  page de connexion.
