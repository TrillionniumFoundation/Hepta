"""Bounded real-byte and synthetic metadata controls; no native gate is run."""
import base64,copy,hashlib,io,json,os,pathlib,stat,struct,sys,tempfile,types,unittest,warnings,zipfile
from unittest import mock
SOURCE=pathlib.Path(sys.argv[1]).absolute()
RAW=SOURCE.read_bytes()
M=types.ModuleType("owner_metadata_control")
M.__file__=str(SOURCE)
exec(compile(RAW,str(SOURCE),"exec"),M.__dict__)
REAL_OWNERS=[
  {
    "path": "hia-cold.native-cold/cold/process-owner.receipt",
    "artifact_id": 15689146391,
    "bytes": 848,
    "sha256": "bc1d8011f7f9b8271d3544bff29fa5db880c97ba99a1976dceca54de6ac265a9",
    "raw_base64": "SElBQ09SMDECAAAAAAAAALMOAAAAAAAAsQ4AAAAAAACfMkD9KgAAAJ86FuZUAAAAtAAAAAAAAAAAXtCyAAAAALQOAAAAAAAAfAAAAAAAAAABAAAAAAAAAAAAAAAAAAAAAQAAAAAAAAABAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAKAAAAAAAAAAAAAAAAAAAABAAAAAAAAACZAlzmVAAAAJlgLJlVAAAAAAAAAAAAAAABAAAAAAAAAFiwnudUAAAAAAAAAAAAAAAAEAAAAAAAAABAAAAAAAAAAAABAAAAAAABAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAALQOAAAAAAAAF0kAAAAAAACxDgAAAAAAALEOAAAAAAAAsw4AAAAAAAADAAAAAAAAAF+bAAAAAAAAlowAAAAAAACxDgAAAAAAALEOAAAAAAAAsw4AAAAAAAACAAAAAAAAAGCbAAAAAAAAlowAAAAAAACxDgAAAAAAALEOAAAAAAAAsw4AAAAAAAACAAAAAAAAAIebAAAAAAAA6owAAAAAAACxDgAAAAAAALEOAAAAAAAAsw4AAAAAAAACAAAAAAAAAAEAAAAAAAAAfjS3kCsAAAC0DgAAAAAAAAAAAAAAAAAAAAAAAAAAAAACAAAAAAAAACQRXOZUAAAAtA4AAAAAAAAXSQAAAAAAALEOAAAAAAAABAAAAAAAAAAkEVzmVAAAALQOAAAAAAAAF0kAAAAAAAAJAAAAAAAAAAIAAAAAAAAAqRND51QAAABfmwAAAAAAAJaMAAAAAAAAsQ4AAAAAAAACAAAAAAAAAKkTQ+dUAAAAYJsAAAAAAACWjAAAAAAAALEOAAAAAAAAAgAAAAAAAACpE0PnVAAAAIebAAAAAAAA6owAAAAAAACxDgAAAAAAAAUAAAAAAAAAqRND51QAAAC0DgAAAAAAABdJAAAAAAAAfAAAAAAAAAAFAAAAAAAAAKkTQ+dUAAAAX5sAAAAAAACWjAAAAAAAAPH/////////BQAAAAAAAACpE0PnVAAAAGCbAAAAAAAAlowAAAAAAADx/////////wUAAAAAAAAAqRND51QAAACHmwAAAAAAAOqMAAAAAAAASgAAAAAAAAA="
  },
  {
    "path": "hia-cold.native-cold/toolchain/process-owner.receipt",
    "artifact_id": 15689146391,
    "bytes": 464,
    "sha256": "74f9d4592313ec7effd361d1f70eef5f1612fd2dbfb36514d4628a1a66d4a644",
    "raw_base64": "SElBQ09SMDEAAAAAAAAAADELAAAAAAAAKwsAAAAAAAA2NhIREwAAADY+6Pk8AAAAtAAAAAAAAAAAXtCyAAAAADILAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEAAAAAAAAAAQAAAAAAAAABAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEAAAAAAAAAAAAAAAAAAAAAQAAAAAAAADJdibRIwAAAMnU9oMkAAAAAAAAAAAAAAABAAAAAAAAAKH4hdEjAAAAAAAAAAAAAAAAEAAAAAAAAABAAAAAAAAAAAABAAAAAAABAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADILAAAAAAAA/R8AAAAAAAArCwAAAAAAACsLAAAAAAAAMQsAAAAAAAACAAAAAAAAAAEAAAAAAAAAwlNVERMAAAAyCwAAAAAAAAAAAAAAAAAAAAAAAAAAAAADAAAAAAAAAGxmJtEjAAAAMgsAAAAAAAABAAAAAAAAAAAAAAAAAAAAAgAAAAAAAACagCbRIwAAADILAAAAAAAA/R8AAAAAAAArCwAAAAAAAAUAAAAAAAAAmoAm0SMAAAAyCwAAAAAAAP0fAAAAAAAAAAAAAAAAAAA="
  }
]
WANTED=("prepare.json","terminal-admission.json","reader.stdout","reader.stderr","readback/report.json","readback/original-small-receipts.json","readback/physical-phase-index.json")
def zip_bytes(extra=None,symlink=None,duplicate=None):
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,"w",compression=zipfile.ZIP_STORED) as archive:
        for name in (*WANTED,"unselected-original-payload.bin"):
            info=zipfile.ZipInfo(name);info.create_system=3;info.external_attr=(stat.S_IFREG|0o600)<<16
            archive.writestr(info,b"original complete "+name.encode())
        if extra is not None:archive.writestr(extra,b"x")
        if symlink is not None:
            info=zipfile.ZipInfo(symlink);info.create_system=3;info.external_attr=(stat.S_IFLNK|0o700)<<16;archive.writestr(info,b"../external")
        if duplicate is not None:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore",UserWarning);archive.writestr(duplicate,b"second bytes")
    return stream.getvalue()
def api_metadata(case="formal"):
    expected=M.CASES[case]
    return {
        "actions/runs/"+str(M.EXPORT_RUN):{"id":M.EXPORT_RUN,"head_sha":M.EXPORT_COMMIT,"status":"completed","conclusion":"success","run_attempt":1,"repository":{"id":1432132756}},
        "actions/jobs/"+str(expected["job_id"]):{"id":expected["job_id"],"run_id":M.EXPORT_RUN,"head_sha":M.EXPORT_COMMIT,"status":"completed","conclusion":"success","run_attempt":1},
        "actions/artifacts/"+str(expected["artifact_id"]):{"id":expected["artifact_id"],"name":expected["name"],"size_in_bytes":expected["bytes"],"digest":"sha256:"+expected["sha256"],"expired":False,"workflow_run":{"id":M.EXPORT_RUN,"head_sha":M.EXPORT_COMMIT}},
        "actions/artifacts/"+str(expected["artifact_id"])+"/zip":"https://fixed.blob.core.windows.net/container/private",
    }
class OwnerMetadataControls(unittest.TestCase):
    def test_real_fullcold_and_seven_stage_owner_bytes(self):
        rows=[M.decode_owner(x) for x in REAL_OWNERS]
        cold=next(x for x in rows if x["path"].endswith("/cold/process-owner.receipt"))
        tool=next(x for x in rows if x["path"].endswith("/toolchain/process-owner.receipt"))
        self.assertEqual((cold["bytes"],cold["original_result_status"],cold["native_work_ns"],cold["native_cleanup_ns"]),(848,2,"180004573178","21147071"))
        self.assertEqual((tool["bytes"],tool["original_result_status"],tool["native_work_ns"],tool["native_cleanup_ns"]),(464,0,"71942029459","6259160"))
        self.assertEqual(cold["header"]["leader_reaped"],"1")
        self.assertEqual(cold["header"]["timed_out"],"1")
        self.assertEqual(cold["header"]["remaining_direct_children"],"0")
    def test_wrong_raw_owner_pin_refused_before_interpretation(self):
        for original in REAL_OWNERS:
            row=copy.deepcopy(original);raw=bytearray(base64.b64decode(row["raw_base64"]));raw[-1]^=1;row["raw_base64"]=base64.b64encode(raw).decode()
            with self.assertRaisesRegex(ValueError,"receipt pin"):M.decode_owner(row)
    def test_owner_complete_extent_and_monotonic_fields(self):
        row=copy.deepcopy(REAL_OWNERS[0]);original=base64.b64decode(row["raw_base64"])
        for altered in (original[:-1],original+b"x",original[:128]+struct.pack("<Q",999999)+original[136:],original[:152]+struct.pack("<Q",0)+original[160:]):
            changed={**row,**M.pin(altered),"raw_base64":base64.b64encode(altered).decode()}
            with self.assertRaises(ValueError):M.decode_owner(changed)
    def test_duplicate_json_key_rejected(self):
        with self.assertRaisesRegex(ValueError,"duplicate"):M.parse(b'{"a":1,"a":2}')
    def test_all_zip_members_are_read_including_unselected(self):
        raw=zip_bytes()
        selected,inventory=M.full_zip(io.BytesIO(raw))
        self.assertEqual(set(selected),set(WANTED));self.assertEqual(len(inventory),8)
        self.assertEqual(inventory[-1]["sha256"],hashlib.sha256(b"original complete unselected-original-payload.bin").hexdigest())
        bad=bytearray(raw);start=bad.index(b"original complete unselected-original-payload.bin");bad[start]^=1
        with self.assertRaises(zipfile.BadZipFile):M.full_zip(io.BytesIO(bad))
    def test_unsafe_zip_paths_duplicates_and_symlinks(self):
        for raw in (zip_bytes(extra="../outside"),zip_bytes(extra="/absolute"),zip_bytes(extra="a\\b"),zip_bytes(extra="a/./b"),zip_bytes(symlink="link"),zip_bytes(duplicate=WANTED[0])):
            with self.assertRaises(ValueError):M.full_zip(io.BytesIO(raw))
    def test_missing_selected_metadata_fails(self):
        stream=io.BytesIO()
        with zipfile.ZipFile(stream,"w") as z:z.writestr("readback/report.json",b"{}")
        with self.assertRaisesRegex(ValueError,"seven"):M.full_zip(io.BytesIO(stream.getvalue()))
    def test_owned_fd_read_and_durable_full_readback(self):
        with tempfile.TemporaryDirectory(prefix="hepta-owner-metadata-control-") as directory:
            path=pathlib.Path(directory)/"file"
            self.assertEqual(M.save(path,b"actual bytes"),M.pin(b"actual bytes"))
            self.assertEqual(M.read(path),b"actual bytes")
            with self.assertRaises(FileExistsError):M.save(path,b"overwrite")
    def test_final_or_parent_symlink_and_hardlink_refused(self):
        with tempfile.TemporaryDirectory(prefix="hepta-owner-metadata-control-") as directory:
            root=pathlib.Path(directory);p=root/"file";p.write_bytes(b"x")
            q=root/"link";q.symlink_to(p)
            with self.assertRaises(OSError):M.read(q)
            d=root/"dir";d.mkdir();(d/"child").write_bytes(b"x")
            (root/"parent-link").symlink_to(d,target_is_directory=True)
            with self.assertRaises(OSError):M.read(root/"parent-link"/"child")
            os.link(p,root/"hard")
            with self.assertRaises(ValueError):M.read(p)
    def test_held_fd_change_detected(self):
        with tempfile.TemporaryDirectory(prefix="hepta-owner-metadata-control-") as directory:
            path=pathlib.Path(directory)/"file";path.write_bytes(b"before")
            item=M.owned_open(path,64)
            try:
                path.write_bytes(b"changed")
                with self.assertRaisesRegex(ValueError,"identity"):M.validate(item)
            finally:M.close(item)
    def test_api_exact_run_job_and_artifact_controls(self):
        fixture=api_metadata()
        with mock.patch.object(M,"api",side_effect=lambda path,redirect=False:copy.deepcopy(fixture[path])):
            metadata,url=M.admit_api("formal")
        self.assertEqual(metadata["run"]["id"],M.EXPORT_RUN);self.assertTrue(url.startswith("https://fixed."))
        mutations=[
            ("actions/runs/"+str(M.EXPORT_RUN),"conclusion","failure"),
            ("actions/runs/"+str(M.EXPORT_RUN),"head_sha","0"*40),
            ("actions/jobs/"+str(M.CASES["formal"]["job_id"]),"status","in_progress"),
            ("actions/jobs/"+str(M.CASES["formal"]["job_id"]),"run_attempt",2),
            ("actions/artifacts/"+str(M.CASES["formal"]["artifact_id"]),"expired",True),
            ("actions/artifacts/"+str(M.CASES["formal"]["artifact_id"]),"digest","sha256:"+"0"*64),
        ]
        for endpoint,key,value in mutations:
            bad=copy.deepcopy(fixture);bad[endpoint][key]=value
            with mock.patch.object(M,"api",side_effect=lambda path,redirect=False:copy.deepcopy(bad[path])):
                with self.assertRaises(ValueError):M.admit_api("formal")
    def test_download_separate_request_never_carries_api_token(self):
        data=b"entire exported bytes";requests=[]
        class Reply(io.BytesIO):
            status=200
        class Opener:
            def open(self,request,timeout):requests.append(request);return Reply(data)
        with tempfile.TemporaryDirectory(prefix="hepta-owner-metadata-control-") as directory:
            with mock.patch.dict(os.environ,{"GITHUB_TOKEN":"TEST-ONLY-SECRET"}),mock.patch.object(M.urllib.request,"build_opener",return_value=Opener()):
                M.download("https://fixed.blob.core.windows.net/opaque",pathlib.Path(directory)/"ok",M.pin(data))
            self.assertIsNone(requests[0].get_header("Authorization"))
            self.assertNotIn("TEST-ONLY-SECRET",str(requests[0].headers))
            with mock.patch.object(M.urllib.request,"build_opener",return_value=Opener()):
                with self.assertRaisesRegex(ValueError,"digest"):M.download("https://fixed.blob.core.windows.net/opaque",pathlib.Path(directory)/"bad",{**M.pin(data),"sha256":"0"*64})
    def test_absolute_deadline_refuses_late_result(self):
        with mock.patch.object(M,"DEADLINE",0):
            with self.assertRaises(TimeoutError):M.check()
if __name__=="__main__":
    if not sys.flags.isolated or not sys.dont_write_bytecode or sys.flags.optimize:raise SystemExit("isolated Python required")
    unittest.main(argv=[sys.argv[0]],verbosity=2)
