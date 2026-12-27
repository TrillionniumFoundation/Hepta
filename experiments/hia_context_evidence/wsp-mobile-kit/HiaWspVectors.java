package org.hepta.wsp;

import java.io.ByteArrayInputStream;
import java.io.DataInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;

/** The caller owns the InputStream. Throws on a missing, altered, or mismatching row. */
public final class HiaWspVectors {
    private HiaWspVectors() {}
    public static final String ASSET = "org/hepta/wsp/cases.bin";
    private static final String ID = "7f599516ae10cdc627199b4b3c9558a4eb6c2d3c1f591038c7b721a520fc3330";

    public static int verify(InputStream asset) throws IOException {
        byte[] raw = new byte[892 * 64];
        new DataInputStream(asset).readFully(raw);
        if (asset.read() != -1) throw new IOException("Trailing HIA data");
        try {
            byte[] hash = MessageDigest.getInstance("SHA-256").digest(raw);
            for (int i = 0; i < hash.length; ++i) {
                if ((hash[i] & 255) != Integer.parseInt(ID.substring(2*i, 2*i+2), 16))
                    throw new IOException("Unexpected HIA vectors");
            }
        } catch (NoSuchAlgorithmException impossible) {
            throw new IOException(impossible);
        }
        DataInputStream in = new DataInputStream(new ByteArrayInputStream(raw));
        long[] a = new long[6];
        int[] argc = {6, 4, 5, 4, 3};
        for (int row = 1; row <= 892; ++row) {
            int k = in.readInt();
            if (k < 0 || k >= argc.length || in.readInt() != argc[k])
                throw new IOException("Invalid HIA row " + row);
            long expected = in.readLong();
            for (int i = 0; i < 6; ++i) a[i] = in.readLong();
            long actual;
            switch (k) {
                case 0: actual = HiaWsp.qualityGate(a[0], a[1], a[2], a[3], a[4], a[5]); break;
                case 1: actual = HiaWsp.clockSelect(a[0], a[1], a[2], a[3]); break;
                case 2: actual = HiaWsp.localFosdSelect(a[0], a[1], a[2], a[3], a[4]); break;
                case 3: actual = HiaWsp.weighted(a[0], a[1], a[2], a[3]); break;
                case 4: actual = HiaWsp.mergeBits(a[0], a[1], a[2]); break;
                default: throw new IOException("Invalid HIA rule");
            }
            if (actual != expected) throw new AssertionError("HIA result differs at row " + row);
        }
        return 892;
    }
}
