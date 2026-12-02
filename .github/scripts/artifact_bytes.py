#!/usr/bin/env python3
"""Read every byte of fixed original artifacts; never execute or extract members."""
from __future__ import annotations
import base64, hashlib, io, json, os, stat, subprocess, sys, tarfile, urllib.error, urllib.parse, urllib.request, zipfile
from pathlib import Path, PurePosixPath

def require(condition, message):
    if not condition:
        raise ValueError(message)

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def object_sha(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()

def safe_name(name):
    path = PurePosixPath(name)
    require(type(name) is str and name and not path.is_absolute()
            and ".." not in path.parts and "\\" not in name
            and str(path) == name.rstrip("/"), "unsafe archive member")
    return name

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def request_api(repository, suffix, binary=False):
    url = "https://api.github.com/repos/" + repository + "/" + suffix
    request = urllib.request.Request(url, headers={
        "Authorization": "Bearer " + os.environ["GH_TOKEN"],
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "hia-source-derivation-readback"})
    try:
        response = urllib.request.build_opener(NoRedirect).open(request, timeout=90)
    except urllib.error.HTTPError as error:
        require(binary and error.code in (301, 302, 303, 307, 308),
                "unexpected GitHub response status " + str(error.code))
        location = error.headers["Location"]
        require(urllib.parse.urlsplit(location).scheme == "https", "non-HTTPS artifact redirect")
        # Credentials are never forwarded from the GitHub API to artifact storage.
        response = urllib.request.urlopen(location, timeout=90)
    with response:
        raw = response.read()
    return raw if binary else json.loads(raw)

def read_zip(raw, retain):
    rows, selected = [], {}
    seen = set()
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        for member in archive.infolist():
            name = safe_name(member.filename)
            require(name not in seen, "duplicate ZIP member")
            seen.add(name)
            kind = stat.S_IFMT(member.external_attr >> 16)
            if member.is_dir():
                require(kind in (0, stat.S_IFDIR), "non-directory ZIP directory")
                continue
            require(kind in (0, stat.S_IFREG), "non-regular ZIP member")
            require(not member.flag_bits & 1, "encrypted ZIP member")
            data = archive.read(member)  # Checks CRC while reading the complete original bytes.
            require(len(data) == member.file_size, "ZIP member byte count differs")
            rows.append({"path": name, "mode": member.external_attr >> 16, **pin(data)})
            if name in retain:
                selected[name] = data
    require(set(selected) == set(retain), "required ZIP members missing")
    return rows, selected

def read_delivery(raw, files):
    require(type(files) is dict and len(files) == 13, "delivery must contain thirteen files")
    seen, payloads = set(), {}
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as archive:
        for member in archive:
            name = safe_name(member.name)
            require(name not in seen and name in files, "duplicate or foreign TAR member")
            seen.add(name)
            require(member.isfile() and not member.issym() and not member.islnk(),
                    "delivery must use regular standalone files")
            row = files[name]
            require(member.mode == row["mode"] and member.size == row["bytes"], "delivery mode or size differs")
            data = archive.extractfile(member).read()
            require(pin(data) == {key: row[key] for key in ("bytes", "sha256")}, "delivery byte digest differs")
            require(object_sha(data) == row["git_blob"], "delivery Git blob differs")
            require(row["git_mode"] == ("100755" if member.mode & 0o100 else "100644"), "Git mode differs")
            payloads[name] = data
    require(seen == set(files), "delivery member set differs")
    return payloads

