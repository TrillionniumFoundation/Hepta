"""Run all eleven unchanged historical current-profile tests in their data fixture."""
from tests.hia_native_final_current_profile_fixture import suite


def load_tests(loader, tests, pattern):
    return suite(loader)
