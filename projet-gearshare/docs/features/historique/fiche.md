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

## 5. Hors périmètre

Cette version ne fait **pas**, volontairement :

- les actions directement depuis l'historique (annuler, clôturer, laisser un avis) : la page est
  en lecture seule, chaque ligne renvoie vers l'annonce où se trouvent les boutons ;
- le filtre par statut et la recherche dans l'historique ;
- la pagination avancée (numéros de page, « charger plus ») ;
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
| API (routes, codes de statut) | Une lecture « mes réservations » de l'utilisateur connecté, séparant emprunts et prêts, enrichie de ce que la lecture actuelle ne renvoie pas : le titre de l'objet et le nom de l'autre partie. La consultation d'une réservation par un tiers devient un refus (accès refusé). La liste existante, filtrée ou non par objet, ne renvoie plus que les réservations de l'utilisateur. |
| Autorisation (qui a le droit de quoi) | Historique : utilisateur connecté, sur ses seules réservations. Consultation d'une réservation : emprunteur ou propriétaire de l'objet. L'identité vient toujours du jeton. Les actions existantes (annuler, clôturer, avis) ne changent pas. |
| Frontend (écrans, formulaires) | Une nouvelle page « Mes réservations » avec deux listes et des messages de liste vide ; un lien dans la barre de navigation, pour les seuls utilisateurs connectés ; redirection vers la connexion pour un visiteur. La page d'une annonce n'affiche plus que les réservations que le backend renvoie, avec un texte adapté pour un tiers. |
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
| Comment présenter l'historique ? | Deux listes : « Mes emprunts » et « Mes prêts » | Une seule liste, avec mon rôle sur chaque ligne | |
| Peut-on agir depuis l'historique ? | Non, lecture seule ; chaque ligne renvoie vers l'annonce | Oui, annuler / clôturer / laisser un avis sur la ligne | |
| Quelles réservations afficher ? | Toutes, triées de la plus récente à la plus ancienne | Toutes, avec un filtre par statut | |
| Que voit un tiers qui demande la réservation d'un autre ? | Un refus explicite (« vous n'avez pas accès ») | Rien, comme si elle n'existait pas | |
| Que voit un tiers sur l'annonce d'un objet ? | Aucune réservation | Les créneaux occupés, sans le nom de l'emprunteur | |
| Signaler ce qui attend une action ? | Oui : « à clôturer », « avis à laisser » | Non, la page liste seulement | |
| Indicateurs « à clôturer » / « avis à laisser » | Calculés à la lecture | Stockés et mis à jour | |

## 8. MVP et itérations suivantes

- **MVP** : US-01 (voir mes emprunts), US-02 (voir mes prêts), US-03 (protéger la confidentialité
  des réservations).
- **V2** : filtre par statut ; actions directement depuis l'historique ; pagination.
- **Plus tard / backlog** : export ; statistiques ; notifications de prêts à clôturer et d'avis à
  laisser ; créneaux occupés visibles par un tiers (selon ce que donnera la recherche par
  créneau).

## 9. Questions ouvertes

- **Nombre de lignes** : l'historique affiche-t-il **toutes** les réservations de l'utilisateur,
  ou seulement les N plus récentes (par exemple 50) tant que la pagination est hors périmètre ?
- **Nom affiché de l'autre partie** : le nom d'affichage (`display_name`) suffit-il ? Je propose
  oui, jamais l'adresse e-mail.
- **Retour après connexion** (AC-01.5) : la connexion sait déjà renvoyer vers une page demandée ;
  je propose de réutiliser ce mécanisme. À confirmer.
- **Points à trancher** : la colonne « Décision » de la section 7. Vos réponses en séance
  correspondent à l'option A partout ; il reste à les reporter avec leur raison.
