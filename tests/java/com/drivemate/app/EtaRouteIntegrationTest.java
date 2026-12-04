package com.drivemate.app;
import java.util.*;
public final class EtaRouteIntegrationTest {
    static int checks;
    static void check(boolean value,String message){checks++;if(!value)throw new AssertionError(message);}
    public static void main(String[] args){
        List<GeoMath.Point> points=Arrays.asList(new GeoMath.Point(53,-2),new GeoMath.Point(53.01,-2),new GeoMath.Point(53.02,-2));
        double length=GeoMath.length(points);
        RouteTiming timing=new RouteTiming(new double[]{0,length/2,length},new double[]{0,30,300});
        TomTomApi.Route local=new TomTomApi.Route(points,Collections.emptyList(),length,300,0,Collections.emptyList(),Collections.emptyList(),Collections.emptyList(),"DriveMate",timing);
        check(local.remainingSeconds(length/2)==270,"local route must use segment timing");
        check(!local.trafficFresh(System.currentTimeMillis()),"local ETA cannot claim traffic");
        TomTomApi.Route online=new TomTomApi.Route(points,Collections.emptyList(),length,450,150,Collections.emptyList(),Collections.emptyList(),Collections.emptyList(),"TomTom");
        online.trafficFetchedAtMs=1000000;
        check(online.remainingSeconds(length/2)==225,"provider without segment profile retains summary");
        TomTomApi.Route merged=OnlineRouteOnLocalRoads.choose(online,local);
        check(merged!=online,"same-road overlay exercised");
        check(merged.timeSeconds==450,"provider travel time retained");
        check(merged.trafficFetchedAtMs==online.trafficFetchedAtMs,"merge must not refresh traffic timestamp");
        check(merged.trafficFresh(1060000),"recent merged traffic");
        check(!merged.trafficFresh(1480001),"merged stale traffic remains stale");
        check(merged.timingLabel(1480001).contains("outdated"),"merged label");
        check(merged.remainingSeconds(length/2)==225,"merged ETA uses online summary rather than offline speeds");
        try{new TomTomApi.Route(points,Collections.emptyList(),length+1,300,0,Collections.emptyList(),Collections.emptyList(),Collections.emptyList(),"DriveMate",timing);throw new AssertionError("mismatched profile accepted");}
        catch(IllegalArgumentException expected){checks++;}
        try{new TomTomApi.Route(points,Collections.emptyList(),length,1,0,Collections.emptyList(),Collections.emptyList(),Collections.emptyList(),"DriveMate",timing);throw new AssertionError("mismatched duration accepted");}
        catch(IllegalArgumentException expected){checks++;}
        System.out.println("PASS "+checks+" route ETA integration assertions");
    }
}
