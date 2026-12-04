package com.drivemate.app;

/** Monotonic measurement ages; wall time is only a fallback for legacy measurements. */
final class FixTiming {
    private FixTiming(){}
    static long age(long wall,long elapsedNanos,long wallNow,long elapsedNow){
        if(wall<=0||elapsedNanos<0)return Long.MAX_VALUE;
        if(elapsedNanos>0)return elapsedNow>=elapsedNanos?(elapsedNow-elapsedNanos)/1_000_000L:Long.MAX_VALUE;
        return elapsedNanos==0&&wall>0&&wallNow>=wall?wallNow-wall:Long.MAX_VALUE;
    }
    static long sampleMillis(long wall,long elapsedNanos,long wallOffset){
        return elapsedNanos>0?elapsedNanos/1_000_000L:wall-wallOffset;
    }
}
