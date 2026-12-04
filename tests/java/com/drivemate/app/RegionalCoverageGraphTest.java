package com.drivemate.app;
import java.io.*;
import java.util.*;
import org.json.*;
/** Candidate recovery must still calculate a real integrity-checked local route with avoidance. */
public final class RegionalCoverageGraphTest {
    static int checks;
    static void check(boolean value){checks++;if(!value)throw new AssertionError("check "+checks);}
    public static void main(String[] args)throws Exception{
        List<RegionCandidates.Loader<DmTileEngine>> loaders=Arrays.asList(
            ()->new DmTileEngine("{}".getBytes(java.nio.charset.StandardCharsets.UTF_8),"0".repeat(64),name->{throw new AssertionError("unverified source read");}),
            ()->RouteAvoidanceGraphTest.engine("motorway","","asphalt",true));
        List<DmTileEngine> regions=RegionCandidates.collect(loaders,e->e instanceof IOException||e instanceof JSONException);
        check(regions.size()==1);
        GeoMath.Point start=new GeoMath.Point(53.01,-1.99),end=new GeoMath.Point(53.03,-1.99);
        DmTileEngine.Route route=regions.get(0).route(start,end,null,Double.NaN,null,new RoutePreferences(true,false,false));
        check(route.ways.equals(Arrays.asList(20L,20L)));
        check(route.elapsedSeconds.equals(Arrays.asList(0.0,100.0,200.0)));
        try{regions.get(0).route(end,start);throw new AssertionError("invented boundary connection");}
        catch(DmTileEngine.CoverageException expected){checks++;}
        // A valid checksum cannot make malformed graph metadata usable.
        byte[] invalid="{}".getBytes(java.nio.charset.StandardCharsets.UTF_8);
        List<RegionCandidates.Loader<DmTileEngine>> malformed=Arrays.asList(
            ()->new DmTileEngine(invalid,DmTileEngine.sha(invalid),name->{throw new AssertionError("invalid metadata source read");}),loaders.get(1));
        check(RegionCandidates.collect(malformed,e->e instanceof IOException||e instanceof JSONException).size()==1);
        Thread.currentThread().interrupt();
        try{regions.get(0).route(start,end);throw new AssertionError("cancelled graph continued");}
        catch(InterruptedIOException expected){checks++;}finally{Thread.interrupted();}
        System.out.println("PASS "+checks+" production graph coverage assertions");
    }
}
