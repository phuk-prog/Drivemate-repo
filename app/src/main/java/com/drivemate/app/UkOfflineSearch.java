package com.drivemate.app;

import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.*;
import java.util.zip.GZIPInputStream;
import org.json.JSONObject;

/** UK mapped locations bundled in the APK. No key, network, GPS fix or regional routing pack is needed. */
final class UkOfflineSearch {
    private static final long MAX_BYTES=1_500_000_000L;
    private static SQLiteDatabase database;
    private UkOfflineSearch() { }

    private static synchronized SQLiteDatabase open(Context context) throws Exception {
        if(database!=null&&database.isOpen())return database;
        JSONObject meta;
        try(InputStream in=context.getAssets().open("uk-search.sqlite.json")){
            meta=new JSONObject(new String(DmTileEngine.read(in,8192),StandardCharsets.UTF_8));
        }
        String sha=meta.getString("sha256");long bytes=meta.getLong("bytes");
        if(!sha.matches("[a-f0-9]{64}")||bytes<=0||bytes>MAX_BYTES||
                !"drivemate-uk-search-v1".equals(meta.getString("format"))||
                !NativeRegionPacks.SOURCE.equals(meta.getString("source_sha256")))throw new IOException("UK search identity mismatch");
        File folder=new File(context.getFilesDir(),"uk-search");
        if(!folder.isDirectory()&&!folder.mkdirs())throw new IOException("Cannot prepare offline search storage");
        File target=new File(folder,sha+".sqlite");
        if(!valid(target,bytes,sha)){
            File stage=new File(folder,"install.tmp");boolean complete=false;
            try{
                MessageDigest digest=MessageDigest.getInstance("SHA-256");long count=0;
                try(InputStream in=new GZIPInputStream(context.getAssets().open("uk-search.sqlite.gz"));OutputStream out=new FileOutputStream(stage)){
                    byte[] buffer=new byte[65536];int n;
                    while((n=in.read(buffer))!=-1){count+=n;if(count>bytes)throw new IOException("UK search exceeds declared size");digest.update(buffer,0,n);out.write(buffer,0,n);}
                }
                StringBuilder actual=new StringBuilder();for(byte b:digest.digest())actual.append(String.format(Locale.ROOT,"%02x",b&255));
                if(count!=bytes||!sha.contentEquals(actual))throw new IOException("UK search checksum mismatch");
                if(!stage.renameTo(target))throw new IOException("Cannot install offline search");
                complete=true;
            }finally{if(!complete)stage.delete();}
        }
        SQLiteDatabase opened=SQLiteDatabase.openDatabase(target.getPath(),null,SQLiteDatabase.OPEN_READONLY);
        try(Cursor cursor=opened.rawQuery("SELECT value FROM meta WHERE key='source_sha256'",null)){
            if(!cursor.moveToFirst()||!NativeRegionPacks.SOURCE.equals(cursor.getString(0)))throw new IOException("UK search source mismatch");
        }catch(Exception invalid){opened.close();target.delete();throw invalid;}
        database=opened;
        // Remove obsolete versions only after the current APK's index is ready.
        File[] old=folder.listFiles();if(old!=null)for(File file:old)if(!file.equals(target))file.delete();
        return database;
    }

    private static boolean valid(File file,long expected,String sha)throws Exception{
        if(!file.isFile()||file.length()!=expected)return false;
        MessageDigest digest=MessageDigest.getInstance("SHA-256");
        try(InputStream in=new FileInputStream(file)){byte[] buffer=new byte[65536];int n;while((n=in.read(buffer))!=-1)digest.update(buffer,0,n);}
        StringBuilder actual=new StringBuilder();for(byte b:digest.digest())actual.append(String.format(Locale.ROOT,"%02x",b&255));
        return sha.contentEquals(actual);
    }

    static List<TomTomApi.Destination> search(Context context,String query,GeoMath.Point near)throws Exception{
        String q=PackSearch.normalize(UkSearch.normalize(query));
        if(q.length()<2||q.length()>100)return Collections.emptyList();
        String full=UkSearch.normalize(query);
        String[] words=q.split(" ");
        // Full UK postcode lookup also accepts missing spaces, including BT (Northern Ireland).
        if(full.matches("(?i)(GIR 0AA|[A-Z]{1,2}[0-9][A-Z0-9]? [0-9][A-Z]{2})"))words=new String[]{q.replace(" ","")};
        StringBuilder match=new StringBuilder();for(String word:words){if(match.length()>0)match.append(" AND ");match.append('"').append(word).append("\"*");}
        List<TomTomApi.Destination> out=new ArrayList<>();
        String order="CASE WHEN lower(p.label)=? THEN 0 ELSE 1 END";
        List<String> arguments=new ArrayList<>(Arrays.asList(match.toString(),query.trim().toLowerCase(Locale.ROOT)));
        if(near!=null){order+=",(p.lat-?)*(p.lat-?)+(p.lon-?)*(p.lon-?)*0.36";
            arguments.add(Double.toString(near.lat));arguments.add(Double.toString(near.lat));
            arguments.add(Double.toString(near.lon));arguments.add(Double.toString(near.lon));}
        try(Cursor cursor=open(context).rawQuery("SELECT p.label,p.detail,p.lat,p.lon FROM search JOIN place p ON p.id=search.docid WHERE search.tokens MATCH ? ORDER BY "+order+" LIMIT 100",arguments.toArray(new String[0]))){
            while(cursor.moveToNext()){
                TomTomApi.Destination item=new TomTomApi.Destination(cursor.getString(0),cursor.getString(1)+" · Mapped location",new GeoMath.Point(cursor.getDouble(2),cursor.getDouble(3)));
                boolean duplicate=false;
                for(TomTomApi.Destination prior:out)if(prior.title.equalsIgnoreCase(item.title)&&GeoMath.distance(prior.point,item.point)<30){duplicate=true;break;}
                if(!duplicate)out.add(item);
            }
        }
        if(near!=null)out.sort(Comparator.comparingDouble(d->GeoMath.distance(near,d.point)));
        return new ArrayList<>(out.subList(0,Math.min(20,out.size())));
    }
}
