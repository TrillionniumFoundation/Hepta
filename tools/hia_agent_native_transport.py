"""Bounded stdio MCP transport used by HIA qualification and fresh clients.

This module carries no HIA grammar, examples, optimizer or task fixture.
"""
from __future__ import annotations

from contextlib import contextmanager
import json
import math
import os
import select
import subprocess
import tempfile
import time


def json_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


class QualificationFailure(AssertionError):
    pass


def _strict_json(line):
    def unique_fields(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate JSON-RPC field: " + key)
            result[key] = value
        return result

    def reject_constant(value):
        raise ValueError("nonfinite JSON-RPC value: " + value)

    def finite_float(value):
        number = float(value)
        if not math.isfinite(number):
            reject_constant(value)
        return number

    return json.loads(line, object_pairs_hook=unique_fields,
                      parse_constant=reject_constant, parse_float=finite_float)


def strict_jsonrpc_message(line):
    """Reject ambiguous or non-JSON server frames before trusting any RPC id."""
    try:
        return _strict_json(line)
    except (ValueError, UnicodeError) as error:
        raise QualificationFailure("invalid MCP JSON-RPC frame: " + str(error)) from error


class MCPStdio:
    """An actual newline-delimited MCP client with bounded waits and readback.

    The server command is administrator supplied on this CLI, never a HIA tool
    argument. A nonterminal HIA operation is observed by replaying its exact
    original call; a fresh request key is never manufactured for a retry.
    """

    def __init__(self, command, *, cwd=None, env=None, timeout=180):
        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError("MCP timeout must be finite and positive")
        self.timeout = timeout
        self._operation_deadline = None
        self._write_failed = False
        self.stderr_file = tempfile.TemporaryFile(mode="w+b")
        self.process = subprocess.Popen(command, cwd=cwd, env=env, stdin=subprocess.PIPE,
                                        stdout=subprocess.PIPE, stderr=self.stderr_file,
                                        bufsize=0, start_new_session=True)
        self.counter = 0
        self.pending_bytes = b""
        self.protocol_records = []
        try:
            os.set_blocking(self.process.stdin.fileno(), False)
            self.initialized = self.rpc("initialize", {
                "protocolVersion": "2025-03-26", "capabilities": {},
                "clientInfo": {"name": "hia-agent-native-qualification", "version": "1"}})
            self.notify("notifications/initialized", {})
        except BaseException:
            self.close()
            raise

    def notify(self, method, params):
        deadline = self._deadline()
        message = {"jsonrpc": "2.0", "method": method, "params": params}
        self._write_message(json_bytes(message) + b"\n", deadline)

    def _deadline(self):
        deadline = time.monotonic() + self.timeout
        if self._operation_deadline is not None:
            deadline = min(deadline, self._operation_deadline)
        return deadline

    @staticmethod
    def _remaining(deadline):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("MCP operation deadline expired; operation outcome is unknown")
        return remaining

    @contextmanager
    def _operation(self):
        previous = self._operation_deadline
        deadline = self._deadline()
        self._operation_deadline = deadline
        try:
            yield deadline
        finally:
            self._operation_deadline = previous

    def _write_message(self, raw, deadline):
        """Own every partial pipe write inside the same operation deadline."""
        if self._write_failed:
            raise QualificationFailure("MCP write outcome is unknown; reconnect before recovery")
        offset = 0
        fd = self.process.stdin.fileno()
        try:
            while offset < len(raw):
                remaining = self._remaining(deadline)
                _, ready, _ = select.select([], [fd], [], min(remaining, 1))
                if not ready:
                    if self.process.poll() is not None:
                        raise QualificationFailure("MCP server exited during request transmission")
                    continue
                self._remaining(deadline)
                try:
                    count = os.write(fd, raw[offset:offset + 65536])
                except (BlockingIOError, InterruptedError):
                    continue
                if count <= 0:
                    raise QualificationFailure("MCP request pipe made no progress")
                offset += count
            self._remaining(deadline)
        except BaseException:
            # A new frame after an incomplete prefix would corrupt the stream.
            # Never synthesize or automatically resend the uncertain request.
            self._write_failed = True
            raise

    def _read_message(self, deadline):
        while True:
            remaining = self._remaining(deadline)
            if b"\n" in self.pending_bytes:
                line, self.pending_bytes = self.pending_bytes.split(b"\n", 1)
                if line.strip():
                    message = strict_jsonrpc_message(line)
                    self._remaining(deadline)
                    return message
                continue
            ready, _, _ = select.select([self.process.stdout], [], [], min(remaining, 1))
            if not ready:
                if self.process.poll() is not None:
                    raise QualificationFailure("MCP server exited: " + self.stderr())
                continue
            chunk = os.read(self.process.stdout.fileno(), 65536)
            if not chunk:
                raise QualificationFailure("MCP stream closed: " + self.stderr())
            self.pending_bytes += chunk
            if len(self.pending_bytes) > 4 * 1024 * 1024:
                raise QualificationFailure("MCP response exceeded qualification client limit")

    def rpc(self, method, params):
        deadline = self._deadline()
        self._remaining(deadline)
        self.counter += 1
        request = {"jsonrpc": "2.0", "id": self.counter, "method": method, "params": params}
        self._write_message(json_bytes(request) + b"\n", deadline)
        while True:
            response = self._read_message(deadline)
            self.protocol_records.append({"request": request, "response": response})
            if not isinstance(response, dict):
                raise QualificationFailure("MCP server emitted a non-object JSON-RPC message")
            if "id" not in response:
                # Server-side notifications may occur between responses.
                if response.get("jsonrpc") != "2.0" or not isinstance(response.get("method"), str):
                    raise QualificationFailure("MCP server emitted a malformed notification")
                continue
            # Python considers True == 1 and 1.0 == 1. Require the exact
            # JSON-RPC request-id type, not numeric/coercive equality.
            if type(response["id"]) is not type(request["id"]) or response["id"] != request["id"]:
                continue
            if (response.get("jsonrpc") != "2.0"
                    or ("error" in response) == ("result" in response)):
                raise QualificationFailure("MCP server emitted a malformed matching response")
            if "error" in response:
                raise QualificationFailure(f"MCP {method} error: {response['error']}")
            self._remaining(deadline)
            return response["result"]

    @staticmethod
    def _domain_result(result):
        structured = result.get("structuredContent")
        if isinstance(structured, dict) and "contract_version" in structured:
            return structured
        for content in result.get("content", []):
            if content.get("type") == "text":
                try:
                    value = _strict_json(content["text"])
                except (json.JSONDecodeError, TypeError, UnicodeError):
                    continue
                except ValueError as error:
                    raise QualificationFailure("invalid typed HIA envelope: " + str(error)) from error
                if isinstance(value, dict) and "contract_version" in value:
                    return value
        raise QualificationFailure("MCP tool returned no typed HIA envelope: " + json.dumps(result))

    def call(self, tool, arguments):
        with self._operation() as deadline:
            while True:
                result = self._domain_result(self.rpc("tools/call", {"name": tool, "arguments": arguments}))
                if result.get("status") != "accepted":
                    self._remaining(deadline)
                    return result
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return result  # accepted remains accepted; never manufacture completion
                time.sleep(min(0.05, remaining))
                if time.monotonic() >= deadline:
                    return result  # do not start another poll outside the original bound

    def list_tools(self):
        with self._operation() as deadline:
            result = self.rpc("tools/list", {})
            tools = list(result.get("tools", []))
            while result.get("nextCursor"):
                result = self.rpc("tools/list", {"cursor": result["nextCursor"]})
                tools.extend(result.get("tools", []))
            self._remaining(deadline)
            return tools

    def stderr(self):
        self.stderr_file.flush()
        return os.pread(self.stderr_file.fileno(), 65536, 0).decode("utf-8", errors="replace")

    def close(self):
        if self.process.stdin and not self.process.stdin.closed:
            try:
                self.process.stdin.close()
            except OSError:
                pass
        try:
            self.process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.process.terminate()
            try:
                self.process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=10)
        if self.process.stdout and not self.process.stdout.closed:
            self.process.stdout.close()
        self.stderr_file.close()

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        self.close()

