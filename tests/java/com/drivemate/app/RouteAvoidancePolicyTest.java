package com.drivemate.app;
public final class RouteAvoidancePolicyTest {
    private static int checks;
    private static void check(boolean value){checks++;if(!value)throw new AssertionError("check "+checks);}
    public static void main(String[] args)throws Exception{
        RoutePreferences m=new RoutePreferences(true,false,false),f=new RoutePreferences(false,true,false),u=new RoutePreferences(false,false,true);
        check(RoutePreferences.NONE.allows(null,null,null,null));
        check(!m.allows("motorway","","asphalt",""));check(!m.allows(" MOTORWAY_LINK ","","",""));
        check(m.allows("trunk","","gravel",""));check(m.allows("residential","","",""));
        check(!f.allows("","FERRY","",""));check(f.allows("motorway","","",""));
        for(String surface:new String[]{"gravel","unpaved","fine_gravel","compacted","dirt","earth","ground","grass","sand","mud","pebblestone","asphalt;gravel"})check(!u.allows("track","",surface,""));
        for(String surface:new String[]{"asphalt","concrete","paving_stones",""})check(u.allows("residential","",surface,""));
        check(!u.allows("track","","","grade2"));check(!u.allows("track","","","grade5"));
        check(u.allows("track","","","grade1"));
        try{m.allows("","","","");throw new AssertionError("missing tags accepted");}catch(RoutePreferences.UnavailableException expected){checks++;}
        check(m.availability()==RoutePreferences.Availability.UNAVAILABLE_NEEDS_MAP_UPDATE);
        check(m.availability(true)==RoutePreferences.Availability.APPLIED);
        check(RoutePreferences.NONE.availability()==RoutePreferences.Availability.NOT_REQUESTED);
        int[] fallbacks={0};
        check(m.choose(()->"restricted",()->{fallbacks[0]++;return "unrestricted";}).equals("restricted"));
        try{m.choose(()->{throw new java.io.IOException("no allowed route");},()->{fallbacks[0]++;return "unrestricted";});throw new AssertionError("restricted failure swallowed");}
        catch(java.io.IOException expected){checks++;}
        check(fallbacks[0]==0);
        check(RoutePreferences.NONE.choose(()->null,()->{fallbacks[0]++;return "fallback";}).equals("fallback"));
        check(fallbacks[0]==1);
        int[] seen=new int[SettingsGroups.TOTAL];for(SettingsGroups.Group group:SettingsGroups.GROUPS)for(int index:group.items)seen[index]++;
        check(seen.length==40);for(int count:seen)check(count==1);
        check(SettingsGroups.GROUPS[3].items[0]==39);
        System.out.println("PASS "+checks+" route-avoidance and settings assertions");
    }
}
