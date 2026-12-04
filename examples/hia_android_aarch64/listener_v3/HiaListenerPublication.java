package org.hepta.directarm64.v9;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.Arrays;
import java.util.Locale;

/** Framed immutable records. No Android, sockets, native calls or business work. */
public final class HiaListenerPublication {
    public static final int PAYLOAD_LIMIT = 16384;
    public static final int MARKER_BYTES = 88;
    public static final int RECORD_LIMIT = PAYLOAD_LIMIT + MARKER_BYTES;
    public static final String PROFILE = "exclusive-framed-sync-readback-v3";

    /** Implementations are fixed application storage, never caller supplied. */
    public interface Storage {
        Stored createExclusive(String name) throws Exception;
        Stored openExisting(String name) throws Exception;
        void syncDirectory() throws Exception;
    }
    public interface Stored {
        void write(byte[] bytes) throws Exception;
        byte[] readAll() throws Exception;
        void sync() throws Exception;
        void close() throws Exception;
    }
    public static final class Observation {
        private final byte[] original;
        private final byte[] payload;
        private Observation(byte[] original, byte[] payload) {
            this.original = original.clone(); this.payload = payload.clone();
        }
        public byte[] original() { return original.clone(); }
        public byte[] payload() { return payload.clone(); }
    }
    private static void require(boolean value, String reason) throws IOException {
        if (!value) throw new IOException(reason);
    }
    public static void recordName(String name) throws IOException {
        require(name != null && name.matches("lan-listener-[0-9a-f]{32}-(origin|stop|terminal)\\.json"),
                "closed immutable listener record name");
    }
    private static void payload(byte[] raw) throws IOException {
        require(raw != null && raw.length >= 3 && raw.length <= PAYLOAD_LIMIT &&
                raw[0] == '{' && raw[raw.length-2] == '}' && raw[raw.length-1] == '\n',
                "complete bounded one-line JSON payload");
        for (int i=0; i<raw.length-1; ++i)
            require(raw[i] != '\n' && raw[i] != '\r', "one exact original payload line");
    }
    private static String hex(byte[] raw) {
        StringBuilder out = new StringBuilder(raw.length*2);
        for (byte value:raw) out.append(String.format(Locale.ROOT,"%02x",value&255));
        return out.toString();
    }
    private static byte[] marker(byte[] raw) throws Exception {
        payload(raw);
        byte[] tail = ("HIALISTENER03:"+String.format(Locale.ROOT,"%08x",raw.length)+":"+
            hex(MessageDigest.getInstance("SHA-256").digest(raw))+"\n").getBytes(StandardCharsets.US_ASCII);
        require(tail.length == MARKER_BYTES, "fixed complete commit marker");
        return tail;
    }
    public static byte[] framed(byte[] raw) throws Exception {
        byte[] tail=marker(raw), result=Arrays.copyOf(raw,raw.length+tail.length);
        System.arraycopy(tail,0,result,raw.length,tail.length);return result;
    }
    public static byte[] checkedPayload(byte[] raw) throws Exception {
        require(raw != null && raw.length >= MARKER_BYTES+3 && raw.length <= RECORD_LIMIT,
                "complete bounded framed record");
        byte[] body=Arrays.copyOf(raw,raw.length-MARKER_BYTES);
        require(MessageDigest.isEqual(raw,framed(body)), "complete payload length and SHA-bound marker");
        return body;
    }
    public static void publish(Storage storage,String name,byte[] raw) throws Exception {
        recordName(name);
        byte[] body=raw.clone(), full=framed(body);
        // Successful O_EXCL permanently consumes this pathname. No failure
        // path removes, truncates, rewrites or retries the existing record.
        Stored file=storage.createExclusive(name);
        try {
            file.write(body);
            file.sync();
            storage.syncDirectory();
            require(MessageDigest.isEqual(file.readAll(),body), "full same-inode body before commit marker");
            file.write(Arrays.copyOfRange(full,body.length,full.length));
            file.sync();
            require(MessageDigest.isEqual(file.readAll(),full), "full same-inode framed record");
        } finally {
            // A sync or close failure still throws. A visible complete marker
            // alone does not prove that this publication call returned.
            file.close();
        }
    }
    public static Observation observe(Storage storage,String name) throws Exception {
        recordName(name);
        Stored file=storage.openExisting(name);
        byte[] raw, body;
        try {
            raw=file.readAll();body=checkedPayload(raw);
            // A distinct, measured recovery read establishes durability now.
            // It never edits the record or reclassifies its original writer.
            file.sync();
            storage.syncDirectory();
            require(MessageDigest.isEqual(file.readAll(),raw), "unchanged same-inode recovery observation");
        } finally { file.close(); }
        return new Observation(raw,body);
    }
    private HiaListenerPublication() { }
}
