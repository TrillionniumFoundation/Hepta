"""Exact original ordinary native frame functions; no execution wrapper."""
import struct
LIMIT = 1 << 20

def _validate_frame_parameters(image, source, capacity, workspace_size, workspace_fill, output_fd=None):
    if (not isinstance(image, bytes) or not 0 < len(image) <= 4*LIMIT
            or not isinstance(source, bytes) or len(source) > LIMIT
            or type(capacity) is not int or not 0 <= capacity <= LIMIT
            or type(workspace_size) is not int or not 0 <= workspace_size <= LIMIT
            or type(workspace_fill) is not int or not 0 <= workspace_fill <= 255
            or (output_fd is not None and (type(output_fd) is not int or not 3 <= output_fd <= 2147483647))):
        raise ValueError('native observer frame exceeds the unchanged byte ABI limits')


def frame(image, source, capacity, workspace_size, workspace_fill, output_fd=None):
    _validate_frame_parameters(image, source, capacity, workspace_size, workspace_fill, output_fd)
    return b'HIAOBS02'+struct.pack('<6Q',len(image),len(source),capacity,workspace_size,workspace_fill,
        (1<<64)-1 if output_fd is None else output_fd)+image+source

