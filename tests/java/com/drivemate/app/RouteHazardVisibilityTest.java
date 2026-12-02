package com.drivemate.app;

import java.util.Arrays;
import java.util.Collections;
import java.util.List;

/** Network-free regression checks. Uses synthetic geometry, never a recorded journey. */
public final class RouteHazardVisibilityTest {
    private static GeoMath.Point p(double north,double east){return new GeoMath.Point(51+north/111195,east/69977);}
    private static void check(boolean condition,String message){if(!condition)throw new AssertionError(message);}
    public static void main(String[] args){
        List<GeoMath.Point> route=Arrays.asList(p(0,0),p(1000,0));
        check(RouteHazardVisibility.track(false,route,0).isEmpty(),"browse/preview must hide hazards");
        check(RouteHazardVisibility.track(true,null,0).isEmpty(),"missing route");
        check(RouteHazardVisibility.track(true,Collections.emptyList(),0).isEmpty(),"empty route");
        check(RouteHazardVisibility.track(true,Arrays.asList(p(0,0),p(0,0)),0).isEmpty(),"zero length");
        for(double progress:new double[]{Double.NaN,Double.POSITIVE_INFINITY,-1,1001})
            check(RouteHazardVisibility.track(true,route,progress).isEmpty(),"invalid/finished progress");
        check(RouteHazardVisibility.track(true,route,GeoMath.length(route)).isEmpty(),"arrival");
        List<GeoMath.Point> track=RouteHazardVisibility.track(true,route,100);
        check(RouteHazardVisibility.contains(track,p(200,0)),"on route ahead");
        check(!RouteHazardVisibility.contains(track,p(95,0)),"already passed");
        check(!RouteHazardVisibility.contains(track,p(405,0)),"beyond lookahead");
        check(!RouteHazardVisibility.contains(track,p(200,30)),"nearby parallel road outside corridor");
        check(!RouteHazardVisibility.contains(track,new GeoMath.Point(Double.NaN,0)),"invalid hazard");
        check(!RouteHazardVisibility.contains(track,new GeoMath.Point(91,0)),"out of range hazard");
        check(RouteHazardVisibility.track(true,Arrays.asList(p(0,0),new GeoMath.Point(0,Double.NaN)),0).isEmpty(),"invalid route");
        check(!RouteHazardVisibility.contains(RouteHazardVisibility.track(false,route,100),p(200,0)),"stop hides cached hazards");
        check(RouteHazardVisibility.contains(RouteHazardVisibility.track(true,route,100),p(200,0)),"restart restores hazards");
        List<GeoMath.Point> replacement=Arrays.asList(p(0,100),p(1000,100));
        check(!RouteHazardVisibility.contains(RouteHazardVisibility.track(true,replacement,100),p(200,0)),"reroute removes old hazards");
        List<GeoMath.Point> bend=Arrays.asList(p(0,0),p(100,0),p(100,100),p(0,100));
        check(RouteHazardVisibility.contains(RouteHazardVisibility.track(true,bend,0),p(100,50)),"retain bend vertices");
        check(!RouteHazardVisibility.contains(RouteHazardVisibility.track(true,bend,0),p(50,50)),"do not cut corners");
        System.out.println("PASS: navigation state, route corridor, progress, reroute, bends and invalid geometry");
    }
}
