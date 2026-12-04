package com.drivemate.app;
public final class GpsSystemPolicyTest {
    static int checks;
    static void check(boolean value){checks++;if(!value)throw new AssertionError("check "+checks);}
    public static void main(String[] args){
        check(FixTiming.age(100000,1_000_000_000L,500,2_000_000_000L)==1000);
        check(FixTiming.age(100000,1_000_000_000L,999999999,2_000_000_000L)==1000);
        check(FixTiming.age(100000,3_000_000_000L,999999999,2_000_000_000L)==Long.MAX_VALUE);
        check(FixTiming.age(1000,0,1500,0)==500);check(FixTiming.age(1500,0,1000,0)==Long.MAX_VALUE);
        check(FixTiming.age(0,1,1000,10000)==Long.MAX_VALUE);
        check(FixTiming.sampleMillis(500000,2_000_000_000L,400000)==2000);
        check(FixTiming.sampleMillis(500000,0,400000)==100000);
        HeadingFusion h=new HeadingFusion();
        h.onSensorAzimuth(10,1000,3);h.onTrustedGpsBearing(30,1000);check(h.fusedHeading(1000)==30);
        h.onSensorAzimuth(20,2000,3);check(h.fusedHeading(2000)==40);
        check(Double.isNaN(h.fusedHeading(4001)));check(Double.isNaN(h.fusedHeading(999)));
        h.onSensorAzimuth(300,1500,3);check(h.fusedHeading(2000)==40);
        h.onSensorAzimuth(30,2500,1);check(Double.isNaN(h.fusedHeading(2500)));
        h.onSensorAzimuth(30,3000,3);check(Double.isNaN(h.fusedHeading(3000)));
        h.onTrustedGpsBearing(50,3000);check(h.fusedHeading(3000)==50);
        h.invalidateSensor();check(Double.isNaN(h.fusedHeading(3000)));
        h.onSensorAzimuth(0,5000,3);h.onTrustedGpsBearing(10,4999);check(Double.isNaN(h.fusedHeading(5000)));
        check(GpsConfidence.state(1000,10,false)==GpsConfidence.State.GOOD);
        check(GpsConfidence.state(1000,50,false)==GpsConfidence.State.LOW_ACCURACY);
        check(GpsConfidence.state(1000,Float.NaN,false)==GpsConfidence.State.LOW_ACCURACY);
        check(GpsConfidence.state(15001,5,false)==GpsConfidence.State.LOST);
        check(GpsConfidence.state(-1,5,false)==GpsConfidence.State.LOST);
        check(GpsConfidence.state(Long.MAX_VALUE,5,true)==GpsConfidence.State.ESTIMATED);
        check(GpsConfidence.label(GpsConfidence.State.ESTIMATED).contains("no GPS"));
        check(!ProviderRecoveryPolicy.networkNeeded(7999,0,Long.MAX_VALUE));
        check(ProviderRecoveryPolicy.networkNeeded(8000,0,Long.MAX_VALUE));
        check(!ProviderRecoveryPolicy.networkNeeded(8000,0,1000));
        check(ProviderRecoveryPolicy.networkNeeded(8000,0,8000));
        check(ProviderRecoveryPolicy.retry(0,-1));check(!ProviderRecoveryPolicy.retry(29999,0));check(ProviderRecoveryPolicy.retry(30000,0));
        System.out.println("PASS "+checks+" GPS timing/heading/confidence/recovery assertions");
    }
}
