package org.hepta.directarm64.currentvisible;

/** UI-thread-owned lease; it never supplies or extends the LAN deadline. */
public final class HiaVisibleSession {
    public static final long LIMIT_NS = 600000000000L;
    private String session = "";
    private long started, deadline, generation;
    private boolean active;

    private static void need(boolean condition, String message) {
        if (!condition) throw new IllegalStateException(message);
    }
    public void acquire(String selected, long originalStart, long originalDeadline, long now) {
        need(selected != null && selected.matches("[0-9a-f]{32}"), "exact visible session identity");
        need(originalStart >= 0 && originalDeadline > originalStart &&
                originalDeadline - originalStart == LIMIT_NS && now >= originalStart && now < originalDeadline,
                "original absolute LAN interval only");
        if (session.equals(selected)) {
            need(started == originalStart && deadline == originalDeadline, "same session cannot renew its deadline");
        } else {
            need(!isLive(now), "another live session owns visibility");
            session = selected;started = originalStart;deadline = originalDeadline;
        }
        active = true;generation++;
    }
    public boolean isLive(long now) {
        if (active && (now < started || now >= deadline)) { active = false;generation++; }
        return active;
    }
    public long remainingMillis(long now) {
        return isLive(now) ? (deadline - now + 999999L) / 1000000L : 0;
    }
    public boolean release(String selected) {
        if (!session.equals(selected) || !active) return false;
        active = false;generation++;return true;
    }
    public void releaseAll() { active = false;generation++; }
    public String session() { return session; }
    public long deadline() { return deadline; }
    public long generation() { return generation; }
}
