"""Export without connecting to PostgreSQL; used for TypeScript type generation."""

import json
import sys

from lahl_api.main import app

json.dump(app.openapi(), sys.stdout, indent=2)
sys.stdout.write("\n")
