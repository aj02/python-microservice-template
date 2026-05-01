"""Test package init.

Sets default environment variables before any ``app.*`` module is imported, so
that ``app.core.config.Settings`` (cached at first access) uses the test
configuration. Pytest imports this package before discovering test modules.
"""

import os

os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("APP_DEBUG", "false")
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
os.environ.setdefault("DATABASE_SYNC_URL", "sqlite:///:memory:")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
