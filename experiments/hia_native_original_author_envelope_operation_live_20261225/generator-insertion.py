
def document_native_original_author_source_envelope(**manifest_pins):
    """Explicit live original-source native envelope and native operation record authoring."""
    if not __debug__:
        raise ValueError('original author native route requires active assertions')
    from hepta.hia_original_author_source_envelope_native import document_original_source_layout_envelope
    return document_original_source_layout_envelope(sys.modules[__name__],
        source=source_program(byte_word_io=False).encode('ascii'),**manifest_pins)


def document_native_original_author_source_envelope_operation_json(**manifest_pins):
    """Explicit original-source both native JSON byte producers."""
    if not __debug__:
        raise ValueError('original author native route requires active assertions')
    from hepta.hia_original_author_source_envelope_native import document_original_source_layout_envelope_operation_json
    return document_original_source_layout_envelope_operation_json(sys.modules[__name__],
        source=source_program(byte_word_io=False).encode('ascii'),**manifest_pins)

