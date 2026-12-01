"""Point d'entrée de l'API : uvicorn app.main:app"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.errors import register_error_handlers
from app.api.routes import auth, comments, members, projects, roles, tasks, users
from app.core.config import get_settings
from app.core.database import engine, init_db

logger = logging.getLogger("app")

DESCRIPTION = """
API de gestion de projets collaboratifs.

**Pour commencer :** créez un compte avec `POST /signup`, puis cliquez sur **Authorize**
et saisissez votre email dans le champ `username`.

| Action | Propriétaire | Contributeur | Visiteur |
|---|:---:|:---:|:---:|
| Consulter le projet, ses membres, ses tâches et leurs commentaires | ✅ | ✅ | ✅ |
| Modifier le projet, gérer les tâches, commenter | ✅ | ✅ | ❌ |
| Gérer les membres, supprimer le projet | ✅ | ❌ | ❌ |

Si le rôle est insuffisant, l'API renvoie une erreur **403**. Les non-membres reçoivent
une erreur **404**, qui ne révèle pas l'existence du projet.
"""


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    logging.basicConfig(format="%(asctime)s %(levelname)s %(name)s - %(message)s")
    logger.setLevel(settings.log_level)
    if settings.uses_ephemeral_secret:
        logger.warning(
            "COLLAB_SECRET_KEY n'est pas définie : une clé temporaire est utilisée, "
            "les jetons seront invalides après un redémarrage."
        )
    init_db(engine)
    yield
    engine.dispose()


def create_app() -> FastAPI:
    app = FastAPI(
        title="Plateforme de gestion de projets collaboratifs",
        description=DESCRIPTION,
        version="1.0.0",
        lifespan=lifespan,
    )
    register_error_handlers(app)
    for module in (auth, users, roles, projects, members, tasks, comments):
        app.include_router(module.router)
    return app


app = create_app()
