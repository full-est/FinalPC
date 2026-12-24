"""Load the shared demo catalog only into an empty store."""

import asyncio
import json
from pathlib import Path

from sqlalchemy import exists, select, text

from src.api.configurator.compatibility import REQUIRED_CATEGORIES, SINGLE_INSTANCE_CATEGORIES
from src.core.database.connection import async_session_factory, engine
from src.core.models import Build, BuildComponent, Category, Component, Stock


async def seed() -> None:
    data = json.loads(Path("/app/catalog.json").read_text(encoding="utf-8"))
    async with async_session_factory.begin() as session:
        await session.execute(text("SELECT pg_advisory_xact_lock(719042)"))
        for model in (Category, Component, Build):
            if await session.scalar(select(exists().select_from(model))):
                return

        categories = {}
        for row in data["CATEGORIES"]:
            slug = row["slug"]
            categories[slug] = Category(
                slug=slug, name=row["name"], sort_order=row["id"],
                is_required=slug in REQUIRED_CATEGORIES,
                max_quantity=1 if slug in SINGLE_INSTANCE_CATEGORIES else 8,
            )

        parts = {}
        for row in data["COMPONENTS"]:
            parts[row["id"]] = Component(
                category=categories[row["category"]], name=row["name"], brand=row["brand"],
                sku=f"DEMO-{row['id']}", price=row["price"], specs=row["specs"],
                description=row["description"], stock=Stock(quantity=row["stock"]),
            )
        session.add_all(parts.values())
        for row in data["BUILDS"]:
            session.add(Build(
                name=row["name"], slug=row["slug"], description=row["description"],
                is_preset=True, is_published=True,
                items=[BuildComponent(component=parts[key], quantity=1) for key in row["items"]],
            ))


async def main() -> None:
    try:
        await seed()
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
