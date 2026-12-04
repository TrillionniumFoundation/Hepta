package org.hepta.directarm64.v9;

/**
 * Pure state accounting for one listener instance. It grants no execution or
 * delivery authority. A missing physical terminal is always unresolved.
 */
public final class HiaListenerState {
    public static final long SESSION_NS = 600000000000L;
    public static final int CONNECTIONS = 96;
    public static final long SEQUENCE_MAX = 1000000000L;
    public final String instance, sessionSha256, keySha256, bundleSha256, observerSha256;
    public final long sessionStartedNs, sessionDeadlineNs, originNs;
    public final int bootCount, processId, initialConnections;
    public final long initialSequence;
    private int connections;
    private long lastSequence, lastObservationNs, loopStartedNs = -1, stopRequestedNs = -1;
    private String stopReason;
    private boolean finished;

    private static void check(boolean okay, String why) {
        if (!okay) throw new IllegalArgumentException("listener accounting: " + why);
    }
    private static boolean digest(String value) {
        return value != null && value.matches("[0-9a-f]{64}");
    }
    public HiaListenerState(String instance, String sessionSha256, String keySha256,
                            String bundleSha256, String observerSha256,
                            long sessionStartedNs, long sessionDeadlineNs, long originNs,
                            int bootCount, int processId, int connections, long sequence) {
        check(instance != null && instance.matches("[0-9a-f]{32}"), "instance identity");
        check(digest(sessionSha256) && digest(keySha256) && digest(bundleSha256) &&
              digest(observerSha256), "full digest identities");
        check(sessionStartedNs >= 0 && sessionDeadlineNs >= sessionStartedNs &&
              sessionDeadlineNs - sessionStartedNs == SESSION_NS, "original session interval");
        check(originNs >= sessionStartedNs && originNs < sessionDeadlineNs, "unexpired instance origin");
        check(bootCount >= 0 && processId > 0, "actual boot and process identity");
        check(connections >= 0 && connections < CONNECTIONS, "unexhausted original connection allowance");
        check(sequence >= -1 && sequence <= SEQUENCE_MAX, "initial sequence");
        this.instance=instance; this.sessionSha256=sessionSha256; this.keySha256=keySha256;
        this.bundleSha256=bundleSha256; this.observerSha256=observerSha256;
        this.sessionStartedNs=sessionStartedNs; this.sessionDeadlineNs=sessionDeadlineNs;
        this.originNs=originNs; this.bootCount=bootCount; this.processId=processId;
        this.initialConnections=connections; this.initialSequence=sequence;
        this.connections=connections; this.lastSequence=sequence; this.lastObservationNs=originNs;
    }
    private void current(long now) {
        check(!finished, "terminal is immutable");
        check(now >= lastObservationNs, "one nondecreasing monotonic clock");
    }
    public synchronized void beginLoop(long now) {
        current(now); check(loopStartedNs < 0, "one loop entry"); loopStartedNs=now; lastObservationNs=now;
    }
    public synchronized void observedPersisted(int count, long sequence, long now) {
        current(now);
        check(count >= connections && count <= CONNECTIONS, "persisted connection count cannot decrease");
        check(sequence >= lastSequence && sequence <= SEQUENCE_MAX, "persisted sequence cannot decrease");
        connections=count; lastSequence=sequence; lastObservationNs=now;
    }
    /** Returns true only for the first explicit stop request. */
    public synchronized boolean requestStop(String reason, long now) {
        check(reason != null && (reason.equals("on_destroy") || reason.equals("lan_stop") ||
              reason.equals("startup_aborted")), "declared lifecycle stop reason");
        if (finished || stopReason != null) return false;
        current(now); stopReason=reason; stopRequestedNs=now; lastObservationNs=now; return true;
    }
    public synchronized Snapshot snapshot() {
        return new Snapshot(connections,lastSequence,loopStartedNs,stopRequestedNs,stopReason);
    }
    public synchronized Terminal finish(String reason, String stage, String failureClass,
                                        long now, boolean listenerClosed, boolean activeClosed,
                                        boolean finalConfigVerified) {
        current(now);
        check(reason != null && (reason.equals("deadline_expired") || reason.equals("connection_limit") ||
              reason.equals("listener_exception") || reason.equals("startup_exception") ||
              reason.equals("loop_stopped")), "declared terminal cause");
        check(stage != null && stage.matches("[a-z_]{1,40}"), "bounded source stage");
        check(failureClass != null && failureClass.matches("[A-Za-z0-9_.$]{0,160}"), "exception class");
        if (stopReason == null && reason.equals("deadline_expired"))
            check(now >= sessionDeadlineNs, "deadline cause needs actual expiry");
        if (stopReason == null && reason.equals("connection_limit"))
            check(connections == CONNECTIONS, "connection cause needs complete allowance");
        check(!reason.equals("loop_stopped") || stopReason != null, "stopped loop needs explicit request");
        check(listenerClosed && activeClosed, "terminal requires sockets closed");
        lastObservationNs=now; finished=true;
        return new Terminal(stopReason == null ? reason : stopReason,reason,stage,failureClass,
            now,connections,lastSequence,loopStartedNs,stopRequestedNs,finalConfigVerified);
    }
    public static final class Snapshot {
        public final int connections;
        public final long sequence,loopStartedNs,stopRequestedNs;
        public final String stopReason;
        private Snapshot(int c,long s,long loop,long stop,String reason) {
            connections=c;sequence=s;loopStartedNs=loop;stopRequestedNs=stop;stopReason=reason;
        }
    }
    public static final class Terminal {
        public final String reason,observedCause,stage,failureClass;
        public final long endedNs,sequence,loopStartedNs,stopRequestedNs;
        public final int connections;
        public final boolean finalConfigVerified;
        private Terminal(String reason,String cause,String stage,String failure,long end,int count,
                         long sequence,long loop,long stop,boolean verified) {
            this.reason=reason;this.observedCause=cause;this.stage=stage;this.failureClass=failure;
            endedNs=end;connections=count;this.sequence=sequence;loopStartedNs=loop;
            stopRequestedNs=stop;finalConfigVerified=verified;
        }
    }
}
