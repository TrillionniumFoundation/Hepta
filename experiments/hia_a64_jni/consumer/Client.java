import org.hepta.hia.HiaCombine;

public final class Client {
    public static int add(int left, int right) {
        return HiaCombine.combine(left, right);
    }
}
