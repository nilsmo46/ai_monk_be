from uuid import UUID
from sqlalchemy import select, insert, update, delete, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from model import Node
from uuid import UUID, uuid4

def uuid_to_ltree(u) -> str:
    if not u:
        return "missing_id"
    return str(u).replace("-", "_")


async def upsert_tree(db: AsyncSession, node_data: dict, parent_id: UUID | None = None) -> dict:
    node_id = node_data.get("id")
    if isinstance(node_id, str):
        try:
            node_id = UUID(node_id)
        except ValueError:
            node_id = None

    if isinstance(parent_id, str):
        try:
            parent_id = UUID(parent_id)
        except ValueError:
            parent_id = None

    name = node_data["name"]
    data = node_data.get("data")
    children_data = node_data.get("children", [])

    if data and children_data:
        raise ValueError(f"Node '{name}' cannot have both data and children.")

    db_node = None
    if node_id:
        db_node = await db.scalar(select(Node).where(Node.id == node_id))

    if not db_node:
        new_id = uuid4() if not node_id else node_id
        await db.execute(
            insert(Node).values(
                id=new_id,
                name=name,
                parent_id=parent_id,
                data=data,
            )
        )
        node_id = new_id
        safe_id = uuid_to_ltree(node_id)

        if parent_id is None:
            path = safe_id
        else:
            parent_path = await db.scalar(select(Node.path).where(Node.id == parent_id))
            path = f"{parent_path}.{safe_id}" if parent_path else safe_id

        await db.execute(update(Node).where(Node.id == node_id).values(path=text(f"'{path}'::ltree")))
        await db.commit()

    else:
        await db.execute(
            update(Node)
            .where(Node.id == node_id)
            .values(name=name, parent_id=parent_id)
        )
        await db.commit()
        print(f"🟡 Updated node: {name} ({node_id})")

        if data is not None:
            await db.execute(update(Node).where(Node.id == node_id).values(data=data))
            await db.execute(delete(Node).where(Node.parent_id == node_id))
            await db.commit()
            children_data = []

        elif children_data:
            await db.execute(update(Node).where(Node.id == node_id).values(data=None))
            await db.commit()

    child_dicts = []
    if children_data:
        existing_child_ids = set(
            [c[0] for c in (await db.execute(select(Node.id).where(Node.parent_id == node_id))).all()]
        )
        incoming_child_ids = set()
        for c in children_data:
            if isinstance(c.get("id"), str):
                try:
                    incoming_child_ids.add(UUID(c["id"]))
                except ValueError:
                    pass
            elif isinstance(c.get("id"), UUID):
                incoming_child_ids.add(c["id"])

        ids_to_delete = existing_child_ids - incoming_child_ids
        if ids_to_delete:
            await db.execute(delete(Node).where(Node.id.in_(ids_to_delete)))
            await db.commit()

        for child in children_data:
            child_dict = await upsert_tree(db, child, node_id)
            child_dicts.append(child_dict)

    row = await db.execute(
        select(Node.id, Node.name, Node.parent_id, Node.path, Node.data).where(Node.id == node_id)
    )
    r = row.first()

    return {
        "id": r.id,
        "name": r.name,
        "parent_id": r.parent_id,
        "path": str(r.path),
        "data": r.data,
        "children": child_dicts,
    }

async def get_all_nodes(db: AsyncSession) -> list[dict]:
    result = await db.execute(select(Node).options(selectinload(Node.children)))
    nodes = result.unique().scalars().all()

    by_id = {
        n.id: {
            "id": n.id,
            "name": n.name,
            "parent_id": n.parent_id,
            "path": str(n.path),
            "children": [],
            "data": n.data,
        }
        for n in nodes
    }
    roots = []
    for n in nodes:
        if n.parent_id and n.parent_id in by_id:
            by_id[n.parent_id]["children"].append(by_id[n.id])
        else:
            roots.append(by_id[n.id])
    return roots


async def get_subtree(db: AsyncSession, root_id: UUID) -> list[dict]:
    root_path = await db.scalar(select(Node.path).where(Node.id == root_id))
    if not root_path:
        return []
    q = select(Node).options(selectinload(Node.children)).where(text(f"path <@ '{root_path}'"))
    result = await db.execute(q)
    nodes = result.unique().scalars().all()

    by_id = {
        n.id: {
            "id": n.id,
            "name": n.name,
            "parent_id": n.parent_id,
            "path": str(n.path),
            "children": [],
            "data": n.data,
        }
        for n in nodes
    }
    roots = []
    for n in nodes:
        if n.parent_id and n.parent_id in by_id:
            by_id[n.parent_id]["children"].append(by_id[n.id])
        else:
            roots.append(by_id[n.id])
    return roots

async def delete_subtree(db: AsyncSession, node_id: int):
    path = await db.scalar(select(Node.path).where(Node.id == node_id))
    if not path:
        return 0
    await db.execute(delete(Node).where(text(f"path <@ '{path}'")))
    await db.commit()
    return 1
