"""Expose every original service capture obligation at its historical data view."""
from tests.hia_native_final_service_capture_scope import scope

_retained = scope()
RetainedCommonManifestTests = _retained["RetainedCommonManifestTests"]
RetainedFrontendSourceCaptureTests = _retained["RetainedFrontendSourceCaptureTests"]
CombinedFrontendWordC2SourceCaptureTests = _retained["CombinedFrontendWordC2SourceCaptureTests"]
ServiceSourceCaptureTests = _retained["ServiceSourceCaptureTests"]
