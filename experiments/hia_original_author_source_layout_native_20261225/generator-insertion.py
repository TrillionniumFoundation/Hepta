
def document_native_original_author_source_layout(**manifest_pins):
    """Distinct explicit original-source and native eight-owner author composition."""
    if not __debug__:
        raise ValueError('original author native route requires active assertions')
    from hepta.hia_original_author_source_layout_native import document_original_source_layout
    return document_original_source_layout(sys.modules[__name__],
        source=source_program(byte_word_io=False).encode('ascii'),**manifest_pins)

