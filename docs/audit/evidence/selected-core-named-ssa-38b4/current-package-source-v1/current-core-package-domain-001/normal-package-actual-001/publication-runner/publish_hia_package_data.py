"""Publish one exact, already generated data blob; execute no project source."""
from pathlib import Path
import base64, hashlib, json, os, stat, urllib.request

REPOSITORY = "TrillionniumFoundation/Hepta"
EXPECTED_GIT = "d2eadc1e5007f3b3929e5e555892c97b48c480f2"
EXPECTED_SHA256 = "d61d0c90abfb30dcfabd651b5724cde5dff245a645d257ebd4c13c064f521fbd"
EXPECTED_BYTES = 13538265
INPUT_COMMIT = "e9ea19974eaf98f2837f21970270e56ac69a416f"
PARTS = ("fragment-000.b64", "fragment-001.b64", "fragment-002.b64", "fragment-003.b64", "fragment-004.b64", "fragment-005.b64", "fragment-006.b64", "fragment-007.b64", "fragment-008.b64", "fragment-009.b64", "fragment-010.b64", "fragment-011.b64", "fragment-012.b64", "fragment-013.b64", "fragment-014.b64", "fragment-015.b64", "fragment-016.b64", "fragment-017.b64")

def pin(raw):
 return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
         "git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}

def post_blob(content,encoding):
 body=json.dumps({"content":content,"encoding":encoding},separators=(",",":")).encode("utf-8")
 request=urllib.request.Request("https://api.github.com/repos/"+REPOSITORY+"/git/blobs",
   data=body,method="POST",headers={
    "Authorization":"Bearer "+os.environ["HIA_ARTIFACT_PUBLISH_TOKEN"],
    "Accept":"application/vnd.github+json","Content-Type":"application/json",
    "X-GitHub-Api-Version":"2022-11-28"})
 with urllib.request.urlopen(request,timeout=60) as response:
  result=json.loads(response.read(1<<20))
 return result["sha"]

def main():
 assert os.environ["GITHUB_REPOSITORY"]==REPOSITORY
 root=Path("payload")
 manifest=json.loads((root/"manifest.json").read_text())
 assert manifest["schema"]=="hepta.normal-package-history.transport.v1"
 assert manifest["source_input"]==INPUT_COMMIT
 assert manifest["git_blob"]==EXPECTED_GIT and manifest["sha256"]==EXPECTED_SHA256
 assert manifest["bytes"]==EXPECTED_BYTES
 assert [r["path"] for r in manifest["parts"]]==list(PARTS)
 pieces=[]
 for row in manifest["parts"]:
  path=root/row["path"];before=path.lstat()
  assert stat.S_ISREG(before.st_mode) and before.st_nlink==1
  raw=path.read_bytes();after=path.lstat()
  assert (before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
  assert pin(raw)=={k:row[k] for k in ("bytes","sha256","git_blob")}
  pieces.append(raw.decode("ascii"))
 text="".join(pieces)
 raw=base64.b64decode(text,validate=True)
 assert base64.b64encode(raw).decode("ascii")==text
 expected={"bytes":EXPECTED_BYTES,"sha256":EXPECTED_SHA256,"git_blob":EXPECTED_GIT}
 assert pin(raw)==expected
 published=post_blob(text,"base64")
 assert published==EXPECTED_GIT
 receipt={"schema":"hepta.exact-data-blob-publication.v1","status":"PASS",
   "repository":REPOSITORY,"source_input":INPUT_COMMIT,"runner_head":os.environ["GITHUB_SHA"],
   "normal_output":expected,"parts":manifest["parts"],"server_blob_sha":published,
   "project_source_native_vm_install_or_worker_executed":False,"normal_author_or_tests_rerun":False,
   "ref_mutated_by_publisher":False}
 receipt_raw=json.dumps(receipt,indent=2,sort_keys=True)+"\n"
 Path("PUBLICATION_RESULT.json").write_text(receipt_raw)
 receipt_sha=post_blob(receipt_raw,"utf-8")
 assert receipt_sha==pin(receipt_raw.encode())["git_blob"]
 print(receipt_raw,end="")
 print(json.dumps({"receipt_blob_sha":receipt_sha,"receipt":pin(receipt_raw.encode())},sort_keys=True))

if __name__=="__main__":main()
