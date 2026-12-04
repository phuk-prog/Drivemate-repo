package com.drivemate.app;
import android.content.Context;
import android.location.*;
import android.os.*;

public final class LocationHubDeliveryTest {
    static int checks;
    static void check(boolean value){checks++;if(!value)throw new AssertionError("check "+checks);}
    static final class Sink implements LocationHub.Sink {
        int received;boolean mutate;Location latest;
        public void onFix(Location value){received++;latest=value;if(mutate)value.setLatitude(0);}
        public void onSatellites(int used,int l5){}
        public void onProviderDisabled(String provider){}
    }
    static Location fix(long elapsed){Location l=new Location("gps");l.setTime(System.currentTimeMillis());l.setElapsedRealtimeNanos(elapsed);return l;}
    public static void main(String[] args){
        Context context=new Context();LocationHub.useTestFeedOnly(context);LocationHub hub=LocationHub.get(context);
        Sink screen=new Sink(),engine=new Sink();screen.mutate=true;hub.attach(screen);hub.setEngine(engine);
        Location first=fix(SystemClock.now-1_000_000L);hub.submitTestFix(first,()->{});Handler.drain();
        check(screen.received==1);check(engine.received==1);check(engine.latest.getLatitude()==53.4);check(hub.lastFix().getLatitude()==53.4);
        first.setLatitude(1);check(hub.lastFix().getLatitude()==53.4);
        Location exported=hub.lastFix();exported.setLatitude(2);check(hub.lastFix().getLatitude()==53.4);
        hub.submitTestFix(fix(SystemClock.now-1_000_000L),()->{});Handler.drain();check(screen.received==1);check(engine.received==1);
        Location bad=fix(SystemClock.now+1_000_000_000L);hub.submitTestFix(bad,()->{});Handler.drain();check(engine.received==1);
        bad=fix(SystemClock.now+1_000_000_000L);bad.setTime(System.currentTimeMillis()+60000);hub.submitTestFix(bad,()->{});Handler.drain();check(engine.received==1);
        bad=fix(SystemClock.now);bad.setLatitude(Double.NaN);hub.submitTestFix(bad,()->{});Handler.drain();check(engine.received==1);
        Location good=fix(SystemClock.now);hub.submitTestFix(good,()->{});Handler.drain();check(engine.received==2);check(screen.received==2);
        Sink replacement=new Sink();hub.attach(replacement);SystemClock.now+=4_000_000_000L;Handler.drain();check(replacement.received==0);
        SystemClock.now+=30_000_000_000L;hub.submitTestFix(good,()->{});Handler.drain();check(engine.received==2);
        Location current=fix(SystemClock.now);hub.submitTestFix(current,()->{});Handler.drain();check(engine.received==3);check(replacement.received==1);
        hub.subscribe(false,1000,0,1000);hub.subscribe(true,1000,0,1000);
        hub.submitTestFix(current,()->{});Handler.drain();check(engine.received==3);
        Sink newest=new Sink();hub.attach(newest);Handler.drain();check(newest.received==1);check(newest.latest!=hub.lastFix());
        System.out.println("PASS "+checks+" LocationHub delivery assertions using host Android adapters");
    }
}
