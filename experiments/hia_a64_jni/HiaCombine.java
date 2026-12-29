package org.hepta.hia;

/** Fixed two-input example. Each argument is reduced modulo 256. */
public final class HiaCombine {
    private HiaCombine() {}
    static { System.loadLibrary("hiacombine"); }
    public static native int combine(int a, int b);
}
