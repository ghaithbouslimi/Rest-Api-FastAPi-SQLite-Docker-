# Plateforme de gestion de projets collaboratifs

API REST de gestion de projets, de tâches et de commentaires, avec authentification JWT et droits d'accès par projet.

**Technologies :** Python 3.12+, FastAPI, SQLAlchemy 2, SQLite, Pydantic 2 et pytest

## Livrables

| Livrable | Emplacement |
|---|---|
| MCD avec cardinalités | [PNG](docs/mcd.png) |
| Rapport d'architecture (1 page) | [PDF](rapport_architecture.pdf) |
| Code source de l'API | [app/](app/) |
| Tests pytest | [tests/](tests/) |
| Complément : diagramme de cas d'utilisation | [PNG](docs/diagramme_cas_utilisation.png) |
| Complément : guide de simulation | [GUIDE_SIMULATION.md](GUIDE_SIMULATION.md) |

## Installation

Prérequis : Python 3.12 ou plus récent. Les commandes sont à exécuter depuis ce dossier.

**Windows (PowerShell)**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

**Linux / macOS**

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
```

Les commandes suivantes sont écrites pour Windows. Sous Linux ou macOS, remplacez `.\.venv\Scripts\python.exe` par `.venv/bin/python`.

Pour lancer l'API sans les tests, `requirements.txt` suffit.

### Configuration (facultative)

L'API démarre sans configuration. Elle utilise alors une clé JWT temporaire : il faut se reconnecter après chaque redémarrage. Pour conserver les sessions, copiez `.env.example` en `.env` et définissez `COLLAB_SECRET_KEY`.

| Variable | Valeur par défaut | Rôle |
|---|---|---|
| `COLLAB_SECRET_KEY` | aléatoire à chaque démarrage | Signature des JWT (32 caractères minimum). **À définir en production et avec plusieurs processus.** |
| `COLLAB_DATABASE_URL` | `sqlite:///./collab.db` | Base de données SQLite |
| `COLLAB_ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Durée de validité d'un jeton |
| `COLLAB_LOG_LEVEL` | `INFO` | Niveau des logs. Les emails simulés sont visibles avec `INFO` ou `DEBUG`. |

## Lancement

```powershell
# Facultatif : ajouter des données de démonstration
.\.venv\Scripts\python.exe -m scripts.seed_demo

.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

La base et ses tables sont créées automatiquement.

- Swagger : <http://127.0.0.1:8000/docs>
- ReDoc : <http://127.0.0.1:8000/redoc>

## Utilisation avec Swagger

Les données de démonstration contiennent un projet et quatre comptes. Leur mot de passe est `Demo1234!` ; ils sont réservés à un usage local.

| Email | Accès au projet |
|---|---|
| `owner@example.com` | Propriétaire |
| `contributor@example.com` | Contributeur |
| `visitor@example.com` | Visiteur |
| `outsider@example.com` | Aucun |

1. Cliquez sur **Authorize**, puis saisissez l'email dans le champ `username` et le mot de passe. Laissez les autres champs vides.
2. Récupérez l'identifiant du projet avec `GET /projects`.
3. Avec `visitor`, essayez `PUT /projects/{project_id}` : l'API renvoie **403**.
4. Avec `outsider`, essayez `GET /projects/{project_id}` : l'API renvoie **404**.
5. Avec `contributor`, commentez une tâche : l'email simulé apparaît dans la console.

Sans les données de démonstration, commencez par créer un compte avec `POST /signup`.

> `POST /login` attend un **formulaire** OAuth2 (`username` et `password`), et non du JSON. Les autres routes utilisent du JSON. Le jeton est à envoyer dans l'en-tête `Authorization: Bearer <jeton>`.

## Routes

Toutes les routes nécessitent un jeton, sauf `/signup` et `/login`. Celles marquées ➕ complètent l'énoncé.

| Méthode | Route | Accès |
|---|---|---|
| POST | `/signup` | Public |
| POST | `/login` | Public |
| GET | `/users` ➕ | Utilisateur connecté (profils sans email) |
| GET | `/users/me` ➕ | Utilisateur connecté |
| GET | `/users/{user_id}` | Utilisateur connecté (profil sans email) |
| GET | `/roles` ➕ | Utilisateur connecté |
| GET | `/projects` | Utilisateur connecté (ses projets uniquement) |
| POST | `/projects` | Utilisateur connecté (il devient propriétaire) |
| GET | `/projects/{project_id}` | Tous les membres |
| PUT | `/projects/{project_id}` | Propriétaire, contributeur |
| DELETE | `/projects/{project_id}` | Propriétaire |
| GET | `/projects/{project_id}/members` ➕ | Tous les membres |
| POST | `/projects/{project_id}/members` ➕ | Propriétaire |
| PUT, DELETE | `/projects/{project_id}/members/{user_id}` ➕ | Propriétaire |
| GET | `/projects/{project_id}/tasks` | Tous les membres |
| POST | `/projects/{project_id}/tasks` | Propriétaire, contributeur |
| GET | `/tasks` ➕ | Utilisateur connecté (tâches de ses projets uniquement) |
| GET | `/tasks/{task_id}` | Tous les membres |
| PUT, DELETE | `/tasks/{task_id}` | Propriétaire, contributeur |
| GET | `/comments` ➕ | Utilisateur connecté (commentaires de ses projets uniquement) |
| GET | `/tasks/{task_id}/comments` | Tous les membres |
| POST | `/tasks/{task_id}/comments` | Propriétaire, contributeur |

« Tous les membres » comprend le propriétaire, les contributeurs et les visiteurs. Les choix concernant les droits sont expliqués dans le [rapport d'architecture](rapport_architecture.pdf).

### Pagination et filtres

Les listes d'utilisateurs, de projets, de tâches et de commentaires acceptent `page` (1 par défaut) et `size` (20 par défaut, 100 maximum). La réponse a la forme `{"items": [...], "total": 42, "page": 1, "size": 20, "pages": 3}`.

| Liste | Filtres (cumulables) |
|---|---|
| Projets | `owner_id` (propriétaire), `user_id` (participant, quel que soit son rôle), `search` (titre) |
| Tâches | `status` (`todo`, `in_progress` ou `done`), `assignee_id`, `search` (titre) |

Exemple : `GET /projects/1/tasks?status=done&page=1&size=10`

La recherche ne tient pas compte de la casse, sauf pour les lettres accentuées (limite de SQLite).

### Erreurs

Toutes les erreurs ont le même format. `details` n'est présent que pour les erreurs de validation.

```json
{
  "error": {
    "code": "validation_error",
    "message": "Données invalides.",
    "details": [{"field": "body.title", "message": "Field required"}]
  }
}
```

| Code HTTP | Signification |
|---|---|
| 401 | Jeton absent, invalide ou expiré, ou identifiants incorrects |
| 403 | Membre du projet dont le rôle est insuffisant |
| 404 | Ressource inexistante ou inaccessible |
| 409 | Conflit (email déjà utilisé, utilisateur déjà membre, etc.) |
| 422 | Données invalides ou règle métier non respectée |

### Notifications simulées

Les emails sont écrits dans les logs avec la mention `[EMAIL SIMULÉ]` dans les cas suivants :

- **Ajout à un projet :** le nouveau membre est prévenu.
- **Assignation d'une tâche :** la personne assignée est prévenue, sauf si elle s'est assignée elle-même.
- **Nouveau commentaire :** le propriétaire et la personne assignée sont prévenus, sauf l'auteur du commentaire.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m pytest --cov --cov-report=term-missing   # avec la couverture
.\.venv\Scripts\python.exe -m ruff check .                             # analyse du code
```

Chaque test utilise sa propre base en mémoire : `collab.db` n'est jamais modifiée.

| Dossier | Contenu |
|---|---|
| `tests/unit/` | Sécurité et JWT, matrice des droits, validation, contraintes de la base, notifications |
| `tests/integration/` | Parcours HTTP, chaque route avec chaque niveau d'accès, filtres, pagination et erreurs |

## Structure

```text
app/
├── main.py         Création de l'application
├── api/            Routes, dépendances (authentification, permissions) et erreurs
├── core/           Configuration, base de données, sécurité et matrice des droits
├── models/         Tables SQLAlchemy
├── schemas/        Validation Pydantic
└── services/       Règles métier, requêtes et notifications
docs/               MCD et diagramme de cas d'utilisation (PNG)
scripts/            Données de démonstration
tests/              Tests unitaires et d'intégration
GUIDE_SIMULATION.md Scénarios de vérification de l'application
```
