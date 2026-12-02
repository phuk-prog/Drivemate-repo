package com.drivemate.app;

import android.content.Context;
import android.location.GnssStatus;
import android.location.Location;
import android.location.LocationListener;
import android.location.LocationManager;
import android.location.LocationRequest;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.HandlerThread;
import android.os.Looper;

/**
 * The phone's position, owned by the app process rather than by the screen.
 *
 * GPS, fused and network updates are registered here, on DriveMate's own "dm-location" thread, and handed to
 * whichever screen is attached on the main thread. The registration outlives the screen: when the screen is
 * rebuilt (the phone is rotated, or Android recreates it in the background) the GPS stays locked, and the new
 * screen gets the latest fix straight away instead of waiting for a fresh one. While a route is driven,
 * {@link NavigationService} keeps the process — and so this hub — running.
 */
final class LocationHub {
    /** The screen side: called on the main thread. */
    interface Sink {
        void onFix(Location fix);
        /** Optional pure preparation on the location worker; returned action runs on main. */
        default Runnable prepareFix(Location fix){return ()->onFix(fix);}
        /** Only a non-UI service sink may receive its delivery directly on the GPS worker. */
        default boolean directDelivery(){return false;}
        void onSatellites(int used, int l5);
        void onProviderDisabled(String provider);
    }

    static final int REQUESTED = 1, FUSED = 2, GPS = 4;
    /** A fix younger than this is handed to a newly attached screen at once. */
    static final long REPLAY_FRESH_MS = 3000;

    private static LocationHub instance;

    static synchronized LocationHub get(Context context) {
        if (instance == null) instance = new LocationHub(context.getApplicationContext());
        return instance;
    }

    private final LocationManager manager;
    private final Handler worker;
    private final Handler main = new Handler(Looper.getMainLooper());
    private volatile Sink sink;
    private volatile Sink fallback;
    private Sink target(){Sink current=sink;return current!=null?current:fallback;}
    void setFallback(Sink value){fallback=value;}
    void clearFallback(Sink value){if(fallback==value)fallback=null;}
    /** The trip's guidance engine: gets every fix whether or not a screen is attached (it runs on its own thread). */
    private volatile Sink engine;
    void setEngine(Sink value){engine=value;}
    void clearEngine(Sink value){if(engine==value)engine=null;}
    private volatile Location last;
    private int flags;
    private boolean subscribed, navigating;
    /** Drive lab only: no real provider is registered; positions come solely from the scripted drive. */
    private static volatile boolean testFeedOnly;

    /**
     * Drive lab only: stop listening to the device's own location providers, so scripted fixes are the only
     * positions the app sees (an emulator's GPS is elsewhere and on its own clock). Never used by the app.
     */
    static void useTestFeedOnly(Context context) {
        LocationHub hub = get(context);
        synchronized (hub) { hub.unsubscribe(); testFeedOnly = true; hub.last=null; hub.lastPostedTime=Long.MIN_VALUE; }
    }

    /** Instrumented drive lab: exercise the same worker preparation and ordered delivery as real GPS. */
    void submitTestFix(Location fix,Runnable done){
        if(!testFeedOnly)throw new IllegalStateException("Not in test-feed mode");
        Location copy=new Location(fix);
        worker.post(()->{try{listener.onLocationChanged(copy);}finally{main.post(done);}});
    }

    private LocationHub(Context context) {
        manager = (LocationManager) context.getSystemService(Context.LOCATION_SERVICE);
        HandlerThread thread = new HandlerThread("dm-location", android.os.Process.THREAD_PRIORITY_FOREGROUND);
        thread.start();
        worker = new Handler(thread.getLooper());
    }

    LocationManager manager() { return manager; }

    /** Attach the screen; it gets the latest fix at once if it is fresh. */
    void attach(Sink s) {
        sink = s;
        Location fix = last;
        if (fix != null && System.currentTimeMillis() - fix.getTime() <= REPLAY_FRESH_MS)
            main.post(() -> { if (sink == s) s.onFix(fix); });
    }

    /** Detach the screen. Updates keep running if subscribed (a rebuilt screen re-attaches). */
    void detach(Sink s) { if (sink == s) sink = null; }

    Location lastFix() { return last; }

    synchronized boolean subscribed() { return subscribed; }

    /**
     * Register for updates at the rate for this mode. Already registered for the same mode: nothing changes.
     * @return {@link #REQUESTED}, {@link #FUSED}, {@link #GPS} flags; 0 when no provider is on
     * @throws SecurityException without location permission (the caller checks it first and reports it)
     */
    @android.annotation.SuppressLint("MissingPermission")
    synchronized int subscribe(boolean navigatingMode, long intervalMs, float minDistance, long networkIntervalMs) {
        if (manager == null) return 0;
        if (subscribed && navigating == navigatingMode) return flags;
        lastPostedTime = Long.MIN_VALUE;
        if (subscribed) unsubscribe();
        if (testFeedOnly) {
            subscribed = true; navigating = navigatingMode; flags = REQUESTED | GPS;
            return flags;
        }
        int got = 0;
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S
                && manager.hasProvider(LocationManager.FUSED_PROVIDER)
                && manager.isProviderEnabled(LocationManager.FUSED_PROVIDER)) {
            LocationRequest request = new LocationRequest.Builder(intervalMs)
                    .setQuality(LocationRequest.QUALITY_HIGH_ACCURACY)
                    .setMinUpdateIntervalMillis(intervalMs)
                    .setMinUpdateDistanceMeters(minDistance)
                    .build();
            manager.requestLocationUpdates(LocationManager.FUSED_PROVIDER, request, worker::post, listener);
            got |= REQUESTED | FUSED;
        }
        if (manager.isProviderEnabled(LocationManager.GPS_PROVIDER)) {
            manager.requestLocationUpdates(LocationManager.GPS_PROVIDER, intervalMs, minDistance, listener, worker.getLooper());
            manager.registerGnssStatusCallback(gnss, worker);
            got |= REQUESTED | GPS;
        }
        if ((got & FUSED) == 0 && manager.isProviderEnabled(LocationManager.NETWORK_PROVIDER)) {
            manager.requestLocationUpdates(LocationManager.NETWORK_PROVIDER, networkIntervalMs, minDistance, listener, worker.getLooper());
            got |= REQUESTED;
        }
        subscribed = (got & REQUESTED) != 0;
        navigating = navigatingMode;
        flags = got;
        return got;
    }

    synchronized void unsubscribe() {
        if (manager == null || !subscribed) return;
        if (testFeedOnly) { subscribed = false; flags = 0; return; }
        try {
            manager.removeUpdates(listener);
            manager.unregisterGnssStatusCallback(gnss);
        } catch (SecurityException ignored) {
            // Permission revoked: nothing is registered any more.
        }
        subscribed = false;
        flags = 0;
    }

    /** Time of the last fix handed to the main thread (only touched on the location thread). */
    private volatile long lastPostedTime = Long.MIN_VALUE;
    private final LocationListener listener = new LocationListener() {
        @Override public void onLocationChanged(Location fix) {
            if (fix == null) return;
            // Fused and GPS are both on, so the same satellite fix often arrives twice. Only a newer fix goes to the
            // main thread, which runs matching, guidance and the camera for each one.
            if (!LocationThresholds.newer(lastPostedTime, fix.getTime())) return;
            lastPostedTime = fix.getTime();
            final Location snapshot = new Location(fix);
            last = snapshot;
            final Sink target = target();
            if(target!=null){
                Runnable delivery;
                try{delivery=target.prepareFix(snapshot);}catch(RuntimeException failure){delivery=()->target.onFix(snapshot);}
                final Runnable ready=delivery;
                if(target.directDelivery()){if(target()==target)ready.run();}
                else main.post(() -> { if(target()==target)ready.run(); });
            }
            final Sink trip = engine;
            if(trip!=null&&trip!=target)trip.onFix(snapshot);
        }
        @Override public void onProviderDisabled(String provider) {
            main.post(() -> { Sink s = target(); if (s != null) s.onProviderDisabled(provider); });
        }
        @Override public void onProviderEnabled(String provider) { /* fixes follow */ }
        @Override @SuppressWarnings("deprecation")
        public void onStatusChanged(String provider, int status, Bundle extras) { }
    };

    private final GnssStatus.Callback gnss = new GnssStatus.Callback() {
        @Override public void onSatelliteStatusChanged(GnssStatus status) {
            int used = 0, l5 = 0;
            for (int i = 0; i < status.getSatelliteCount(); i++) {
                if (!status.usedInFix(i)) continue;
                used++;
                if (status.hasCarrierFrequencyHz(i) && GnssBands.isL5(status.getCarrierFrequencyHz(i))) l5++;
            }
            final int u = used, l = l5;
            main.post(() -> { Sink s = target(); if (s != null) s.onSatellites(u, l); });
        }
    };
}
