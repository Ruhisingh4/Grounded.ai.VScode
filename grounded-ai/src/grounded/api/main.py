from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.grounded.api.routes_ingest import router as ingest_router
from src.grounded.api.routes_query import router as query_router
from src.grounded.api.routes_admin import router as admin_router

app = FastAPI()

# CORS middleware to allow cross-origin requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust this in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers for different API routes
app.include_router(ingest_router, prefix="/documents", tags=["documents"])
app.include_router(query_router, prefix="/ask", tags=["query"])
app.include_router(admin_router, prefix="/admin", tags=["admin"])

@app.get("/health")
async def health_check():
    return {"status": "healthy"}