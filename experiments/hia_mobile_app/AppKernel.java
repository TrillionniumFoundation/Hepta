package io.hepta.portable;

public final class AppKernel {
    static { System.loadLibrary("hia_example"); }
    private AppKernel() {}
    public static native String receipt(String challenge);
}
