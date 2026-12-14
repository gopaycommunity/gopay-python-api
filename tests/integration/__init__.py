import pytest

# Detailed assertion messages in the shared helpers, as in the test modules
pytest.register_assert_rewrite("tests.integration.assertions")
