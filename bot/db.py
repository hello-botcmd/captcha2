"""All MongoDB access lives here."""
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from pymongo import AsyncMongoClient, ReturnDocument
from pymongo.errors import DuplicateKeyError, OperationFailure

HEX = "0123456789ABCDEF"
DEFAULT_KICK_MINUTES = 5
IP_TTL_HOURS = 24


def user_hash(user_id: int, key: str) -> str:
    """Keyed hash of a user ID — links IP records without storing the raw ID."""
    return hmac.new(key.encode(), f"user:{user_id}".encode(), hashlib.sha256).hexdigest()


def now() -> datetime:
    return datetime.now(timezone.utc)


def pending_deadline(pending: dict, minutes: int) -> datetime:
    """One deadline shared by the captcha link and the auto-kick timer."""
    since = pending.get("since") or now()
    return since + timedelta(minutes=minutes)


class Database:
    def __init__(self, uri: str, name: str):
        self.client = AsyncMongoClient(uri, tz_aware=True)
        db = self.client[name]
        self.db = db
        self.users = db.users
        self.tickets = db.tickets
        self.relay = db.relay          # admin-group message id -> ticket id
        self.admins = db.admins        # support admins added by owners
        self.settings = db.settings
        self.counters = db.counters
        self.pending = db.pending      # members waiting for captcha
        self.used_ips = db.used_ips    # keyed IP hashes only, no user IDs
        self.banned_users = db.banned_users  # users blocked from using the bot
        self.modlog = db.modlog              # audit log for /allow, /banbot, /unbanbot

    async def init(self):
        # One active (pending/open) ticket per user
        await self.tickets.create_index(
            "user_id", unique=True, partialFilterExpression={"active": True})
        await self.tickets.create_index([("user_id", 1), ("_id", -1)])
        await self.tickets.create_index("created_at")
        await self.tickets.create_index("code", unique=True, sparse=True)
        await self.tickets.create_index("solved_by_id")
        await self.pending.create_index("token", unique=True)
        await self.pending.create_index("user_id")
        await self.pending.create_index("since")
        # IP verification stores keyed IP + user hashes only — no raw IDs.
        # Migrate from the old IP-only unique index.
        try:
            await self.used_ips.drop_index("ip_hash_1")
        except OperationFailure:
            pass
        await self.used_ips.create_index([("ip_hash", 1), ("user_hash", 1)], unique=True)
        await self.used_ips.create_index("at")
        # Clear any legacy solved-user records from earlier deployments
        try:
            await self.db.drop_collection("verified")
        except OperationFailure:
            pass

    # ---------- users ----------
    async def user(self, user_id: int) -> dict:
        return await self.users.find_one({"_id": user_id}) or {}

    async def set_user(self, user_id: int, **fields):
        await self.users.update_one({"_id": user_id}, {"$set": fields}, upsert=True)

    async def clear_user_state(self, user_id: int):
        await self.users.update_one(
            {"_id": user_id},
            {"$set": {"state": None}, "$unset": {"feedback_ticket": ""}}, upsert=True)

    async def lang(self, user_id: int) -> str:
        return (await self.user(user_id)).get("lang", "en")

    # ---------- global bot ban & moderation log ----------
    async def ban_user(self, user_id: int, by: str | None = None):
        fields = {"at": now()}
        if by:
            fields["banned_by"] = by
        await self.banned_users.update_one(
            {"_id": user_id}, {"$set": fields}, upsert=True)

    async def unban_user(self, user_id: int):
        await self.banned_users.delete_one({"_id": user_id})

    async def is_banned(self, user_id: int) -> bool:
        return await self.banned_users.find_one({"_id": user_id}) is not None

    async def log_action(self, action: str, user_id: int, by: str, chat_id: int | None = None):
        doc = {"action": action, "user_id": user_id, "by": by,
               "chat_id": chat_id, "at": now()}
        if action == "approve":
            doc["approved_by"] = by
        elif action in ("ban", "banbot"):
            doc["banned_by"] = by
        await self.modlog.insert_one(doc)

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
        return doc["mode"] if doc else "simple"

    async def set_captcha_mode(self, mode: str):
        await self.settings.update_one({"_id": "captcha"}, {"$set": {"mode": mode}}, upsert=True)

    async def kick_timer(self) -> int:
        doc = await self.settings.find_one({"_id": "auto_kick"})
        return int(doc["minutes"]) if doc else DEFAULT_KICK_MINUTES

    async def set_kick_timer(self, minutes: int):
        await self.settings.update_one(
            {"_id": "auto_kick"}, {"$set": {"minutes": minutes}}, upsert=True)

    # ---------- tickets ----------
    async def create_ticket(self, user, issue_type: str, text: str) -> dict | None:
        """Returns None if the user already has an active ticket."""
        counter = await self.counters.find_one_and_update(
            {"_id": "ticket"}, {"$inc": {"seq": 1}},
            upsert=True, return_document=ReturnDocument.AFTER)
        for _ in range(8):
            ticket = {
                "_id": 1000 + counter["seq"],
                "code": "T-" + "".join(secrets.choice(HEX) for _ in range(6)),
                "user_id": user.id, "name": user.full_name,
                "username": user.username, "type": issue_type, "text": text,
                "status": "pending", "active": True, "created_at": now(),
                "last_activity_at": now(), "history": [],
            }
            try:
                await self.tickets.insert_one(ticket)
                return ticket
            except DuplicateKeyError:
                if await self.tickets.find_one({"user_id": user.id, "active": True}):
                    return None
        return None

    async def ticket(self, ref: int | str) -> dict | None:
        """Look up a ticket by numeric _id or by its T-XXXXXX code."""
        if isinstance(ref, str):
            return await self.tickets.find_one({"code": ref.upper()})
        return await self.tickets.find_one({"_id": ref})

    async def ticket_by_code(self, code: str) -> dict | None:
        return await self.tickets.find_one({"code": code.upper()})

    async def active_ticket(self, user_id: int) -> dict | None:
        return await self.tickets.find_one({"user_id": user_id, "active": True})

    async def transition(self, ticket_id: int, from_status: str, **fields) -> dict | None:
        """Atomic status change, so two admins can't both accept/close a ticket."""
        return await self.tickets.find_one_and_update(
            {"_id": ticket_id, "status": from_status}, {"$set": fields},
            return_document=ReturnDocument.AFTER)

    async def update_ticket(self, ticket_id: int, **fields):
        await self.tickets.update_one({"_id": ticket_id}, {"$set": fields})

    async def touch_ticket(self, ticket_id: int):
        await self.tickets.update_one({"_id": ticket_id}, {"$set": {"last_activity_at": now()}})

    async def stale_open_tickets(self, cutoff: datetime) -> list:
        return await self.tickets.find({"status": "open", "$or": [
            {"last_activity_at": {"$lte": cutoff}},
            {"last_activity_at": {"$exists": False}, "accepted_at": {"$lte": cutoff}},
            {"last_activity_at": {"$exists": False}, "accepted_at": {"$exists": False},
             "created_at": {"$lte": cutoff}},
        ]}).to_list(None)

    async def delete_ticket(self, ticket_id: int):
        await self.tickets.delete_one({"_id": ticket_id})

    async def add_history(self, ticket_id: int, sender: str, text: str):
        entry = {"from": sender, "text": text[:500], "at": now()}
        await self.tickets.update_one(
            {"_id": ticket_id}, {"$push": {"history": {"$each": [entry], "$slice": -50}}})

    async def user_tickets(self, user_id: int, skip: int, limit: int) -> list:
        cur = self.tickets.find({"user_id": user_id}).sort("_id", -1).skip(skip).limit(limit)
        return await cur.to_list(None)

    async def solved_tickets_by(self, staff_id: int, skip: int, limit: int) -> list:
        query = {"status": "solved", "$or": [
            {"solved_by_id": staff_id}, {"solved_by_id": {"$exists": False}, "admin_id": staff_id}]}
        cur = self.tickets.find(query).sort("_id", -1).skip(skip).limit(limit)
        return await cur.to_list(None)

    async def count_solved_by(self, staff_id: int) -> int:
        query = {"status": "solved", "$or": [
            {"solved_by_id": staff_id}, {"solved_by_id": {"$exists": False}, "admin_id": staff_id}]}
        return await self.tickets.count_documents(query)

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

    async def old_pending(self, cutoff: datetime) -> list:
        return await self.pending.find({"since": {"$lte": cutoff}}).to_list(None)

    async def save_pending(self, chat_id: int, user_id: int, **fields):
        await self.pending.update_one(
            {"_id": f"{chat_id}:{user_id}"},
            {"$set": {"chat_id": chat_id, "user_id": user_id, **fields},
             "$setOnInsert": {"since": now()}}, upsert=True)

    async def delete_pending(self, chat_id: int, user_id: int):
        await self.pending.delete_one({"_id": f"{chat_id}:{user_id}"})

    async def delete_pending_all(self, user_id: int):
        await self.pending.delete_many({"user_id": user_id})

    # ---------- IP verification (keyed hashes only, never raw user IDs) ----------
    async def ip_used_by_other(self, ip_hash: str, u_hash: str) -> bool:
        """True when a *different* account used this IP within the TTL window."""
        cutoff = now() - timedelta(hours=IP_TTL_HOURS)
        await self.used_ips.delete_many({"at": {"$lt": cutoff}})
        return await self.used_ips.find_one({
            "ip_hash": ip_hash, "user_hash": {"$ne": u_hash}, "at": {"$gte": cutoff}}) is not None

    async def mark_ip(self, ip_hash: str, u_hash: str) -> bool:
        """Record this IP + user pair; repeat verifications by the same user are fine."""
        await self.used_ips.update_one(
            {"_id": f"{ip_hash}:{u_hash}"},
            {"$setOnInsert": {"ip_hash": ip_hash, "user_hash": u_hash, "at": now()}},
            upsert=True)
        return True
