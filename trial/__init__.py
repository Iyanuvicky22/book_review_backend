from fastapi import FastAPI
from trial.books_package.routes import book_router
from trial.auth.routes import auth_router
from contextlib import asynccontextmanager
from trial.db.main import init_db


@asynccontextmanager
async def life_span_event(app: FastAPI):
    print("Server is starting ....")
    await init_db()
    yield
    print("Server has been stopped!")


version = "v1"

app = FastAPI(
    title="Bookly",
    description="A REST API for a book review web service.",
    version=version,
    lifespan=life_span_event,
)

app.include_router(book_router, prefix=f"/api/{version}/books", tags=["Book"])
app.include_router(auth_router, prefix=f"/api/{version}/auth", tags=["Auth"])
