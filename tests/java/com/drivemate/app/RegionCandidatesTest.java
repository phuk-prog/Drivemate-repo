package com.drivemate.app;
import java.io.*;
import java.util.*;
import java.util.function.Predicate;

public final class RegionCandidatesTest {
    static int checks;
    static void check(boolean value){checks++;if(!value)throw new AssertionError("check "+checks);}
    static final Predicate<Exception> DATA=e->e instanceof IOException;
    public static void main(String[] args)throws Exception{
        int[] visits={0};
        List<RegionCandidates.Loader<String>> loaders=Arrays.asList(
            ()->{visits[0]++;throw new IOException("bad manifest checksum");},
            ()->{visits[0]++;return "verified covering area";},
            ()->{visits[0]++;throw new IOException("missing manifest");});
        check(RegionCandidates.collect(loaders,DATA).equals(Collections.singletonList("verified covering area")));check(visits[0]==3);
        check(RegionCandidates.collect(Arrays.asList(()->"small",()->"large"),DATA).equals(Arrays.asList("small","large")));
        IOException underlying=new IOException("damaged");
        try{RegionCandidates.collect(Collections.singletonList(()->{throw underlying;}),DATA);throw new AssertionError("all failures accepted");}
        catch(IOException expected){check(expected.getCause()==underlying);check(expected.getMessage().contains("No external fallback"));}
        try{RegionCandidates.collect(Collections.emptyList(),DATA);throw new AssertionError("invented coverage");}catch(IOException expected){check(expected.getCause()==null);}
        visits[0]=0;
        try{RegionCandidates.collect(Arrays.asList(()->{throw new InterruptedIOException("cancelled");},()->{visits[0]++;return "must not open";}),DATA);throw new AssertionError("cancellation swallowed");}
        catch(InterruptedIOException expected){check(visits[0]==0);}
        try{
            Thread.currentThread().interrupt();
            RegionCandidates.collect(Collections.singletonList(()->{visits[0]++;return "must not open";}),DATA);
            throw new AssertionError("interrupted work continued");
        }catch(InterruptedIOException expected){check(visits[0]==0);check(Thread.currentThread().isInterrupted());}
        finally{Thread.interrupted();}
        try{RegionCandidates.collect(Collections.singletonList(()->{throw new InterruptedException("cancelled");}),DATA);throw new AssertionError("interruption swallowed");}
        catch(InterruptedException expected){check(Thread.currentThread().isInterrupted());}finally{Thread.interrupted();}
        IllegalStateException bug=new IllegalStateException("unexpected programming failure");
        try{RegionCandidates.collect(Collections.singletonList(()->{throw bug;}),DATA);throw new AssertionError("bug swallowed");}catch(IllegalStateException expected){check(expected==bug);}
        try{RegionCandidates.collect(Collections.singletonList(()->null),DATA);throw new AssertionError("null accepted");}catch(IllegalStateException expected){check(true);}
        RegionCandidates.requireRecoverable(underlying,DATA);check(true);
        try{RegionCandidates.requireRecoverable(bug,DATA);throw new AssertionError("bug swallowed");}catch(IllegalStateException expected){check(expected==bug);}
        System.out.println("PASS "+checks+" regional candidate assertions");
    }
}
