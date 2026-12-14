from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    url: str = Field(min_length=1, pattern=r"^https?://[^\s/$.?#].[^\s]*$")
    username: str = Field(min_length=1, max_length=128, pattern=r"^[a-zA-Z0-9_-]+$")
    password: str = Field(min_length=1)
    totp_secret: str = Field(min_length=16, pattern=r"^[A-Za-z2-7]+=*$")
    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)
    ntfy_topic: str | None = Field(
        default=None, min_length=1, pattern=r"^https?://[^\s/$.?#].[^\s]*$"
    )

    model_config = SettingsConfigDict(
        env_prefix="ADP_TIMECLOCK_BOT__",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )
