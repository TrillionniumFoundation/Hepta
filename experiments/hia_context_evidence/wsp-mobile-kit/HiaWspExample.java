import java.io.IOException;
import java.io.InputStream;
import org.hepta.wsp.HiaWsp;
import org.hepta.wsp.HiaWspVectors;

/** In an Android app, pass context.getAssets().open(HiaWspVectors.ASSET). */
public final class HiaWspExample {
    private HiaWspExample() {}
    public static int check(InputStream cases) throws IOException {
        long one = Double.doubleToRawLongBits(1.0);
        long negativeZero = Double.doubleToRawLongBits(-0.0);
        if (HiaWsp.qualityGate(0, 0, 0, one, 0, 2) != 0
            || HiaWsp.clockSelect(11, 17, 6, 6) != 17
            || HiaWsp.localFosdSelect(1, 4, negativeZero, one, 1) != 4
            || HiaWsp.weighted(7, 6, 9, 2) != 49
            || HiaWsp.mergeBits(0xab, 0x10, 0x0f) != 0x1b)
            throw new AssertionError("Unexpected HIA mobile smoke result");
        return HiaWspVectors.verify(cases);
    }
}
