"""Download and pin one existing failed Actions artifact; never execute its contents."""
import hashlib,json,os,stat,sys,urllib.error,urllib.parse,urllib.request
from pathlib import Path
PIN={"bytes":307922874,"sha256":"edbe89b65492ff567a65cc7a0f691418ecf2bff62c39f13643a7c60f4d20b31c","git_blob":"8c07fc4841a19389df3fea55576a872384e96e98"}
RUN=49483320956
JOB=152331927728
ARTIFACT=16853137678
HEAD="0c6efbae4f8d90e9b89587a0db1b245521f95e1a"
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):return None
def need(ok,msg):
 if not ok:raise ValueError(msg)
def pin(raw):
 return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
         "git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
def write(path,raw,mode=0o600):
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_CLOEXEC|os.O_NOFOLLOW,mode)
 try:
  view=memoryview(raw);at=0
  while at<len(raw):
   n=os.write(fd,view[at:]);need(n>0,"write progress");at+=n
  os.fsync(fd);need(os.fstat(fd).st_size==len(raw),"complete file write")
 finally:os.close(fd)
def main():
 root=Path(os.environ["HIA_DOWNLOAD_ROOT"]);output=Path(os.environ["HIA_READBACK_OUTPUT"])
 root.mkdir(mode=0o700);output.mkdir(mode=0o700)
 token=os.environ.pop("GITHUB_TOKEN");need(bool(token),"read-only Actions token")
 api="https://api.github.com/repos/TrillionniumFoundation/Hepta/"
 opener=urllib.request.build_opener(NoRedirect())
 headers={"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28"}
 values={}
 for name,suffix in (("ORIGINAL_RUN.json","actions/runs/"+str(RUN)),("ORIGINAL_ARTIFACT.json","actions/artifacts/"+str(ARTIFACT))):
  try:
   with opener.open(urllib.request.Request(api+suffix,headers=headers),timeout=30) as r:raw=r.read(1048577)
   need(len(raw)<=1048576,"metadata bound")
  except BaseException as e:raise RuntimeError("Original metadata fetch failed: "+type(e).__name__) from None
  write(output/name,raw);values[name]=json.loads(raw)
 run=values["ORIGINAL_RUN.json"];artifact=values["ORIGINAL_ARTIFACT.json"]
 need(run["id"]==RUN and run["head_sha"]==HEAD and run["status"]=="completed" and run["conclusion"]=="failure" and run["run_attempt"]==1,"exact original failed run")
 need(artifact["id"]==ARTIFACT and artifact["size_in_bytes"]==PIN["bytes"] and artifact["expired"] is False and artifact["workflow_run"]["id"]==RUN and artifact["digest"]=="sha256:"+PIN["sha256"],"exact original artifact metadata")
 request=urllib.request.Request(api+"actions/artifacts/"+str(ARTIFACT)+"/zip",headers=headers)
 try:opener.open(request,timeout=30)
 except urllib.error.HTTPError as e:
  need(e.code in (301,302,303,307,308),"artifact redirect status");location=e.headers["Location"]
 else:raise ValueError("Missing fixed artifact redirect")
 del token,headers,request
 url=urllib.parse.urlsplit(location)
 need(url.scheme=="https" and url.username is None and url.password is None and url.hostname is not None,"HTTPS artifact redirect")
 need(url.hostname.endswith((".blob.core.windows.net",".githubusercontent.com",".amazonaws.com")),"original GitHub artifact host")
 try:
  with urllib.request.urlopen(location,timeout=45) as r:raw=r.read(PIN["bytes"]+1)
 except BaseException as e:raise RuntimeError("Original artifact download failed: "+type(e).__name__) from None
 need(pin(raw)==PIN,"complete original bytes/SHA256/Git")
 path=root/"original.zip";write(path,raw,0o400)
 with path.open("rb") as f:after=f.read(PIN["bytes"]+1)
 need(pin(after)==PIN,"complete retained original readback")
 report={"status":"ORIGINAL_FAILED_ARTIFACT_RETAINED","original_run_id":RUN,"original_job_id":JOB,"original_artifact_id":ARTIFACT,
         "archive":PIN,"native_or_product_execution":False,"original_fullcold_passed":False,"download_token_removed_before_content_download":True}
 data=(json.dumps(report,sort_keys=True,indent=2)+"\n").encode();write(output/"DOWNLOAD.json",data)
 print(json.dumps(report,sort_keys=True),flush=True)
if __name__=="__main__":main()
