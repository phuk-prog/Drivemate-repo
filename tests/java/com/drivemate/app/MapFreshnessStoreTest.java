package com.drivemate.app;
import java.io.*;
import java.nio.file.*;
import java.util.Arrays;

/** Executes production file storage and status policy on the host; no Android/emulator required. */
public final class MapFreshnessStoreTest {
    private static int checks;
    private static void check(boolean value){checks++;if(!value)throw new AssertionError("check "+checks);}
    interface Action{void run()throws Exception;}
    private static void rejected(Action action)throws Exception{try{action.run();throw new AssertionError("expected failure");}catch(IOException expected){checks++;}}
    public static void main(String[] args)throws Exception{
        check("Unknown".equals(MapFreshness.date((String)null)));
        check("Unknown".equals(MapFreshness.date("tiles-20261203T0100Z")));
        check("Unknown".equals(MapFreshness.date("2026-99-03T01:00:00Z")));
        check("2026-12-03T01:00:00Z".equals(MapFreshness.date("2026-12-03T01:00:00Z")));
        check("Never".equals(MapFreshness.date(0)));
        check(MapFreshness.due(0,100,10));check(MapFreshness.due(100,99,10));
        check(!MapFreshness.due(100,109,10));check(MapFreshness.due(100,110,10));
        check(MapFreshness.displayStatus("old",null,false).contains("unknown"));
        check(MapFreshness.displayStatus("same","same",true).contains("matches"));
        check(MapFreshness.displayStatus("old","new",false).contains("remains active"));
        check(MapFreshness.displayStatus("old","new",true).contains("restart"));
        Path dir=Files.createTempDirectory("map-freshness-");
        byte[] old={1,2,3},oldSig={4,5},next={6,7},nextSig={8,9};
        try{
            VerifiedCatalogStore.write(dir.toFile(),old,oldSig);
            VerifiedCatalogStore.Pair pair=VerifiedCatalogStore.read(dir.toFile());
            check(Arrays.equals(pair.catalog,old));check(Arrays.equals(pair.signature,oldSig));
            rejected(()->VerifiedCatalogStore.write(dir.toFile(),next,nextSig,(from,to)->{throw new AtomicMoveNotSupportedException(from.toString(),to.toString(),"injected interruption");}));
            pair=VerifiedCatalogStore.read(dir.toFile());
            check(Arrays.equals(pair.catalog,old));check(Arrays.equals(pair.signature,oldSig));
            try(java.util.stream.Stream<Path> files=Files.list(dir)){check(files.count()==1);}
            VerifiedCatalogStore.write(dir.toFile(),next,nextSig);
            pair=VerifiedCatalogStore.read(dir.toFile());check(Arrays.equals(pair.catalog,next));check(Arrays.equals(pair.signature,nextSig));
            rejected(()->VerifiedCatalogStore.write(dir.toFile(),new byte[0],nextSig));
            Path file=dir.resolve("verified-catalog.bin");byte[] good=Files.readAllBytes(file);
            for(int len:new int[]{0,4,11,good.length-1}){
                Files.write(file,Arrays.copyOf(good,len));rejected(()->VerifiedCatalogStore.read(dir.toFile()));
            }
            byte[] trailing=Arrays.copyOf(good,good.length+1);Files.write(file,trailing);rejected(()->VerifiedCatalogStore.read(dir.toFile()));
            try(DataOutputStream out=new DataOutputStream(Files.newOutputStream(file))){out.writeInt(0x444d4331);out.writeInt(Integer.MAX_VALUE);out.writeInt(2);}
            rejected(()->VerifiedCatalogStore.read(dir.toFile()));
        }finally{try(java.util.stream.Stream<Path> files=Files.list(dir)){for(Path file:(Iterable<Path>)files::iterator)Files.deleteIfExists(file);}Files.deleteIfExists(dir);}
        System.out.println("PASS "+checks+" map freshness/storage assertions");
    }
}
