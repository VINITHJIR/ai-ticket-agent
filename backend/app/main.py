from fastapi import FastAPI
from app.core.database import Base, engine
from app.routers import agent_router, ticket_router


Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="AI Support Ticket Assistant Agent",
    description="FastAPI + Groq AI + PostgreSQL based support ticket agent",
    version="1.0.0"
)


app.include_router(agent_router.router)
app.include_router(ticket_router.router)


@app.get("/")
def home():
    return {
        "message": "AI Support Ticket Assistant Agent is running"
    }