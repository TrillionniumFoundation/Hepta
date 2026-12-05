"""Bounded immutable HTTP range view after one complete original-byte SHA pass.

This module is a read-only evidence transport. It grants no native or source
qualification. It never writes a file or executes an archive member.
"""
from collections import OrderedDict
from hashlib import sha256
import io
import re
import time
import urllib.request


class ReadbackRefusal(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise ReadbackRefusal(message)


class OriginalArtifactRange(io.BufferedIOBase):
    """Seekable bytes from one pinned artifact, with complete range transfers.

    The initial pass reads every byte and commits fixed block SHA256 values.
    Every later HTTP range must be a full block with the same digest. At most
    cache_blocks immutable blocks remain cached. read(n) fills the requested
    extent, or the actual EOF extent; it never returns a short cache fragment.
    A request larger than max_read is refused as an explicit memory bound.
    """

    def __init__(self, url, size, digest, *, deadline_ns, opener=None,
                 clock=time.monotonic_ns, block_bytes=8 << 20,
                 cache_blocks=2, max_read=16 << 20):
        super().__init__()
        require(type(size) is int and size > 0, "original artifact size")
        require(type(digest) is str and re.fullmatch(r"[0-9a-f]{64}", digest), "original artifact SHA256")
        require(type(url) is str and url.startswith("https://"), "original HTTPS handoff")
        require(type(deadline_ns) is int, "original observation deadline")
        require(type(block_bytes) is int and 1 <= block_bytes <= 8 << 20, "bounded fixed block")
        require(type(cache_blocks) is int and 1 <= cache_blocks <= 2, "bounded block cache")
        require(type(max_read) is int and 1 <= max_read <= 16 << 20, "bounded single materialized read")
        self.url, self.size, self.digest = url, size, digest
        self.deadline_ns, self.clock = deadline_ns, clock
        self.opener = opener or urllib.request.urlopen
        self.block_bytes, self.cache_blocks, self.max_read = block_bytes, cache_blocks, max_read
        self.position = 0
        self.cache = OrderedDict()
        self.block_digests = []
        self.failed = None
        self.initial_headers = None
        self.range_observations = []
        self.cache_hits = 0
        self.initial_read_bytes = 0
        self.range_read_bytes = 0
        self.max_cache_bytes = 0
        self._capture()

    def _check(self):
        require(not self.closed, "range view closed")
        require(self.failed is None, "sticky previous range refusal")
        if self.clock() >= self.deadline_ns:
            self.failed = "TimeoutError"
            self.cache.clear()
            raise TimeoutError("fixed original artifact read deadline")

    def _timeout(self):
        self._check()
        remaining = self.deadline_ns - self.clock()
        if remaining <= 0:
            self.failed = "TimeoutError"
            self.cache.clear()
            raise TimeoutError("fixed original artifact read deadline")
        return min(30.0, remaining / 1e9)

    @staticmethod
    def _status(response):
        status = getattr(response, "status", None)
        return response.getcode() if status is None else status

    @staticmethod
    def _headers(response):
        return {name: response.headers.get(name)
                for name in ("Content-Length", "Content-Range", "ETag", "Last-Modified", "Content-Encoding")}

    @staticmethod
    def _content_length(headers, expected):
        value = headers["Content-Length"]
        if value is not None:
            require(re.fullmatch(r"[0-9]+", value) is not None and int(value) == expected,
                    "complete HTTP content length")
        require(headers["Content-Encoding"] in (None, "identity"), "no HTTP content transformation")

    def _capture(self):
        h, block, count = sha256(), bytearray(), 0
        try:
            request = urllib.request.Request(self.url, headers={"Accept-Encoding": "identity"})
            with self.opener(request, timeout=self._timeout()) as response:
                require(self._status(response) == 200, "initial full GET status")
                headers = self._headers(response)
                self._content_length(headers, self.size)
                require(headers["Content-Range"] is None, "initial full GET cannot be partial")
                while True:
                    self._check()
                    data = response.read(min(1 << 20, self.size - count + 1))
                    require(isinstance(data, bytes), "full GET returned bytes")
                    if not data:
                        break
                    count += len(data)
                    require(count <= self.size, "original artifact full GET overrun")
                    h.update(data)
                    at = 0
                    while at < len(data):
                        take = min(self.block_bytes - len(block), len(data) - at)
                        block.extend(data[at:at + take])
                        at += take
                        if len(block) == self.block_bytes:
                            self.block_digests.append(sha256(block).hexdigest())
                            block.clear()
                require(count == self.size and h.hexdigest() == self.digest, "complete original artifact SHA256")
                if block:
                    self.block_digests.append(sha256(block).hexdigest())
                require(len(self.block_digests) == (self.size + self.block_bytes - 1) // self.block_bytes,
                        "complete fixed block commitment count")
                self.initial_headers = headers
                self.initial_read_bytes = count
            self._check()
        except BaseException as error:
            self.failed = type(error).__name__
            raise

    def _block(self, index):
        self._check()
        if index in self.cache:
            self.cache_hits += 1
            value = self.cache.pop(index)
            self.cache[index] = value
            return value
        start = index * self.block_bytes
        stop = min(self.size, start + self.block_bytes)
        require(0 <= start < stop <= self.size, "range block extent")
        expected = stop - start
        try:
            request = urllib.request.Request(
                self.url, headers={"Range": "bytes=%d-%d" % (start, stop - 1), "Accept-Encoding": "identity"})
            with self.opener(request, timeout=self._timeout()) as response:
                require(self._status(response) == 206, "range GET must return 206")
                headers = self._headers(response)
                self._content_length(headers, expected)
                require(headers["Content-Range"] == "bytes %d-%d/%d" % (start, stop - 1, self.size),
                        "exact HTTP Content-Range")
                for name in ("ETag", "Last-Modified"):
                    if self.initial_headers[name] is not None:
                        require(headers[name] == self.initial_headers[name], "original response identity " + name)
                data = bytearray()
                while True:
                    self._check()
                    chunk = response.read(min(1 << 20, expected - len(data) + 1))
                    require(isinstance(chunk, bytes), "range GET returned bytes")
                    if not chunk:
                        break
                    data.extend(chunk)
                    require(len(data) <= expected, "range body overrun")
                require(len(data) == expected, "complete range EOF")
                actual = sha256(data).hexdigest()
                require(actual == self.block_digests[index], "range bytes differ from original complete SHA pass")
                value = bytes(data)
            self._check()
            self.range_read_bytes += len(value)
            self.range_observations.append({
                "block": index, "start": start, "end_exclusive": stop, "bytes": len(value),
                "sha256": actual, "http_status": 206, "headers": headers,
                "equal_original_fixed_block": True,
            })
            while len(self.cache) >= self.cache_blocks:
                self.cache.popitem(last=False)
            self.cache[index] = value
            self.max_cache_bytes = max(self.max_cache_bytes, sum(map(len, self.cache.values())))
            require(self.max_cache_bytes <= self.block_bytes * self.cache_blocks, "cache extent bound")
            return value
        except BaseException as error:
            self.failed = type(error).__name__
            self.cache.clear()
            raise

    def readable(self):
        return not self.closed

    def seekable(self):
        return not self.closed

    def tell(self):
        self._check()
        return self.position

    def seek(self, offset, whence=io.SEEK_SET):
        self._check()
        require(type(offset) is int and type(whence) is int, "integer seek")
        if whence == io.SEEK_SET:
            target = offset
        elif whence == io.SEEK_CUR:
            target = self.position + offset
        elif whence == io.SEEK_END:
            target = self.size + offset
        else:
            raise ValueError("invalid whence")
        require(target >= 0, "nonnegative seek")
        self.position = target
        return target

    def read(self, size=-1):
        self._check()
        require(type(size) is int and size >= -1, "integer read size")
        available = max(0, self.size - self.position)
        count = available if size == -1 else min(size, available)
        require(count <= self.max_read, "single read exceeds fixed observation memory bound")
        if count == 0:
            return b""
        start = self.position
        data = bytearray()
        try:
            while len(data) < count:
                position = start + len(data)
                index, inside = divmod(position, self.block_bytes)
                block = self._block(index)
                take = min(count - len(data), len(block) - inside)
                require(take > 0, "forward range read")
                data.extend(block[inside:inside + take])
            self._check()
            require(len(data) == count, "read fulfilled complete requested or EOF extent")
            self.position = start + count
            return bytes(data)
        except BaseException as error:
            self.failed = type(error).__name__
            self.cache.clear()
            raise

    def readinto(self, buffer):
        data = self.read(len(buffer))
        buffer[:len(data)] = data
        return len(data)

    def finish_observation(self):
        self._check()
        return {
            "schema": "hepta.original-artifact-fixed-block-range.v1",
            "original_bytes": self.size, "original_sha256": self.digest,
            "initial_full_sha_pass_bytes": self.initial_read_bytes,
            "initial_response_headers": self.initial_headers,
            "fixed_block_bytes": self.block_bytes, "original_block_sha256": self.block_digests,
            "cache_block_limit": self.cache_blocks, "max_cache_bytes": self.max_cache_bytes,
            "max_single_materialized_read": self.max_read,
            "range_bytes_read": self.range_read_bytes, "range_observations": self.range_observations,
            "cache_hits": self.cache_hits, "original_deadline_ns": self.deadline_ns,
            "file_writes": 0, "native_executions": 0,
            "filesystem_physical_identity_claimed": False,
            "all_returned_bytes_bound_to_original_complete_sha_pass": True,
            "all_archive_members_crc_read": False,
            "scope": "transport only; the caller must still read every archive member and validate CRC/SHA",
        }

    def close(self):
        cache = getattr(self, "cache", None)
        if cache is not None:
            cache.clear()
        super().close()
