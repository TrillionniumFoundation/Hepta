/** Shell ART entry point. No APK or package manager involvement. */
public final class HiaScalar {
    private static native byte[] text(int index);
    private static native long value(int index);
    private static native int pid();

    private static void texts() {
        if (text(-1) != null || text(11) != null) throw new AssertionError("bounds");
        for (int i = 0; i < 11; i++) {
            byte[] code = text(i);
            if (code == null || code.length == 0) throw new AssertionError("unverified code");
            StringBuilder hex = new StringBuilder(code.length * 2);
            for (byte b : code) {
                hex.append(Character.forDigit((b & 255) >>> 4, 16));
                hex.append(Character.forDigit(b & 15, 16));
            }
            System.out.println("TEXT " + i + " " + hex);
        }
    }

    private static void reject(int index) {
        try { value(index); }
        catch (IllegalArgumentException expected) { return; }
        throw new AssertionError("bounds");
    }

    public static void main(String[] args) {
        if (args.length != 1) throw new IllegalArgumentException();
        System.load(args[0]);
        texts();
        reject(-1);
        reject(868);
        for (int i = 0; i < 868; i++) {
            System.out.println("CASE " + i + " " + Long.toHexString(value(i)));
        }
        texts();
        System.out.println("JNI " + pid());
        System.out.flush();
    }
}
