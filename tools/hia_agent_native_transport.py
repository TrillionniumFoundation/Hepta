"""Bounded stdio MCP transport used by HIA qualification and fresh clients.

This module carries no HIA grammar, examples, optimizer or task fixture.
"""
from __future__ import annotations

import json
import os
import select
import subprocess
import tempfile
import time


MAX_CATALOG_PAGES = 128
MAX_CATALOG_TOOLS = 4096
MAX_CATALOG_BYTES = 4 * 1024 * 1024


def json_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


class QualificationFailure(AssertionError):
    pass


class MCPStdio:
    """An actual newline-delimited MCP client with bounded waits and readback.

    The server command is administrator supplied on this CLI, never a HIA tool
    argument. A nonterminal HIA operation is observed by replaying its exact
    original call; a fresh request key is never manufactured for a retry.
    """

    def __init__(self, command, *, cwd=None, env=None, timeout=180):
        self.timeout = timeout
        self.stderr_file = tempfile.TemporaryFile(mode="w+b")
        self.process = subprocess.Popen(command, cwd=cwd, env=env, stdin=subprocess.PIPE,
                                        stdout=subprocess.PIPE, stderr=self.stderr_file,
                                        bufsize=0, start_new_session=True)
        self.counter = 0
        self.pending_bytes = b""
        self.protocol_records = []
        try:
            self.initialized = self.rpc("initialize", {
                "protocolVersion": "2025-03-26", "capabilities": {},
                "clientInfo": {"name": "hia-agent-native-qualification", "version": "1"}})
            self.notify("notifications/initialized", {})
        except BaseException:
            self.close()
            raise

    def notify(self, method, params):
        message = {"jsonrpc": "2.0", "method": method, "params": params}
        self.process.stdin.write(json_bytes(message) + b"\n")
        self.process.stdin.flush()

    def _read_message(self, deadline):
        while True:
            if b"\n" in self.pending_bytes:
                line, self.pending_bytes = self.pending_bytes.split(b"\n", 1)
                if line.strip():
                    return json.loads(line)
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("MCP response deadline expired; operation outcome is unknown")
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

    def rpc(self, method, params, *, deadline=None):
        local_deadline = time.monotonic() + self.timeout
        deadline = local_deadline if deadline is None else min(deadline, local_deadline)
        if time.monotonic() >= deadline:
            raise TimeoutError("MCP response deadline expired before request admission")
        self.counter += 1
        request = {"jsonrpc": "2.0", "id": self.counter, "method": method, "params": params}
        self.process.stdin.write(json_bytes(request) + b"\n")
        self.process.stdin.flush()
        while True:
            response = self._read_message(deadline)
            self.protocol_records.append({"request": request, "response": response})
            if response.get("id") != request["id"]:
                continue
            if "error" in response:
                raise QualificationFailure(f"MCP {method} error: {response['error']}")
            return response["result"]

    @staticmethod
    def _domain_result(result):
        structured = result.get("structuredContent")
        if isinstance(structured, dict) and "contract_version" in structured:
            return structured
        for content in result.get("content", []):
            if content.get("type") == "text":
                try:
                    value = json.loads(content["text"])
                except (ValueError, TypeError):
                    continue
                if isinstance(value, dict) and "contract_version" in value:
                    return value
        raise QualificationFailure("MCP tool returned no typed HIA envelope: " + json.dumps(result))

    def call(self, tool, arguments):
        deadline = time.monotonic() + self.timeout
        accepted = None
        while True:
            if accepted is not None and time.monotonic() >= deadline:
                return accepted
            try:
                result = self._domain_result(self.rpc(
                    "tools/call", {"name": tool, "arguments": arguments}, deadline=deadline))
            except TimeoutError:
                if accepted is None:
                    raise
                # A timed-out observation keeps the last original job handle;
                # it grants neither completion nor a replacement request key.
                return accepted
            if result.get("status") != "accepted":
                return result
            accepted = result
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return accepted
            time.sleep(min(0.05, remaining))

    def list_tools(self):
        # Discovery is one bounded operation even when the server paginates it.
        # A repeated cursor cannot restart that budget or grow the catalog forever.
        deadline = time.monotonic() + self.timeout
        tools, names, cursors = [], set(), set()
        params, total_bytes = {}, 0
        for _ in range(MAX_CATALOG_PAGES):
            result = self.rpc("tools/list", params, deadline=deadline)
            if time.monotonic() >= deadline:
                raise TimeoutError("MCP tool discovery deadline expired")
            if not isinstance(result, dict) or not isinstance(result.get("tools"), list):
                raise QualificationFailure("MCP tools/list omitted a tool array")
            total_bytes += len(json_bytes(result))
            if total_bytes > MAX_CATALOG_BYTES or len(tools) + len(result["tools"]) > MAX_CATALOG_TOOLS:
                raise QualificationFailure("MCP tool catalog exceeded qualification client limit")
            for tool in result["tools"]:
                name = tool.get("name") if isinstance(tool, dict) else None
                if not isinstance(name, str) or not name or name in names:
                    raise QualificationFailure("MCP tool catalog has a malformed or repeated tool name")
                names.add(name)
                tools.append(tool)
            cursor = result.get("nextCursor")
            if cursor is None:
                return tools
            if not isinstance(cursor, str) or not cursor or cursor in cursors:
                raise QualificationFailure("MCP tool catalog has an invalid or repeated cursor")
            cursors.add(cursor)
            params = {"cursor": cursor}
        raise QualificationFailure("MCP tool catalog exceeded qualification page limit")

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
