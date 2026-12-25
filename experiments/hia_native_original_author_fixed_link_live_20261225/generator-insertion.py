def document_native_original_author_source_envelope_operation_json_verify_bytes(**manifest_pins):
    """Explicit original-source both native JSON byte producers and immutable-byte verification."""
    if not __debug__:
        raise ValueError('original author native route requires active assertions')
    from hepta.hia_original_author_source_envelope_native import document_original_source_layout_envelope_operation_json_verify_bytes
    return document_original_source_layout_envelope_operation_json_verify_bytes(sys.modules[__name__],
        source=source_program(byte_word_io=False).encode('ascii'),**manifest_pins)


def document_native_original_author_source_envelope_operation_json_verify_bytes_fixed_link(**manifest_pins):
    """Explicit original-source fixed historical linked byte pair and immutable-byte verification."""
    if not __debug__:
        raise ValueError('original author native route requires active assertions')
    from hepta.hia_original_author_source_envelope_native import document_original_source_layout_envelope_operation_json_verify_bytes_fixed_link
    return document_original_source_layout_envelope_operation_json_verify_bytes_fixed_link(sys.modules[__name__],
        source=source_program(byte_word_io=False).encode('ascii'),**manifest_pins)
