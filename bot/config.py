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
        token=env["BOT_TOKEN"],
        owner_ids=frozenset(int(x) for x in env["OWNER_IDS"].split(",") if x.strip()),
        main_group=int(env["MAIN_GROUP_ID"]),
        admin_group=int(env["ADMIN_GROUP_ID"]),
        mongo_uri=env.get("MONGO_URI", "mongodb://localhost:27017"),
        mongo_db=env.get("MONGO_DB", "group_help_bot"),
        channel_link=env["CHANNEL_LINK"],
        group_link=env["GROUP_LINK"],
        base_url=env["BASE_URL"].rstrip("/"),
        web_host=env.get("WEB_HOST", "0.0.0.0"),
        web_port=int(env.get("PORT") or env.get("WEB_PORT", "8080")),
        proxy_hops=int(env.get("TRUSTED_PROXY_HOPS", "0")),
        secret_key=env["SECRET_KEY"],
    )
