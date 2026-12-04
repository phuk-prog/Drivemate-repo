package com.drivemate.app;
import java.io.*;
import java.util.*;
import java.util.zip.GZIPOutputStream;
import org.json.*;
/** Small deterministic graph; executes the production search, not a replacement router. */
public final class RouteAvoidanceGraphTest {
    private static int checks;
    private static void check(boolean value,String message){checks++;if(!value)throw new AssertionError(message);}
    private static final String CELL="1060_-40";
    private static final GeoMath.Point START=new GeoMath.Point(53.01,-1.99),END=new GeoMath.Point(53.03,-1.99);
    private static DmTileEngine engine(String highway,String route,String surface,boolean tags)throws Exception{
        return engine(highway,route,surface,tags,"residential");
    }
    private static DmTileEngine engine(String highway,String route,String surface,boolean tags,String alternativeHighway)throws Exception{
        JSONArray nodes=new JSONArray(),features=new JSONArray();
        int[] lat={53010000,53020000,53020000,53030000},lon={-1990000,-1990000,-1980000,-1990000};
        for(int i=0;i<4;i++){
            JSONArray edges=new JSONArray();
            if(i==0){edges.put(edge(1,2,10,10000));edges.put(edge(2,3,20,100000));}
            if(i==1)edges.put(edge(3,4,10,10000));
            if(i==2)edges.put(edge(4,4,20,100000));
            nodes.put(new JSONArray().put(i+1).put(lat[i]).put(lon[i]).put(edges).put(new JSONArray()));
        }
        if(tags){
            features.put(new JSONArray().put(10).put(new JSONObject().put("highway",highway).put("route",route).put("surface",surface)).put(new JSONArray()));
            features.put(new JSONArray().put(20).put(new JSONObject().put("highway",alternativeHighway).put("surface","asphalt")).put(new JSONArray()));
        }
        JSONObject tile=new JSONObject().put("nodes",nodes).put("features",features).put("places",new JSONArray());
        ByteArrayOutputStream bytes=new ByteArrayOutputStream();try(GZIPOutputStream zip=new GZIPOutputStream(bytes)){zip.write(tile.toString().getBytes(java.nio.charset.StandardCharsets.UTF_8));}
        byte[] blob=bytes.toByteArray();JSONObject meta=new JSONObject().put("name",CELL+".dmt.gz").put("bytes",blob.length).put("sha256",DmTileEngine.sha(blob));
        byte[] manifest=new JSONObject().put("format","drivemate-tiles-v1").put("cell_microdegrees",50000).put("license","ODbL-1.0")
                .put("global_rules",new JSONObject()).put("tiles",new JSONObject().put(CELL,meta)).toString().getBytes(java.nio.charset.StandardCharsets.UTF_8);
        return new DmTileEngine(manifest,DmTileEngine.sha(manifest),name->new ByteArrayInputStream(blob));
    }
    private static JSONArray edge(int id,int dst,int way,int ms){return new JSONArray().put(id).put(dst).put(CELL).put(way).put(1000000).put(ms);}
    public static void main(String[] args)throws Exception{
        String[][] kinds={{"motorway","","asphalt"},{"motorway_link","","asphalt"},{"","ferry",""},{"track","","gravel"}};
        for(int i=0;i<kinds.length;i++){
            String[] kind=kinds[i];DmTileEngine e=engine(kind[0],kind[1],kind[2],true);
            check(e.route(START,END).ways.equals(Arrays.asList(10L,10L)),"unrestricted shortest route");
            RoutePreferences options=new RoutePreferences(i<2,i==2,i==3);
            DmTileEngine.Route avoided=e.route(START,END,null,Double.NaN,null,options);
            check(avoided.ways.equals(Arrays.asList(20L,20L)),"forbidden way in route "+i);
            check(avoided.elapsedSeconds.equals(Arrays.asList(0.0,100.0,200.0)),"actual cumulative edge timing");
            check(avoided.elapsedSeconds.get(avoided.elapsedSeconds.size()-1)==avoided.seconds,"profile and summary duration");
            check(e.route(START,END,null,Double.NaN,null,options).ways.equals(avoided.ways),"reroute lost avoidance");
            check(e.route(START,END).ways.equals(Arrays.asList(10L,10L)),"options leaked into unrestricted search");
            try{e.route(END,START,null,Double.NaN,null,options);throw new AssertionError("invented reverse edge");}catch(DmTileEngine.CoverageException expected){checks++;}
        }
        DmTileEngine old=engine("motorway","","",false);
        check(old.route(START,END).ways.contains(10L),"legacy default behaviour");
        try{old.route(START,END,null,Double.NaN,null,new RoutePreferences(true,false,false));throw new AssertionError("missing metadata ignored");}
        catch(RoutePreferences.UnavailableException expected){checks++;}
        DmTileEngine mixed=engine("motorway","","asphalt",true);
        Set<Long> penalised=new HashSet<>(Arrays.asList(20L));
        check(mixed.route(START,END,null,Double.NaN,penalised,new RoutePreferences(true,false,false)).ways.equals(Arrays.asList(20L,20L)),"alternative penalty bypassed avoidance");
        try{engine("motorway","","asphalt",true,"motorway").route(START,END,null,Double.NaN,null,new RoutePreferences(true,false,false));throw new AssertionError("all-forbidden graph returned route");}
        catch(DmTileEngine.CoverageException expected){checks++;}
        check(engine("residential","","",true).route(START,END,null,Double.NaN,null,new RoutePreferences(false,false,true)).ways.contains(10L),"unknown surface incorrectly labelled unpaved");
        check(engine("motorway","","gravel",true).route(START,END,null,Double.NaN,null,new RoutePreferences(true,true,true)).ways.equals(Arrays.asList(20L,20L)),"combined exclusions failed");
        System.out.println("PASS "+checks+" production graph routing assertions");
    }
}
