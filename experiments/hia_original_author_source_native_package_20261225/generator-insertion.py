
def document_native_original_author_source(**manifest_pins):
    """Explicit closed original-source native parse/serializer and six-owner developer authoring."""
    if not __debug__:
        raise ValueError('original author native route requires active assertions')
    from hepta.hia_original_author_source_native import document_original_source
    return document_original_source(sys.modules[__name__],
        source=source_program(byte_word_io=False).encode('ascii'),**manifest_pins)

