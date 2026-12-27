import java.io.BufferedInputStream;
import java.io.BufferedOutputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import org.hepta.weighted.NativeWeighted;

/** Desktop-only fixture. Excluded from classes.jar. */
public final class HostCheck {
    public static void main(String[] args) throws Exception {
        NativeWeighted.smokeTest();
        DataInputStream in = new DataInputStream(new BufferedInputStream(System.in));
        DataOutputStream out = new DataOutputStream(new BufferedOutputStream(System.out));
        for (int i = 0; i < 4139; i++) {
            out.writeLong(NativeWeighted.weighted(in.readLong(), in.readLong(),
                                                  in.readLong(), in.readLong()));
        }
        if (in.read() != -1) throw new AssertionError("extra row data");
        out.flush();
    }
}
