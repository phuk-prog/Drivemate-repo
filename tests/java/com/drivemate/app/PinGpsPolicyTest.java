package com.drivemate.app;
import java.util.*;

/** Pure geometry and provider-delivery checks; no Android, emulator or real location data. */
public final class PinGpsPolicyTest {
    static int checks;
    static void check(boolean value){checks++;if(!value)throw new AssertionError("check "+checks);}
    static LocationDeliveryPolicy.Stamp stamp(long wall,long elapsed){return new LocationDeliveryPolicy.Stamp(wall,elapsed*1_000_000L);}
    public static void main(String[] args){
        check(!PinDropPolicy.valid(null));check(!PinDropPolicy.valid(new GeoMath.Point(Double.NaN,0)));
        check(!PinDropPolicy.valid(new GeoMath.Point(86,0)));check(!PinDropPolicy.valid(new GeoMath.Point(53,181)));
        check(PinDropPolicy.coordinates(new GeoMath.Point(53.4,-2.16)).equals("53.400000, -2.160000"));
        for(double bearing:new double[]{0,45,180,270})for(double tilt:new double[]{0,30,55}){
            NativeMapProjection.Camera camera=new NativeMapProjection.Camera(53.4,-2.16,16,bearing,tilt,1080,1920);
            for(GeoMath.Point original:Arrays.asList(new GeoMath.Point(53.4,-2.16),new GeoMath.Point(53.4001,-2.1599))){
                float[] pixel=new float[2];camera.screen(NativeMapProjection.x(original.lon),NativeMapProjection.y(original.lat),pixel);
                GeoMath.Point selected=PinDropPolicy.ground(camera,pixel[0],pixel[1],1080,1920);
                check(selected!=null&&GeoMath.distance(original,selected)<.1);
            }
            check(PinDropPolicy.ground(camera,Float.NaN,50,1080,1920)==null);
            check(PinDropPolicy.ground(camera,-1,50,1080,1920)==null);
            check(PinDropPolicy.ground(camera,50,1921,1080,1920)==null);
        }
        check(PinDropPolicy.ground(null,0,0,0,0)==null);
        NativeMapProjection.Camera invalid=new NativeMapProjection.Camera(Double.NaN,0,16,0,0,1080,1920);
        check(PinDropPolicy.ground(invalid,540,960,1080,1920)==null);
        // Provider timestamps are monotonic when present, including after a wall-clock rollback.
        check(LocationDeliveryPolicy.newer(stamp(20000,1000),stamp(10000,2000)));
        check(!LocationDeliveryPolicy.newer(stamp(10000,2000),stamp(20000,1000)));
        check(!LocationDeliveryPolicy.newer(stamp(10000,2000),stamp(10001,2000)));
        check(LocationDeliveryPolicy.newer(null,stamp(10000,2000)));
        check(!LocationDeliveryPolicy.newer(null,null));
        check(LocationDeliveryPolicy.newer(stamp(10000,0),stamp(10001,0)));
        check(!LocationDeliveryPolicy.newer(stamp(200000,0),stamp(1000,0)));
        check(LocationDeliveryPolicy.fresh(stamp(1000,1000),2000,2_000_000_000L,1000));
        check(!LocationDeliveryPolicy.fresh(stamp(1000,1000),2000,2_001_000_000L,1000));
        check(LocationDeliveryPolicy.fresh(stamp(3000,1000),2000,2_000_000_000L,1000)); // Valid monotonic time wins after wall-clock rollback.
        check(!LocationDeliveryPolicy.fresh(stamp(1000,3000),2000,2_000_000_000L,1000));
        check(!LocationDeliveryPolicy.fresh(stamp(0,1000),2000,2_000_000_000L,1000));
        check(!LocationDeliveryPolicy.fresh(null,2000,2_000_000_000L,1000));
        check(LocationDeliveryPolicy.fresh(stamp(1000,0),2000,2_000_000_000L,1000));
        check(!LocationDeliveryPolicy.fresh(stamp(1000,0),2001,2_000_000_000L,1000));
        check(!LocationDeliveryPolicy.fresh(new LocationDeliveryPolicy.Stamp(1000,-1),2000,2_000_000_000L,1000));
        check(!LocationDeliveryPolicy.coordinates(Double.NaN,0));check(!LocationDeliveryPolicy.coordinates(0,181));check(LocationDeliveryPolicy.coordinates(53.4,-2.16));
        // An old/future delivery cannot become the ordering watermark and block the next valid fix.
        LocationDeliveryPolicy.Stamp last=stamp(1000,1000),bad=stamp(999999,999999),good=stamp(2000,2000);
        if(LocationDeliveryPolicy.fresh(bad,2000,2_000_000_000L,20000)&&LocationDeliveryPolicy.newer(last,bad))last=bad;
        check(LocationDeliveryPolicy.newer(last,good));
        System.out.println("PASS "+checks+" pin geometry/GPS delivery assertions");
    }
}
