from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    DATABASE_URL: str
    SECRET_KEY: str
    AWS_REGION: str = ""
    AWS_S3_BUCKET: str

    SEED_ADMIN_EMAIL: str | None = None
    SEED_ADMIN_PASSWORD: str | None = None
    SEED_ADMIN_FULL_NAME: str | None = None
    
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="allow",
    )

settings = Settings()
