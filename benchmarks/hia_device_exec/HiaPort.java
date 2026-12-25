import android.os.Build;
import android.os.Process;
import android.system.Os;
import android.system.OsConstants;
import java.io.BufferedReader;
import java.io.FileReader;
import org.trillionnium.hia.ScalarDemo;

/** Observe only the mappings of our pinned test APK in this fresh ART process. */
public final class HiaPort {
    private static void checkMapping(String apk, long expectedOffset, long end) throws Exception {
        int found = 0;
        try (BufferedReader maps = new BufferedReader(new FileReader("/proc/self/maps"))) {
            for (String line; (line = maps.readLine()) != null; ) {
                if (!line.endsWith(" " + apk)) continue;
                String[] fields = line.split("\\s+", 6);
                if (fields.length != 6 || !fields[5].equals(apk)) throw new AssertionError("mapping");
                if (fields[1].charAt(2) != 'x') continue;
                if (!fields[1].equals("r-xp")) throw new AssertionError("unexpected permissions");
                String[] region = fields[0].split("-");
                long length = Long.parseLong(region[1],16) - Long.parseLong(region[0],16);
                long offset = Long.parseLong(fields[2],16);
                if (offset == expectedOffset && length >= end) ++found;
                else throw new AssertionError("unexpected APK code range " + offset + " " + length);
            }
        }
        if (found != 1) throw new AssertionError("expected one APK RX mapping " + found);
    }

    public static void main(String[] args) {
        try {
            execute(args);
        } catch (Exception | AssertionError problem) {
            problem.printStackTrace(System.err);
            System.exit(1);
        }
    }

    private static void execute(String[] args) throws Exception {
        if (args.length != 2 || !Process.is64Bit()) throw new AssertionError("64-bit process required");
        String arch = System.getProperty("os.arch");
        boolean x86 = arch.equals("x86_64");
        if (!x86 && !arch.equals("aarch64")) throw new AssertionError("architecture");
        // The pinned APK stores each library uncompressed, aligned at 16 KiB.
        long offset = Long.parseLong(args[1]);
        if (offset <= 0 || offset % 16384 != 0) throw new AssertionError("offset");
        long end = x86 ? 0x1440 : 0x1500;
        int a = ScalarDemo.selfCheck();
        checkMapping(args[0], offset, end);
        int b = ScalarDemo.selfCheck();
        checkMapping(args[0], offset, end);
        if (a != 868 || b != 868) throw new AssertionError("fixture count");
        System.out.println("HIA_ART " + a + " " + b + " " + Build.VERSION.SDK_INT
            + " " + Os.sysconf(OsConstants._SC_PAGESIZE)
            + " " + arch + " " + System.getProperty("java.vm.name") + " RX " + offset);
    }
}
