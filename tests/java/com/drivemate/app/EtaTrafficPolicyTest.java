package com.drivemate.app;
public final class EtaTrafficPolicyTest {
    private static int checks;
    private static void check(boolean ok,String message){checks++;if(!ok)throw new AssertionError(message);}
    private static void invalid(double[] m,double[] s){try{new RouteTiming(m,s);throw new AssertionError("bad profile accepted");}catch(IllegalArgumentException expected){checks++;}}
    public static void main(String[] args){
        double[] distance={0,10000,11000},time={0,300,600};
        RouteTiming t=new RouteTiming(distance,time);
        check(t.remainingSeconds(0)==600,"initial duration");
        check(t.remainingSeconds(5000)==450,"fast section interpolation");
        check(t.remainingSeconds(10000)==300,"slow section retained instead of distance scaling");
        check(t.remainingSeconds(10500)==150,"slow section interpolation");
        check(t.remainingSeconds(10999)==1,"round up approaching destination");
        check(t.remainingSeconds(11000)==0,"arrival");check(t.remainingSeconds(20000)==0,"clamped completion");
        check(t.remainingSeconds(-10)==600,"clamped start");
        distance[1]=1;time[1]=599;check(t.remainingSeconds(10000)==300,"profile is immutable");
        check(RouteTiming.proportional(1000,120).remainingSeconds(500)==60,"summary-only fallback");
        check(RouteTiming.proportional(0,120).remainingSeconds(0)==0,"degenerate empty route");
        check(new RouteTiming(new double[]{0,0,100},new double[]{0,20,120}).remainingSeconds(50)==50,"zero-distance timing entry");
        invalid(new double[]{0,2,1},new double[]{0,1,2});invalid(new double[]{0,1,2},new double[]{0,2,1});
        invalid(new double[]{1,2},new double[]{0,1});invalid(new double[]{0,1},new double[]{0,Double.NaN});
        invalid(new double[]{0},new double[]{0,1});invalid(null,null);
        try{t.remainingSeconds(Double.NaN);throw new AssertionError("bad progress accepted");}catch(IllegalArgumentException expected){checks++;}
        long fetched=1000000,now=fetched+60000;
        check(TrafficTimingPolicy.fresh(true,fetched,now),"recent traffic");
        check(!TrafficTimingPolicy.fresh(false,fetched,now),"local estimate is not live");
        check(TrafficTimingPolicy.fresh(true,fetched,fetched+480000),"freshness boundary");
        check(!TrafficTimingPolicy.fresh(true,fetched,fetched+480001),"stale traffic");
        check(!TrafficTimingPolicy.fresh(true,fetched,fetched-1),"future timestamp");
        check(!TrafficTimingPolicy.fresh(true,0,now),"unknown timestamp");
        check(TrafficTimingPolicy.label(false,fetched,now).equals("Estimate · no live traffic"),"local label");
        check(TrafficTimingPolicy.label(true,fetched,fetched).contains("just now"),"recent label");
        check(TrafficTimingPolicy.label(true,fetched,now).contains("1 min ago"),"age label");
        check(TrafficTimingPolicy.label(true,fetched,fetched+480001).contains("outdated"),"stale label");
        check(RouteMessages.traffic(true,fetched,fetched+480001).contains("outdated"),"preview freshness");
        check(RouteMessages.traffic(false,fetched,now).contains("no live traffic"),"preview source");
        System.out.println("PASS "+checks+" ETA and traffic policy assertions");
    }
}
