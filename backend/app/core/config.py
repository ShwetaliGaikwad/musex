import os
class Settings:
    llm_base_url = os.getenv("MUSEX_LLM_BASE_URL", "https://api.openai.com/v1")
    llm_api_key = os.getenv("MUSEX_LLM_API_KEY", "")
    llm_model = os.getenv("MUSEX_LLM_MODEL", "gpt-4o-mini")
    max_steps = int(os.getenv("MUSEX_MAX_STEPS", "6"))
settings = Settings()
