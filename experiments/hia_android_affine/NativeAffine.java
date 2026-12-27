package org.hepta.scalar;

/** Java int arguments and result carry the exact 32 bits of each HIA u32. */
public final class NativeAffine {
    private NativeAffine() {}

    static {
        System.loadLibrary("hia_affine");
    }

    public static native int affine(int x, int gain, int bias);

    /** Shared by the desktop JVM control and the Android example Activity. */
    public static int smokeTest() {
        int value = affine(7, 6, 1);
        if (value != 42 || affine(0, 0, 0) != -1 ||
                affine(-1, -1, 0) != 0 || affine(Integer.MIN_VALUE, 2, 1) != 0) {
            throw new AssertionError("HIA affine result differs");
        }
        return value;
    }
}
