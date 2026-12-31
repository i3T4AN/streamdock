# i3T4AN (Ethan Blair)
# Project: streamdock
# File: tests/test_backend_dependencies.py
# First tracked: 2026-12-31

"""Offline general dependency smoke tests (no running server or database)."""

import tempfile
import unittest
from pathlib import Path

import aiofiles
import asyncpg
import httpx
import psycopg2
import uvicorn
from dotenv import dotenv_values
from fastapi import FastAPI, Form
from pydantic import BaseModel
from sqlalchemy import Integer, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Item(Base):
    __tablename__ = "fixture_items"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)


class Payload(BaseModel):
    name: str


app = FastAPI()


@app.post("/fixture")
async def fixture(item: Payload):
    return {"name": item.name}


@app.post("/form")
async def form(text: str = Form()):
    return {"text": text}


class Dependencies(unittest.IsolatedAsyncioTestCase):
    async def test_local_asgi(self):
        # ASGITransport calls the fixture application directly, without networking.
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://fixture.invalid"
        ) as client:
            result = await client.post("/fixture", json={"name": "fictional"})
            self.assertEqual(result.status_code, 200)
            self.assertEqual(result.json(), {"name": "fictional"})
            invalid = await client.post("/fixture", json={})
            self.assertEqual(invalid.status_code, 422)
            multipart = await client.post("/form", files={"text": (None, "synthetic")})
            self.assertEqual(multipart.status_code, 200)
            self.assertEqual(multipart.json(), {"text": "synthetic"})
        self.assertIs(uvicorn.Config(app).app, app)

    async def test_database_configuration_without_connecting(self):
        self.assertTrue(asyncpg.__version__)
        self.assertTrue(psycopg2.__version__)
        engine = create_async_engine("postgresql+asyncpg://mock:mock@127.0.0.1:1/mock")
        try:
            self.assertIsNotNone(async_sessionmaker(engine, expire_on_commit=False))
            self.assertIn("fixture_items", str(select(Item)))
        finally:
            # No connection or session is ever opened.
            await engine.dispose()

    async def test_local_file_and_dotenv(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture.env"
            async with aiofiles.open(path, "w") as handle:
                await handle.write("MOCK=synthetic\n")
            self.assertEqual(dotenv_values(path)["MOCK"], "synthetic")


if __name__ == "__main__":
    unittest.main()
