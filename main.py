from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from typing import List
import database, model, controller, schemas
from uuid import UUID
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="AIMONK TASK")

origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup():
    async with database.engine.begin() as conn:
        await conn.run_sync(model.Base.metadata.create_all)

@app.post("/tree/upsert", response_model=schemas.NodeRead)
async def upsert_tree_api(
    payload: schemas.NodeNestedCreate,
    db: AsyncSession = Depends(database.get_db),
):
    try:
        result = await controller.upsert_tree(db, payload.dict())
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return schemas.NodeRead.model_validate(result)


@app.get("/tree/", response_model=List[schemas.NodeRead])
async def get_tree(db: AsyncSession = Depends(database.get_db)):
    data = await controller.get_all_nodes(db)
    return [schemas.NodeRead.model_validate(item) for item in data]

@app.get("/nodes/{node_id}/subtree", response_model=List[schemas.NodeRead])
async def get_subtree(node_id: UUID, db: AsyncSession = Depends(database.get_db)):
    data = await controller.get_subtree(db, node_id)
    if not data:
        raise HTTPException(status_code=404, detail="Node not found")
    return [schemas.NodeRead.model_validate(item) for item in data]

@app.delete("/nodes/{node_id}", status_code=204)
async def delete_node(node_id: UUID, db: AsyncSession = Depends(database.get_db)):
    res = await controller.delete_subtree(db, node_id)
    if not res:
        raise HTTPException(status_code=404, detail="Node not found")
    return

