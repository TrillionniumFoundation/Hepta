import pathlib,sys,json,hashlib,stat,time,struct,os,fcntl,subprocess,unittest
base=pathlib.Path('/home/qq/HeptaRuntimeTasks/hia-d10c0-mcp-custody-20261203-b1359-v1');root=base/'source';built=base/'fresh-mcp-components';out=base/'fresh-mcp-execution'
sys.path.insert(0,str(root))
from tools.hia_cold_compiler import read_cold_build_inputs
from tools.qualify_hia_selfhost import invoke
from tools.qualify_hia_selfhost_cli import inspect_executable
cold=read_cold_build_inputs(base/'fresh-cold.json')
rows=json.loads((built/'BUILD_RESULTS.json').read_text());products={r['kind']:r for r in rows}
def pin(path):
 raw=path.read_bytes();return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'mode':stat.S_IMODE(path.stat().st_mode)}
product_before={}
for row in rows:
 for key in ('manifest','image','executable','report'):
  p=pathlib.Path(row[key]['path']);a=pin(p);assert all(a[k]==row[key][k] for k in a);product_before[str(p)]=a
 path=pathlib.Path(row['executable']['path']);inspect_executable(path.read_bytes())
 image=pathlib.Path(row['image']['path']).read_bytes();assert path.read_bytes().endswith(image)
os.environ['HIA_TEST_MCP_CONNECTION_EXE']=products['mcp-connection']['executable']['path']
from tests import test_hia_mcp_request_native as request,test_hia_mcp_reply_native as reply,test_hia_mcp_terminal_native as terminal,test_hia_mcp_negotiation_native as negotiation,test_hia_mcp_catalog_native as catalog,test_hia_mcp_uri_native as uri,test_hia_mcp_schema_native as schema,test_hia_mcp_connection_native as connection,test_hia_agent_read_page_native as page
calls=[];case_root=out/'case-bytes';case_root.mkdir(mode=0o700);seq=0
def call_checked(case,kind,wire,capacity,workspace,descriptor,observe=False):
 global seq
 seq+=1;label=str(seq).zfill(4)+'-'+kind;folder=case_root/label;folder.mkdir(mode=0o700)
 (folder/'input.bin').write_bytes(wire);row=products[kind];image=pathlib.Path(row['image']['path']);exe=pathlib.Path(row['executable']['path'])
 status,output=invoke(folder,'mapped',image,wire,capacity=capacity,workspace_size=workspace,output_initial=b'\xa5'*capacity,observe_trap_writes=observe)
 case.assertEqual(status['status'],'returned',status);case.assertEqual(status['abi_status'],0,status)
 core=status['core_u32'];(folder/'mapped-output.bin').write_bytes(output);(folder/'mapped-status.json').write_text(json.dumps(status,sort_keys=True,indent=2)+'\n')
 fd=os.memfd_create('hia-d10c-protocol-input',os.MFD_ALLOW_SEALING)
 with os.fdopen(fd,'wb',buffering=0) as stream:
  stream.write(wire);stream.seek(0);fcntl.fcntl(fd,fcntl.F_ADD_SEALS,15)
  started=time.monotonic_ns();run=subprocess.run([str(exe)],stdin=stream,env={'PATH':''},capture_output=True,timeout=3);elapsed=time.monotonic_ns()-started
 (folder/'stdio.stdout').write_bytes(run.stdout);(folder/'stdio.stderr').write_bytes(run.stderr)
 if len(wire)<2:
  case.assertEqual((run.returncode,run.stdout,run.stderr),(2,b'',b''))
 else:
  case.assertEqual((run.returncode,run.stderr),(0,b''));case.assertGreaterEqual(len(run.stdout),8)
  case.assertEqual(struct.unpack_from('<Q',run.stdout)[0],core)
  body=(output[:core] if (core==descriptor if descriptor else 2<=core<=capacity) else b'')
  case.assertEqual(run.stdout[8:],body)
 record={'sequence':seq,'kind':kind,'input':pin(folder/'input.bin'),'mapped_core_status':core,'mapped_status':pin(folder/'mapped-status.json'),'mapped_output':pin(folder/'mapped-output.bin'),'stdio_returncode':run.returncode,'stdio_stdout':pin(folder/'stdio.stdout'),'stdio_stderr':pin(folder/'stdio.stderr'),'stdio_elapsed_ns':elapsed,'physical_executable':row['executable']}
 calls.append(record);(out/'CALLS.json').write_text(json.dumps(calls,sort_keys=True,indent=2)+'\n')
 return core,output
class ColdRequest(request.RoutingCases,unittest.TestCase):
 def run_route(self,wire):return call_checked(self,'mcp-request',wire,request.OUTPUT_BYTES,1<<14,88)
class ColdReply(reply.ReplyCases,unittest.TestCase):
 def run_reply(self,wire):return call_checked(self,'mcp-reply',wire,reply.OUTPUT_BYTES,1<<14,0)
class ColdTerminal(terminal.TerminalCases,unittest.TestCase):
 def run_terminal(self,wire):return call_checked(self,'mcp-terminal',wire,terminal.RESULT_SCRATCH,1<<15,0)
class ColdNegotiation(negotiation.NegotiationCases,unittest.TestCase):
 def run_wire(self,wire):return call_checked(self,'mcp-negotiation',wire,negotiation.OUTPUT_BYTES,1<<14,112)
class ColdCatalog(catalog.CatalogCases,unittest.TestCase):
 def run_wire(self,wire):return call_checked(self,'mcp-catalog',wire,1<<20,1<<20,0)
 test_current_installed_catalog=catalog.McpCatalogNativeTests.test_current_installed_catalog
class ColdUri(uri.UriCases,unittest.TestCase):
 def run_wire(self,wire):return call_checked(self,'mcp-uri',wire,uri.DESCRIPTOR_BYTES,0,24,True)
class ColdSchema(schema.McpSchemaStdioTests):
 @classmethod
 def setUpClass(cls):
  cls.images={name:pathlib.Path(products[kind]['executable']['path']) for name,kind in [('input','mcp-input-schema'),('response','mcp-response-schema'),('proof','mcp-proof-schema')]}
page.AgentReadPageNativeTests.manifest=pathlib.Path(products['read-page']['manifest']['path'])
page.AgentReadPageNativeTests.executable=pathlib.Path(products['read-page']['executable']['path'])
page.AgentReadPageNativeTests.test_root=out
selected_page=['test_utf8_and_binary_compare_to_original_page_logic','test_malformed_and_small_output_leave_bytes_untouched','test_issued_cursor_matches_canonical_reference_and_exact_next_offset','test_standalone_page_rejects_open_input_and_preserves_issued_cursor','test_tool_resource_alias_and_restart_reuse_exact_cursor']
loader=unittest.defaultTestLoader;suite=unittest.TestSuite()
for cls in [ColdRequest,ColdReply,ColdTerminal,ColdNegotiation,ColdCatalog,ColdUri,ColdSchema,connection.McpConnectionExecutableTests,page.AgentReadPageSourceTests]:suite.addTests(loader.loadTestsFromTestCase(cls))
for name in selected_page:suite.addTest(page.AgentReadPageNativeTests(name))
def test_ids(suite):
 ids=[]
 for t in suite:
  if isinstance(t,unittest.TestSuite):ids.extend(test_ids(t))
  else:ids.append(t.id())
 return ids
ids=test_ids(suite);(out/'SELECTED_TESTS.json').write_text(json.dumps(ids,indent=2)+'\n')
started=time.monotonic_ns()
with (out/'tests.stderr').open('x') as stream:result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
cold.unchanged()
for path,row in product_before.items():assert pin(pathlib.Path(path))==row,path
report={'source_head':'d10c0bf86a84590871a2382ba9a2068aa6078030','selected_test_count':len(ids),'tests_run':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'skipped':len(result.skipped),'successful':result.wasSuccessful() and not result.skipped,'elapsed_ns':time.monotonic_ns()-started,'mapped_and_sealed_stdio_case_count':len(calls),'products_bytes_and_modes_unchanged':True,'current_fresh_native_cold_inputs_unchanged':True,'original_mixin_test_bodies_unchanged':True,'business_11_tools_executed':False,'installed_native_store_control_executed':False,'whole_native_delivery_qualified':False}
(out/'SUMMARY.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps(report),flush=True);print((out/'tests.stderr').read_text(),flush=True)
raise SystemExit(0 if report['successful'] else 1)
