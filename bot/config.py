"""Simple fixed configuration. Environment variables override any value if set."""
import os
from dataclasses import dataclass

BOT_TOKEN = "9137694764:AAG7VISV9eRzJxWP8YlRv1E8FN_gnT2-dH8"
MONGO_URI = "mongodb+srv://nexacoders2_db_user:dxYh7QOdHvH6OVdd@cluster0.f4qxcbk.mongodb.net/?appName=Cluster0"
MONGO_DB = "group_help_bot"
OWNER_IDS = "111111111,222222222"
MAIN_GROUP_ID = -1001111111111
ADMIN_GROUP_ID = -1002222222222
CHANNEL_LINK = "https://t.me/your_channel"
GROUP_LINK = "https://t.me/your_group"
BASE_URL = "https://cap-3b74a7da072f.herokuapp.com"
WEB_HOST = "0.0.0.0"
WEB_PORT = 8080
TRUSTED_PROXY_HOPS = 1
SECRET_KEY = "3ec447a1e05fe2f168c299547a08130772b0c9cb91b9c82b683888f0cbb67828"


@dataclass(frozen=True)
class Config:
    token: str
    owner_ids: frozenset
    main_group: int
    admin_group: int
    mongo_uri: str
    mongo_db: str
    channel_link: str
    group_link: str
    base_url: str
    web_host: str
    web_port: int
    proxy_hops: int
    secret_key: str


def load() -> Config:
    return Config(
        token=os.getenv("BOT_TOKEN", BOT_TOKEN),
        owner_ids=frozenset(int(x) for x in os.getenv("OWNER_IDS", OWNER_IDS).split(",") if x.strip()),
        main_group=int(os.getenv("MAIN_GROUP_ID", MAIN_GROUP_ID)),
        admin_group=int(os.getenv("ADMIN_GROUP_ID", ADMIN_GROUP_ID)),
        mongo_uri=os.getenv("MONGO_URI", MONGO_URI),
        mongo_db=os.getenv("MONGO_DB", MONGO_DB),
        channel_link=os.getenv("CHANNEL_LINK", CHANNEL_LINK),
        group_link=os.getenv("GROUP_LINK", GROUP_LINK),
        base_url=os.getenv("BASE_URL", BASE_URL).rstrip("/"),
        web_host=os.getenv("WEB_HOST", WEB_HOST),
        web_port=int(os.getenv("PORT") or os.getenv("WEB_PORT", WEB_PORT)),
        proxy_hops=int(os.getenv("TRUSTED_PROXY_HOPS", TRUSTED_PROXY_HOPS)),
        secret_key=os.getenv("SECRET_KEY", SECRET_KEY),
    )
