"""All MongoDB access lives here."""
from datetime import datetime, timezone

from pymongo import AsyncMongoClient, ReturnDocument
from pymongo.errors import DuplicateKeyError


def now() -> datetime:
    return datetime.now(timezone.utc)


class Database:
    def __init__(self, uri: str, name: str):
        self.client = AsyncMongoClient(uri, tz_aware=True)
        db = self.client[name]
        self.users = db.users
        self.tickets = db.tickets
        self.relay = db.relay          # admin-group message id -> ticket id
        self.admins = db.admins        # support admins added by owners
        self.settings = db.settings
        self.counters = db.counters
        self.pending = db.pending      # members waiting for captcha
        self.verified = db.verified

    async def init(self):
        # One active (pending/open) ticket per user
        await self.tickets.create_index(
            "user_id", unique=True, partialFilterExpression={"active": True})
        await self.tickets.create_index([("user_id", 1), ("_id", -1)])
        await self.tickets.create_index("created_at")
        await self.pending.create_index("token", unique=True)
        await self.pending.create_index("user_id")
        # One account per IP per chat (only for IP-verified records)
        await self.verified.create_index(
            [("chat_id", 1), ("ip_hash", 1)], unique=True,
            partialFilterExpression={"ip_hash": {"$type": "string"}})

    # ---------- users ----------
    async def user(self, user_id: int) -> dict:
        return await self.users.find_one({"_id": user_id}) or {}

    async def set_user(self, user_id: int, **fields):
        await self.users.update_one({"_id": user_id}, {"$set": fields}, upsert=True)

    async def lang(self, user_id: int) -> str:
        return (await self.user(user_id)).get("lang", "en")

    # ---------- support admins ----------
    async def add_admin(self, user_id: int, name: str, username: str | None):
        await self.admins.update_one(
            {"_id": user_id}, {"$set": {"name": name, "username": username}}, upsert=True)

    async def remove_admin(self, user_id: int):
        await self.admins.delete_one({"_id": user_id})

    async def is_support_admin(self, user_id: int) -> bool:
        return await self.admins.find_one({"_id": user_id}) is not None

    async def list_admins(self) -> list:
        return await self.admins.find({}).to_list(None)

    # ---------- settings ----------
    async def captcha_mode(self) -> str:
        doc = await self.settings.find_one({"_id": "captcha"})
        return doc["mode"] if doc else "off"

    async def set_captcha_mode(self, mode: str):
        await self.settings.update_one({"_id": "captcha"}, {"$set": {"mode": mode}}, upsert=True)

    # ---------- tickets ----------
    async def create_ticket(self, user, issue_type: str, text: str) -> dict | None:
        """Returns None if the user already has an active ticket."""
        counter = await self.counters.find_one_and_update(
            {"_id": "ticket"}, {"$inc": {"seq": 1}},
            upsert=True, return_document=ReturnDocument.AFTER)
        ticket = {
            "_id": 1000 + counter["seq"], "user_id": user.id, "name": user.full_name,
            "username": user.username, "type": issue_type, "text": text,
            "status": "pending", "active": True, "created_at": now(), "history": [],
        }
        try:
            await self.tickets.insert_one(ticket)
        except DuplicateKeyError:
            return None
        return ticket

    async def ticket(self, ticket_id: int) -> dict | None:
        return await self.tickets.find_one({"_id": ticket_id})

    async def active_ticket(self, user_id: int) -> dict | None:
        return await self.tickets.find_one({"user_id": user_id, "active": True})

    async def transition(self, ticket_id: int, from_status: str, **fields) -> dict | None:
        """Atomic status change, so two admins can't both accept/close a ticket."""
        return await self.tickets.find_one_and_update(
            {"_id": ticket_id, "status": from_status}, {"$set": fields},
            return_document=ReturnDocument.AFTER)

    async def update_ticket(self, ticket_id: int, **fields):
        await self.tickets.update_one({"_id": ticket_id}, {"$set": fields})

    async def delete_ticket(self, ticket_id: int):
        await self.tickets.delete_one({"_id": ticket_id})

    async def add_history(self, ticket_id: int, sender: str, text: str):
        entry = {"from": sender, "text": text[:500], "at": now()}
        await self.tickets.update_one(
            {"_id": ticket_id}, {"$push": {"history": {"$each": [entry], "$slice": -50}}})

    async def user_tickets(self, user_id: int, skip: int, limit: int) -> list:
        cur = self.tickets.find({"user_id": user_id}).sort("_id", -1).skip(skip).limit(limit)
        return await cur.to_list(None)

    async def count_tickets(self, query: dict | None = None) -> int:
        return await self.tickets.count_documents(query or {})

    async def pending_tickets(self) -> list:
        return await self.tickets.find({"status": "pending"}).sort("_id", 1).to_list(None)

    async def map_message(self, message_id: int, ticket_id: int):
        await self.relay.update_one({"_id": message_id}, {"$set": {"ticket": ticket_id}}, upsert=True)

    async def ticket_for_message(self, message_id: int) -> int | None:
        doc = await self.relay.find_one({"_id": message_id})
        return doc["ticket"] if doc else None

    # ---------- captcha ----------
    async def get_pending(self, **query) -> dict | None:
        return await self.pending.find_one(query)

    async def all_pending(self) -> list:
        return await self.pending.find({}).to_list(None)

    async def save_pending(self, chat_id: int, user_id: int, **fields):
        await self.pending.update_one(
            {"_id": f"{chat_id}:{user_id}"},
            {"$set": {"chat_id": chat_id, "user_id": user_id, **fields}}, upsert=True)

    async def delete_pending(self, chat_id: int, user_id: int):
        await self.pending.delete_one({"_id": f"{chat_id}:{user_id}"})

    async def is_verified(self, chat_id: int, user_id: int) -> bool:
        return await self.verified.find_one({"_id": f"{chat_id}:{user_id}"}) is not None

    async def mark_verified(self, chat_id: int, user_id: int, ip_hash: str | None = None) -> bool:
        """False when the IP already belongs to another account."""
        fields = {"chat_id": chat_id, "user_id": user_id, "at": now()}
        if ip_hash:
            fields["ip_hash"] = ip_hash
        try:
            await self.verified.update_one(
                {"_id": f"{chat_id}:{user_id}"}, {"$set": fields}, upsert=True)
        except DuplicateKeyError:
            return False
        return True
