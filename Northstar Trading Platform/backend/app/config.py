from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file="../.env", extra="ignore")
    apca_api_key_id: str = ""
    apca_api_secret_key: str = ""
    apca_data_feed: str = "iex"
    database_url: str = "sqlite:///./trading.db"
    demo_mode: bool = True
    cors_origins: str = "http://localhost:5173"

    @property
    def alpaca_configured(self) -> bool:
        return bool(self.apca_api_key_id.strip() and self.apca_api_secret_key.strip())

    @property
    def alpaca_active(self) -> bool:
        return self.alpaca_configured and not self.demo_mode


settings = Settings()
