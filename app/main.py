import hmac
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, HTTPException, Request, status
from psycopg_pool import AsyncConnectionPool

from app.config import Principal, RuntimeConfig, Settings
from app.models import AnswerRequest, AnswerResponse, Event
from app.service import EventConflict, answer_question, ingest_event


def create_app(config: RuntimeConfig | None = None) -> FastAPI:
    runtime = config or RuntimeConfig.from_settings(Settings())

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        pool = AsyncConnectionPool(
            runtime.database_url,
            min_size=runtime.pool_min_size,
            max_size=runtime.pool_max_size,
            open=False,
        )
        await pool.open(wait=True)
        app.state.pool = pool
        try:
            yield
        finally:
            await pool.close()

    app = FastAPI(title="Synq procurement evidence pilot", version="0.1.0", lifespan=lifespan)

    def authenticate(authorization: str | None = Header(default=None)) -> Principal:
        if authorization is None or not authorization.startswith("Bearer "):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="missing bearer token")
        supplied = authorization.removeprefix("Bearer ")
        principal = next(
            (
                value
                for token, value in runtime.credentials.items()
                if hmac.compare_digest(supplied, token)
            ),
            None,
        )
        if principal is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid bearer token")
        return principal

    @app.get("/healthz")
    async def healthz():
        return {"status": "ok"}

    @app.get("/readyz")
    async def readyz(request: Request):
        try:
            async with request.app.state.pool.connection() as conn:
                await conn.execute("SELECT 1 FROM schema_migrations LIMIT 1")
        except Exception:
            raise HTTPException(status_code=503, detail="database not ready") from None
        return {"status": "ready"}

    @app.post("/events")
    async def events(
        event: Event,
        request: Request,
        principal: Principal = Depends(authenticate),
    ):
        if principal.role != "feed":
            raise HTTPException(status_code=403, detail="feed role required")
        try:
            async with request.app.state.pool.connection() as conn:
                result = await ingest_event(conn, principal.company, event)
        except EventConflict as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return {"status": result.status}

    @app.post("/answers", response_model=AnswerResponse, response_model_exclude_none=True)
    async def answers(
        body: AnswerRequest,
        request: Request,
        principal: Principal = Depends(authenticate),
    ):
        if principal.role not in {"operations", "finance"}:
            raise HTTPException(status_code=403, detail="reader role required")
        if body.question.strip().casefold() != "what are the payment terms?":
            raise HTTPException(status_code=422, detail="unsupported question")
        async with request.app.state.pool.connection() as conn:
            return await answer_question(conn, principal.company, principal.role, body.supplier)

    return app


app = create_app()

