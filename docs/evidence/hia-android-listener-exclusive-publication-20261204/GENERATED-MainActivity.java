package org.hepta.directarm64.v9;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.os.SystemClock;
import android.provider.Settings;
import android.util.AtomicFile;
import android.widget.TextView;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

/** Closed test application. Business SHA executes only in the packaged HIA ELF. */
public final class MainActivity extends Activity {
    private TextView screen;
    private static final int MAX_BYTES = 4 << 20;
    private static final int LAN_MAX_CONNECTIONS = 96;
    private static final long LAN_SESSION_NS = 600000000000L;
    private static final long LAN_CONNECTION_NS = 8000000000L;
    private static final byte[] LAN_MAGIC = "HIADLAN1".getBytes(StandardCharsets.US_ASCII);
    private static final byte[] LAN_REPLY_MAGIC = "HIADLAR1".getBytes(StandardCharsets.US_ASCII);
    private volatile LanServer lanServer;
    private static byte[] read(InputStream input) throws Exception {
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        byte[] block = new byte[8192]; int n;
        while ((n = input.read(block)) != -1) {
            if (n > MAX_BYTES - out.size()) throw new IOException("bounded output exceeded");
            out.write(block, 0, n);
        }
        return out.toByteArray();
    }
    private static String hex(byte[] raw) {
        StringBuilder out = new StringBuilder(raw.length * 2);
        for (byte b : raw) out.append(String.format(java.util.Locale.ROOT, "%02x", b & 255));
        return out.toString();
    }
    private static byte[] unhex(String value) throws Exception {
        require(value.length() % 2 == 0 && value.length() <= MAX_BYTES * 2, "hex extent");
        byte[] raw = new byte[value.length() / 2];
        for (int n = 0; n < raw.length; ++n) {
            int a = Character.digit(value.charAt(2*n),16), b = Character.digit(value.charAt(2*n+1),16);
            require(a >= 0 && b >= 0, "hex digit"); raw[n] = (byte)((a << 4) | b);
        }
        return raw;
    }
    private static String hash(byte[] raw) throws Exception {
        return hex(MessageDigest.getInstance("SHA-256").digest(raw));
    }
    private static void require(boolean value, String reason) throws IOException {
        if (!value) throw new IOException(reason);
    }
    private byte[] file(String name) throws Exception {
        try (InputStream in = new AtomicFile(new File(getFilesDir(),name)).openRead()) { return read(in); }
    }
    private void save(String name, byte[] raw) throws Exception {
        AtomicFile file = new AtomicFile(new File(getFilesDir(), name));
        FileOutputStream out = file.startWrite();
        try { out.write(raw); file.finishWrite(out); }
        catch (Exception e) { file.failWrite(out); throw e; }
    }
    private void saveJson(String name, JSONObject value) throws Exception {
        save(name, (value.toString() + "\n").getBytes(StandardCharsets.UTF_8));
    }
    @Override public void onCreate(Bundle bundle) {
        super.onCreate(bundle);screen = new TextView(this);screen.setPadding(32,32,32,32);
        screen.setText("HIA Direct Arm64");setContentView(screen);submit(getIntent());
    }
    @Override protected void onNewIntent(Intent intent) { super.onNewIntent(intent);setIntent(intent);submit(intent); }
    @Override protected void onDestroy() {
        LanServer server = lanServer;
        if (server != null) server.requestStop("on_destroy");
        super.onDestroy();
    }
    private void submit(final Intent intent) {
        new Thread(() -> {
            JSONObject result;
            try { result = execute(intent); }
            catch (Exception e) {
                result = new JSONObject();
                try { result.put("status","FAIL");result.put("error",e.getClass().getSimpleName()+": "+e.getMessage()); }
                catch (Exception ignored) { }
            }
            try { saveJson("latest.json",result); } catch (Exception ignored) { }
            final String text = result.optString("status") + "\n" + result.optString("operation") + "\n" +
                    result.optString("digest", result.optString("error",""));
            runOnUiThread(() -> screen.setText(text));
        }, "hia-request").start();
    }
    private static String verifyNativeRecords(JSONObject child, JSONObject owner, JSONObject image,
                                               int byteValue, int size) throws Exception {
        require("child".equals(child.getString("kind")) && "aarch64".equals(child.getString("machine")) &&
                "owner".equals(owner.getString("kind")) && "PASS_CHILD".equals(owner.getString("status")) &&
                child.getLong("pid") == owner.getLong("child_pid") && child.getLong("ppid") == owner.getLong("pid") &&
                owner.getInt("returncode") == 0 && !owner.getBoolean("timed_out") &&
                owner.getLong("wall_limit_ns") == 3000000000L && owner.getLong("wall_ns") <= 3000000000L,
                "actual child custody and original wall budget");
        require(child.getInt("parent_death_signal") == 9 &&
                owner.getLong("work_limit_ns") == 2750000000L &&
                owner.getLong("cleanup_reserve_ns") == 250000000L &&
                owner.getLong("work_deadline_ns") - owner.getLong("started_ns") == 2750000000L &&
                owner.getLong("overall_deadline_ns") - owner.getLong("started_ns") == 3000000000L &&
                owner.getBoolean("child_reaped") && owner.getBoolean("observed_echild") &&
                owner.getBoolean("process_group_empty") && owner.getBoolean("cleanup_complete") &&
                owner.getBoolean("cleanup_within_deadline"),"bounded owner cleanup and parent death custody");
        for (String key : new String[]{"cpu_limit_seconds","address_space_limit_bytes","core_limit_bytes"}) {
            JSONArray limits = child.getJSONArray(key);
            long expected = key.equals("cpu_limit_seconds") ? 2 : key.equals("address_space_limit_bytes") ? 268435456 : 0;
            require(limits.length() == 2 && limits.getLong(0) == expected && limits.getLong(1) == expected,"original limits");
        }
        require(child.getInt("byte") == byteValue && child.getInt("size") == size &&
                child.getBoolean("readback_before_entry") && child.getBoolean("readback_after_entry") &&
                "r-xp".equals(child.getString("protection")) &&
                child.getLong("payload_file_offset") == image.getLong("payload_file_offset") &&
                child.getLong("payload_vaddr") == image.getLong("payload_vaddr") &&
                child.getLong("payload_bytes") == image.getLong("payload_bytes") &&
                child.getLong("payload_address") == child.getLong("load_bias") + image.getLong("payload_vaddr") &&
                child.getLong("entry_address") == child.getLong("load_bias") +
                    image.getJSONObject("public_entry_vaddrs").getLong("digest") &&
                child.getLong("file_bytes") == image.getLong("final_bytes") && child.getLong("inode") > 0 &&
                child.getLong("payload_file_offset") == child.getLong("mapping_file_offset") +
                    child.getLong("payload_address") - child.getLong("mapping_start") &&
                child.getLong("mapped_address_space_bytes_before_readback") <= 268435456L,
                "loaded payload and actual entry metadata");
        byte[] before = unhex(child.getString("payload_before_hex")), after = unhex(child.getString("payload_after_hex"));
        require(before.length == image.getLong("payload_bytes") && java.util.Arrays.equals(before,after) &&
                hash(before).equals(image.getString("payload_sha256")),"complete loaded business bytes");
        require(!child.getBoolean("finite"),"ordinary request cannot use finite-case receipt");
        JSONArray rb=child.getJSONArray("resource_before"),ra=child.getJSONArray("resource_after");
        require(rb.length()==5&&ra.length()==5,"complete original allocator counters");
        for(int i=0;i<5;++i)require(rb.getLong(i)==0,"fresh original allocator state");
        require(ra.getLong(0)==(size==0?8:12)&&ra.getLong(1)==ra.getLong(0)&&
                ra.getLong(2)==0&&ra.getLong(3)==0&&ra.getLong(4)>0&&ra.getLong(4)<=8,
                "original allocator effects and terminal conservation");
        byte[] input = new byte[size];java.util.Arrays.fill(input,(byte)byteValue);
        String expectedDigest = hash(input);
        require(expectedDigest.equals(child.getString("digest")),"independent complete SHA oracle");
        return expectedDigest;
    }
    private static boolean sameJson(Object left, Object right) throws Exception {
        if (left instanceof JSONObject && right instanceof JSONObject) {
            JSONObject a=(JSONObject)left,b=(JSONObject)right;
            if (a.length()!=b.length()) return false;
            java.util.Iterator<String> keys=a.keys();
            while (keys.hasNext()) {
                String key=keys.next();
                if (!b.has(key) || !sameJson(a.get(key),b.get(key))) return false;
            }
            return true;
        }
        if (left instanceof JSONArray && right instanceof JSONArray) {
            JSONArray a=(JSONArray)left,b=(JSONArray)right;
            if (a.length()!=b.length()) return false;
            for (int i=0;i<a.length();++i) if (!sameJson(a.get(i),b.get(i))) return false;
            return true;
        }
        return left.equals(right);
    }
    private void recoverCommittedReceipt(JSONObject state, JSONObject manifest, String bundleHash) throws Exception {
        if (!state.has("pending")) return;
        JSONObject pending=state.getJSONObject("pending");
        String id=pending.getString("request_id"),nonce=pending.getString("receipt_nonce");
        require(id.matches("[A-Za-z0-9_-]{1,64}") && nonce.matches("[0-9a-f]{32}"),"pending receipt identity");
        byte[] original;
        try { original=file("request-"+id+".json"); } catch (FileNotFoundException unfinished) { return; }
        JSONObject receipt=new JSONObject(new String(original,StandardCharsets.UTF_8));
        int version=pending.getInt("version"),byteValue=pending.getInt("byte"),size=pending.getInt("size");
        require((version==9) && byteValue>=0 && byteValue<=255 && size>=0 && size<=1024 &&
                state.getInt("version")==version && state.getLong("generation")==pending.getLong("generation") &&
                "EXECUTED".equals(receipt.getString("status")) && !receipt.getBoolean("cached") &&
                "run".equals(receipt.getString("operation")) && id.equals(receipt.getString("request_id")) &&
                nonce.equals(receipt.getString("receipt_nonce")) && bundleHash.equals(receipt.getString("bundle_sha256")) &&
                receipt.getInt("version")==version && receipt.getInt("byte")==byteValue && receipt.getInt("size")==size &&
                receipt.getLong("generation")==state.getLong("generation") &&
                !state.getJSONObject("requests").has(id),"pending receipt does not bind its original state");
        JSONObject image=manifest.getJSONObject("images").getJSONObject(Integer.toString(version));
        byte[] nativeRaw=receipt.getString("native_stdout_utf8").getBytes(StandardCharsets.UTF_8);
        require(hash(nativeRaw).equals(receipt.getString("native_stdout_sha256")),"retained original stdout changed");
        String[] lines=new String(nativeRaw,StandardCharsets.UTF_8).trim().split("\\n");
        require(lines.length==2,"retained original native record count");
        JSONObject child=new JSONObject(lines[0]),owner=new JSONObject(lines[1]);
        require(sameJson(child,receipt.getJSONObject("child")) && sameJson(owner,receipt.getJSONObject("owner")),
                "retained parsed records differ from original native bytes");
        String digest=verifyNativeRecords(child,owner,image,byteValue,size);
        require(digest.equals(receipt.getString("digest")),"retained digest differs");
        File executable=new File(getApplicationInfo().nativeLibraryDir,"libhia_sha_v"+version+".so");
        try (InputStream input=new FileInputStream(executable)) {
            require(hash(read(input)).equals(image.getString("final_elf_sha256")),"retained execution image changed");
        }
        state.getJSONObject("requests").put(id,new JSONObject().put("byte",byteValue).put("size",size)
                .put("version",version).put("receipt_sha256",hash(original)));
        state.remove("pending");saveJson("state.json",state);
        saveJson("recovered-"+id+".json",new JSONObject().put("schema","hepta.hia.android-receipt-commit-recovery.v1")
                .put("request_id",id).put("receipt_sha256",hash(original)).put("native_reexecuted",false)
                .put("all_original_native_guards_replayed",true));
    }
    private static final String RECOVERY_SHA256 = "fb52687317726d89ec42c2ec4b9d8e8377d29198304f034f5440dbfc7cbe36d2";
    private static final String HISTORICAL_AUTHORITY_SHA256 =
            "aa6678811737a97b7681e4ad8c1bd76a816e43391d16e2b0bed5a0adbd1289cc";
    private byte[] asset(String name) throws Exception {
        try (InputStream input=getAssets().open(name)) { return read(input); }
    }
    private JSONObject listenerObserver() throws Exception {
        byte[] raw=asset("listener-observer.json");
        JSONObject observer=new JSONObject(new String(raw,StandardCharsets.UTF_8));
        require("hepta.hia.android-listener-observer.v3".equals(observer.getString("schema")) &&
                HISTORICAL_AUTHORITY_SHA256.equals(observer.getString("historical_business_authority_sha256")) &&
                !observer.getBoolean("historical_authority_is_current_source") &&
                !observer.getBoolean("native_reexecution_enabled") &&
                observer.getInt("android_version_code")==3 &&
                HiaListenerPublication.PROFILE.equals(observer.getString("record_publication_profile")) &&
                observer.getLong("session_ns")==LAN_SESSION_NS &&
                observer.getLong("connection_ns")==LAN_CONNECTION_NS &&
                observer.getInt("connections")==LAN_MAX_CONNECTIONS &&
                RECOVERY_SHA256.equals(observer.getString("recovery_inventory_sha256")),
                "separate current listener source and historical business authority");
        return observer;
    }
    private void recoveryState(JSONObject state, String bundleHash) throws Exception {
        listenerObserver();
        byte[] raw=asset("recovery-inventory.json");
        require(hash(raw).equals(RECOVERY_SHA256),"frozen original nine-receipt inventory");
        JSONObject recovery=new JSONObject(new String(raw,StandardCharsets.UTF_8));
        require("hepta.hia.android-original-nine-recovery.v1".equals(recovery.getString("schema")) &&
                HISTORICAL_AUTHORITY_SHA256.equals(bundleHash) &&
                bundleHash.equals(recovery.getString("bundle_sha256")) &&
                !state.has("pending") && state.getInt("version")==9 &&
                state.getLong("generation")==recovery.getLong("generation"),
                "recovery requires the already committed original state");
        JSONArray rows=recovery.getJSONArray("requests");
        JSONObject requests=state.getJSONObject("requests");
        require(rows.length()==9 && requests.length()==9,"all nine original requests remain in the denominator");
        java.util.HashSet<String> ids=new java.util.HashSet<>();
        for(int i=0;i<rows.length();++i) {
            JSONObject row=rows.getJSONObject(i);String id=row.getString("request_id");
            require(id.matches("[A-Za-z0-9_-]{1,64}") && ids.add(id) && requests.has(id),
                    "unique complete original request identity");
            JSONObject retained=requests.getJSONObject(id);
            require(retained.getInt("version")==9 &&
                    retained.getInt("byte")==row.getInt("byte") &&
                    retained.getInt("size")==row.getInt("size") &&
                    retained.getString("receipt_sha256").equals(row.getString("receipt_sha256")),
                    "original request body and receipt commitment");
            byte[] receipt=file("request-"+id+".json");
            require(receipt.length==row.getLong("receipt_bytes") &&
                    hash(receipt).equals(row.getString("receipt_sha256")),
                    "missing or changed original receipt cannot execute again");
        }
    }
    private HiaListenerPublication.Storage listenerStorage() {
        final File root=getFilesDir();
        return new HiaListenerPublication.Storage() {
            private HiaListenerPublication.Stored opened(String name,boolean create) throws Exception {
                HiaListenerPublication.recordName(name);
                final File target=new File(root,name);
                int flags=android.system.OsConstants.O_NOFOLLOW|android.system.OsConstants.O_CLOEXEC;
                flags|=create?android.system.OsConstants.O_RDWR|android.system.OsConstants.O_CREAT|
                        android.system.OsConstants.O_EXCL:android.system.OsConstants.O_RDONLY;
                final java.io.FileDescriptor fd=android.system.Os.open(target.getAbsolutePath(),flags,0600);
                final android.system.StructStat initial;
                try {
                    initial=android.system.Os.fstat(fd);
                    require(android.system.OsConstants.S_ISREG(initial.st_mode) && initial.st_nlink==1 &&
                            (!create||initial.st_size==0),"exclusive ordinary immutable listener file");
                } catch(Exception failure) { android.system.Os.close(fd);throw failure; }
                final boolean writable=create;
                return new HiaListenerPublication.Stored() {
                    boolean closed;
                    android.system.StructStat check() throws Exception {
                        require(!closed,"owned listener descriptor remains open");
                        android.system.StructStat current=android.system.Os.fstat(fd);
                        android.system.StructStat path=android.system.Os.lstat(target.getAbsolutePath());
                        require(current.st_dev==initial.st_dev&&current.st_ino==initial.st_ino&&
                                current.st_mode==initial.st_mode&&current.st_nlink==1&&
                                current.st_uid==initial.st_uid&&current.st_gid==initial.st_gid&&
                                current.st_size>=0&&current.st_size<=HiaListenerPublication.RECORD_LIMIT&&
                                path.st_dev==current.st_dev&&path.st_ino==current.st_ino&&
                                path.st_mode==current.st_mode&&path.st_nlink==current.st_nlink&&
                                path.st_uid==current.st_uid&&path.st_gid==current.st_gid&&
                                path.st_size==current.st_size&&path.st_mtime==current.st_mtime&&
                                path.st_ctime==current.st_ctime,"same full listener descriptor and pathname");
                        return current;
                    }
                    public void write(byte[] bytes) throws Exception {
                        require(writable,"read-only recovery never writes a record");
                        android.system.StructStat before=check();
                        require(bytes.length<=HiaListenerPublication.RECORD_LIMIT-before.st_size,
                                "complete bounded record append");
                        require(android.system.Os.lseek(fd,0,android.system.OsConstants.SEEK_END)==before.st_size,
                                "append to original exclusive record");
                        int offset=0;
                        while(offset<bytes.length) {
                            int count=android.system.Os.write(fd,bytes,offset,bytes.length-offset);
                            require(count>0&&count<=bytes.length-offset,"bounded positive record write");offset+=count;
                        }
                        require(check().st_size==before.st_size+bytes.length,"whole appended record extent");
                    }
                    public byte[] readAll() throws Exception {
                        android.system.StructStat before=check();
                        byte[] bytes=new byte[(int)before.st_size];
                        require(android.system.Os.lseek(fd,0,android.system.OsConstants.SEEK_SET)==0,
                                "same original descriptor read from zero");
                        int offset=0;
                        while(offset<bytes.length) {
                            int count=android.system.Os.read(fd,bytes,offset,bytes.length-offset);
                            require(count>0&&count<=bytes.length-offset,"complete original record read");offset+=count;
                        }
                        require(android.system.Os.read(fd,new byte[1],0,1)<=0,"complete original record EOF");
                        android.system.StructStat after=check();
                        require(before.st_size==after.st_size&&before.st_mtime==after.st_mtime&&
                                before.st_ctime==after.st_ctime,"record stable across same-inode read");
                        return bytes;
                    }
                    public void sync() throws Exception { check();android.system.Os.fsync(fd);check(); }
                    public void close() throws Exception {
                        require(!closed,"one owned listener close");closed=true;android.system.Os.close(fd);
                    }
                };
            }
            public HiaListenerPublication.Stored createExclusive(String name) throws Exception { return opened(name,true); }
            public HiaListenerPublication.Stored openExisting(String name) throws Exception { return opened(name,false); }
            public void syncDirectory() throws Exception {
                java.io.FileDescriptor directory=android.system.Os.open(root.getAbsolutePath(),
                        android.system.OsConstants.O_RDONLY|android.system.OsConstants.O_NONBLOCK|
                        android.system.OsConstants.O_NOFOLLOW|android.system.OsConstants.O_CLOEXEC,0);
                try {
                    android.system.StructStat first=android.system.Os.fstat(directory);
                    require(android.system.OsConstants.S_ISDIR(first.st_mode),"listener parent is a directory");
                    android.system.Os.fsync(directory);
                    android.system.StructStat after=android.system.Os.fstat(directory);
                    android.system.StructStat path=android.system.Os.lstat(root.getAbsolutePath());
                    require(first.st_dev==after.st_dev&&first.st_ino==after.st_ino&&
                            after.st_dev==path.st_dev&&after.st_ino==path.st_ino&&
                            android.system.OsConstants.S_ISDIR(path.st_mode),"same listener parent after sync");
                } finally { android.system.Os.close(directory); }
            }
        };
    }
    private void listenerRecord(String name,JSONObject value) throws Exception {
        HiaListenerPublication.publish(listenerStorage(),name,
                (value.toString()+"\n").getBytes(StandardCharsets.UTF_8));
    }
    private JSONObject listenerRecordReadback(String name) throws Exception {
        long started=SystemClock.elapsedRealtimeNanos();
        listenerObserver();
        HiaListenerPublication.Observation observation=HiaListenerPublication.observe(listenerStorage(),name);
        byte[] raw=observation.original(),payload=observation.payload();
        JSONObject original=new JSONObject(new String(payload,StandardCharsets.UTF_8));
        String schema=original.getString("schema");
        require(schema.equals("hepta.hia.android-listener-origin.v2")||
                schema.equals("hepta.hia.android-listener-stop.v2")||
                schema.equals("hepta.hia.android-listener-terminal.v2"),"registered original listener payload schema");
        require(name.equals("lan-listener-"+original.getString("instance")+"-"+
                    schema.substring("hepta.hia.android-listener-".length()).replace(".v2","")+".json")&&
                original.getString("listener_observer_sha256").equals(hash(asset("listener-observer.json"))),
                "same record instance and explicit current observer source");
        long ended=SystemClock.elapsedRealtimeNanos();
        require(ended>=started&&ended-started<LAN_CONNECTION_NS,"bounded original record-read allowance");
        return new JSONObject().put("schema","hepta.hia.android-listener-record-readback.v3")
                .put("record_name",name).put("record_profile",HiaListenerPublication.PROFILE)
                .put("raw_bytes",raw.length).put("raw_sha256",hash(raw))
                .put("payload_bytes",payload.length).put("payload_sha256",hash(payload))
                .put("reader_process_id",android.os.Process.myPid()).put("reader_boot_count",bootCount())
                .put("started_elapsed_ns",started).put("ended_elapsed_ns",ended)
                .put("read_limit_ns",LAN_CONNECTION_NS).put("same_inode_full_read",true)
                .put("record_fsync_complete",true).put("parent_fsync_complete",true)
                .put("descriptor_closed",true).put("original_writer_outcome_reclassified",false)
                .put("native_reexecuted",false).put("business_state_written",false)
                .put("listener_observer_sha256",hash(asset("listener-observer.json")));
    }
    private int bootCount() throws Exception {
        int count = Settings.Global.getInt(getContentResolver(),Settings.Global.BOOT_COUNT,-1);
        require(count >= 0,"LAN boot identity unavailable");return count;
    }
    private JSONObject lanConfig() throws Exception {
        return new JSONObject(new String(file("lan-session-private.json"),StandardCharsets.UTF_8));
    }
    private void validateLanConfig(JSONObject config, String bundleHash) throws Exception {
        long now = SystemClock.elapsedRealtimeNanos();
        require("hepta.hia.android-lan-private.v1".equals(config.getString("schema")) &&
                config.getBoolean("enabled") && bundleHash.equals(config.getString("bundle_sha256")) &&
                config.getInt("boot_count") == bootCount() &&
                now >= config.getLong("started_elapsed_ns") && now < config.getLong("deadline_elapsed_ns") &&
                config.getLong("deadline_elapsed_ns") - config.getLong("started_elapsed_ns") == LAN_SESSION_NS &&
                config.getInt("connections") >= 0 && config.getInt("connections") <= LAN_MAX_CONNECTIONS &&
                config.getLong("last_sequence") >= -1 && config.getLong("last_sequence") <= 1000000000L &&
                config.getString("session").matches("[0-9a-f]{32}") &&
                config.getString("key_hex").matches("[0-9a-f]{64}"),"LAN session authority expired or changed");
    }
    private JSONObject publicLan(JSONObject config) throws Exception {
        JSONObject result = new JSONObject().put("schema","hepta.hia.android-lan-session.v1")
                .put("protocol","HIADLAN1 / HMAC-SHA256 / one request per TCP connection")
                .put("process_id",android.os.Process.myPid()).put("max_connections",LAN_MAX_CONNECTIONS)
                .put("connection_limit_ns",LAN_CONNECTION_NS).put("read_timeout_ms",1000);
        for (String name : new String[]{"session","address","port","bundle_sha256","boot_count",
                "started_elapsed_ns","deadline_elapsed_ns","last_sequence","connections","enabled"})
            result.put(name,config.get(name));
        return result;
    }
    private static InetAddress privateLanAddress(String raw) throws Exception {
        require(raw != null && raw.matches("[0-9]{1,3}(\\.[0-9]{1,3}){3}"),"numeric IPv4 LAN address required");
        InetAddress address = InetAddress.getByName(raw);
        require(address instanceof Inet4Address && address.isSiteLocalAddress() &&
                !address.isAnyLocalAddress() && !address.isLoopbackAddress() &&
                NetworkInterface.getByInetAddress(address) != null,"bind must name an actual private LAN interface");
        return address;
    }
    private JSONObject startLan(Intent intent, String bundleHash) throws Exception {
        String rawAddress = intent.getStringExtra("bind_address");
        InetAddress address = privateLanAddress(rawAddress);
        int port = intent.getIntExtra("port",0);require(port == 0 || (port >= 1024 && port <= 65535),"LAN port bound");
        if (lanServer != null && !lanServer.closed) {
            JSONObject previous = lanConfig();validateLanConfig(previous,bundleHash);
            require(previous.getString("address").equals(address.getHostAddress()) &&
                    (port == 0 || port == previous.getInt("port")),"active LAN selection conflict");
            return publicLan(previous);
        }
        byte[] key = new byte[32], session = new byte[16];SecureRandom random = new SecureRandom();
        random.nextBytes(key);random.nextBytes(session);
        ServerSocket listener = new ServerSocket();LanServer server = null;
        try {
            listener.setReuseAddress(true);listener.bind(new InetSocketAddress(address,port),4);listener.setSoTimeout(1000);
            long started = SystemClock.elapsedRealtimeNanos();
            JSONObject config = new JSONObject().put("schema","hepta.hia.android-lan-private.v1")
                    .put("enabled",true).put("session",hex(session)).put("key_hex",hex(key))
                    .put("address",address.getHostAddress()).put("port",listener.getLocalPort())
                    .put("bundle_sha256",bundleHash).put("boot_count",bootCount())
                    .put("started_elapsed_ns",started).put("deadline_elapsed_ns",started+LAN_SESSION_NS)
                    .put("last_sequence",-1).put("connections",0);
            saveJson("lan-session-private.json",config);
            server = new LanServer(listener,config);lanServer = server;
            saveJson("lan-session.json",publicLan(config));server.startObserved();return publicLan(config);
        } catch (Exception e) { if(server!=null)server.abortedBeforeStart(e);listener.close();throw e; }
    }
    private void resumeLan(String bundleHash) throws Exception {
        if (lanServer != null && !lanServer.closed) return;
        JSONObject config;
        try { config = lanConfig(); } catch (FileNotFoundException absent) { return; }
        if (!config.optBoolean("enabled")) return;
        ServerSocket listener = null;LanServer server = null;
        try {
            validateLanConfig(config,bundleHash);
            require(config.getInt("connections") < LAN_MAX_CONNECTIONS,"LAN connection allowance exhausted");
            InetAddress address = privateLanAddress(config.getString("address"));
            int port = config.getInt("port");require(port >= 1024 && port <= 65535,"retained LAN port bound");
            listener = new ServerSocket();listener.setReuseAddress(true);
            listener.bind(new InetSocketAddress(address,port),4);listener.setSoTimeout(1000);
            server = new LanServer(listener,config);lanServer = server;
            saveJson("lan-session.json",publicLan(config).put("resumed_without_extending_deadline",true));server.startObserved();
        } catch (Exception e) {
            if(server!=null)server.abortedBeforeStart(e);
            if (listener != null) listener.close();lanServer = null;
            saveJson("lan-session.json",new JSONObject().put("schema","hepta.hia.android-lan-session.v1")
                    .put("status","HOLD").put("error",e.getClass().getSimpleName()+": "+e.getMessage()));
        }
    }
    private static byte[] lanMac(byte[] key, String domain, byte[] header, byte[] payload) throws Exception {
        Mac mac = Mac.getInstance("HmacSHA256");mac.init(new SecretKeySpec(key,"HmacSHA256"));
        mac.update((domain+"\0").getBytes(StandardCharsets.US_ASCII));mac.update(header);return mac.doFinal(payload);
    }
    private static byte[] lanHeader(byte[] magic, int length) throws Exception {
        ByteArrayOutputStream bytes = new ByteArrayOutputStream();DataOutputStream output = new DataOutputStream(bytes);
        output.write(magic);output.writeInt(length);return bytes.toByteArray();
    }
    private static long lanInteger(String raw, long maximum) throws Exception {
        require(raw.matches("0|[1-9][0-9]{0,18}"),"canonical LAN integer");
        long value;
        try { value = Long.parseLong(raw); } catch (NumberFormatException e) { throw new IOException("LAN integer overflow"); }
        require(value >= 0 && value <= maximum,"LAN integer bound");return value;
    }
    private static final class LanCommand {
        final String session;final long sequence;final Intent intent;
        LanCommand(byte[] raw) throws Exception {
            for (byte value : raw) require(value >= 0 && value <= 127,"ASCII LAN request required");
            String text = new String(raw,StandardCharsets.US_ASCII);
            require(text.endsWith("\n") && text.indexOf('\n') == text.length()-1,"one canonical LAN record required");
            String[] fields = text.substring(0,text.length()-1).split("\t",-1);
            require(fields.length >= 3 && fields[0].matches("[0-9a-f]{32}"),"LAN session field");
            session=fields[0];sequence=lanInteger(fields[1],1000000000L);intent=new Intent();
            String operation=fields[2];intent.putExtra("operation",operation);
            if ("status".equals(operation)) require(fields.length == 3,"closed status request");
            else if ("receipt".equals(operation)) {
                require(fields.length == 4 && fields[3].matches("[A-Za-z0-9_-]{1,64}"),"closed receipt request");
                intent.putExtra("request_id",fields[3]);
            }
            else if ("run".equals(operation)) {
                require(fields.length == 6 && fields[3].matches("[A-Za-z0-9_-]{1,64}"),"closed run request");
                intent.putExtra("request_id",fields[3]);intent.putExtra("byte",(int)lanInteger(fields[4],255));
                intent.putExtra("size",(int)lanInteger(fields[5],1024));
            } else if ("select".equals(operation)) {
                require(fields.length == 5,"closed select request");int version=(int)lanInteger(fields[3],9);
                require(version == 9,"packaged version required");
                intent.putExtra("version",version);intent.putExtra("expected_generation",lanInteger(fields[4],1000000000L));
            } else throw new IOException("LAN operation refused");
        }
    }
    private synchronized void lanEvent(String session, JSONObject event) throws Exception {
        require(session.matches("[0-9a-f]{32}"),"LAN event session");String name="lan-events-"+session+".json";
        JSONArray events;
        try { events=new JSONArray(new String(file(name),StandardCharsets.UTF_8)); }
        catch (FileNotFoundException absent) { events=new JSONArray(); }
        require(events.length() < LAN_MAX_CONNECTIONS,"bounded LAN event inventory");events.put(event);
        save(name,(events.toString()+"\n").getBytes(StandardCharsets.UTF_8));
    }
    private final class LanServer extends Thread {
        final ServerSocket listener;final String session,bundleHash;final byte[] key;
        final HiaListenerState accounting;
        volatile boolean closed;volatile Socket active;
        volatile boolean recordPublicationFailed,terminalAttempted;
        LanServer(ServerSocket listener, JSONObject config) throws Exception {
            super("hia-lan");this.listener=listener;session=config.getString("session");
            bundleHash=config.getString("bundle_sha256");key=unhex(config.getString("key_hex"));setDaemon(true);
            byte[] instance=new byte[16];new SecureRandom().nextBytes(instance);
            listenerObserver();
            accounting=new HiaListenerState(hex(instance),
                    hash(session.getBytes(StandardCharsets.US_ASCII)),hash(key),bundleHash,
                    hash(asset("listener-observer.json")),config.getLong("started_elapsed_ns"),
                    config.getLong("deadline_elapsed_ns"),SystemClock.elapsedRealtimeNanos(),
                    config.getInt("boot_count"),android.os.Process.myPid(),
                    config.getInt("connections"),config.getLong("last_sequence"));
            listenerRecord(recordName("origin"),recordIdentity("origin")
                    .put("origin_elapsed_ns",accounting.originNs)
                    .put("initial_connections",accounting.initialConnections)
                    .put("initial_last_accepted_sequence",accounting.initialSequence)
                    .put("terminal",false).put("delivery_qualified",false));
        }
        String recordName(String kind) { return "lan-listener-"+accounting.instance+"-"+kind+".json"; }
        JSONObject recordIdentity(String kind) throws Exception {
            return new JSONObject().put("schema","hepta.hia.android-listener-"+kind+".v2")
                    .put("instance",accounting.instance).put("session_sha256",accounting.sessionSha256)
                    .put("key_sha256",accounting.keySha256).put("bundle_sha256",accounting.bundleSha256)
                    .put("listener_observer_sha256",accounting.observerSha256)
                    .put("process_id",accounting.processId).put("boot_count",accounting.bootCount)
                    .put("session_started_elapsed_ns",accounting.sessionStartedNs)
                    .put("session_deadline_elapsed_ns",accounting.sessionDeadlineNs)
                    .put("session_limit_ns",LAN_SESSION_NS).put("connection_limit_ns",LAN_CONNECTION_NS)
                    .put("max_connections",LAN_MAX_CONNECTIONS);
        }
        void requestStop(String reason) {
            synchronized(accounting) {
                try {
                    long now=SystemClock.elapsedRealtimeNanos();
                    if(accounting.requestStop(reason,now))
                        listenerRecord(recordName("stop"),recordIdentity("stop")
                                .put("reason",reason).put("requested_elapsed_ns",now)
                                .put("terminal",false).put("delivery_qualified",false));
                } catch(Exception failure) {
                    recordPublicationFailed=true;
                    android.util.Log.e("HIAListener","stop record publication failed",failure);
                }
            }
            closeSockets();
        }
        void closeSockets() {
            closed=true;try { listener.close(); } catch (IOException ignored) { }
            Socket socket=active;if (socket != null) try { socket.close(); } catch (IOException ignored) { }
        }
        void startObserved() throws Exception {
            try { start(); }
            catch(Exception failure) {
                closeSockets();finishObserved("startup_exception","thread_start",failure);throw failure;
            }
        }
        void abortedBeforeStart(Exception failure) {
            if(getState()!=Thread.State.NEW || terminalAttempted) return;
            requestStop("startup_aborted");finishObserved("startup_exception","publish_start",failure);
        }
        void finishObserved(String reason,String stage,Exception failure) {
            synchronized(accounting) { if(terminalAttempted) return;terminalAttempted=true; }
            closeSockets();
            boolean verified=false;
            synchronized(MainActivity.this) {
                try {
                    JSONObject config=lanConfig();
                    require(session.equals(config.getString("session")) &&
                            MessageDigest.isEqual(key,unhex(config.getString("key_hex"))) &&
                            bundleHash.equals(config.getString("bundle_sha256")) &&
                            config.getInt("boot_count")==accounting.bootCount &&
                            config.getLong("started_elapsed_ns")==accounting.sessionStartedNs &&
                            config.getLong("deadline_elapsed_ns")==accounting.sessionDeadlineNs,
                            "terminal snapshot belongs to the same original session");
                    accounting.observedPersisted(config.getInt("connections"),config.getLong("last_sequence"),
                            SystemClock.elapsedRealtimeNanos());verified=true;
                } catch(Exception unavailable) {
                    // Counters below remain the last fully persisted observation;
                    // absence or replacement is explicit and never zero-filled.
                }
            }
            synchronized(accounting) {
                try {
                    Socket socket=active;
                    HiaListenerState.Terminal end=accounting.finish(reason,stage,
                            failure==null?"":failure.getClass().getName(),SystemClock.elapsedRealtimeNanos(),
                            listener.isClosed(),socket==null||socket.isClosed(),verified);
                    JSONObject record=recordIdentity("terminal").put("reason",end.reason)
                            .put("observed_cause",end.observedCause).put("stage",end.stage)
                            .put("exception_class",end.failureClass)
                            .put("exception_message_sha256",failure==null?JSONObject.NULL:
                                    hash(String.valueOf(failure.getMessage()).getBytes(StandardCharsets.UTF_8)))
                            .put("origin_elapsed_ns",accounting.originNs)
                            .put("loop_started_elapsed_ns",end.loopStartedNs)
                            .put("stop_requested_elapsed_ns",end.stopRequestedNs)
                            .put("ended_elapsed_ns",end.endedNs)
                            .put("last_accepted_sequence",end.sequence).put("connections",end.connections)
                            .put("accepted_sequence_semantics","persisted_before_transport_accepted_reply")
                            .put("final_config_verified",end.finalConfigVerified)
                            .put("listener_socket_closed",listener.isClosed())
                            .put("active_socket_closed",socket==null||socket.isClosed())
                            .put("earlier_record_publication_failed",recordPublicationFailed)
                            .put("terminal",true).put("thread_return_claimed",false)
                            .put("process_exit_claimed",false).put("delivery_qualified",false);
                    listenerRecord(recordName("terminal"),record);
                } catch(Exception publicationFailure) {
                    recordPublicationFailed=true;
                    android.util.Log.e("HIAListener","terminal record publication failed",publicationFailure);
                }
            }
        }
        JSONObject configuration() throws Exception {
            JSONObject config=lanConfig();validateLanConfig(config,bundleHash);
            require(!closed && session.equals(config.getString("session")) &&
                    MessageDigest.isEqual(key,unhex(config.getString("key_hex"))),"LAN owner changed");return config;
        }
        @Override public void run() {
            String reason="loop_stopped",stage="loop_entry";Exception failure=null;
            try {
                accounting.beginLoop(SystemClock.elapsedRealtimeNanos());
                while (!closed) {
                    stage="check_session";
                    if(SystemClock.elapsedRealtimeNanos()>=accounting.sessionDeadlineNs) {
                        reason="deadline_expired";break;
                    }
                    synchronized (MainActivity.this) {
                        JSONObject config=configuration();
                        accounting.observedPersisted(config.getInt("connections"),config.getLong("last_sequence"),
                                SystemClock.elapsedRealtimeNanos());
                        if(config.getInt("connections")==LAN_MAX_CONNECTIONS) { reason="connection_limit";break; }
                    }
                    stage="accept";
                    Socket socket;
                    try { socket=listener.accept(); } catch (SocketTimeoutException idle) { continue; }
                    active=socket;
                    try {
                        stage="persist_connection";
                        synchronized (MainActivity.this) {
                            JSONObject config=configuration();
                            config.put("connections",config.getInt("connections")+1);saveJson("lan-session-private.json",config);
                            accounting.observedPersisted(config.getInt("connections"),config.getLong("last_sequence"),
                                    SystemClock.elapsedRealtimeNanos());
                        }
                        stage="handle_connection";handle(socket);
                    } finally {
                        try { socket.close(); }
                        catch(IOException closeFailure) { stage="close_connection";throw closeFailure; }
                        finally { if(socket.isClosed()) active=null; }
                    }
                }
            } catch (Exception error) {
                failure=error;
                reason=SystemClock.elapsedRealtimeNanos()>=accounting.sessionDeadlineNs?
                        "deadline_expired":"listener_exception";
            } finally { finishObserved(reason,stage,failure); }
        }
        private int reply(Socket socket, JSONObject value) throws Exception {
            byte[] payload=(value.toString()+"\n").getBytes(StandardCharsets.UTF_8);
            require(payload.length <= MAX_BYTES,"LAN response bound");byte[] header=lanHeader(LAN_REPLY_MAGIC,payload.length);
            DataOutputStream output=new DataOutputStream(socket.getOutputStream());output.write(header);output.write(payload);
            output.write(lanMac(key,"hepta.hia.android-lan.response.v1",header,payload));output.flush();
            return header.length+payload.length+32;
        }
        private JSONObject envelope(String phase, long sequence, String requestHash) throws Exception {
            return new JSONObject().put("schema","hepta.hia.android-lan-response.v1").put("phase",phase)
                    .put("session",session).put("sequence",sequence).put("request_sha256",requestHash);
        }
        private void handle(Socket socket) throws Exception {
            final long started=SystemClock.elapsedRealtimeNanos();final AtomicBoolean ended=new AtomicBoolean(false);
            Thread watchdog=new Thread(() -> {
                try { Thread.sleep(LAN_CONNECTION_NS/1000000L); }
                catch (InterruptedException complete) { return; }
                if (!ended.get()) try { socket.close(); } catch (IOException ignored) { }
            },"hia-lan-deadline");watchdog.setDaemon(true);watchdog.start();
            JSONObject event=new JSONObject().put("started_elapsed_ns",started).put("authenticated",false)
                    .put("peer_address",socket.getInetAddress().getHostAddress()).put("peer_port",socket.getPort())
                    .put("local_address",socket.getLocalAddress().getHostAddress()).put("local_port",socket.getLocalPort());
            boolean authenticated=false;long sequence=-1;String requestHash="";
            try {
                socket.setSoTimeout(1000);socket.setTcpNoDelay(true);DataInputStream input=new DataInputStream(socket.getInputStream());
                byte[] magic=new byte[8];input.readFully(magic);require(MessageDigest.isEqual(magic,LAN_MAGIC),"LAN magic");
                int length=input.readInt();require(length>0 && length<=1024,"LAN request length");
                byte[] payload=new byte[length],suppliedMac=new byte[32];input.readFully(payload);input.readFully(suppliedMac);
                require(input.read() == -1,"exactly one frame and a request half-close required");
                requestHash=hash(payload);event.put("request_sha256",requestHash).put("request_bytes",length);
                require(MessageDigest.isEqual(suppliedMac,lanMac(key,"hepta.hia.android-lan.request.v1",
                        lanHeader(magic,length),payload)),"LAN authentication");authenticated=true;event.put("authenticated",true);
                LanCommand command=new LanCommand(payload);sequence=command.sequence;event.put("sequence",sequence);
                require(session.equals(command.session),"LAN session mismatch");
                synchronized (MainActivity.this) {
                    JSONObject config=configuration();require(sequence>config.getLong("last_sequence"),"LAN sequence replay");
                    config.put("last_sequence",sequence);saveJson("lan-session-private.json",config);
                    accounting.observedPersisted(config.getInt("connections"),sequence,SystemClock.elapsedRealtimeNanos());
                }
                event.put("accepted_bytes_written",reply(socket,envelope("TRANSPORT_ACCEPTED",sequence,requestHash)));
                JSONObject result;
                synchronized (MainActivity.this) {
                    configuration();
                    try { result=execute(command.intent); }
                    catch (Exception failure) { result=new JSONObject().put("status","FAIL")
                            .put("error",failure.getClass().getSimpleName()+": "+failure.getMessage()); }
                }
                event.put("result_status",result.getString("status"));
                event.put("final_bytes_written",reply(socket,envelope("RESULT",sequence,requestHash).put("result",result)));
            } catch (Exception failure) {
                event.put("error",failure.getClass().getSimpleName()+": "+failure.getMessage());
                if (authenticated) try {
                    reply(socket,envelope("REFUSED",sequence,requestHash).put("error",failure.getClass().getSimpleName()+": "+failure.getMessage()));
                } catch (Exception unavailable) { event.put("refusal_write_failed",true); }
            } finally {
                ended.set(true);watchdog.interrupt();long elapsed=SystemClock.elapsedRealtimeNanos()-started;
                event.put("elapsed_ns",elapsed).put("connection_limit_ns",LAN_CONNECTION_NS)
                        .put("within_connection_deadline",elapsed<=LAN_CONNECTION_NS)
                        .put("response_delivery_claimed",false);
                lanEvent(session,event);
            }
        }
    }
    private synchronized JSONObject execute(Intent intent) throws Exception {
        byte[] manifestRaw;
        try (InputStream input = getAssets().open("android-manifest.json")) { manifestRaw = read(input); }
        JSONObject manifest = new JSONObject(new String(manifestRaw,StandardCharsets.UTF_8));
        require("hepta.hia.android-aarch64-v9-apk-input.v1".equals(manifest.getString("schema")), "manifest schema");
        String bundleHash = hash(manifestRaw);
        JSONObject state;
        try { state = new JSONObject(new String(file("state.json"),StandardCharsets.UTF_8)); }
        catch (FileNotFoundException e) { throw new IOException("recovery candidate requires the original committed state",e); }
        require(bundleHash.equals(state.getString("bundle_sha256")), "installed bundle differs from persisted state");
        recoveryState(state,bundleHash);
        String operation = intent.getStringExtra("operation");
        if (operation == null) operation = "status";
        require("status".equals(operation)||"receipt".equals(operation)||"run".equals(operation)||
                "lan_start".equals(operation)||"lan_stop".equals(operation)||
                "listener_record_observe".equals(operation),"recovery-only operation domain");
        JSONObject answer = new JSONObject().put("operation",operation).put("bundle_sha256",bundleHash);
        if ("listener_record_observe".equals(operation))
            return answer.put("status","LISTENER_RECORD_OBSERVED")
                    .put("record_readback",listenerRecordReadback(intent.getStringExtra("record_name")));
        if ("lan_start".equals(operation))
            return answer.put("status","LAN_READY").put("lan",startLan(intent,bundleHash));
        if ("lan_stop".equals(operation)) {
            LanServer server = lanServer;
            if (server != null) server.requestStop("lan_stop");
            lanServer = null;
            try {
                JSONObject config = new JSONObject(new String(file("lan-session-private.json"),StandardCharsets.UTF_8));
                config.put("enabled",false);saveJson("lan-session-private.json",config);
            } catch (FileNotFoundException ignored) { }
            return answer.put("status","LAN_STOPPED");
        }
        resumeLan(bundleHash);
        if ("status".equals(operation))
            return answer.put("status","READY").put("version",state.getInt("version"))
                    .put("generation",state.getLong("generation")).put("pending",state.opt("pending"))
                    .put("completed_requests",state.getJSONObject("requests").length());
        if ("select".equals(operation)) {
            require(!state.has("pending"),"unresolved native outcome");
            int version = intent.getIntExtra("version",-1);
            require(version == 9,"version must be the packaged v9 Linux object");
            long expected = intent.getLongExtra("expected_generation",-1);
            require(expected == state.getLong("generation"),"selection generation conflict");
            state.put("version",version).put("generation",expected+1);saveJson("state.json",state);
            return answer.put("status","SELECTED").put("version",version).put("generation",expected+1);
        }
        if ("receipt".equals(operation)) {
            String id=intent.getStringExtra("request_id");
            require(id != null && id.matches("[A-Za-z0-9_-]{1,64}"),"request identity");
            JSONObject retained=state.getJSONObject("requests").getJSONObject(id);
            byte[] original=file("request-"+id+".json");
            require(hash(original).equals(retained.getString("receipt_sha256")),"retained receipt changed");
            return answer.put("status","RETAINED_RECEIPT").put("request_id",id)
                    .put("receipt_sha256",hash(original)).put("receipt_bytes",original.length)
                    .put("receipt_utf8",new String(original,StandardCharsets.UTF_8));
        }
        require("run".equals(operation),"closed operation");
        String id = intent.getStringExtra("request_id");
        require(id != null && id.matches("[A-Za-z0-9_-]{1,64}"),"request identity");
        int byteValue = intent.getIntExtra("byte",-1), size = intent.getIntExtra("size",-1);
        require(byteValue >= 0 && byteValue <= 255 && size >= 0 && size <= 1024,"request bounds");
        JSONObject requests = state.getJSONObject("requests");
        if (requests.has(id)) {
            JSONObject retained = requests.getJSONObject(id);
            require(retained.getInt("byte") == byteValue && retained.getInt("size") == size,"old request conflict");
            byte[] original = file("request-"+id+".json");
            require(hash(original).equals(retained.getString("receipt_sha256")),"retained receipt changed");
            JSONObject receipt = new JSONObject(new String(original,StandardCharsets.UTF_8));
            return answer.put("status","REPLAYED").put("cached",true).put("request_id",id)
                    .put("receipt_sha256",hash(original)).put("digest",receipt.getString("digest"))
                    .put("version",receipt.getInt("version"));
        }
        require(requests.has(id),"recovery candidate never reexecutes a missing original ID");
        require(!state.has("pending"),"PENDING_EXECUTION_OUTCOME_UNKNOWN");
        require(requests.length() < 128,"bounded retained request inventory");
        int version = state.getInt("version");
        JSONObject image = manifest.getJSONObject("images").getJSONObject(Integer.toString(version));
        File executable = new File(getApplicationInfo().nativeLibraryDir,"libhia_sha_v"+version+".so");
        byte[] executableBytes;
        try (InputStream input = new FileInputStream(executable)) { executableBytes = read(input); }
        require(hash(executableBytes).equals(image.getString("final_elf_sha256")),"installed ELF changed");
        byte[] nonceBytes=new byte[16];new SecureRandom().nextBytes(nonceBytes);String receiptNonce=hex(nonceBytes);
        state.put("pending",new JSONObject().put("request_id",id).put("version",version)
                .put("byte",byteValue).put("size",size).put("generation",state.getLong("generation"))
                .put("receipt_nonce",receiptNonce));saveJson("state.json",state);
        long started = System.nanoTime();
        Process process = new ProcessBuilder(executable.getAbsolutePath(),Integer.toString(byteValue),Integer.toString(size)).start();
        process.getOutputStream().close();
        final byte[][] errorBytes = new byte[1][];
        final Exception[] readerError = new Exception[1];
        Thread errors = new Thread(() -> {
            try { errorBytes[0] = read(process.getErrorStream()); }
            catch (Exception e) { readerError[0] = e; }
        },"hia-stderr");
        errors.start();
        final byte[][] outputBytes = new byte[1][];
        Thread outputs = new Thread(() -> {
            try { outputBytes[0] = read(process.getInputStream()); }
            catch (Exception e) { readerError[0] = e; }
        },"hia-stdout");
        outputs.start();
        long observerDeadline=started+7000000000L;
        boolean ended=process.waitFor(5,TimeUnit.SECONDS),reaped=ended;
        if (!ended) {
            process.destroyForcibly();
            process.getInputStream().close();process.getErrorStream().close();
            long remaining=observerDeadline-System.nanoTime();
            if (remaining>0) reaped=process.waitFor(remaining,TimeUnit.NANOSECONDS);
        }
        for (Thread reader : new Thread[]{outputs,errors}) {
            long remaining=observerDeadline-System.nanoTime();
            if (remaining>0) reader.join(Math.max(1,remaining/1000000L));
        }
        require(ended && reaped && System.nanoTime()<=observerDeadline &&
                !outputs.isAlive() && !errors.isAlive() && readerError[0] == null &&
                process.exitValue() == 0 && errorBytes[0] != null && errorBytes[0].length == 0 &&
                outputBytes[0] != null,"native owner execution");
        String[] lines = new String(outputBytes[0],StandardCharsets.UTF_8).trim().split("\\n");
        require(lines.length == 2,"complete child and owner records");
        JSONObject child = new JSONObject(lines[0]), owner = new JSONObject(lines[1]);
        String expectedDigest = verifyNativeRecords(child,owner,image,byteValue,size);
        try (InputStream in = new FileInputStream(executable)) {
            require(java.util.Arrays.equals(executableBytes,read(in)),"installed ELF changed during call");
        }
        JSONObject receipt = answer.put("status","EXECUTED").put("cached",false).put("request_id",id)
                .put("version",version).put("generation",state.getLong("generation")).put("byte",byteValue)
                .put("size",size).put("digest",expectedDigest).put("child",child).put("owner",owner)
                .put("receipt_nonce",receiptNonce)
                .put("app_wall_ns",System.nanoTime()-started).put("native_stdout_sha256",hash(outputBytes[0]))
                .put("native_stdout_utf8",new String(outputBytes[0],StandardCharsets.UTF_8));
        byte[] encoded = (receipt.toString()+"\n").getBytes(StandardCharsets.UTF_8);
        save("request-"+id+".json",encoded);
        if (intent.getBooleanExtra("fault_after_receipt_commit",false)) {
            require((getApplicationInfo().flags & android.content.pm.ApplicationInfo.FLAG_DEBUGGABLE)!=0,
                    "receipt fault control requires the explicit debug application");
            android.os.Process.killProcess(android.os.Process.myPid());
            throw new IOException("receipt fault control did not terminate its own process");
        }
        requests.put(id,new JSONObject().put("byte",byteValue).put("size",size).put("version",version)
                .put("receipt_sha256",hash(encoded)));
        state.remove("pending");saveJson("state.json",state);return receipt;
    }
}
