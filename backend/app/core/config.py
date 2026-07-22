from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "MiniMontage"
    DEBUG: bool = True

    API_PREFIX: str = "/api/v1"

    DATABASE_PATH: str = "minimontage.db"

    # ollama (local, free) | gemini (free tier) | openrouter | fake (no key, demo)
    LLM_PROVIDER: str = "ollama"
    LLM_MODEL: str = "ollama/llama3.2"
    GEMINI_API_KEY: str = ""

    # wikimedia (no key, free) | fake (no network, demo)
    MEDIA_PROVIDER: str = "wikimedia"
    STORAGE_DIR: str = "storage"

    # piper (local, free — needs a voice model) | fake (silent WAV, demo)
    TTS_PROVIDER: str = "piper"
    PIPER_MODEL: str = ""
    PIPER_EXECUTABLE: str = "piper"  # full path if not on PATH

    # ffmpeg (local, free — needs the ffmpeg binary) | fake (stub file, demo)
    RENDERER: str = "ffmpeg"

    # Frontend dev server origin(s) allowed to call the API (override via env JSON).
    # Both spellings, since the page may be opened as localhost or 127.0.0.1.
    CORS_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )


settings = Settings()