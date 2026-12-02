import os
import tempfile

# Tests run against a throwaway SQLite file, never the developer's database.
# This must happen before anything imports core.db, which creates the engine at import time.
_db_file = os.path.join(tempfile.mkdtemp(prefix="microcore-tests-"), "test.db").replace("\\", "/")
os.environ["DATABASE_URL"] = f"sqlite:///{_db_file}"

from core.db import Base, engine  # noqa: E402
from core import models  # noqa: E402,F401  (registers the tables on Base)

Base.metadata.create_all(bind=engine)
