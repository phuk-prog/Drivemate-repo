package com.drivemate.app;
import java.io.IOException;
import java.util.*;
public final class NativeFirstPolicyTest {
    public static void main(String[] args)throws Exception{
        if(!"native".equals(NativeFirst.choose(()->"native",()->{throw new AssertionError("Unexpected network");})))throw new AssertionError();
        if(!List.of("fallback").equals(NativeFirst.choose(Collections::emptyList,()->List.of("fallback"))))throw new AssertionError();
        IOException original=new IOException("No local region");
        if(!"fallback".equals(NativeFirst.choose(()->{throw original;},()->"fallback")))throw new AssertionError();
        try{NativeFirst.choose(()->{throw original;},()->null);throw new AssertionError();}catch(IOException e){if(e!=original)throw new AssertionError();}
        System.out.println("Native-first fallback policy checks passed");
    }
}
