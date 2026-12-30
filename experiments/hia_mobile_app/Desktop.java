package io.hepta.portable;

public final class Desktop {
    public static void main(String[] args) {
        String[] rejected = {null, "", "abcdef", "0123456789abcdef0", "0123456789abcdef\n",
                             "0123456789abcdeg", "0123456789abcde\u00ff"};
        for (String s : rejected) {
            if (AppKernel.receipt(s)!=null) throw new AssertionError("invalid code accepted");
        }
        for (String code : args) {
            String row = AppKernel.receipt(code);
            if (row == null) throw new AssertionError("native check failed");
            System.out.println(row);
        }
    }
}
