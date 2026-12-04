"""Actual LocationHub with deterministic host Android adapters; never registers real providers."""
from pathlib import Path
import subprocess
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
STUBS={
'android/annotation/SuppressLint.java':'package android.annotation; public @interface SuppressLint {String[] value();}',
'android/content/Context.java':'package android.content; public class Context {public static final String LOCATION_SERVICE="location";public Context getApplicationContext(){return this;}public Object getSystemService(String name){return new android.location.LocationManager();}}',
'android/os/Bundle.java':'package android.os;public class Bundle {}',
'android/os/Build.java':'package android.os;public class Build {public static class VERSION {public static int SDK_INT=31;}public static class VERSION_CODES {public static final int S=31;}}',
'android/os/Process.java':'package android.os;public class Process {public static final int THREAD_PRIORITY_FOREGROUND=0;}',
'android/os/SystemClock.java':'package android.os;public class SystemClock {public static long now=100000000000L;public static long elapsedRealtimeNanos(){return now;}public static long elapsedRealtime(){return now/1000000L;}}',
'android/os/Looper.java':'package android.os;public class Looper {public static final Looper MAIN=new Looper();public static Looper getMainLooper(){return MAIN;}}',
'android/os/HandlerThread.java':'package android.os;public class HandlerThread {public HandlerThread(String name,int priority){}public void start(){}public Looper getLooper(){return new Looper();}}',
'android/os/Handler.java':'package android.os;import java.util.*;public class Handler {public static final List<Runnable> posted=new ArrayList<>();private final Looper looper;public Handler(Looper l){looper=l;}public Looper getLooper(){return looper;}public boolean post(Runnable r){if(looper==Looper.MAIN)posted.add(r);else r.run();return true;}public static final List<Runnable> delayed=new ArrayList<>();public boolean postDelayed(Runnable r,long delay){delayed.add(r);return true;}public void removeCallbacks(Runnable r){delayed.removeIf(x->x==r);}public static void tick(){List<Runnable> copy=new ArrayList<>(delayed);delayed.clear();for(Runnable r:copy)r.run();}public static void drain(){while(!posted.isEmpty())posted.remove(0).run();}}',
'android/location/Location.java':'package android.location;public class Location {private long time,elapsed;private double lat=53.4,lon=-2.16;public Location(String provider){}public Location(Location o){time=o.time;elapsed=o.elapsed;lat=o.lat;lon=o.lon;}public boolean hasAccuracy(){return true;}public float getAccuracy(){return 5;}public String getProvider(){return "gps";}public boolean hasSpeed(){return true;}public float getSpeed(){return 10;}public boolean hasBearing(){return true;}public float getBearing(){return 0;}public boolean hasBearingAccuracy(){return true;}public float getBearingAccuracyDegrees(){return 5;}public long getTime(){return time;}public void setTime(long v){time=v;}public long getElapsedRealtimeNanos(){return elapsed;}public void setElapsedRealtimeNanos(long v){elapsed=v;}public double getLatitude(){return lat;}public double getLongitude(){return lon;}public void setLatitude(double v){lat=v;}}',
'android/location/LocationListener.java':'package android.location;public interface LocationListener {void onLocationChanged(Location l);void onProviderDisabled(String p);void onProviderEnabled(String p);void onStatusChanged(String p,int s,android.os.Bundle b);}',
'android/location/LocationRequest.java':'package android.location;public class LocationRequest {public static final int QUALITY_HIGH_ACCURACY=1;public static class Builder {public Builder(long t){}public Builder setQuality(int v){return this;}public Builder setMinUpdateIntervalMillis(long t){return this;}public Builder setMinUpdateDistanceMeters(float d){return this;}public LocationRequest build(){return new LocationRequest();}}}',
'android/location/LocationManager.java':'package android.location;public class LocationManager {public static boolean fusedFails;public static int networkRequests,gpsRequests,fusedRequests;public static final String GPS_PROVIDER="gps",FUSED_PROVIDER="fused",NETWORK_PROVIDER="network";public boolean hasProvider(String p){return true;}public boolean isProviderEnabled(String p){return true;}public void requestLocationUpdates(String p,LocationRequest r,java.util.concurrent.Executor e,LocationListener l){fusedRequests++;if(fusedFails)throw new IllegalArgumentException("unsupported fused provider");}public void requestLocationUpdates(String p,long t,float d,LocationListener l,android.os.Looper o){if(p.equals(NETWORK_PROVIDER))networkRequests++;if(p.equals(GPS_PROVIDER))gpsRequests++;}public void registerGnssStatusCallback(GnssStatus.Callback c,android.os.Handler h){}public void removeUpdates(LocationListener l){}public void unregisterGnssStatusCallback(GnssStatus.Callback c){}}',
'android/location/GnssStatus.java':'package android.location;public class GnssStatus {public static class Callback {public void onSatelliteStatusChanged(GnssStatus s){}}public int getSatelliteCount(){return 0;}public boolean usedInFix(int i){return false;}public boolean hasCarrierFrequencyHz(int i){return false;}public float getCarrierFrequencyHz(int i){return 0;}}',
}
class LocationHubTest(unittest.TestCase):
    def test_delivery_isolation_and_cache(self):
        with tempfile.TemporaryDirectory() as out:
            work=Path(out)
            for name,content in STUBS.items():
                p=work/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(content)
            src=ROOT/'app/src/main/java';test=ROOT/'tests/java'
            subprocess.run(['java','-m','jdk.compiler/com.sun.tools.javac.Main','-d',out,'-sourcepath',':'.join(map(str,[src,test,work])),str(test/'com/drivemate/app/LocationHubDeliveryTest.java')],check=True)
            subprocess.run(['java','-cp',out,'com.drivemate.app.LocationHubDeliveryTest'],check=True)
