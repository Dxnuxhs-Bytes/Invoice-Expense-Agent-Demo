from pydantic_settings import BaseSettings, SettingsConfigDict

from pydantic import AliasChoices, Field, field_validator

class Settings(BaseSettings):
    APP_NAME: str = "Invoice Expense Processing Agent"
    APP_ENV: str = "development"
    DEBUG: bool = False

    # Existing invoice policy configuration
    MAX_INVOICE_AMOUNT: float = 100000.0
    ALLOWED_CURRENCIES: str = "INR"

    # Database configuration
    DATABASE_URL: str

    # Authentication and JWT configuration
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    @field_validator("JWT_SECRET_KEY")
    @classmethod
    def validate_jwt_secret(cls, value: str) -> str:
        if not value or len(value) < 32:
            raise ValueError(
                "JWT_SECRET_KEY must contain at least 32 characters."
            )
        return value

    @field_validator("JWT_ALGORITHM")
    @classmethod
    def validate_jwt_algorithm(cls, value: str) -> str:
        if value != "HS256":
            raise ValueError(
                "Only HS256 is supported by this application."
            )
        return value

    @field_validator("JWT_ACCESS_TOKEN_EXPIRE_MINUTES")
    @classmethod
    def validate_jwt_expiration(cls, value: int) -> int:
        if value <= 0 or value > 1440:
            raise ValueError(
                "JWT expiration must be between 1 and 1440 minutes."
            )
        return value

    # Frontend configuration
    FRONTEND_URL: str = "http://localhost:5173"

    # RAG and Ollama configuration
    OLLAMA_BASE_URL: str = Field(default="http://localhost:11434", validation_alias=AliasChoices("OLLAMA_BASE_URL", "OLLAMA_URL"))
    OLLAMA_CHAT_MODEL: str = Field(default="qwen2.5:1.5b", validation_alias=AliasChoices("OLLAMA_CHAT_MODEL", "OLLAMA_MODEL"))
    OLLAMA_EMBEDDING_MODEL: str = "nomic-embed-text"

    # ChromaDB configuration
    CHROMA_PERSIST_DIRECTORY: str = "./chroma_db"
    RAG_COLLECTION_NAME: str = "invoice_policy_knowledge"

    # Policy document configuration
    POLICY_DIRECTORY: str = "./knowledge_base/policies"
    RAG_CHUNK_SIZE: int = 800
    RAG_CHUNK_OVERLAP: int = 150
    RAG_MAX_DISTANCE: float = 0.80

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()

