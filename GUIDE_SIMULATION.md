# Guide de simulation – Plateforme de gestion de projets collaboratifs

Ce guide permet de vérifier l'ensemble de l'application, étape par étape, par rapport à l'énoncé. Chaque cas indique le compte à utiliser, la requête à envoyer, le résultat attendu et les emails simulés à observer.

| Parcours | Durée indicative | Contenu |
|---|---|---|
| **Complet** | 1 h 30 à 2 h | Sections 2 à 8 |
| **Express** | 15 à 20 min | Sections 2 et 3, puis [section 6](#6-parcours-express) |

## Sommaire

1. [Exigences vérifiées](#1-exigences-vérifiées)
2. [Préparation](#2-préparation)
3. [Mode d'emploi](#3-mode-demploi)
4. [Vérification des livrables](#4-vérification-des-livrables)
5. [Scénarios de simulation](#5-scénarios-de-simulation)
6. [Parcours express](#6-parcours-express)
7. [Tests automatisés](#7-tests-automatisés)
8. [Bilan](#8-bilan)
9. [Problèmes fréquents](#9-problèmes-fréquents)

---

## 1. Exigences vérifiées

| Exigence de l'énoncé | Vérification |
|---|---|
| MCD avec entités, relations et cardinalités | Section 4 |
| Création de compte et connexion JWT | AUTH |
| Gestion des utilisateurs | AUTH, USR |
| Gestion des projets | PRJ, CAS |
| Gestion des tâches (statut, assignation) | TSK, DRT |
| Gestion des commentaires (auteur, texte, date) | COM |
| Droits du propriétaire, des contributeurs et des visiteurs | PRJ, MEM, TSK, COM, DRT |
| Base SQLite avec SQLAlchemy | PER, CAS, section 7 |
| Validation des données avec Pydantic | Cas **422** `validation_error` |
| Gestion des erreurs et accès non autorisés | Cas **401**, **403**, **404**, **405**, **409** et **422** |
| Documentation Swagger | DOC |
| Dépendances FastAPI pour l'authentification et les permissions | Lecture de `app/api/deps.py` ; AUTH, PRJ, MEM, TSK, COM |
| Code modulaire | Section 4 |
| Tests unitaires et d'intégration avec pytest | Section 7 |
| Bonus : pagination | PAG |
| Bonus : filtres avancés | FIL |
| Bonus : notifications simulées | NOT et colonne 📧 des autres scénarios |

**Compléments à l'énoncé :** gestion des membres, profil personnel (`/users/me`) et listes globales (`/users`, `/roles`, `/tasks`, `/comments`).

---

## 2. Préparation

### 2.1 Prérequis

- Python 3.12 ou plus récent
- Windows avec **PowerShell 7** (commande `pwsh`)
- Un navigateur
- Le port 8000 disponible : arrêter toute autre instance de l'API

Toutes les commandes sont à exécuter depuis le dossier `collab-api`.

### 2.2 Installation (la première fois uniquement)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

### 2.3 Démarrage – terminal 1

Ces commandes créent une **nouvelle base** à chaque simulation. C'est indispensable pour obtenir les mêmes identifiants que dans ce guide. La base `collab.db` n'est pas utilisée.

```powershell
$env:COLLAB_DATABASE_URL = "sqlite:///./simulation_$(Get-Date -Format yyyyMMdd_HHmmss).db"
$env:COLLAB_LOG_LEVEL = "INFO"
$env:COLLAB_ACCESS_TOKEN_EXPIRE_MINUTES = "180"
Remove-Item Env:COLLAB_SECRET_KEY -ErrorAction Ignore

.\.venv\Scripts\python.exe -m scripts.seed_demo
.\.venv\Scripts\python.exe -m uvicorn app.main:app
```

Ne pas ajouter `--reload` : un redémarrage automatique rendrait les jetons invalides.

**Contrôles avant de commencer :**

- [ ] `seed_demo` affiche **4** lignes `[EMAIL SIMULÉ]`, puis `Données créées`.
- [ ] `uvicorn` affiche `Application startup complete`.
- [ ] <http://127.0.0.1:8000/docs> affiche Swagger.

L'avertissement sur `COLLAB_SECRET_KEY` est normal : la clé temporaire sert au scénario PER. Si un fichier `.env` définit cette clé, la mettre en commentaire pendant la simulation.

**Garder le terminal 1 visible : c'est là que s'affichent les emails simulés.**

### 2.4 Données de départ

Le mot de passe des quatre comptes est `Demo1234!`.

| Compte | Email | ID | Rôle dans le projet 1 |
|---|---|:-:|---|
| `owner` | `owner@example.com` | 1 | Propriétaire |
| `contributor` | `contributor@example.com` | 2 | Contributeur |
| `visitor` | `visitor@example.com` | 3 | Visiteur |
| `outsider` | `outsider@example.com` | 4 | Aucun (non-membre) |

| Élément | ID | État |
|---|:-:|---|
| Projet « Refonte du site » | 1 | Appartient à `owner` |
| Tâche « Créer la maquette » | 1 | En cours, assignée à `contributor` |
| Tâche « Rédiger les contenus » | 2 | À faire, non assignée |
| Commentaire « Première version prête. » | 1 | Écrit par `contributor` sur la tâche 1 |

---

## 3. Mode d'emploi

### 3.1 Changer de compte dans Swagger

1. Cliquer sur **Authorize**. Si un compte est déjà connecté, cliquer sur **Logout**.
2. Saisir l'**email** dans `username` et le mot de passe dans `password`. Laisser les autres champs vides.
3. Cliquer sur **Authorize**, puis sur **Close**.

Pour un cas dont le compte est « — », se déconnecter avec **Logout**.

### 3.2 Exécuter un cas

1. Se connecter avec le compte indiqué.
2. Ouvrir la route, puis cliquer sur **Try it out**. Dans Swagger, les identifiants apparaissent sous la forme `{project_id}`, `{task_id}` ou `{user_id}`. Par exemple, pour `GET /tasks/1`, ouvrir `GET /tasks/{task_id}` et saisir `1`.
3. Saisir les paramètres. Ceux qui suivent `?` ont leur propre champ ; laisser les autres champs facultatifs vides. **Remplacer tout** l'exemple de corps par celui du tableau.
4. Cliquer sur **Execute**, puis lire **Server response**. Ne pas confondre avec les exemples affichés plus bas.
5. Comparer le code HTTP, la réponse et les emails du terminal 1 avec le résultat attendu.
6. Cocher la case ☐, ou noter l'anomalie dans la [section 8](#8-bilan).

### 3.3 Lire les tableaux

| Élément | Signification |
|---|---|
| **422** `invalid_assignee` | Code HTTP, puis valeur de `error.code` dans la réponse |
| Colonne 📧 | Comptes qui doivent recevoir un email simulé. « — » : **aucun** email ne doit apparaître. |
| 🌐 | À exécuter dans le terminal 2 (section 3.4), car Swagger peut bloquer la requête ou ne pas la proposer |
| `username=…&password=…` | Champs du formulaire `POST /login`, à remplir dans Swagger |

> **Suivre l'ordre des scénarios : les cas dépendent des précédents.** Si un cas est oublié ou exécuté deux fois, repartir de la section 2.3.

### 3.4 Cas 🌐 – terminal 2

Ouvrir un deuxième terminal **PowerShell 7** et exécuter ce bloc une fois :

```powershell
$api = "http://127.0.0.1:8000"
$login = Invoke-RestMethod "$api/login" -Method Post -Body @{ username = "owner@example.com"; password = "Demo1234!" }
$owner = @{ Authorization = "Bearer $($login.access_token)" }

function Show-Api($Method, $Path, $Headers = @{}, $Body = $null) {
    $request = @{ Uri = "$api$Path"; Method = $Method; Headers = $Headers; SkipHttpErrorCheck = $true }
    if ($Body) { $request.Body = $Body; $request.ContentType = "application/json" }
    $response = Invoke-WebRequest @request
    "$($response.StatusCode) $($response.Content)"
}
```

Exécuter ensuite la commande correspondant au cas :

| Cas | Commande |
|---|---|
| AUTH-10 | `Show-Api GET "/projects" @{ Authorization = "Bearer abc" }` |
| USR-06 | `Show-Api GET "/users/0" $owner` |
| PAG-06 | `Show-Api GET "/projects/1/tasks?page=0" $owner` |
| PAG-07 | `Show-Api GET "/projects/1/tasks?size=101" $owner` |
| FIL-09 | `Show-Api GET "/projects/1/tasks?status=inconnu" $owner` |
| ERR-01 | `Show-Api POST "/projects" $owner "{invalide"` |
| ERR-02 | `Show-Api GET "/inconnu"` |
| ERR-03 | `Show-Api PATCH "/projects"` |

---

## 4. Vérification des livrables

| Livrable | Emplacement | À vérifier | ✔ |
|---|---|---|:-:|
| MCD | [docs/mcd.png](docs/mcd.png) | 5 entités (Utilisateur, Projet, Tâche, Commentaire, Rôle), 6 associations et cardinalités lisibles | ☐ |
| Code source | [app/](app/) | Séparation entre `api`, `services`, `schemas`, `models` et `core` | ☐ |
| README | [README.md](README.md) | Instructions d'installation et d'utilisation | ☐ |
| Tests | [tests/](tests/) | Dossiers `unit` et `integration` | ☐ |
| Rapport | [rapport_architecture.pdf](rapport_architecture.pdf) | Une page maximum et contenu à jour | ☐ |

**Relations à retrouver dans le MCD :**

- [ ] Un projet appartient à un seul propriétaire : `PROJET 1,1 – POSSÉDER – 0,n UTILISATEUR`.
- [ ] Un projet peut avoir plusieurs membres, chacun avec un rôle : `PARTICIPER` relie UTILISATEUR, PROJET et RÔLE.
- [ ] Une tâche appartient à un seul projet : `TÂCHE 1,1 – CONTENIR – 0,n PROJET`.
- [ ] Une tâche est assignée à une personne au maximum : `TÂCHE 0,1 – ASSIGNER – 0,n UTILISATEUR`.
- [ ] Une tâche peut avoir plusieurs commentaires : `TÂCHE 0,n – CONCERNER – 1,1 COMMENTAIRE`.
- [ ] Un commentaire a un seul auteur : `COMMENTAIRE 1,1 – RÉDIGER – 0,n UTILISATEUR`.

---

## 5. Scénarios de simulation

### DOC – Documentation

**Objectif :** vérifier que la documentation est générée automatiquement. Ouvrir ces adresses dans le navigateur, après `http://127.0.0.1:8000`.

| N° | Compte | Requête | Corps | Résultat attendu | 📧 | ✔ |
|---|---|---|---|---|---|:-:|
| DOC-01 | — | `GET /docs` | — | **200** – Swagger s'affiche, avec le bouton **Authorize** | — | ☐ |
| DOC-02 | — | `GET /redoc` | — | **200** – ReDoc s'affiche | — | ☐ |
| DOC-03 | — | `GET /openapi.json` | — | **200** – description de l'API au format JSON | — | ☐ |

### AUTH – Inscription et connexion

**Objectif :** vérifier la création de compte, la connexion JWT et la protection des routes.

| N° | Compte | Requête | Corps | Résultat attendu | 📧 | ✔ |
|---|---|---|---|---|---|:-:|
| AUTH-01 | — | `POST /signup` | `{"email":"alice@example.com","full_name":"Alice","password":"motdepasse123"}` | **201** – ID 5, sans mot de passe dans la réponse | — | ☐ |
| AUTH-02 | — | `POST /signup` | `{"email":"ALICE@example.com","full_name":"Alice","password":"motdepasse123"}` | **409** `email_already_used` – majuscules et minuscules sont équivalentes | — | ☐ |
| AUTH-03 | — | `POST /signup` | `{"email":"alice","full_name":"Alice","password":"motdepasse123"}` | **422** `validation_error` – email invalide | — | ☐ |
| AUTH-04 | — | `POST /signup` | `{"email":"bob@example.com","full_name":"Bob","password":"123"}` | **422** `validation_error` – mot de passe trop court, absent de la réponse | — | ☐ |
| AUTH-05 | — | `POST /signup` | `{"email":"bob@example.com","full_name":"Bob","password":"motdepasse123","is_admin":true}` | **422** `validation_error` – champ inconnu refusé | — | ☐ |
| AUTH-06 | — | `POST /login` | `username=alice@example.com&password=motdepasse123` | **200** – `access_token` présent et `token_type: bearer` | — | ☐ |
| AUTH-07 | — | `POST /login` | `username=alice@example.com&password=mauvais` | **401** `invalid_credentials` | — | ☐ |
| AUTH-08 | — | `POST /login` | `username=inconnu@example.com&password=mauvais` | **401** `invalid_credentials` – même réponse que AUTH-07 | — | ☐ |
| AUTH-09 | — | `GET /projects` | — | **401** `unauthorized` – connexion obligatoire | — | ☐ |
| AUTH-10 🌐 | faux jeton | `GET /projects` | — | **401** `invalid_token` | — | ☐ |

### USR – Utilisateurs et rôles

**Objectif :** vérifier l'accès aux profils et la confidentialité des emails.

| N° | Compte | Requête | Corps | Résultat attendu | 📧 | ✔ |
|---|---|---|---|---|---|:-:|
| USR-01 | owner | `GET /users/me` | — | **200** – profil personnel, **avec** l'email | — | ☐ |
| USR-02 | owner | `GET /users/2` | — | **200** – profil de Karim, **sans** l'email | — | ☐ |
| USR-03 | owner | `GET /users` | — | **200** – 5 utilisateurs, sans aucun email | — | ☐ |
| USR-04 | owner | `GET /roles` | — | **200** – 3 rôles : `contributor`, `owner` et `visitor` | — | ☐ |
| USR-05 | owner | `GET /users/999` | — | **404** `user_not_found` | — | ☐ |
| USR-06 🌐 | owner | `GET /users/0` | — | **422** `validation_error` – identifiant invalide | — | ☐ |

### PRJ – Projets

**Objectif :** vérifier la gestion des projets et les droits de chaque rôle.

| N° | Compte | Requête | Corps | Résultat attendu | 📧 | ✔ |
|---|---|---|---|---|---|:-:|
| PRJ-01 | owner | `GET /projects` | — | **200** – projet 1 uniquement | — | ☐ |
| PRJ-02 | outsider | `GET /projects` | — | **200** – liste vide | — | ☐ |
| PRJ-03 | owner | `POST /projects` | `{"title":"Projet test","description":"Projet temporaire"}` | **201** – ID 2, `created_at` renseigné et `my_role: owner` | — | ☐ |
| PRJ-04 | owner | `POST /projects` | `{"title":"   "}` | **422** `validation_error` – titre vide | — | ☐ |
| PRJ-05 | visitor | `GET /projects/1` | — | **200** – `my_role: visitor` | — | ☐ |
| PRJ-06 | outsider | `GET /projects/1` | — | **404** `project_not_found` – existence du projet masquée | — | ☐ |
| PRJ-07 | contributor | `PUT /projects/1` | `{"title":"Refonte du site v2","description":"Modifié"}` | **200** – projet modifié | — | ☐ |
| PRJ-08 | visitor | `PUT /projects/1` | `{"title":"Interdit","description":null}` | **403** `forbidden` – lecture seule | — | ☐ |
| PRJ-09 | outsider | `PUT /projects/1` | `{"title":"Interdit","description":null}` | **404** `project_not_found` | — | ☐ |
| PRJ-10 | owner | `PUT /projects/1` | `{"title":"Titre seul"}` | **422** `validation_error` – `description` est obligatoire | — | ☐ |
| PRJ-11 | owner | `GET /projects/1` | — | **200** – toujours « Refonte du site v2 » et « Modifié » : les refus n'ont rien changé | — | ☐ |
| PRJ-12 | contributor | `DELETE /projects/1` | — | **403** `forbidden` – réservé au propriétaire | — | ☐ |
| PRJ-13 | owner | `DELETE /projects/2` | — | **204** – réponse vide | — | ☐ |
| PRJ-14 | owner | `GET /projects/2` | — | **404** `project_not_found` – projet supprimé | — | ☐ |

### MEM – Membres et attribution des rôles

**Objectif :** vérifier que seul le propriétaire gère les membres et que les changements s'appliquent immédiatement.

| N° | Compte | Requête | Corps | Résultat attendu | 📧 | ✔ |
|---|---|---|---|---|---|:-:|
| MEM-01 | visitor | `GET /projects/1/members` | — | **200** – 3 personnes, propriétaire en premier | — | ☐ |
| MEM-02 | contributor | `POST /projects/1/members` | `{"email":"outsider@example.com","role":"visitor"}` | **403** `forbidden` | — | ☐ |
| MEM-03 | owner | `POST /projects/1/members` | `{"email":"outsider@example.com","role":"visitor"}` | **201** – membre ajouté | outsider | ☐ |
| MEM-04 | outsider | `GET /projects/1` | — | **200** – `my_role: visitor`, accès immédiat | — | ☐ |
| MEM-05 | owner | `POST /projects/1/members` | `{"email":"outsider@example.com","role":"visitor"}` | **409** `already_member` | — | ☐ |
| MEM-06 | owner | `POST /projects/1/members` | `{"email":"owner@example.com","role":"visitor"}` | **409** `already_owner` | — | ☐ |
| MEM-07 | owner | `POST /projects/1/members` | `{"email":"inconnu@example.com","role":"visitor"}` | **404** `user_not_found` | — | ☐ |
| MEM-08 | owner | `POST /projects/1/members` | `{"email":"alice@example.com","role":"owner"}` | **422** `validation_error` – le rôle `owner` ne peut pas être attribué | — | ☐ |
| MEM-09 | owner | `PUT /projects/1/members/4` | `{"role":"contributor"}` | **200** – `role: contributor` | — | ☐ |
| MEM-10 | owner | `PUT /projects/1/members/1` | `{"role":"visitor"}` | **404** `member_not_found` – le rôle du propriétaire ne peut pas être modifié | — | ☐ |
| MEM-11 | owner | `DELETE /projects/1/members/4` | — | **204** – membre retiré | — | ☐ |
| MEM-12 | outsider | `GET /projects/1` | — | **404** `project_not_found` – accès retiré immédiatement | — | ☐ |

### TSK – Tâches

**Objectif :** vérifier la gestion des tâches, les statuts, l'assignation et les droits.

| N° | Compte | Requête | Corps | Résultat attendu | 📧 | ✔ |
|---|---|---|---|---|---|:-:|
| TSK-01 | visitor | `GET /projects/1/tasks` | — | **200** – 2 tâches | — | ☐ |
| TSK-02 | visitor | `GET /tasks/1` | — | **200** – statut `in_progress`, assignée à Karim (ID 2) | — | ☐ |
| TSK-03 | contributor | `POST /projects/1/tasks` | `{"title":"Tester l'API","assignee_id":1}` | **201** – ID 3, statut `todo` par défaut | owner | ☐ |
| TSK-04 | visitor | `POST /projects/1/tasks` | `{"title":"Interdit"}` | **403** `forbidden` | — | ☐ |
| TSK-05 | outsider | `POST /projects/1/tasks` | `{"title":"Interdit"}` | **404** `project_not_found` | — | ☐ |
| TSK-06 | owner | `POST /projects/1/tasks` | `{"title":"Test","status":"archived"}` | **422** `validation_error` – statut inconnu | — | ☐ |
| TSK-07 | owner | `POST /projects/1/tasks` | `{"title":"Test","assignee_id":3}` | **422** `invalid_assignee` – un visiteur ne peut pas être assigné | — | ☐ |
| TSK-08 | owner | `POST /projects/1/tasks` | `{"title":"Test","assignee_id":4}` | **422** `invalid_assignee` – un non-membre non plus | — | ☐ |
| TSK-09 | contributor | `PUT /tasks/2` | `{"title":"Rédiger les contenus","description":"Terminé","status":"done","assignee_id":null}` | **200** – statut `done` | — | ☐ |
| TSK-10 | owner | `PUT /tasks/2` | `{"title":"Test","status":"todo"}` | **422** `validation_error` – champs manquants | — | ☐ |
| TSK-11 | owner | `GET /tasks/2` | — | **200** – toujours `done` et « Terminé » : le refus n'a rien changé | — | ☐ |
| TSK-12 | outsider | `GET /tasks/1` | — | **404** `task_not_found` | — | ☐ |
| TSK-13 | visitor | `DELETE /tasks/3` | — | **403** `forbidden` | — | ☐ |
| TSK-14 | contributor | `DELETE /tasks/3` | — | **204** – réponse vide | — | ☐ |
| TSK-15 | owner | `GET /tasks/3` | — | **404** `task_not_found` – tâche supprimée | — | ☐ |
| TSK-16 | visitor | `GET /tasks` | — | **200** – 2 tâches : celles de ses projets | — | ☐ |
| TSK-17 | outsider | `GET /tasks` | — | **200** – liste vide | — | ☐ |

### COM – Commentaires

**Objectif :** vérifier les commentaires, leur auteur, leur date et les droits.

| N° | Compte | Requête | Corps | Résultat attendu | 📧 | ✔ |
|---|---|---|---|---|---|:-:|
| COM-01 | visitor | `GET /tasks/1/comments` | — | **200** – 1 commentaire, avec son auteur, son texte et sa date | — | ☐ |
| COM-02 | contributor | `POST /tasks/1/comments` | `{"text":"Maquette terminée"}` | **201** – l'auteur est Karim (ID 2) | owner | ☐ |
| COM-03 | owner | `POST /tasks/1/comments` | `{"text":"Merci"}` | **201** – l'auteur est Olivia (ID 1) | contributor | ☐ |
| COM-04 | visitor | `POST /tasks/1/comments` | `{"text":"Interdit"}` | **403** `forbidden` | — | ☐ |
| COM-05 | outsider | `POST /tasks/1/comments` | `{"text":"Interdit"}` | **404** `task_not_found` | — | ☐ |
| COM-06 | owner | `POST /tasks/1/comments` | `{"text":"   "}` | **422** `validation_error` – texte vide | — | ☐ |
| COM-07 | visitor | `GET /comments` | — | **200** – 3 commentaires : ceux de ses projets | — | ☐ |
| COM-08 | outsider | `GET /comments` | — | **200** – liste vide | — | ☐ |

### PAG – Pagination (bonus)

**Objectif :** vérifier le découpage en pages et les limites. Par défaut, `page=1` et `size=20` ; `size` est limité à 100.

| N° | Compte | Requête | Corps | Résultat attendu | 📧 | ✔ |
|---|---|---|---|---|---|:-:|
| PAG-01 | owner | `GET /projects/1/tasks?page=1&size=1` | — | **200** – tâche 1, `total: 2`, `pages: 2` | — | ☐ |
| PAG-02 | owner | `GET /projects/1/tasks?page=2&size=1` | — | **200** – tâche 2 : ni doublon ni oubli | — | ☐ |
| PAG-03 | owner | `GET /tasks/1/comments?page=2&size=2` | — | **200** – 1 commentaire, `total: 3`, `pages: 2` | — | ☐ |
| PAG-04 | owner | `GET /users?page=2&size=2` | — | **200** – utilisateurs 3 et 4, `total: 5`, `pages: 3` | — | ☐ |
| PAG-05 | owner | `GET /projects?page=99` | — | **200** – liste vide, `total: 1` | — | ☐ |
| PAG-06 🌐 | owner | `GET /projects/1/tasks?page=0` | — | **422** `validation_error` | — | ☐ |
| PAG-07 🌐 | owner | `GET /projects/1/tasks?size=101` | — | **422** `validation_error` | — | ☐ |

### FIL – Filtres avancés (bonus)

**Objectif :** vérifier les filtres, leur combinaison et la protection des projets privés.

| N° | Compte | Requête | Corps | Résultat attendu | 📧 | ✔ |
|---|---|---|---|---|---|:-:|
| FIL-01 | owner | `GET /projects/1/tasks?status=done` | — | **200** – tâche 2 uniquement | — | ☐ |
| FIL-02 | owner | `GET /projects/1/tasks?assignee_id=2` | — | **200** – tâche 1 uniquement | — | ☐ |
| FIL-03 | owner | `GET /projects/1/tasks?search=MAQUETTE` | — | **200** – tâche 1 : majuscules et minuscules sont équivalentes | — | ☐ |
| FIL-04 | owner | `GET /projects/1/tasks?status=done&assignee_id=2` | — | **200** – liste vide : les filtres se combinent | — | ☐ |
| FIL-05 | visitor | `GET /tasks?status=in_progress` | — | **200** – tâche 1 uniquement | — | ☐ |
| FIL-06 | contributor | `GET /projects?owner_id=1` | — | **200** – projet 1 (filtre par propriétaire) | — | ☐ |
| FIL-07 | owner | `GET /projects?user_id=3&search=refonte` | — | **200** – projet 1 (filtres par participant et par titre) | — | ☐ |
| FIL-08 | outsider | `GET /projects?user_id=1` | — | **200** – liste vide : les projets privés restent masqués | — | ☐ |
| FIL-09 🌐 | owner | `GET /projects/1/tasks?status=inconnu` | — | **422** `validation_error` | — | ☐ |

### NOT – Notifications par email simulé (bonus)

**Objectif :** vérifier qui est notifié, et qui ne doit pas l'être. Les emails ne sont pas réellement envoyés : ils s'affichent dans le **terminal 1**, par exemple :

```text
2026-11-30 13:52:30,196 INFO app.notifications - [EMAIL SIMULÉ] à=contributor@example.com objet='Tâche assignée : « Tester les emails »' message='Olivia Propriétaire vous a assigné cette tâche.'
```

| Événement | Destinataire |
|---|---|
| Ajout d'un membre | Le nouveau membre |
| Nouvelle assignation d'une tâche | La personne assignée, sauf si elle s'assigne elle-même la tâche |
| Nouveau commentaire | Le propriétaire et la personne assignée, sauf l'auteur et sans doublon |

**Méthode :** avant chaque cas, appuyer plusieurs fois sur **Entrée** dans le terminal 1 pour séparer les messages. Après la requête, vérifier le **nombre** de lignes `[EMAIL SIMULÉ]`, ainsi que le destinataire (`à=`), l'objet et le message.

| N° | Compte | Requête | Corps | Résultat attendu | 📧 | ✔ |
|---|---|---|---|---|---|:-:|
| NOT-01 | owner | `POST /projects/1/members` | `{"email":"outsider@example.com","role":"visitor"}` | **201** – objet : « Ajout au projet » | outsider | ☐ |
| NOT-02 | owner | `POST /projects/1/tasks` | `{"title":"Tester les emails","assignee_id":2}` | **201** – ID 3 (SQLite réutilise l'ID libéré), objet : « Tâche assignée » | contributor | ☐ |
| NOT-03 | contributor | `PUT /tasks/3` | `{"title":"Tester les emails","description":null,"status":"todo","assignee_id":1}` | **200** – la personne assignée change, objet : « Tâche assignée » | owner | ☐ |
| NOT-04 | contributor | `PUT /tasks/3` | `{"title":"Tester les emails","description":null,"status":"in_progress","assignee_id":1}` | **200** – la personne assignée ne change pas | — | ☐ |
| NOT-05 | owner | `PUT /tasks/3` | `{"title":"Tester les emails","description":null,"status":"in_progress","assignee_id":null}` | **200** – tâche désassignée | — | ☐ |
| NOT-06 | owner | `POST /projects/1/tasks` | `{"title":"Ma tâche","assignee_id":1}` | **201** – ID 4, le propriétaire s'assigne la tâche | — | ☐ |
| NOT-07 | contributor | `POST /tasks/1/comments` | `{"text":"Une question"}` | **201** – l'auteur est la personne assignée : seul le propriétaire est notifié, objet : « Nouveau commentaire » | owner | ☐ |
| NOT-08 | owner | `POST /tasks/1/comments` | `{"text":"Ma réponse"}` | **201** – l'auteur est le propriétaire : seule la personne assignée est notifiée | contributor | ☐ |
| NOT-09 | contributor | `POST /tasks/4/comments` | `{"text":"Pour information"}` | **201** – le propriétaire est aussi la personne assignée : **un seul** email | owner | ☐ |
| NOT-10 | owner | `PUT /projects/1/members/4` | `{"role":"contributor"}` | **200** – un changement de rôle n'envoie pas d'email | — | ☐ |
| NOT-11 | outsider | `POST /tasks/1/comments` | `{"text":"Je peux aider"}` | **201** – l'auteur n'est ni propriétaire ni assigné : **deux** emails | owner, contributor | ☐ |
| NOT-12 | visitor | `POST /tasks/1/comments` | `{"text":"Interdit"}` | **403** `forbidden` – action refusée | — | ☐ |
| NOT-13 | owner | `POST /projects/1/tasks` | `{"title":"Refusée","assignee_id":3}` | **422** `invalid_assignee` – action refusée | — | ☐ |
| NOT-14 | owner | `DELETE /projects/1/members/4` | — | **204** – le retrait d'un membre n'envoie pas d'email | — | ☐ |

### DRT – Perte de droits et désassignation

**Objectif :** vérifier qu'un changement de rôle s'applique immédiatement et que les tâches sont désassignées.

Pour vérifier DRT-04 **avec l'ancien jeton**, utiliser deux navigateurs (ou une fenêtre privée). Avant DRT-01, se connecter comme `owner` dans l'un et comme `contributor` dans l'autre, puis ne plus changer de compte jusqu'à la fin du scénario.

| N° | Compte | Requête | Corps | Résultat attendu | 📧 | ✔ |
|---|---|---|---|---|---|:-:|
| DRT-01 | owner | `GET /tasks/1` | — | **200** – assignée à Karim (ID 2) | — | ☐ |
| DRT-02 | owner | `PUT /projects/1/members/2` | `{"role":"visitor"}` | **200** – le contributeur devient visiteur | — | ☐ |
| DRT-03 | owner | `GET /tasks/1` | — | **200** – `assignee: null`, désassignation automatique | — | ☐ |
| DRT-04 | contributor | `POST /projects/1/tasks` | `{"title":"Interdit"}` | **403** `forbidden` – avec le jeton obtenu **avant** le changement | — | ☐ |
| DRT-05 | owner | `PUT /projects/1/members/2` | `{"role":"contributor"}` | **200** – il redevient contributeur | — | ☐ |
| DRT-06 | owner | `GET /tasks/1` | — | **200** – toujours `assignee: null`, sans réassignation automatique | — | ☐ |
| DRT-07 | owner | `PUT /tasks/1` | `{"title":"Créer la maquette","description":null,"status":"in_progress","assignee_id":2}` | **200** – réassignée à Karim (ID 2) | contributor | ☐ |
| DRT-08 | owner | `DELETE /projects/1/members/2` | — | **204** – contributeur retiré du projet | — | ☐ |
| DRT-09 | owner | `GET /tasks/1` | — | **200** – `assignee: null` | — | ☐ |
| DRT-10 | contributor | `GET /projects/1` | — | **404** `project_not_found` – accès retiré immédiatement | — | ☐ |
| DRT-11 | contributor | `GET /comments` | — | **200** – liste vide : même ses propres commentaires ne sont plus visibles | — | ☐ |

### ERR – Erreurs techniques

**Objectif :** vérifier que toutes ces erreurs ont le même format : `{"error": {"code": "...", "message": "..."}}`. Une erreur de validation contient aussi `details`.

| N° | Compte | Requête | Corps | Résultat attendu | 📧 | ✔ |
|---|---|---|---|---|---|:-:|
| ERR-01 🌐 | owner | `POST /projects` | `{invalide` | **422** `validation_error` – JSON mal formé | — | ☐ |
| ERR-02 🌐 | — | `GET /inconnu` | — | **404** `not_found` – route inexistante | — | ☐ |
| ERR-03 🌐 | — | `PATCH /projects` | — | **405** `method_not_allowed` | — | ☐ |

### PER – Conservation des données

**Objectif :** vérifier que les données sont conservées dans SQLite après un redémarrage.

1. Se connecter comme `owner` dans Swagger. **Ne pas recharger la page.**
2. Dans le terminal 1, arrêter l'API avec **Ctrl+C**.
3. **Dans ce même terminal**, relancer uniquement l'API, sans exécuter `seed_demo` :

   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn app.main:app
   ```

4. Exécuter PER-01 sans se reconnecter.
5. Se reconnecter comme `owner`, puis exécuter PER-02 et PER-03.

| N° | Compte | Requête | Corps | Résultat attendu | 📧 | ✔ |
|---|---|---|---|---|---|:-:|
| PER-01 | ancien jeton | `GET /projects/1` | — | **401** `invalid_token` – la clé temporaire a changé | — | ☐ |
| PER-02 | owner | `GET /projects/1` | — | **200** – « Refonte du site v2 » est conservé | — | ☐ |
| PER-03 | owner | `GET /projects/1/tasks` | — | **200** – 4 tâches conservées | — | ☐ |

Si `COLLAB_SECRET_KEY` est définie avec la même valeur au redémarrage, le jeton reste valable jusqu'à son expiration : PER-01 renvoie alors **200**. C'est la configuration à utiliser en production.

### CAS – Suppression en cascade

**Objectif :** vérifier que la suppression d'un projet supprime aussi son contenu. **À exécuter en dernier.**

| N° | Compte | Requête | Corps | Résultat attendu | 📧 | ✔ |
|---|---|---|---|---|---|:-:|
| CAS-01 | owner | `DELETE /projects/1` | — | **204** – réponse vide | — | ☐ |
| CAS-02 | owner | `GET /tasks/1` | — | **404** `task_not_found` | — | ☐ |
| CAS-03 | owner | `GET /projects/1/members` | — | **404** `project_not_found` | — | ☐ |
| CAS-04 | visitor | `GET /projects` | — | **200** – liste vide | — | ☐ |

Le test automatisé `test_delete_project_cascades` vérifie directement en base que le projet, ses membres, ses tâches et ses commentaires sont supprimés.

---

## 6. Parcours express

Repartir d'une **nouvelle base** (section 2.3), puis exécuter ces cas dans l'ordre :

`DOC-01` → `AUTH-01` → `AUTH-07` → `AUTH-09` → `PRJ-05` → `PRJ-06` → `PRJ-08` → `MEM-03` → `MEM-04` → `TSK-07` → `FIL-02` → `PAG-01` → `COM-02` → `COM-03` → `DRT-01` → `DRT-02` → `DRT-03` → `DRT-04` → `CAS-01` → `CAS-02`

| Étape | Message à présenter |
|---|---|
| DOC, AUTH | « L'API est documentée et protégée par JWT. » |
| PRJ | « Le visiteur peut consulter le projet, mais pas le modifier. Le non-membre ne sait pas qu'il existe. » |
| MEM | « Le propriétaire ajoute un membre : un email simulé s'affiche et l'accès est immédiat. » |
| TSK, FIL, PAG | « Une tâche ne peut pas être assignée à un visiteur. Les listes sont filtrées et paginées. » |
| COM | « Les commentaires notifient les bonnes personnes, mais jamais leur auteur. » |
| DRT | « Lorsqu'un contributeur devient visiteur, il perd ses droits immédiatement et il est désassigné de ses tâches dans ce projet. » |
| CAS | « La suppression d'un projet supprime aussi ses tâches. » |

---

## 7. Tests automatisés

Ces commandes sont à exécuter dans un nouveau terminal. Chaque test qui utilise la base a sa propre base en mémoire : les données de la simulation ne sont pas modifiées.

| Vérification | Commande | Résultat attendu | ✔ |
|---|---|---|:-:|
| Tous les tests | `.\.venv\Scripts\python.exe -m pytest` | Aucun échec (**194 tests réussis** à la rédaction de ce guide) | ☐ |
| Notifications | `.\.venv\Scripts\python.exe -m pytest -v -k "notif or simulated_email"` | **6 tests réussis** | ☐ |
| Droits d'accès | `.\.venv\Scripts\python.exe -m pytest -v -k "access_matrix"` | **56 tests réussis** (14 opérations × 4 niveaux d'accès) | ☐ |
| Jetons expirés ou falsifiés | `.\.venv\Scripts\python.exe -m pytest -v tests/unit/test_security.py` | Aucun échec | ☐ |
| Couverture du code | `.\.venv\Scripts\python.exe -m pytest --cov --cov-report=term-missing` | Aucun échec et taux de couverture affiché | ☐ |
| Analyse du code | `.\.venv\Scripts\python.exe -m ruff check .` | `All checks passed!` | ☐ |

---

## 8. Bilan

| Information | Valeur |
|---|---|
| Date | |
| Nom du testeur ou de la testeuse | |
| Parcours (complet ou express) | |

### Résultats du parcours complet

| Scénario | Cas prévus | Réussis | Échoués |
|---|:-:|:-:|:-:|
| DOC – Documentation | 3 | | |
| AUTH – Inscription et connexion | 10 | | |
| USR – Utilisateurs et rôles | 6 | | |
| PRJ – Projets | 14 | | |
| MEM – Membres | 12 | | |
| TSK – Tâches | 17 | | |
| COM – Commentaires | 8 | | |
| PAG – Pagination | 7 | | |
| FIL – Filtres | 9 | | |
| NOT – Notifications | 14 | | |
| DRT – Perte de droits | 11 | | |
| ERR – Erreurs techniques | 3 | | |
| PER – Conservation des données | 3 | | |
| CAS – Suppression en cascade | 4 | | |
| **Total** | **121** | | |

Le parcours express compte **20 cas**.

### Anomalies

| N° du cas | Résultat attendu | Résultat obtenu | Gravité | Corrigée |
|---|---|---|---|:-:|
| | | | | ☐ |
| | | | | ☐ |

| Gravité | Définition |
|---|---|
| **Bloquante** | Accès non autorisé, perte de données, erreur 500 ou fonction obligatoire inutilisable |
| **Majeure** | Règle métier non respectée, mauvais code HTTP, ou email manquant, en trop ou envoyé à la mauvaise personne |
| **Mineure** | Erreur de texte ou de présentation, sans effet sur le fonctionnement |

### Décision

- [ ] **Validée :** parcours complet terminé, livrables conformes, aucune anomalie bloquante ou majeure et aucun échec dans les tests automatisés.
- [ ] **Validée avec réserves :** mêmes conditions, avec des anomalies mineures à corriger.
- [ ] **Refusée :** au moins une de ces conditions n'est pas remplie.

Le parcours express sert à présenter l'application. Il ne suffit pas pour la valider.

### Nettoyage

1. Arrêter l'API avec **Ctrl+C**, puis fermer les terminaux pour supprimer les variables temporaires.
2. Afficher les bases de simulation, puis supprimer manuellement celles qui ne sont plus utiles. **Ne pas supprimer `collab.db`.**

   ```powershell
   Get-ChildItem simulation_*.db
   ```

3. Si `COLLAB_SECRET_KEY` a été mise en commentaire dans `.env`, la réactiver.

---

## 9. Problèmes fréquents

| Problème | Solution |
|---|---|
| Les identifiants ne correspondent pas | La base n'est pas neuve, ou un cas a été oublié ou répété. Repartir de la section 2.3. |
| `Les données de démonstration existent déjà` | Exécuter à nouveau **toutes** les commandes de la section 2.3, y compris celle qui définit `COLLAB_DATABASE_URL`. |
| Le port 8000 est déjà utilisé | Arrêter l'autre instance de l'API avec **Ctrl+C**. |
| Erreur **401** inattendue | Se reconnecter. Le jeton est absent, expiré ou antérieur à un redémarrage. Pour les cas 🌐, exécuter à nouveau le bloc de la section 3.4. |
| Swagger n'envoie pas la requête | Vérifier les champs. Pour un cas 🌐, utiliser le terminal 2. |
| `SkipHttpErrorCheck` n'est pas reconnu | Le terminal utilise Windows PowerShell 5. Ouvrir PowerShell 7 avec `pwsh`. |
| Aucun email ne s'affiche | Regarder le terminal d'`uvicorn` et vérifier que `COLLAB_LOG_LEVEL` vaut `INFO` ou `DEBUG`. Vérifier aussi que la colonne 📧 n'indique pas « — ». |
| `No module named ...` | Utiliser `.\.venv\Scripts\python.exe`, et non `python`. Si l'erreur persiste, refaire l'installation (section 2.2). |
