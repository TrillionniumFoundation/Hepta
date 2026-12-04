"""Actual JVM failure controls for captured observer Java statements.

The FileOutputStream double deliberately implements the documented Android 34
non-owning FileDescriptor constructor, not desktop Java's owning constructor.
This tests the captured control flow; it is not Android or device qualification.
The Socket subclass opens no network connection.
"""
from __future__ import annotations
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from tools import hia_android_listener_recovery as subject

ROOT=Path(__file__).resolve().parents[1]
FIXTURE=ROOT/"tests/fixtures/hia_android_aarch64/original-builds-a0fc.zip"
RECOVERY=ROOT/"examples/hia_android_aarch64/listener_v2/RECOVERY_INVENTORY.json"
HELPER=ROOT/"examples/hia_android_aarch64/listener_v2/HiaListenerState.java"

JAVA = r'''
package org.hepta.directarm64.v9;
import java.io.*;
import java.net.Socket;
import java.nio.file.Files;
public final class ListenerResourceControl {
    static int assertions;
    static void yes(boolean value,String why) {
        assertions++;if(!value)throw new AssertionError(why);
    }
    static final class AndroidOs {
        static java.io.FileOutputStream owner;
        static FileDescriptor owned;
        static int closeCalls;
        static boolean failClose;
        static void open(File file) throws Exception {
            owner=new java.io.FileOutputStream(file);owned=owner.getFD();closeCalls=0;
        }
        static void close(FileDescriptor fd) throws IOException {
            yes(fd==owned,"one exact owned descriptor");
            closeCalls++;
            if(failClose)throw new IOException("injected owned descriptor close failure");
            owner.close();
        }
        static void cleanup() throws Exception { if(owner!=null)owner.close(); }
    }
    // Same ownership contract as the public Android FileDescriptor constructor.
    // No source from libcore is copied or executed.
    static final class FileOutputStream implements AutoCloseable {
        static int fault;
        final FileDescriptor descriptor;
        FileOutputStream(FileDescriptor descriptor) throws IOException {
            this.descriptor=descriptor;
            if(fault==3)throw new IOException("injected stream construction failure");
        }
        void write(byte[] raw) throws IOException {
            if(fault==1)throw new IOException("injected write failure");
            AndroidOs.owner.write(raw);
        }
        FileDescriptor getFD() { return descriptor; }
        public void close() throws IOException {
            if(fault==2)throw new IOException("injected borrowed stream close failure");
            // Android's supplied descriptor remains owned by the caller.
        }
    }
    static final class android {
        static final class system {
            static final class Os {
                static void close(FileDescriptor fd) throws IOException { AndroidOs.close(fd); }
            }
        }
    }
    static boolean publicationReached;
    static void capturedWriter(FileDescriptor descriptor,byte[] raw) throws Exception {
__WRITER__
        publicationReached=true;
    }
    static void ownedDescriptors() throws Exception {
        File file=Files.createTempFile("hia-listener-owned-fd-",".data").toFile();
        try {
            for(int fault=0;fault<=3;fault++) {
                FileOutputStream.fault=fault;AndroidOs.failClose=false;AndroidOs.open(file);
                publicationReached=false;Exception error=null;
                try { capturedWriter(AndroidOs.owned,new byte[]{1,2,3}); }
                catch(Exception failure) { error=failure; }
                try {
                    yes(AndroidOs.closeCalls==1,"supplied descriptor needs one explicit owner close");
                    yes(!AndroidOs.owned.valid(),"supplied descriptor leaked after stream scope");
                    yes(publicationReached==(fault==0),"fault must block later publication");
                    yes((error==null)==(fault==0),"original stream outcome must remain visible");
                    if(fault==0)yes(java.util.Arrays.equals(Files.readAllBytes(file.toPath()),new byte[]{1,2,3}),
                                   "original full bytes written and synchronized");
                } finally { AndroidOs.cleanup(); }
            }
        } finally { file.delete(); }
    }
    static void failedOwnerClose() throws Exception {
        File file=Files.createTempFile("hia-listener-failed-close-",".data").toFile();
        try {
            FileOutputStream.fault=0;AndroidOs.failClose=true;AndroidOs.open(file);
            publicationReached=false;Exception error=null;
            try { capturedWriter(AndroidOs.owned,new byte[]{4,5,6}); }
            catch(Exception failure) { error=failure; }
            try {
                yes(error instanceof IOException,"failed owner close must remain a failure");
                yes(AndroidOs.closeCalls==1,"one close attempt, not an implicit borrowed close");
                yes(AndroidOs.owned.valid(),"fault model deliberately keeps the owner descriptor open");
                yes(!publicationReached,"unconfirmed owner close must block record publication");
            } finally { AndroidOs.failClose=false;AndroidOs.cleanup(); }
        } finally { file.delete(); }
    }
    static final class CloseFault extends Socket {
        final int failures;
        final boolean closeBeforeThrow;
        int attempts;
        boolean actualClosed;
        CloseFault(int failures,boolean closeBeforeThrow) {
            this.failures=failures;this.closeBeforeThrow=closeBeforeThrow;
        }
        @Override public void close() throws IOException {
            attempts++;
            if(attempts<=failures) {
                if(closeBeforeThrow)actualClosed=true;
                throw new IOException("injected socket close failure");
            }
            actualClosed=true;
        }
        @Override public boolean isClosed() { return actualClosed; }
    }
    static Socket active;
    static String stage;
    static void capturedSocketClose(Socket socket) throws Exception {
__SOCKET__
    }
    static void capturedCloseSockets() {
        Socket socket=active;if(socket!=null)try { socket.close(); } catch(IOException ignored) { }
    }
    static HiaListenerState state() {
        String d="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
        HiaListenerState s=new HiaListenerState("aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",d,d,d,d,
                    100,600000000100L,200,4,123,24,23);
        s.beginLoop(201);return s;
    }
    static void sockets() throws Exception {
        for(int kind=0;kind<4;kind++) {
            CloseFault socket=new CloseFault(kind==0?0:kind==1?1:100,kind==3);
            active=socket;stage="handle_connection";Exception original=null;
            try { capturedSocketClose(socket); } catch(Exception failure) { original=failure; }
            yes(active!=null||socket.actualClosed,"unclosed accepted socket reference was erased");
            if(original!=null)yes(stage.equals("close_connection"),"real close failure stage retained");
            capturedCloseSockets();
            boolean declared=active==null||active.isClosed();
            yes(declared==socket.actualClosed,"terminal closed flag must reflect the actual socket");
            boolean admitted=true;
            try { state().finish("listener_exception","close_connection","java.io.IOException",202,
                                 true,declared,true); }
            catch(IllegalArgumentException refusal) { admitted=false; }
            yes(admitted==socket.actualClosed,"unclosed socket cannot receive a terminal record");
            if(kind==1)yes(socket.attempts==2,"failed first close kept its reference for final cleanup");
            if(kind==2)yes(socket.attempts==2&&!admitted,"persistent failure stays unsettled");
            active=null;
        }
    }
    public static void main(String[] args) throws Exception {
        if(args.length!=1)throw new IllegalArgumentException("one control name");
        if(args[0].equals("fd"))ownedDescriptors();
        else if(args[0].equals("fd-failure"))failedOwnerClose();
        else if(args[0].equals("socket"))sockets();
        else throw new IllegalArgumentException("unknown control");
        System.out.println("PURE_RESOURCE_CONTROL_PASS "+args[0]+" "+assertions);
    }
}
'''

def captured_fragments(java):
    start=java.index("    private void listenerRecord(")
    end=java.index("    private int bootCount(",start)
    body=java[start:end]
    beginning=body.index("        try {\n",body.index("boolean linked=false;"))+len("        try {\n")
    ending=body.index("            // link is atomic",beginning)
    writer=body[beginning:ending]
    if not writer.strip().startswith("try(FileOutputStream out=new FileOutputStream(descriptor))"):
        raise AssertionError("captured writer scope differs")
    start=java.index("                        try { socket.close(); }",java.index("@Override public void run()"))
    end=java.index("\n                    }\n",start)
    socket=java[start:end]
    if socket.count("active=")!=1:
        raise AssertionError("one captured active reference update")
    return writer,socket

class CapturedJavaResourceControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.javac=shutil.which("javac");cls.java=shutil.which("java")
        if cls.javac is None or cls.java is None:
            raise AssertionError("registered source controls require the existing JDK")
        original,_=subject.original_build(FIXTURE.read_bytes())
        produced=subject.java_source(original["MainActivity.java"],RECOVERY.read_bytes()).decode()
        writer,socket=captured_fragments(produced)
        cls.folder=tempfile.TemporaryDirectory(prefix="hia-listener-resources-")
        folder=Path(cls.folder.name)
        (folder/"HiaListenerState.java").write_bytes(HELPER.read_bytes())
        (folder/"ListenerResourceControl.java").write_text(
            JAVA.replace("__WRITER__",writer).replace("__SOCKET__",socket))
        compiled=subprocess.run([cls.javac,"-J-Xmx128m","-source","8","-target","8","-d",str(folder),
                    str(folder/"HiaListenerState.java"),str(folder/"ListenerResourceControl.java")],
                    stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=20,check=False)
        if compiled.returncode:
            cls.folder.cleanup();raise AssertionError(compiled.stderr.decode())
    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()
    def invoke(self,name):
        result=subprocess.run([self.java,"-Xmx128m","-cp",self.folder.name,
                    "org.hepta.directarm64.v9.ListenerResourceControl",name],
                    stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=10,check=False)
        self.assertEqual(result.returncode,0,result.stderr.decode())
        self.assertEqual(result.stderr,b"")
        self.assertRegex(result.stdout.decode(),r"^PURE_RESOURCE_CONTROL_PASS "+name+r" [1-9][0-9]*\n$")
    def test_supplied_fd_closed_after_normal_write_or_stream_fault(self):
        self.invoke("fd")
    def test_unconfirmed_owned_close_blocks_publication(self):
        self.invoke("fd-failure")
    def test_failed_socket_close_keeps_actual_reference(self):
        self.invoke("socket")

if __name__=="__main__":unittest.main()
