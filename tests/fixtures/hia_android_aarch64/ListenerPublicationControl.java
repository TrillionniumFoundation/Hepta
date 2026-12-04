package org.hepta.directarm64.v9;

import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.nio.file.attribute.BasicFileAttributes;
import java.util.*;

/** Neutral JVM controls of the exact helper, with explicit faults and real files. */
public final class ListenerPublicationControl {
    static final String NAME="lan-listener-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa-origin.json";
    static final byte[] BODY="{\"kind\":\"neutral\"}\n".getBytes(StandardCharsets.UTF_8);
    static int assertions;
    interface Action { void run() throws Exception; }
    static void yes(boolean v) { assertions++;if(!v)throw new AssertionError("control "+assertions); }
    static void refused(Action action) throws Exception {
        assertions++;try { action.run(); }
        catch(Exception expected) { return; }
        throw new AssertionError("accepted refusal "+assertions);
    }
    static byte[] append(byte[] a,byte[] b) {
        byte[] out=Arrays.copyOf(a,a.length+b.length);System.arraycopy(b,0,out,a.length,b.length);return out;
    }
    static final class Memory implements HiaListenerPublication.Storage {
        byte[] data;String fault="";int writes,reads,syncs,parents,closes,opens,creates,live;
        final List<String> events=new ArrayList<>();
        public HiaListenerPublication.Stored createExclusive(String name) throws Exception {
            HiaListenerPublication.recordName(name);events.add("create");creates++;
            if(data!=null)throw new FileAlreadyExistsException(name);
            data=new byte[0];return handle(true);
        }
        public HiaListenerPublication.Stored openExisting(String name) throws Exception {
            HiaListenerPublication.recordName(name);events.add("open");opens++;
            if(data==null)throw new NoSuchFileException(name);return handle(false);
        }
        HiaListenerPublication.Stored handle(final boolean writable) {
            live++;
            return new HiaListenerPublication.Stored() {
                boolean closed;
                void check() throws Exception { if(closed)throw new IOException("closed handle"); }
                public void write(byte[] raw) throws Exception {
                    check();if(!writable)throw new IOException("read-only handle");
                    writes++;events.add("write"+writes);
                    if(fault.equals("write"+writes)) {
                        data=append(data,Arrays.copyOf(raw,raw.length/2));throw new IOException("partial write");
                    }
                    data=append(data,raw);
                }
                public byte[] readAll() throws Exception {
                    check();reads++;events.add("read"+reads);
                    byte[] out=data.clone();
                    if(fault.equals("read"+reads))out[0]^=1;
                    return out;
                }
                public void sync() throws Exception {
                    check();syncs++;events.add("sync"+syncs);
                    if(fault.equals("sync"+syncs))throw new IOException("sync failure");
                }
                public void close() throws Exception {
                    check();closes++;events.add("close");
                    if(fault.equals("close"))throw new IOException("indeterminate close");
                    closed=true;live--;
                }
            };
        }
        public void syncDirectory() throws Exception {
            parents++;events.add("parent");if(fault.equals("parent"))throw new IOException("parent sync failure");
        }
        void resetObservedCounters() { writes=reads=syncs=parents=closes=opens=0;events.clear(); }
    }
    static final class Disk implements HiaListenerPublication.Storage {
        final Path root;
        Disk(Path root) throws Exception { this.root=Files.createDirectory(root); }
        public HiaListenerPublication.Stored createExclusive(String name) throws Exception { return open(name,true); }
        public HiaListenerPublication.Stored openExisting(String name) throws Exception { return open(name,false); }
        HiaListenerPublication.Stored open(String name,boolean create) throws Exception {
            HiaListenerPublication.recordName(name);final Path path=root.resolve(name);
            Set<OpenOption> options=new HashSet<>();options.add(StandardOpenOption.READ);options.add(LinkOption.NOFOLLOW_LINKS);
            if(create) { options.add(StandardOpenOption.WRITE);options.add(StandardOpenOption.CREATE_NEW); }
            final FileChannel file=FileChannel.open(path,options);
            final Object key=Files.readAttributes(path,BasicFileAttributes.class,LinkOption.NOFOLLOW_LINKS).fileKey();
            return new HiaListenerPublication.Stored() {
                void stable() throws Exception {
                    BasicFileAttributes st=Files.readAttributes(path,BasicFileAttributes.class,LinkOption.NOFOLLOW_LINKS);
                    if(!st.isRegularFile()||!Objects.equals(key,st.fileKey()))throw new IOException("changed physical file");
                }
                public void write(byte[] raw) throws Exception {
                    stable();file.position(file.size());ByteBuffer b=ByteBuffer.wrap(raw);
                    while(b.hasRemaining())if(file.write(b)<=0)throw new IOException("short write");stable();
                }
                public byte[] readAll() throws Exception {
                    stable();long size=file.size();
                    if(size<0||size>HiaListenerPublication.RECORD_LIMIT)throw new IOException("size");
                    byte[] raw=new byte[(int)size];ByteBuffer b=ByteBuffer.wrap(raw);file.position(0);
                    while(b.hasRemaining())if(file.read(b)<=0)throw new IOException("partial read");
                    if(file.read(ByteBuffer.allocate(1))!=-1||file.size()!=size)throw new IOException("EOF");stable();return raw;
                }
                public void sync() throws Exception { stable();file.force(true);stable(); }
                public void close() throws Exception { file.close(); }
            };
        }
        public void syncDirectory() throws Exception {
            try(FileChannel d=FileChannel.open(root,StandardOpenOption.READ)) { d.force(true); }
        }
    }
    static void memoryControls() throws Exception {
        Memory good=new Memory();HiaListenerPublication.publish(good,NAME,BODY);
        yes(Arrays.equals(good.data,HiaListenerPublication.framed(BODY)));
        yes(good.events.equals(Arrays.asList("create","write1","sync1","parent","read1","write2","sync2","read2","close")));
        yes(good.live==0);
        byte[] retained=good.data.clone();refused(()->HiaListenerPublication.publish(good,NAME,BODY));
        yes(Arrays.equals(retained,good.data));yes(good.writes==2);
        good.resetObservedCounters();HiaListenerPublication.Observation observed=HiaListenerPublication.observe(good,NAME);
        yes(Arrays.equals(observed.original(),retained));yes(Arrays.equals(observed.payload(),BODY));
        yes(good.events.equals(Arrays.asList("open","read1","sync1","parent","read2","close")));
        yes(good.writes==0&&good.live==0);
        observed.original()[0]^=1;observed.payload()[0]^=1;
        yes(Arrays.equals(observed.original(),retained)&&Arrays.equals(observed.payload(),BODY));
        for(String failure:new String[]{"write1","sync1","parent","read1","write2","sync2","read2","close"}) {
            Memory m=new Memory();m.fault=failure;
            refused(()->HiaListenerPublication.publish(m,NAME,BODY));
            yes(m.data!=null&&m.creates==1&&m.closes==1);
            byte[] partial=m.data.clone();m.fault="";
            refused(()->HiaListenerPublication.publish(m,NAME,BODY));yes(Arrays.equals(partial,m.data));
            if(failure.equals("write1")||failure.equals("sync1")||failure.equals("parent")||
                    failure.equals("read1")||failure.equals("write2")) {
                refused(()->HiaListenerPublication.observe(m,NAME));
                yes(Arrays.equals(partial,m.data));
            } else {
                // Original publish failed. Only a NEW complete sync observation
                // may succeed; it cannot change that original outcome.
                boolean originalPublishSucceeded=false;m.resetObservedCounters();
                HiaListenerPublication.Observation recovered=HiaListenerPublication.observe(m,NAME);
                yes(!originalPublishSucceeded&&Arrays.equals(recovered.original(),partial));
                yes(m.writes==0&&m.syncs==1&&m.parents==1&&m.closes==1);
                if(failure.equals("close"))yes(m.live==1); // original close remains UNKNOWN
            }
        }
        for(String failure:new String[]{"sync1","parent","read2","close"}) {
            Memory m=new Memory();m.data=HiaListenerPublication.framed(BODY);m.fault=failure;
            byte[] original=m.data.clone();
            refused(()->HiaListenerPublication.observe(m,NAME));
            yes(Arrays.equals(original,m.data)&&m.writes==0&&m.closes==1);
        }
        byte[] complete=HiaListenerPublication.framed(BODY);
        for(int n=0;n<complete.length;++n) {
            Memory m=new Memory();m.data=Arrays.copyOf(complete,n);
            byte[] original=m.data.clone();
            refused(()->HiaListenerPublication.observe(m,NAME));
            yes(Arrays.equals(original,m.data)&&m.writes==0&&m.syncs==0&&m.parents==0&&m.live==0);
        }
        for(int n=0;n<complete.length;++n) {
            byte[] bad=complete.clone();bad[n]^=1;
            refused(()->HiaListenerPublication.checkedPayload(bad));
        }
        for(String name:new String[]{"../outside",NAME+".tmp",NAME+"/x",NAME+"\n"})
            refused(()->HiaListenerPublication.recordName(name));
    }
    static void diskControls(Path root) throws Exception {
        Disk d=new Disk(root.resolve("complete"));HiaListenerPublication.publish(d,NAME,BODY);
        byte[] full=Files.readAllBytes(d.root.resolve(NAME));Object key=Files.readAttributes(d.root.resolve(NAME),BasicFileAttributes.class).fileKey();
        refused(()->HiaListenerPublication.publish(d,NAME,BODY));
        yes(Arrays.equals(Files.readAllBytes(d.root.resolve(NAME)),full));
        yes(Objects.equals(key,Files.readAttributes(d.root.resolve(NAME),BasicFileAttributes.class).fileKey()));
        yes(Arrays.equals(HiaListenerPublication.observe(d,NAME).original(),full));
        Disk partial=new Disk(root.resolve("partial"));Files.write(partial.root.resolve(NAME),BODY,StandardOpenOption.CREATE_NEW);
        refused(()->HiaListenerPublication.observe(partial,NAME));
        refused(()->HiaListenerPublication.publish(partial,NAME,BODY));
        yes(Arrays.equals(Files.readAllBytes(partial.root.resolve(NAME)),BODY));
        Path other=Files.write(root.resolve("other"),BODY,StandardOpenOption.CREATE_NEW);
        Disk links=new Disk(root.resolve("links"));Files.createSymbolicLink(links.root.resolve(NAME),other);
        refused(()->HiaListenerPublication.publish(links,NAME,BODY));
        refused(()->HiaListenerPublication.observe(links,NAME));
        yes(Arrays.equals(Files.readAllBytes(other),BODY));
    }
    public static void main(String[] args) throws Exception {
        memoryControls();diskControls(Paths.get(args[0]));
        System.out.println("PURE_PUBLICATION_PASS "+assertions);
        System.out.println(Base64.getEncoder().encodeToString(HiaListenerPublication.framed(BODY)));
    }
}
