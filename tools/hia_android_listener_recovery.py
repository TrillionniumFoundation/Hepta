"""Explicit Android listener-observer v2; historical business bytes stay exact.

This module is a pure producer/reader. It neither runs native code nor grants a
device result. New recovery APKs accept only the nine already committed IDs.
"""
from __future__ import annotations
from hashlib import sha1, sha256
from io import BytesIO
import json
from pathlib import PurePosixPath
import re
import zipfile

ORIGINAL_APK_SOURCE = "a0fc5746d7866b01cb0823b2e6aea02f27172a83"
ORIGINAL_BUILD = (520826, "a7265a2f7e8c3fafb5f0ab3213f9bab71974d9696aa5d79d75e7ae4450a7c935")
ORIGINAL_APK = (53801, "1c3e37703218befda404e39b213a040114bc3808ca4ca39b590c66f778ad8fa0")
ORIGINAL_ELF = (67992, "275155d92514bdae86ed41ece696eeb713929b246d224e1517db403c4bf0c6a0")
AUTHORITY = (13463, "aa6678811737a97b7681e4ad8c1bd76a816e43391d16e2b0bed5a0adbd1289cc")
ORIGINAL_JAVA = (39315, "7f165dc13d0950f6a949a050f03637546edf11ce63135a2daa2bcf7e3d3d0fea")
ORIGINAL_XML = (806, "6f1a35651db2d0a0c4e013924580d52d17199d03a8afba497f2d2e9e9bb7dbfc")
RECOVERY = (2838, "fb52687317726d89ec42c2ec4b9d8e8377d29198304f034f5440dbfc7cbe36d2")
CERTIFICATE_SHA256 = "2a11172073c86d820df94b00c87fe0b2795471082acc5b100b5ea14e60fe801c"
SESSION_NS, CONNECTION_NS, MAX_CONNECTIONS = 600_000_000_000, 8_000_000_000, 96
EXCEPTION_TYPES = ("deadline_expired","connection_limit","listener_exception","startup_exception","loop_stopped")
STOP_TYPES = ("on_destroy","lan_stop","startup_aborted")

def need(ok, why):
    if not ok:
        raise ValueError("listener recovery: " + why)

def pin(raw):
    need(type(raw) is bytes,"exact byte input")
    return {"bytes":len(raw),"sha256":sha256(raw).hexdigest()}

def exact(raw, pair, name):
    need(type(raw) is bytes and (len(raw),sha256(raw).hexdigest())==pair,name+" full original bytes")
    return raw

def canonical(value):
    return (json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()

def unique(raw, maximum=1<<20):
    need(type(raw) is bytes and len(raw)<=maximum,"bounded raw JSON")
    def pairs(rows):
        out={}
        for key,value in rows:
            need(key not in out,"duplicate JSON member")
            out[key]=value
        return out
    return json.loads(raw,object_pairs_hook=pairs,
                      parse_constant=lambda value:(_ for _ in ()).throw(ValueError("nonfinite JSON")))

def integer(value, low, high, name):
    need(type(value) is int and low<=value<=high,"exact integer "+name)
    return value

def digest(value, name):
    need(type(value) is str and re.fullmatch("[0-9a-f]{64}",value) is not None,"digest "+name)
    return value

def signature(raw):
    need(type(raw) is bytes and len(raw)<=16384,"bounded full apksigner stdout")
    text=raw.decode("utf-8")
    need(text.startswith("Verifies\n") and "Number of signers: 1\n" in text and
         "Verified using v2 scheme (APK Signature Scheme v2): true\n" in text and
         "Verified using v3 scheme (APK Signature Scheme v3): true\n" in text,
         "actual original-compatible signature verification")
    rows=re.findall(r"^Signer #([0-9]+) certificate SHA-256 digest: ([0-9a-fA-F]{64})$",text,re.M)
    need(rows==[("1",CERTIFICATE_SHA256)],"same single original debug certificate")
    return CERTIFICATE_SHA256

def _zip(raw, maximum, count):
    need(type(raw) is bytes and len(raw)<=maximum,"bounded full archive")
    with zipfile.ZipFile(BytesIO(raw)) as archive:
        infos=archive.infolist()
        need(len(infos)==len({row.filename for row in infos}) and len(infos)<=count,"unique bounded archive")
        out={}
        for row in infos:
            path=PurePosixPath(row.filename)
            need(not path.is_absolute() and ".." not in path.parts and
                 str(path)==row.filename and not row.is_dir() and
                 row.file_size<=4<<20,"exact ordinary archive member")
            data=archive.read(row)
            need(len(data)==row.file_size,"complete CRC member read")
            out[row.filename]=data
        return out

def original_build(raw):
    exact(raw,ORIGINAL_BUILD,"a0fc original build archive")
    members=_zip(raw,2<<20,256)
    root="build-a0fc-v2/"
    selected={name:members[root+name] for name in (
        "MainActivity.java","AndroidManifest.xml","assets/android-manifest.json",
        "hia-android-v9.apk","libhia_sha_v9.so","REPORT.json","commands/012-verify-apk/stdout")}
    exact(selected["MainActivity.java"],ORIGINAL_JAVA,"original generated Java")
    exact(selected["AndroidManifest.xml"],ORIGINAL_XML,"original generated Android manifest")
    exact(selected["assets/android-manifest.json"],AUTHORITY,"historical business authority")
    exact(selected["hia-android-v9.apk"],ORIGINAL_APK,"original signed APK")
    exact(selected["libhia_sha_v9.so"],ORIGINAL_ELF,"original native ELF")
    apk=_zip(selected["hia-android-v9.apk"],32<<20,64)
    need(apk["assets/android-manifest.json"]==selected["assets/android-manifest.json"] and
         apk["lib/arm64-v8a/libhia_sha_v9.so"]==selected["libhia_sha_v9.so"],
         "old APK complete native and authority members")
    cert=signature(selected["commands/012-verify-apk/stdout"])
    old=unique(selected["assets/android-manifest.json"])
    need(old["schema"]=="hepta.hia.android-aarch64-v9-apk-input.v1" and
         old["package"]=="org.hepta.directarm64.v9" and set(old["images"])=={"9"} and
         old["images"]["9"]["final_elf_sha256"]==ORIGINAL_ELF[1],
         "historical image declaration")
    return selected,{"archive":pin(raw),"apk":pin(selected["hia-android-v9.apk"]),
                     "elf":pin(selected["libhia_sha_v9.so"]),"authority":pin(selected["assets/android-manifest.json"]),
                     "certificate_sha256":cert,"historical_source":ORIGINAL_APK_SOURCE,
                     "current_source_claimed":False,"new_target_execution":False}

def recovery_inventory(raw):
    exact(raw,RECOVERY,"original nine-receipt inventory")
    value=unique(raw)
    need(canonical(value)==raw and type(value) is dict and
         set(value)=={"schema","original_observer_source","original_readback","original_gate",
                      "bundle_sha256","generation","version","requests","claims"} and
         value["schema"]=="hepta.hia.android-original-nine-recovery.v1" and
         value["bundle_sha256"]==AUTHORITY[1],"closed original recovery envelope")
    integer(value["generation"],1,1,"original generation")
    integer(value["version"],9,9,"original business version")
    need(type(value["requests"]) is list and len(value["requests"])==9,"all nine original requests")
    seen=set()
    for index,row in enumerate(value["requests"]):
        need(type(row) is dict and set(row)=={"request_id","byte","size","receipt_bytes","receipt_sha256","digest"},
             "closed original request row")
        need(row["request_id"]=="android186415-original-v1-"+str(index) and row["request_id"] not in seen,
             "registered original IDs in order")
        seen.add(row["request_id"])
        integer(row["byte"],0,255,"byte");integer(row["size"],0,1024,"size")
        integer(row["receipt_bytes"],1,4<<20,"receipt bytes")
        digest(row["receipt_sha256"],"receipt");digest(row["digest"],"result")
    need(value["claims"]=={"old_sequence_24":"UNKNOWN","old_gate_passed":False,
         "new_native_execution_permitted":False,"old_deadline_extended":False},"old unknown remains unchanged")
    return value

def _change(raw, old, new, changes, count=1):
    need(type(raw) is bytes and raw.count(old)==count and old!=new,"whole exact source replacement")
    raw=raw.replace(old,new);changes.append((old,new,count));return raw

def inverse(raw, original, changes):
    for old,new,count in reversed(changes):
        need(raw.count(new)==count,"exact inverse occurrence")
        raw=raw.replace(new,old)
    need(raw==original,"complete original source inverse")
    return raw


JAVA_CHANGES = (
    ("    @Override protected void onDestroy() {\n        LanServer server = lanServer;\n        if (server != null) server.close();\n        super.onDestroy();\n    }\n", "    @Override protected void onDestroy() {\n        LanServer server = lanServer;\n        if (server != null) server.requestStop(\"on_destroy\");\n        super.onDestroy();\n    }\n"),
    ("    private int bootCount() throws Exception {\n", "    private static final String RECOVERY_SHA256 = \"fb52687317726d89ec42c2ec4b9d8e8377d29198304f034f5440dbfc7cbe36d2\";\n    private static final String HISTORICAL_AUTHORITY_SHA256 =\n            \"aa6678811737a97b7681e4ad8c1bd76a816e43391d16e2b0bed5a0adbd1289cc\";\n    private byte[] asset(String name) throws Exception {\n        try (InputStream input=getAssets().open(name)) { return read(input); }\n    }\n    private JSONObject listenerObserver() throws Exception {\n        byte[] raw=asset(\"listener-observer.json\");\n        JSONObject observer=new JSONObject(new String(raw,StandardCharsets.UTF_8));\n        require(\"hepta.hia.android-listener-observer.v2\".equals(observer.getString(\"schema\")) &&\n                HISTORICAL_AUTHORITY_SHA256.equals(observer.getString(\"historical_business_authority_sha256\")) &&\n                !observer.getBoolean(\"historical_authority_is_current_source\") &&\n                !observer.getBoolean(\"native_reexecution_enabled\") &&\n                observer.getInt(\"android_version_code\")==2 &&\n                observer.getLong(\"session_ns\")==LAN_SESSION_NS &&\n                observer.getLong(\"connection_ns\")==LAN_CONNECTION_NS &&\n                observer.getInt(\"connections\")==LAN_MAX_CONNECTIONS &&\n                RECOVERY_SHA256.equals(observer.getString(\"recovery_inventory_sha256\")),\n                \"separate current listener source and historical business authority\");\n        return observer;\n    }\n    private void recoveryState(JSONObject state, String bundleHash) throws Exception {\n        listenerObserver();\n        byte[] raw=asset(\"recovery-inventory.json\");\n        require(hash(raw).equals(RECOVERY_SHA256),\"frozen original nine-receipt inventory\");\n        JSONObject recovery=new JSONObject(new String(raw,StandardCharsets.UTF_8));\n        require(\"hepta.hia.android-original-nine-recovery.v1\".equals(recovery.getString(\"schema\")) &&\n                HISTORICAL_AUTHORITY_SHA256.equals(bundleHash) &&\n                bundleHash.equals(recovery.getString(\"bundle_sha256\")) &&\n                !state.has(\"pending\") && state.getInt(\"version\")==9 &&\n                state.getLong(\"generation\")==recovery.getLong(\"generation\"),\n                \"recovery requires the already committed original state\");\n        JSONArray rows=recovery.getJSONArray(\"requests\");\n        JSONObject requests=state.getJSONObject(\"requests\");\n        require(rows.length()==9 && requests.length()==9,\"all nine original requests remain in the denominator\");\n        java.util.HashSet<String> ids=new java.util.HashSet<>();\n        for(int i=0;i<rows.length();++i) {\n            JSONObject row=rows.getJSONObject(i);String id=row.getString(\"request_id\");\n            require(id.matches(\"[A-Za-z0-9_-]{1,64}\") && ids.add(id) && requests.has(id),\n                    \"unique complete original request identity\");\n            JSONObject retained=requests.getJSONObject(id);\n            require(retained.getInt(\"version\")==9 &&\n                    retained.getInt(\"byte\")==row.getInt(\"byte\") &&\n                    retained.getInt(\"size\")==row.getInt(\"size\") &&\n                    retained.getString(\"receipt_sha256\").equals(row.getString(\"receipt_sha256\")),\n                    \"original request body and receipt commitment\");\n            byte[] receipt=file(\"request-\"+id+\".json\");\n            require(receipt.length==row.getLong(\"receipt_bytes\") &&\n                    hash(receipt).equals(row.getString(\"receipt_sha256\")),\n                    \"missing or changed original receipt cannot execute again\");\n        }\n    }\n    private void listenerRecord(String name, JSONObject value) throws Exception {\n        require(name.matches(\"lan-listener-[0-9a-f]{32}-(origin|stop|terminal)\\\\.json\"),\n                \"closed listener record name\");\n        byte[] raw=(value.toString()+\"\\n\").getBytes(StandardCharsets.UTF_8);\n        require(raw.length<=16384,\"bounded full listener record\");\n        File root=getFilesDir(),target=new File(root,name);\n        byte[] nonce=new byte[16];new SecureRandom().nextBytes(nonce);\n        File temp=new File(root,name+\".\"+hex(nonce)+\".tmp\");\n        java.io.FileDescriptor descriptor=android.system.Os.open(temp.getAbsolutePath(),\n                android.system.OsConstants.O_WRONLY|android.system.OsConstants.O_CREAT|\n                android.system.OsConstants.O_EXCL|android.system.OsConstants.O_NOFOLLOW|\n                android.system.OsConstants.O_CLOEXEC,0600);\n        boolean linked=false;\n        try {\n            try(FileOutputStream out=new FileOutputStream(descriptor)) {\n                out.write(raw);out.getFD().sync();\n            } finally { android.system.Os.close(descriptor); }\n            // link is atomic and refuses an existing destination; old terminal\n            // records can never be silently replaced by a later listener.\n            android.system.Os.link(temp.getAbsolutePath(),target.getAbsolutePath());linked=true;\n            android.system.Os.remove(temp.getAbsolutePath());\n            java.io.FileDescriptor directory=android.system.Os.open(root.getAbsolutePath(),\n                    android.system.OsConstants.O_RDONLY|android.system.OsConstants.O_NONBLOCK|\n                    android.system.OsConstants.O_NOFOLLOW|android.system.OsConstants.O_CLOEXEC,0);\n            try {\n                require(android.system.OsConstants.S_ISDIR(android.system.Os.fstat(directory).st_mode),\n                        \"listener record parent descriptor is a directory\");\n                android.system.Os.fsync(directory);\n            } finally { android.system.Os.close(directory); }\n            try(InputStream input=new FileInputStream(target)) {\n                require(MessageDigest.isEqual(read(input),raw),\"complete published listener record\");\n            }\n        } finally {\n            if(!linked) try { android.system.Os.remove(temp.getAbsolutePath()); }\n                         catch(android.system.ErrnoException absent) { }\n        }\n    }\n    private int bootCount() throws Exception {\n"),
    ("    private JSONObject startLan(Intent intent, String bundleHash) throws Exception {\n        String rawAddress = intent.getStringExtra(\"bind_address\");\n        InetAddress address = privateLanAddress(rawAddress);\n        int port = intent.getIntExtra(\"port\",0);require(port == 0 || (port >= 1024 && port <= 65535),\"LAN port bound\");\n        if (lanServer != null && !lanServer.closed) {\n            JSONObject previous = lanConfig();validateLanConfig(previous,bundleHash);\n            require(previous.getString(\"address\").equals(address.getHostAddress()) &&\n                    (port == 0 || port == previous.getInt(\"port\")),\"active LAN selection conflict\");\n            return publicLan(previous);\n        }\n        byte[] key = new byte[32], session = new byte[16];SecureRandom random = new SecureRandom();\n        random.nextBytes(key);random.nextBytes(session);\n        ServerSocket listener = new ServerSocket();\n        try {\n            listener.setReuseAddress(true);listener.bind(new InetSocketAddress(address,port),4);listener.setSoTimeout(1000);\n            long started = SystemClock.elapsedRealtimeNanos();\n            JSONObject config = new JSONObject().put(\"schema\",\"hepta.hia.android-lan-private.v1\")\n                    .put(\"enabled\",true).put(\"session\",hex(session)).put(\"key_hex\",hex(key))\n                    .put(\"address\",address.getHostAddress()).put(\"port\",listener.getLocalPort())\n                    .put(\"bundle_sha256\",bundleHash).put(\"boot_count\",bootCount())\n                    .put(\"started_elapsed_ns\",started).put(\"deadline_elapsed_ns\",started+LAN_SESSION_NS)\n                    .put(\"last_sequence\",-1).put(\"connections\",0);\n            saveJson(\"lan-session-private.json\",config);\n            LanServer server = new LanServer(listener,config);lanServer = server;\n            saveJson(\"lan-session.json\",publicLan(config));server.start();return publicLan(config);\n        } catch (Exception e) { listener.close();throw e; }\n    }\n", "    private JSONObject startLan(Intent intent, String bundleHash) throws Exception {\n        String rawAddress = intent.getStringExtra(\"bind_address\");\n        InetAddress address = privateLanAddress(rawAddress);\n        int port = intent.getIntExtra(\"port\",0);require(port == 0 || (port >= 1024 && port <= 65535),\"LAN port bound\");\n        if (lanServer != null && !lanServer.closed) {\n            JSONObject previous = lanConfig();validateLanConfig(previous,bundleHash);\n            require(previous.getString(\"address\").equals(address.getHostAddress()) &&\n                    (port == 0 || port == previous.getInt(\"port\")),\"active LAN selection conflict\");\n            return publicLan(previous);\n        }\n        byte[] key = new byte[32], session = new byte[16];SecureRandom random = new SecureRandom();\n        random.nextBytes(key);random.nextBytes(session);\n        ServerSocket listener = new ServerSocket();LanServer server = null;\n        try {\n            listener.setReuseAddress(true);listener.bind(new InetSocketAddress(address,port),4);listener.setSoTimeout(1000);\n            long started = SystemClock.elapsedRealtimeNanos();\n            JSONObject config = new JSONObject().put(\"schema\",\"hepta.hia.android-lan-private.v1\")\n                    .put(\"enabled\",true).put(\"session\",hex(session)).put(\"key_hex\",hex(key))\n                    .put(\"address\",address.getHostAddress()).put(\"port\",listener.getLocalPort())\n                    .put(\"bundle_sha256\",bundleHash).put(\"boot_count\",bootCount())\n                    .put(\"started_elapsed_ns\",started).put(\"deadline_elapsed_ns\",started+LAN_SESSION_NS)\n                    .put(\"last_sequence\",-1).put(\"connections\",0);\n            saveJson(\"lan-session-private.json\",config);\n            server = new LanServer(listener,config);lanServer = server;\n            saveJson(\"lan-session.json\",publicLan(config));server.startObserved();return publicLan(config);\n        } catch (Exception e) { if(server!=null)server.abortedBeforeStart(e);listener.close();throw e; }\n    }\n"),
    ("    private void resumeLan(String bundleHash) throws Exception {\n        if (lanServer != null && !lanServer.closed) return;\n        JSONObject config;\n        try { config = lanConfig(); } catch (FileNotFoundException absent) { return; }\n        if (!config.optBoolean(\"enabled\")) return;\n        ServerSocket listener = null;\n        try {\n            validateLanConfig(config,bundleHash);\n            require(config.getInt(\"connections\") < LAN_MAX_CONNECTIONS,\"LAN connection allowance exhausted\");\n            InetAddress address = privateLanAddress(config.getString(\"address\"));\n            int port = config.getInt(\"port\");require(port >= 1024 && port <= 65535,\"retained LAN port bound\");\n            listener = new ServerSocket();listener.setReuseAddress(true);\n            listener.bind(new InetSocketAddress(address,port),4);listener.setSoTimeout(1000);\n            LanServer server = new LanServer(listener,config);lanServer = server;\n            saveJson(\"lan-session.json\",publicLan(config).put(\"resumed_without_extending_deadline\",true));server.start();\n        } catch (Exception e) {\n            if (listener != null) listener.close();lanServer = null;\n            saveJson(\"lan-session.json\",new JSONObject().put(\"schema\",\"hepta.hia.android-lan-session.v1\")\n                    .put(\"status\",\"HOLD\").put(\"error\",e.getClass().getSimpleName()+\": \"+e.getMessage()));\n        }\n    }\n", "    private void resumeLan(String bundleHash) throws Exception {\n        if (lanServer != null && !lanServer.closed) return;\n        JSONObject config;\n        try { config = lanConfig(); } catch (FileNotFoundException absent) { return; }\n        if (!config.optBoolean(\"enabled\")) return;\n        ServerSocket listener = null;LanServer server = null;\n        try {\n            validateLanConfig(config,bundleHash);\n            require(config.getInt(\"connections\") < LAN_MAX_CONNECTIONS,\"LAN connection allowance exhausted\");\n            InetAddress address = privateLanAddress(config.getString(\"address\"));\n            int port = config.getInt(\"port\");require(port >= 1024 && port <= 65535,\"retained LAN port bound\");\n            listener = new ServerSocket();listener.setReuseAddress(true);\n            listener.bind(new InetSocketAddress(address,port),4);listener.setSoTimeout(1000);\n            server = new LanServer(listener,config);lanServer = server;\n            saveJson(\"lan-session.json\",publicLan(config).put(\"resumed_without_extending_deadline\",true));server.startObserved();\n        } catch (Exception e) {\n            if(server!=null)server.abortedBeforeStart(e);\n            if (listener != null) listener.close();lanServer = null;\n            saveJson(\"lan-session.json\",new JSONObject().put(\"schema\",\"hepta.hia.android-lan-session.v1\")\n                    .put(\"status\",\"HOLD\").put(\"error\",e.getClass().getSimpleName()+\": \"+e.getMessage()));\n        }\n    }\n"),
    ("    private final class LanServer extends Thread {\n        final ServerSocket listener;final String session,bundleHash;final byte[] key;\n        volatile boolean closed;volatile Socket active;\n        LanServer(ServerSocket listener, JSONObject config) throws Exception {\n            super(\"hia-lan\");this.listener=listener;session=config.getString(\"session\");\n            bundleHash=config.getString(\"bundle_sha256\");key=unhex(config.getString(\"key_hex\"));setDaemon(true);\n        }\n        void close() {\n            closed=true;try { listener.close(); } catch (IOException ignored) { }\n            Socket socket=active;if (socket != null) try { socket.close(); } catch (IOException ignored) { }\n        }\n        JSONObject configuration() throws Exception {\n            JSONObject config=lanConfig();validateLanConfig(config,bundleHash);\n            require(!closed && session.equals(config.getString(\"session\")) &&\n                    MessageDigest.isEqual(key,unhex(config.getString(\"key_hex\"))),\"LAN owner changed\");return config;\n        }\n        @Override public void run() {\n            try {\n                while (!closed) {\n                    synchronized (MainActivity.this) {\n                        JSONObject config=configuration();\n                        require(config.getInt(\"connections\") < LAN_MAX_CONNECTIONS,\"LAN connection allowance exhausted\");\n                    }\n                    Socket socket;\n                    try { socket=listener.accept(); } catch (SocketTimeoutException idle) { continue; }\n                    active=socket;\n                    try {\n                        synchronized (MainActivity.this) {\n                            JSONObject config=configuration();\n                            config.put(\"connections\",config.getInt(\"connections\")+1);saveJson(\"lan-session-private.json\",config);\n                        }\n                        handle(socket);\n                    } finally { socket.close();active=null; }\n                }\n            } catch (Exception ignored) {\n                // No native qualification is granted by a listener or transport failure.\n            } finally { close(); }\n        }\n", "    private final class LanServer extends Thread {\n        final ServerSocket listener;final String session,bundleHash;final byte[] key;\n        final HiaListenerState accounting;\n        volatile boolean closed;volatile Socket active;\n        volatile boolean recordPublicationFailed,terminalAttempted;\n        LanServer(ServerSocket listener, JSONObject config) throws Exception {\n            super(\"hia-lan\");this.listener=listener;session=config.getString(\"session\");\n            bundleHash=config.getString(\"bundle_sha256\");key=unhex(config.getString(\"key_hex\"));setDaemon(true);\n            byte[] instance=new byte[16];new SecureRandom().nextBytes(instance);\n            listenerObserver();\n            accounting=new HiaListenerState(hex(instance),\n                    hash(session.getBytes(StandardCharsets.US_ASCII)),hash(key),bundleHash,\n                    hash(asset(\"listener-observer.json\")),config.getLong(\"started_elapsed_ns\"),\n                    config.getLong(\"deadline_elapsed_ns\"),SystemClock.elapsedRealtimeNanos(),\n                    config.getInt(\"boot_count\"),android.os.Process.myPid(),\n                    config.getInt(\"connections\"),config.getLong(\"last_sequence\"));\n            listenerRecord(recordName(\"origin\"),recordIdentity(\"origin\")\n                    .put(\"origin_elapsed_ns\",accounting.originNs)\n                    .put(\"initial_connections\",accounting.initialConnections)\n                    .put(\"initial_last_accepted_sequence\",accounting.initialSequence)\n                    .put(\"terminal\",false).put(\"delivery_qualified\",false));\n        }\n        String recordName(String kind) { return \"lan-listener-\"+accounting.instance+\"-\"+kind+\".json\"; }\n        JSONObject recordIdentity(String kind) throws Exception {\n            return new JSONObject().put(\"schema\",\"hepta.hia.android-listener-\"+kind+\".v2\")\n                    .put(\"instance\",accounting.instance).put(\"session_sha256\",accounting.sessionSha256)\n                    .put(\"key_sha256\",accounting.keySha256).put(\"bundle_sha256\",accounting.bundleSha256)\n                    .put(\"listener_observer_sha256\",accounting.observerSha256)\n                    .put(\"process_id\",accounting.processId).put(\"boot_count\",accounting.bootCount)\n                    .put(\"session_started_elapsed_ns\",accounting.sessionStartedNs)\n                    .put(\"session_deadline_elapsed_ns\",accounting.sessionDeadlineNs)\n                    .put(\"session_limit_ns\",LAN_SESSION_NS).put(\"connection_limit_ns\",LAN_CONNECTION_NS)\n                    .put(\"max_connections\",LAN_MAX_CONNECTIONS);\n        }\n        void requestStop(String reason) {\n            synchronized(accounting) {\n                try {\n                    long now=SystemClock.elapsedRealtimeNanos();\n                    if(accounting.requestStop(reason,now))\n                        listenerRecord(recordName(\"stop\"),recordIdentity(\"stop\")\n                                .put(\"reason\",reason).put(\"requested_elapsed_ns\",now)\n                                .put(\"terminal\",false).put(\"delivery_qualified\",false));\n                } catch(Exception failure) {\n                    recordPublicationFailed=true;\n                    android.util.Log.e(\"HIAListener\",\"stop record publication failed\",failure);\n                }\n            }\n            closeSockets();\n        }\n        void closeSockets() {\n            closed=true;try { listener.close(); } catch (IOException ignored) { }\n            Socket socket=active;if (socket != null) try { socket.close(); } catch (IOException ignored) { }\n        }\n        void startObserved() throws Exception {\n            try { start(); }\n            catch(Exception failure) {\n                closeSockets();finishObserved(\"startup_exception\",\"thread_start\",failure);throw failure;\n            }\n        }\n        void abortedBeforeStart(Exception failure) {\n            if(getState()!=Thread.State.NEW || terminalAttempted) return;\n            requestStop(\"startup_aborted\");finishObserved(\"startup_exception\",\"publish_start\",failure);\n        }\n        void finishObserved(String reason,String stage,Exception failure) {\n            synchronized(accounting) { if(terminalAttempted) return;terminalAttempted=true; }\n            closeSockets();\n            boolean verified=false;\n            synchronized(MainActivity.this) {\n                try {\n                    JSONObject config=lanConfig();\n                    require(session.equals(config.getString(\"session\")) &&\n                            MessageDigest.isEqual(key,unhex(config.getString(\"key_hex\"))) &&\n                            bundleHash.equals(config.getString(\"bundle_sha256\")) &&\n                            config.getInt(\"boot_count\")==accounting.bootCount &&\n                            config.getLong(\"started_elapsed_ns\")==accounting.sessionStartedNs &&\n                            config.getLong(\"deadline_elapsed_ns\")==accounting.sessionDeadlineNs,\n                            \"terminal snapshot belongs to the same original session\");\n                    accounting.observedPersisted(config.getInt(\"connections\"),config.getLong(\"last_sequence\"),\n                            SystemClock.elapsedRealtimeNanos());verified=true;\n                } catch(Exception unavailable) {\n                    // Counters below remain the last fully persisted observation;\n                    // absence or replacement is explicit and never zero-filled.\n                }\n            }\n            synchronized(accounting) {\n                try {\n                    Socket socket=active;\n                    HiaListenerState.Terminal end=accounting.finish(reason,stage,\n                            failure==null?\"\":failure.getClass().getName(),SystemClock.elapsedRealtimeNanos(),\n                            listener.isClosed(),socket==null||socket.isClosed(),verified);\n                    JSONObject record=recordIdentity(\"terminal\").put(\"reason\",end.reason)\n                            .put(\"observed_cause\",end.observedCause).put(\"stage\",end.stage)\n                            .put(\"exception_class\",end.failureClass)\n                            .put(\"exception_message_sha256\",failure==null?JSONObject.NULL:\n                                    hash(String.valueOf(failure.getMessage()).getBytes(StandardCharsets.UTF_8)))\n                            .put(\"origin_elapsed_ns\",accounting.originNs)\n                            .put(\"loop_started_elapsed_ns\",end.loopStartedNs)\n                            .put(\"stop_requested_elapsed_ns\",end.stopRequestedNs)\n                            .put(\"ended_elapsed_ns\",end.endedNs)\n                            .put(\"last_accepted_sequence\",end.sequence).put(\"connections\",end.connections)\n                            .put(\"accepted_sequence_semantics\",\"persisted_before_transport_accepted_reply\")\n                            .put(\"final_config_verified\",end.finalConfigVerified)\n                            .put(\"listener_socket_closed\",listener.isClosed())\n                            .put(\"active_socket_closed\",socket==null||socket.isClosed())\n                            .put(\"earlier_record_publication_failed\",recordPublicationFailed)\n                            .put(\"terminal\",true).put(\"thread_return_claimed\",false)\n                            .put(\"process_exit_claimed\",false).put(\"delivery_qualified\",false);\n                    listenerRecord(recordName(\"terminal\"),record);\n                } catch(Exception publicationFailure) {\n                    recordPublicationFailed=true;\n                    android.util.Log.e(\"HIAListener\",\"terminal record publication failed\",publicationFailure);\n                }\n            }\n        }\n        JSONObject configuration() throws Exception {\n            JSONObject config=lanConfig();validateLanConfig(config,bundleHash);\n            require(!closed && session.equals(config.getString(\"session\")) &&\n                    MessageDigest.isEqual(key,unhex(config.getString(\"key_hex\"))),\"LAN owner changed\");return config;\n        }\n        @Override public void run() {\n            String reason=\"loop_stopped\",stage=\"loop_entry\";Exception failure=null;\n            try {\n                accounting.beginLoop(SystemClock.elapsedRealtimeNanos());\n                while (!closed) {\n                    stage=\"check_session\";\n                    if(SystemClock.elapsedRealtimeNanos()>=accounting.sessionDeadlineNs) {\n                        reason=\"deadline_expired\";break;\n                    }\n                    synchronized (MainActivity.this) {\n                        JSONObject config=configuration();\n                        accounting.observedPersisted(config.getInt(\"connections\"),config.getLong(\"last_sequence\"),\n                                SystemClock.elapsedRealtimeNanos());\n                        if(config.getInt(\"connections\")==LAN_MAX_CONNECTIONS) { reason=\"connection_limit\";break; }\n                    }\n                    stage=\"accept\";\n                    Socket socket;\n                    try { socket=listener.accept(); } catch (SocketTimeoutException idle) { continue; }\n                    active=socket;\n                    try {\n                        stage=\"persist_connection\";\n                        synchronized (MainActivity.this) {\n                            JSONObject config=configuration();\n                            config.put(\"connections\",config.getInt(\"connections\")+1);saveJson(\"lan-session-private.json\",config);\n                            accounting.observedPersisted(config.getInt(\"connections\"),config.getLong(\"last_sequence\"),\n                                    SystemClock.elapsedRealtimeNanos());\n                        }\n                        stage=\"handle_connection\";handle(socket);\n                    } finally {\n                        try { socket.close(); }\n                        catch(IOException closeFailure) { stage=\"close_connection\";throw closeFailure; }\n                        finally { if(socket.isClosed()) active=null; }\n                    }\n                }\n            } catch (Exception error) {\n                failure=error;\n                reason=SystemClock.elapsedRealtimeNanos()>=accounting.sessionDeadlineNs?\n                        \"deadline_expired\":\"listener_exception\";\n            } finally { finishObserved(reason,stage,failure); }\n        }\n"),
    ("                    config.put(\"last_sequence\",sequence);saveJson(\"lan-session-private.json\",config);\n", "                    config.put(\"last_sequence\",sequence);saveJson(\"lan-session-private.json\",config);\n                    accounting.observedPersisted(config.getInt(\"connections\"),sequence,SystemClock.elapsedRealtimeNanos());\n"),
    ("        catch (FileNotFoundException e) {\n            state = new JSONObject().put(\"bundle_sha256\",bundleHash).put(\"version\",9).put(\"generation\",0)\n                    .put(\"requests\",new JSONObject());\n            saveJson(\"state.json\",state);\n        }\n", "        catch (FileNotFoundException e) { throw new IOException(\"recovery candidate requires the original committed state\",e); }\n"),
    ("        recoverCommittedReceipt(state,manifest,bundleHash);\n", "        recoveryState(state,bundleHash);\n"),
    ("        if (operation == null) operation = \"status\";\n", "        if (operation == null) operation = \"status\";\n        require(\"status\".equals(operation)||\"receipt\".equals(operation)||\"run\".equals(operation)||\n                \"lan_start\".equals(operation)||\"lan_stop\".equals(operation),\"recovery-only operation domain\");\n"),
    ("            if (server != null) server.close();\n", "            if (server != null) server.requestStop(\"lan_stop\");\n"),
    ("        require(!state.has(\"pending\"),\"PENDING_EXECUTION_OUTCOME_UNKNOWN\");\n", "        require(requests.has(id),\"recovery candidate never reexecutes a missing original ID\");\n        require(!state.has(\"pending\"),\"PENDING_EXECUTION_OUTCOME_UNKNOWN\");\n"),
)

def java_source(original, recovery_raw):
    exact(original,ORIGINAL_JAVA,"original generated Java")
    recovery_inventory(recovery_raw)
    raw=original;changes=[]
    for old,new in JAVA_CHANGES:
        raw=_change(raw,old.encode(),new.encode(),changes)
    inverse(raw,original,changes)
    return raw

def android_manifest(original):
    exact(original,ORIGINAL_XML,"original Android manifest")
    changes=[];raw=original
    raw=_change(raw,b'android:versionCode="1"',b'android:versionCode="2"',changes)
    raw=_change(raw,b'android:versionName="1.0"',b'android:versionName="2.0-listener-recovery"',changes)
    inverse(raw,original,changes)
    return raw

def application(original, generated, helper, recovery_raw, source_manifest_sha256):
    recovery_inventory(recovery_raw)
    digest(source_manifest_sha256,"current listener source manifest")
    exact(original,AUTHORITY,"unchanged historical business authority")
    return canonical({"schema":"hepta.hia.android-listener-observer.v2",
        "historical_business_authority_sha256":AUTHORITY[1],
        "historical_authority_is_current_source":False,
        "historical_source":ORIGINAL_APK_SOURCE,
        "current_source_manifest_sha256":source_manifest_sha256,
        "current_main_activity":pin(generated),"current_listener_state":pin(helper),
        "recovery_inventory_sha256":RECOVERY[1],"native_reexecution_enabled":False,
        "android_version_code":2,"business_version":9,
        "session_ns":SESSION_NS,"connection_ns":CONNECTION_NS,"connections":MAX_CONNECTIONS,
        "original_sequence_24":"UNKNOWN","new_device_qualification_claimed":False})

def recovery_state(state, receipt_bytes, recovery_raw):
    """Independent pure fixture/reader check; it cannot mint a physical capability."""
    declaration=recovery_inventory(recovery_raw)
    need(type(state) is dict and "pending" not in state and state.get("bundle_sha256")==AUTHORITY[1],
         "existing complete state; no pending native outcome")
    integer(state.get("version"),9,9,"state version")
    integer(state.get("generation"),1,1,"state generation")
    expected={row["request_id"]:row for row in declaration["requests"]}
    need(type(state.get("requests")) is dict and set(state["requests"])==set(expected) and
         type(receipt_bytes) is dict and set(receipt_bytes)==set(expected),"all nine state and physical receipt members")
    for name,row in expected.items():
        actual=state["requests"][name]
        need(type(actual) is dict and set(actual)=={"byte","size","version","receipt_sha256"},
             "closed committed state row")
        integer(actual["byte"],0,255,"stored byte");integer(actual["size"],0,1024,"stored size")
        integer(actual["version"],9,9,"stored version")
        need(actual["byte"]==row["byte"] and actual["size"]==row["size"] and
             actual["receipt_sha256"]==row["receipt_sha256"],"original body and commitment")
        exact(receipt_bytes[name],(row["receipt_bytes"],row["receipt_sha256"]),"original receipt")
    return {"complete_originals":9,"native_reexecuted":False,"physical_authentication_claimed":False}

def read_listener_terminal(origin_raw, terminal_raw, stop_raw=None):
    """Strict reported-record parser. External APK/physical custody is mandatory."""
    origin=unique(origin_raw,16384);terminal=unique(terminal_raw,16384)
    base={"instance","session_sha256","key_sha256","bundle_sha256","listener_observer_sha256",
          "process_id","boot_count","session_started_elapsed_ns","session_deadline_elapsed_ns",
          "session_limit_ns","connection_limit_ns","max_connections"}
    need(type(origin) is dict and set(origin)==base|{"schema","origin_elapsed_ns","initial_connections",
         "initial_last_accepted_sequence","terminal","delivery_qualified"},"origin closed shape")
    needed=base|{"schema","reason","observed_cause","stage","exception_class","exception_message_sha256",
        "origin_elapsed_ns","loop_started_elapsed_ns","stop_requested_elapsed_ns","ended_elapsed_ns",
        "last_accepted_sequence","connections","accepted_sequence_semantics","final_config_verified",
        "listener_socket_closed","active_socket_closed","earlier_record_publication_failed","terminal",
        "thread_return_claimed","process_exit_claimed","delivery_qualified"}
    need(type(terminal) is dict and set(terminal)==needed,"terminal closed shape")
    need(origin["schema"]=="hepta.hia.android-listener-origin.v2" and
         terminal["schema"]=="hepta.hia.android-listener-terminal.v2" and
         all(origin[k]==terminal[k] and type(origin[k]) is type(terminal[k]) for k in base),
         "same instance and original authority")
    need(re.fullmatch("[0-9a-f]{32}",origin["instance"]) is not None,"instance id")
    for key in ("session_sha256","key_sha256","bundle_sha256","listener_observer_sha256"):
        digest(origin[key],key)
    integer(origin["process_id"],1,2**31-1,"actual process")
    integer(origin["boot_count"],0,2**31-1,"actual boot")
    start=integer(origin["session_started_elapsed_ns"],0,2**63-1,"session start")
    deadline=integer(origin["session_deadline_elapsed_ns"],start,2**63-1,"session deadline")
    need(deadline-start==SESSION_NS,"original absolute session deadline retained")
    for key,expected in (("session_limit_ns",SESSION_NS),("connection_limit_ns",CONNECTION_NS),
                         ("max_connections",MAX_CONNECTIONS)):
        integer(origin[key],expected,expected,key)
    opened=integer(origin["origin_elapsed_ns"],start,deadline-1,"instance origin")
    integer(terminal["origin_elapsed_ns"],opened,opened,"same instance origin")
    first=integer(origin["initial_connections"],0,MAX_CONNECTIONS-1,"initial connections")
    seq=integer(origin["initial_last_accepted_sequence"],-1,10**9,"initial sequence")
    count=integer(terminal["connections"],first,MAX_CONNECTIONS,"final connections")
    integer(terminal["last_accepted_sequence"],seq,10**9,"last persisted accepted sequence")
    end=integer(terminal["ended_elapsed_ns"],opened,2**63-1,"actual end")
    loop=integer(terminal["loop_started_elapsed_ns"],-1,end,"actual loop entry")
    stop=integer(terminal["stop_requested_elapsed_ns"],-1,end,"actual stop request")
    need(loop==-1 or loop>=opened,"loop follows instance origin")
    need(stop==-1 or stop>=opened,"stop follows instance origin")
    need(terminal["observed_cause"] in EXCEPTION_TYPES and
         terminal["reason"] in EXCEPTION_TYPES+STOP_TYPES,"declared terminal reason")
    need(type(terminal["stage"]) is str and re.fullmatch("[a-z_]{1,40}",terminal["stage"]) and
         type(terminal["exception_class"]) is str and re.fullmatch("[A-Za-z0-9_.$]{0,160}",terminal["exception_class"]),
         "bounded source stage and failure class")
    if terminal["exception_message_sha256"] is not None:digest(terminal["exception_message_sha256"],"exception message")
    for key in ("final_config_verified","listener_socket_closed","active_socket_closed",
                "earlier_record_publication_failed","terminal","thread_return_claimed",
                "process_exit_claimed","delivery_qualified"):
        need(type(terminal[key]) is bool,"exact terminal flag "+key)
    need(origin["terminal"] is False and origin["delivery_qualified"] is False and
         terminal["terminal"] is True and terminal["listener_socket_closed"] is True and
         terminal["active_socket_closed"] is True and
         terminal["thread_return_claimed"] is False and terminal["process_exit_claimed"] is False and
         terminal["delivery_qualified"] is False and terminal["accepted_sequence_semantics"]==
         "persisted_before_transport_accepted_reply","terminal scope and closed sockets")
    if terminal["reason"] in STOP_TYPES:
        need(stop_raw is not None,"lifecycle terminal retains its original stop record")
        stopped=unique(stop_raw,16384)
        need(set(stopped)==base|{"schema","reason","requested_elapsed_ns","terminal","delivery_qualified"} and
             all(stopped[k]==origin[k] and type(stopped[k]) is type(origin[k]) for k in base) and
             stopped["schema"]=="hepta.hia.android-listener-stop.v2" and
             stopped["reason"]==terminal["reason"] and stopped["terminal"] is False and
             stopped["delivery_qualified"] is False,"same original lifecycle request")
        integer(stopped["requested_elapsed_ns"],stop,stop,"same stop endpoint")
    else:
        need(stop_raw is None and stop==-1 and terminal["reason"]==terminal["observed_cause"],
             "unrequested cause cannot borrow a lifecycle stop")
        if terminal["reason"]=="deadline_expired":need(end>=deadline,"actual expiry")
        if terminal["reason"]=="connection_limit":need(count==MAX_CONNECTIONS,"actual exhausted allowance")
        need(terminal["reason"]!="loop_stopped","stopped loop needs original explicit lifecycle")
    return {"reported_terminal":terminal,"origin":pin(origin_raw),"terminal":pin(terminal_raw),
            "stop":pin(stop_raw) if stop_raw is not None else None,
            "reported_only":True,"physical_authentication_required":True,"device_qualified":False}
