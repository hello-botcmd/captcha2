# language: Python, file: config.py, target: python 3.11+
import os
from dataclasses import dataclass

from dotenv import load_dotenv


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
    load_dotenv()
    env = os.environ
    return Config(
        token=env.get(
            "BOT_TOKEN",
            "9137694764:AAG7VISV9eRzJxWP8YlRv1E8FN_gnT2-dH8",
        ),
        owner_ids=frozenset(
            int(x)
            for x in env.get("OWNER_IDS", "8760574602").split(",")
            if x.strip()
        ),
        main_group=int(env.get("MAIN_GROUP_ID", "-1003956889001")),
        admin_group=int(env.get("ADMIN_GROUP_ID", "-1005752199607")),
        mongo_uri=env.get(
            "MONGO_URI",
            "mongodb+srv://nexacoders2_db_user:dxYh7QOdHvH6OVdd@cluster0.f4qxcbk.mongodb.net/?appName=Cluster0",
        ),
        mongo_db=env.get("MONGO_DB", "group_help_bot"),
        channel_link=env.get("CHANNEL_LINK", "https://t.me/vlrnetwork"),
        group_link=env.get("GROUP_LINK", "https://t.me/nftvaultz"),
        base_url=env.get(
            "BASE_URL",
            "https://cap-3b74a7da072f.herokuapp.com",
        ).rstrip("/"),
        web_host=env.get("WEB_HOST", "0.0.0.0"),
        web_port=int(env.get("PORT") or env.get("WEB_PORT", "8080")),
        proxy_hops=int(env.get("TRUSTED_PROXY_HOPS", "0")),
        secret_key=env.get(
            "SECRET_KEY",
            "9f4c7a1e2b8d6f03a5e1c9b7d2f4a6e8c0b3d5f7a9e1c3b5d7f9a0e2c4b6d8f0",
        ),
    )
