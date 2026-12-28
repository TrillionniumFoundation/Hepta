import java.io.FileInputStream;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.security.MessageDigest;
import java.util.Arrays;

/** Temporary ART entrypoint. No APK or Android application lifecycle is involved. */
public final class HiaRun {
    private static native byte[] text(int index);
    private static native long count(ByteBuffer buffer, int start, int length, int index);
    private static native int execute(ByteBuffer buffer, int stream);
    private static final int LIMIT = 1 << 20;
    private static final int[] SIZES = {49970403, 56003186};

    private static String hash(ByteBuffer data) throws Exception {
        MessageDigest sha = MessageDigest.getInstance("SHA-256");
        sha.update(data.asReadOnlyBuffer());
        StringBuilder result = new StringBuilder(64);
        for (byte value : sha.digest()) {
            result.append(Character.forDigit((value & 255) >>> 4, 16));
            result.append(Character.forDigit(value & 15, 16));
        }
        return result.toString();
    }

    private static void require(boolean value) {
        if (!value) throw new IllegalStateException("incorrect native observation");
    }

    private static void texts(int phase) throws Exception {
        for (int i = 0; i < 8; i++) {
            byte[] body = text(i);
            System.out.println("TEXT " + phase + " " + i + " " + body.length + " " +
                               hash(ByteBuffer.wrap(body)));
        }
    }

    private static void controls() {
        ByteBuffer data = ByteBuffer.allocateDirect(LIMIT + 16);
        byte[] values = new byte[data.capacity()];
        Arrays.fill(values, (byte)10);
        data.put(values);
        ByteBuffer heap = ByteBuffer.wrap(values);
        int[] lengths = {0, 1, 7, 8, 9, 63, 64, 65, 127, 128, 129,
                         32639, 32640, 32641, 32768, 65280, LIMIT};
        for (int i = 0; i < 8; i++) {
            require(count(null, 0, 0, i) == 0);
            require(count(null, 0, 1, i) == 2L << 32);
            require(count(data, 0, LIMIT+1, i) == 1L << 32);
            require(count(data, -1, 1, i) == -1);
            require(count(data, 0, -1, i) == -1);
            require(count(data, 17, LIMIT, i) == -1);
            require(count(heap, 0, 3, i) == -1);
            for (int k = 0; k < lengths.length; ++k)
                require(count(data, k, lengths[k], i) == lengths[k]);
        }
        require(count(data, 0, 1, -1) == -1);
        require(count(data, 0, 1, 8) == -1);
        require(execute(data, 0) == -1);
        require(execute(null, 1) == -1);
        require(execute(data, 2) == -1);
        System.out.println("JNI_CONTROLS 197");
    }

    public static void main(String[] args) throws Exception {
        require(args.length == 2);
        System.load(args[0]);
        texts(0);
        controls();
        try (FileInputStream input = new FileInputStream(args[1])) {
            FileChannel file = input.getChannel();
            ByteBuffer storage = ByteBuffer.allocateDirect(SIZES[1]);
            for (int i = 0; i < 2; ++i) {
                storage.clear();
                storage.limit(SIZES[i]);
                ByteBuffer window = storage.slice();
                while (window.hasRemaining()) require(file.read(window) > 0);
                window.flip();
                String before = hash(window);
                require(execute(window, i) == 0);
                String after = hash(window);
                require(before.equals(after));
                System.out.println("BYTES " + i + " " + before + " " + after);
            }
            require(file.position() == file.size());
        }
        texts(1);
        System.out.println("JNI_DONE");
    }
}
