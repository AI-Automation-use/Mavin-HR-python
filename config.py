import os
from dotenv import load_dotenv
load_dotenv()
class DefaultConfig:
    PORT = int(os.getenv("PORT", 3978))
    APP_ID = os.getenv("MICROSOFT_APP_ID", "")
    APP_PASSWORD = os.getenv("MICROSOFT_APP_PASSWORD", "")

    # Identity type
    MICROSOFT_APP_TYPE = os.getenv("MICROSOFT_APP_TYPE", "SingleTenant")
    MICROSOFT_APP_TENANT_ID = os.getenv("MICROSOFT_APP_TENANT_ID", "")

    # Azure OpenAI / RAG
    AZURE_ENDPOINT = os.getenv("AZURE_ENDPOINT", "")
    AZURE_API_KEY = os.getenv("AZURE_API_KEY", "")
    AZURE_API_VERSION = os.getenv("AZURE_API_VERSION", "")
    MODEL = os.getenv("MODEL", "")
    VECTOR_STORE_ID = os.getenv("VECTOR_STORE_ID", "")

    # Azure Table Storage  (used for consent, feedback, conversation refs, employees)
    AZURE_STORAGE_CONNECTION_STRING = os.getenv("AZURE_STORAGE_CONNECTION_STRING", "")

    # Doc viewer URL (optional prefix for document links)
    DOC_VIEWER_URL = os.getenv("DOC_VIEWER_URL", "")

    # Birthday image base64 PNG (set this to the full base64 string from .NET TimeTriggerController.cs)
    BIRTHDAY_IMAGE_B64 = os.getenv("BIRTHDAY_IMAGE_B64", "")


    # Whizible PMS API (birthday manager notifications)
    WHIZIBLE_TOKEN_URL = os.getenv(
        "WHIZIBLE_TOKEN_URL",
        "",
    )
    WHIZIBLE_ALLOCATION_URL = os.getenv(
        "WHIZIBLE_ALLOCATION_URL",
        "",
    )
    WHIZIBLE_USERNAME = os.getenv("WHIZIBLE_USERNAME", "")
    WHIZIBLE_PASSWORD = os.getenv("WHIZIBLE_PASSWORD", "")
