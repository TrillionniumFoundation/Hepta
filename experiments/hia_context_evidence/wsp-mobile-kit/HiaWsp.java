package org.hepta.wsp;

/** All values are 64-bit words. Preserve binary64 fields with Double.doubleToRawLongBits. */
public final class HiaWsp {
    static { System.loadLibrary("hia_wsp"); }
    private HiaWsp() {}
    public static native long qualityGate(long mean, long risk, long calls, long j, long margin, long scope);
    public static native long clockSelect(long parent, long candidate, long actualTick, long targetTick);
    public static native long localFosdSelect(long parent, long candidate, long cdfMargin, long meanGain, long scope);
    public static native long weighted(long value, long gain, long bias, long charge);
    public static native long mergeBits(long first, long second, long mask);
}
