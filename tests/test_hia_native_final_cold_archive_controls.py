"""Complete original archive controls with explicit current source admission."""
from tools.hia_cold_archive_owner_source_successor import test_scope

for _kind in ('payload', 'lz_word', 'window'):
    globals().update(test_scope(_kind))
del _kind
