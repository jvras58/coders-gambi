from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Multi-Agent Coding MVP"
    app_env: str = "development"
    mistral_api_key: str | None = None
    llm_model_id: str = "mistral-large"
    llm_temperature: float = 0.7
    generated_projects_dir: str = "./generated-projects"
    e2b_api_key: str | None = None
    verify_enabled: bool = True
    lint_fixer_enabled: bool = True
    verify_max_attempts: int = 3
    lint_fix_max_attempts: int = 2

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )


settings = Settings()
