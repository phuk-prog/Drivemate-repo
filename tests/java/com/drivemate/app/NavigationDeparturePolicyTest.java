package com.drivemate.app;
/** Network-free checks; the real graph and GPS pipeline are also exercised by emulator replay. */
public final class NavigationDeparturePolicyTest {
    private static void check(boolean ok){if(!ok)throw new AssertionError();}
    public static void main(String[] args){
        check(StartSnap.allowsDeparture(350,10));
        check(!StartSnap.allowsDeparture(90,270));
        check(StartSnap.allowsDeparture(Double.NaN,270));
        check(!StartSnap.allowsDeparture(90,Double.NaN));
        check(StartSnap.positionPenaltyMetres(90,270,60)==600);
        check(StartSnap.positionPenaltyMetres(90,270,10)==0);
        check(!ReroutePolicy.confirmed(1000,4000,10,false,2));
        check(ReroutePolicy.confirmed(1000,4000,10,false,3));
        check(!ReroutePolicy.confirmed(1000,2999,10,true,2));
        check(ReroutePolicy.confirmed(1000,3000,10,true,2));
        check(!ReroutePolicy.offRoute(Double.POSITIVE_INFINITY,8));
        check(!ReroutePolicy.offRoute(60,-1));
        check(!ReroutePolicy.offRoute(60,80));
        check(Double.isNaN(ReroutePolicy.planningBearing(false,0,false,0,0,180)));
        check(ReroutePolicy.planningBearing(true,90,true,Float.NaN,10,180)==180);
        check(!ReroutePolicy.mayRequest(101000,100000,100000,0));
    }
}
