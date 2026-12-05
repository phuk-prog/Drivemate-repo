package com.drivemate.app;
import android.content.Context;
import android.location.*;
import android.os.*;
import java.util.*;

/** Actual production provider registration and guidance, with host platform adapters and synthetic fixes. */
public final class GpsSystemIntegrationTest {
    static int checks;
    static void check(boolean value){checks++;if(!value)throw new AssertionError("check "+checks);}
    static Location fix(long wall,long monotonic){Location l=new Location("gps");l.setTime(wall);l.setElapsedRealtimeNanos(monotonic*1_000_000L);return l;}
    public static void main(String[] args)throws Exception{
        SystemClock.now+=123;
        Location subMillisecond=fix(System.currentTimeMillis(),SystemClock.elapsedRealtime());subMillisecond.setElapsedRealtimeNanos(SystemClock.now);
        check(LocationTime.fresh(subMillisecond,0));
        check(LocationTime.ageMillis(subMillisecond,SystemClock.elapsedRealtime(),System.currentTimeMillis())==0);
        LocationHub hub=LocationHub.get(new Context());hub.subscribe(true,1000,0,1000);
        check(LocationManager.fusedRequests==1);check(LocationManager.gpsRequests==1);check(LocationManager.networkRequests==0);
        SystemClock.now+=5_000_000_000L;Handler.tick();check(LocationManager.networkRequests==0);
        SystemClock.now+=5_000_000_000L;Handler.tick();check(LocationManager.networkRequests==1);
        int gps=LocationManager.gpsRequests;
        SystemClock.now+=30_000_000_000L;Handler.tick();check(LocationManager.networkRequests==1);check(LocationManager.gpsRequests==gps);
        hub.unsubscribe();check(Handler.delayed.isEmpty());
        LocationManager.fusedFails=true;int network=LocationManager.networkRequests;
        hub.subscribe(true,1000,0,1000);check(LocationManager.gpsRequests==gps+1);check(LocationManager.networkRequests==network+1);hub.unsubscribe();
        long wall=System.currentTimeMillis();long mono=SystemClock.elapsedRealtime();
        List<GeoMath.Point> points=Arrays.asList(new GeoMath.Point(53.4,-2.16),new GeoMath.Point(53.401,-2.16),new GeoMath.Point(53.402,-2.16));
        TomTomApi.Route route=new TomTomApi.Route(points,Collections.emptyList(),GeoMath.length(points),60,0,Collections.emptyList(),Collections.emptyList(),Collections.emptyList(),"DriveMate");
        NavigationPositionEngine position=new NavigationPositionEngine();
        Location first=fix(wall,mono);check(position.accept(NavigationPositionEngine.sample(first),false,null).accepted);
        SystemClock.now+=1_000_000_000L;
        Location rollback=fix(wall-600000,mono+1000);check(position.accept(NavigationPositionEngine.sample(rollback),false,null).accepted);
        check(position.smooth(rollback,null)!=null);
        position.installRoute(route,new TomTomApi.Destination("Synthetic","",points.get(2)));
        NavigationMatch.State before=position.match(route,first,5);
        check(before.confident);
        NavigationMatch.State after=position.match(route,rollback,5);
        check(after.reason!=NavigationMatch.Reason.DUPLICATE);
        SystemClock.now+=20_000_000_000L;check(!LocationTime.fresh(first,10000));
        NavigationMatch.State parallel=new NavigationMatch(Arrays.asList(new GeoMath.Point(53,0),new GeoMath.Point(53.0005,0),new GeoMath.Point(53.0005,.00005),new GeoMath.Point(53,.00005))).match(new GeoMath.Point(53.00025,.000025),5,0,Double.NaN,1000);
        check(!parallel.confident&&parallel.reason==NavigationMatch.Reason.AMBIGUOUS);
        List<GeoMath.Point> tunnelPath=new ArrayList<>();for(int i=0;i<=50;i++)tunnelPath.add(new GeoMath.Point(53+i*.0009,-2));
        RouteDeadReckoner bridge=new RouteDeadReckoner();bridge.setRoute(tunnelPath);bridge.setTunnelSpans(Collections.singletonList(new double[]{150,900}));
        bridge.onFix(GeoMath.pointAtDistance(tunnelPath,200),5,1000,20,0);
        RouteDeadReckoner.Estimate estimate=bridge.estimate(34000);check(estimate!=null&&estimate.estimated&&estimate.inTunnel);
        check(bridge.estimate(1000+LocationThresholds.TUNNEL_BRIDGE_MAX_MS+1)==null);
        System.out.println("PASS "+checks+" GPS production integration assertions with host platform adapters");
    }
}
