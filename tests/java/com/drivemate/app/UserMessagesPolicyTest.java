package com.drivemate.app;
public final class UserMessagesPolicyTest {
    static int checks;
    static void check(boolean ok,String message){checks++;if(!ok)throw new AssertionError(message);}
    public static void main(String[] args){
        check(RouteMessages.friendly("Route avoidance needs a regional map with road tags",true,false).equals(RouteMessages.AVOIDANCE_UNAVAILABLE),"missing-tag explanation must outrank generic coverage");
        check(RouteMessages.friendly("No route satisfies the selected road avoidance within installed regional coverage.",true,true).equals(RouteMessages.AVOIDANCE_NO_ROUTE),"avoidance failure must not promise online recovery");
        check(RouteMessages.friendly("Route crosses unverified regional boundary",true,true).equals(RouteMessages.OUTSIDE_COVERAGE),"internet does not establish routing coverage");
        check(RouteMessages.friendly("No connected route inside pilot limits",false,false).equals(RouteMessages.OUTSIDE_COVERAGE),"offline coverage guidance");
        check(RouteMessages.friendly("Route endpoints too far from verified road nodes",false,true).equals(RouteMessages.NO_ROAD_NEAR),"endpoint guidance");
        check(RouteMessages.friendly("Same snapped junction",false,true).equals(RouteMessages.ALREADY_THERE),"same-place guidance");
        check(RouteMessages.friendly("Unable to resolve host",false,false).contains("internet"),"network guidance");
        check(RouteMessages.friendly("Unexpected failure at /private/user/path?key=SECRET",false,true).equals(RouteMessages.GENERIC),"raw internals must not leak into generic error");
        check(RouteMessages.friendly(null,false,false).equals(RouteMessages.GENERIC),"missing error data");
        System.out.println("PASS "+checks+" user-facing failure-path assertions");
    }
}
