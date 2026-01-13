import os

class Settings:
    # App
    APP_NAME = "Sagify API"
    APP_version = "0.1.0"
    debug: bool = os.getenv('DEBUG', 'False').lower() == 'true'
    Environment = os.getenv('ENVIRONMENT', 'development')

    # Sentry
    SENTRY_DSN = os.getenv('SENTRY_DSN', '')
    SENTRY_TRACES_SAMPLE_RATE = float(os.getenv('SENTRY_TRACES_SAMPLE_RATE', '0.05'))
    SENTRY_PROFILES_SAMPLE_RATE = float(os.getenv('SENTRY_PROFILES_SAMPLE_RATE', '0.0'))

    # Server
    SERVER_HOST = os.getenv('SERVER_HOST', '0.0.0.0')
    SERVER_PORT = int(os.getenv('SERVER_PORT', '9001'))

    # Search Configuration
    SEARCH_MAX_RESULTS = int(os.getenv('SEARCH_MAX_RESULTS', '50'))
    SEARCH_MAX_DURATION_RESULTS = int(os.getenv('SEARCH_MAX_DURATION_RESULTS', '1410'))  # in seconds



# Global settings instance
settings = Settings()
