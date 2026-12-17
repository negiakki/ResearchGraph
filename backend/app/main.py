import logging
import sqlite3
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.exploration import router as exploration_router
from app.api.health import router as health_router
from app.core.config import Settings
from app.db.database import initialize_database
from app.db.papers import PaperRepository
from app.services.embeddings.bharatgen import BharatGenProvider, EmbeddingError
from app.services.embeddings.local import MODELS, LocalProvider
from app.services.search.query_cache import QueryCache, QueryEmbeddings, SearchUnavailable
from app.services.search.retrieval import PaperNotFound, Retrieval

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings if settings is not None else Settings()

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        if settings.embedding_backend == "local":
            model = MODELS.get(settings.local_model)
            if model is None:
                raise ValueError("LOCAL_MODEL must be e5-small, e5-base, or bge-m3")
            path = settings.local_data_dir / "papers.sqlite3"
            if not path.is_file():
                raise RuntimeError("Prepare a local corpus before starting ResearchGraph")
            try:
                local = LocalProvider(model, settings.local_model_root, settings.local_threads)
            except EmbeddingError as error:
                logger.warning("%s", error)
                local = None
            application.state.retrieval = Retrieval(
                PaperRepository(path), settings.local_data_dir / "vector-index.npz",
                QueryEmbeddings(local, None, model_id=model.model_id, dimension=model.dimension,
                                embedding_space=model.metadata),
                graph_min_similarity=model.graph_threshold,
                offline_inference=local is not None,
            )
            yield
            return
        initialize_database(settings.database_path)
        cache = None
        if settings.query_cache_enabled:
            try:
                if settings.query_cache_path in (settings.database_path, settings.vector_index_path):
                    raise ValueError("Use a separate query cache path")
                cache = QueryCache(settings.query_cache_path)
            except (OSError, ValueError, sqlite3.Error):
                logger.warning("The optional query embedding cache could not initialize")
        async with httpx.AsyncClient() as client:
            try:
                provider = BharatGenProvider(settings, client)
            except EmbeddingError:
                provider = None
            application.state.retrieval = Retrieval(
                PaperRepository(settings.database_path), settings.vector_index_path,
                QueryEmbeddings(provider, cache),
            )
            yield

    application = FastAPI(title="ResearchGraph", version="0.3.0", lifespan=lifespan)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )
    application.include_router(health_router)
    application.include_router(exploration_router)

    @application.exception_handler(PaperNotFound)
    async def paper_not_found(_: Request, error: PaperNotFound) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": str(error)})

    @application.exception_handler(SearchUnavailable)
    async def search_unavailable(_: Request, error: SearchUnavailable) -> JSONResponse:
        return JSONResponse(status_code=503, content={"detail": str(error)})

    return application


app = create_app()
