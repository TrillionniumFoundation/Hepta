import org.hepta.scalar.NativeAffine;

public final class HostCheck {
    public static void main(String[] args) {
        NativeAffine.smokeTest();
        for (int i = 0; i < args.length; i += 3) {
            int value = NativeAffine.affine(
                (int) Long.parseLong(args[i]),
                (int) Long.parseLong(args[i + 1]),
                (int) Long.parseLong(args[i + 2]));
            System.out.println(value & 0xffffffffL);
        }
    }
}
