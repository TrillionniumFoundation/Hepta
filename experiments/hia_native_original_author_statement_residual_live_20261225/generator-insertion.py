
def document_native_original_author_source_statement_residual(**manifest_pins):
    """Distinct explicit original-source, native statements and residual expression author route."""
    if not __debug__:
        raise ValueError('original author native route requires active assertions')
    from hepta.hia_original_author_source_statement_residual_native import document_original_source_layout_statement_residual
    return document_original_source_layout_statement_residual(sys.modules[__name__],
        source=source_program(byte_word_io=False).encode('ascii'),**manifest_pins)

