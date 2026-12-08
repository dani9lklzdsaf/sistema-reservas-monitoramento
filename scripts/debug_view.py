import os, sys, traceback
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ["SECRET_KEY"] = "test-key"
os.environ["DEBUG"] = "True"
os.environ["ALLOWED_HOSTS"] = "localhost"
os.environ["POSTGRES_HOST"] = "localhost"
os.environ["POSTGRES_DB"] = "test_db"
os.environ["POSTGRES_USER"] = "test"
os.environ["POSTGRES_PASSWORD"] = "test"
os.environ["POSTGRES_PORT"] = "5432"
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings_test"

import django
django.setup()

from django.test.utils import setup_test_environment
setup_test_environment()

# Create the test database manually
from django.test.runner import DiscoverRunner
runner = DiscoverRunner(verbosity=0)
old_config = runner.setup_databases()

from django.test import Client
c = Client(raise_request_exception=True)
try:
    r = c.get("/")
    print("Status:", r.status_code)
except Exception as e:
    traceback.print_exc()

runner.teardown_databases(old_config)
