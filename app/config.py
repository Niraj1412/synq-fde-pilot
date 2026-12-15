import json
from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict


class Principal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    identity: str
    company: str
    role: str


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    credentials_json: str
    pool_min_size: int = 1
    pool_max_size: int = 10

    def credentials(self) -> dict[str, Principal]:
        try:
            raw = json.loads(self.credentials_json)
            credentials = {token: Principal.model_validate(value) for token, value in raw.items()}
        except (json.JSONDecodeError, ValidationError, AttributeError) as exc:
            raise ValueError("CREDENTIALS_JSON must be a token-to-principal JSON object") from exc
        if not credentials or any(not token for token in credentials):
            raise ValueError("CREDENTIALS_JSON must contain non-empty tokens")
        allowed = {"feed", "operations", "finance"}
        if any(principal.role not in allowed for principal in credentials.values()):
            raise ValueError("credential role must be feed, operations, or finance")
        return credentials


@dataclass(frozen=True)
class RuntimeConfig:
    database_url: str
    credentials: dict[str, Principal]
    pool_min_size: int = 1
    pool_max_size: int = 10

    @classmethod
    def from_settings(cls, settings: Settings) -> "RuntimeConfig":
        return cls(
            database_url=settings.database_url,
            credentials=settings.credentials(),
            pool_min_size=settings.pool_min_size,
            pool_max_size=settings.pool_max_size,
        )

