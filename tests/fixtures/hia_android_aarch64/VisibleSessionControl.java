package org.hepta.directarm64.currentvisible;

public final class VisibleSessionControl {
    private static int controls;
    private static void need(boolean ok) { controls++;if(!ok)throw new AssertionError("visible control "+controls); }
    private static void refuses(Runnable action) {
        try { action.run();throw new AssertionError("accepted forbidden lease"); }
        catch (IllegalStateException expected) { controls++; }
    }
    public static void main(String[] arguments) {
        String a="11111111111111111111111111111111",b="22222222222222222222222222222222";
        long start=1000,end=start+HiaVisibleSession.LIMIT_NS;
        HiaVisibleSession lease=new HiaVisibleSession();
        lease.acquire(a,start,end,start);need(lease.isLive(start));need(lease.deadline()==end);
        lease.acquire(a,start,end,start+1234);need(lease.deadline()==end);
        refuses(()->lease.acquire(a,start+1,end+1,start+2));
        refuses(()->lease.acquire(b,start,end,start+2));
        need(!lease.release(b));need(lease.isLive(start+2));
        need(lease.release(a));need(!lease.isLive(start+2));
        refuses(()->lease.acquire(a,start+1,end+1,start+2));
        lease.acquire(a,start,end,start+3);need(lease.remainingMillis(end-1)==1);
        need(!lease.isLive(end));need(lease.remainingMillis(end)==0);
        refuses(()->lease.acquire(a,start,end,end));
        HiaVisibleSession restarted=new HiaVisibleSession();
        restarted.acquire(a,start,end,start+500);need(restarted.deadline()==end);
        restarted.releaseAll();need(!restarted.isLive(start+501));
        lease.acquire(b,end,end+HiaVisibleSession.LIMIT_NS,end+1);need(lease.isLive(end+1));
        lease.releaseAll();need(!lease.isLive(end+2));
        System.out.println("PASS_VISIBLE_SESSION_CONTROLS "+controls);
    }
}
