
def document_native_original_author_source_statement_action(**manifest_pins):
    """Distinct explicit original-source, numeric branch and static statement native author route."""
    if not __debug__:
        raise ValueError('original author native route requires active assertions')
    from hepta.hia_original_author_source_statement_action_native import document_original_source_layout_statement_action
    return document_original_source_layout_statement_action(sys.modules[__name__],
        source=source_program(byte_word_io=False).encode('ascii'),**manifest_pins)

