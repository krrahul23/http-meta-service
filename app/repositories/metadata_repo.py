from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorCollection


class MetadataRepository:
    def __init__(self, collection: AsyncIOMotorCollection) -> None:
        self._collection = collection

    async def find_by_url_hash(self, url_hash: str) -> dict | None:
        return await self._collection.find_one({"url_hash": url_hash})

    async def find_by_id(self, doc_id: str) -> dict | None:
        try:
            oid = ObjectId(doc_id)
        except Exception:
            return None
        return await self._collection.find_one({"_id": oid})

    async def insert(self, document: dict) -> str:
        result = await self._collection.insert_one(document)
        return str(result.inserted_id)

    async def update(self, doc_id: str, fields: dict) -> None:
        await self._collection.update_one(
            {"_id": ObjectId(doc_id)},
            {"$set": fields},
        )

    async def upsert_by_url_hash(self, url_hash: str, document: dict) -> str:
        result = await self._collection.update_one(
            {"url_hash": url_hash},
            {"$set": document},
            upsert=True,
        )
        if result.upserted_id:
            return str(result.upserted_id)
        doc = await self._collection.find_one({"url_hash": url_hash})
        return str(doc["_id"])
