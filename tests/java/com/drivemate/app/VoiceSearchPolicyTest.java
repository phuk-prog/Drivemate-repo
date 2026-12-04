package com.drivemate.app;
import java.util.*;

public final class VoiceSearchPolicyTest {
    static int checks;
    static void check(boolean value){checks++;if(!value)throw new AssertionError("check "+checks);}
    public static void main(String[] args){
        check(VoiceSearchPolicy.alternatives(null).isEmpty());
        check(VoiceSearchPolicy.alternatives(Arrays.asList(null,""," ","a",42)).isEmpty());
        check(VoiceSearchPolicy.alternatives(Arrays.asList("  12\tHigh  Street  ","12 high street","SW1A\u00a01AA")).equals(Arrays.asList("12 High Street","SW1A 1AA")));
        check(VoiceSearchPolicy.alternatives(Arrays.asList("bad\u0000text","bad\u202etext","bad\ud800text")).isEmpty());
        check(VoiceSearchPolicy.alternatives(Arrays.asList("x".repeat(101),"x".repeat(401))).isEmpty());
        check(VoiceSearchPolicy.alternatives(Collections.singletonList("x".repeat(100))).size()==1);
        check(VoiceSearchPolicy.alternatives(Arrays.asList("Place one","Place two","Place three","Place four","Place five","Place six")).size()==5);
        check(VoiceSearchPolicy.alternatives(Arrays.asList("King’s Road","St John's","École Road")).size()==3);
        List<String> many=new ArrayList<>(Collections.nCopies(20,""));many.add("Late result");check(VoiceSearchPolicy.alternatives(many).isEmpty());
        VoiceSearchPolicy.Session s=new VoiceSearchPolicy.Session();
        check(!s.begin(false));check(!s.pending());check(!s.finish(true));
        check(s.begin(true));check(s.pending());check(!s.begin(true));long first=s.revision();
        check(s.finish(true));check(!s.pending());check(s.choose(first,true));check(!s.choose(first,true));
        check(s.begin(true));check(!s.finish(false));check(!s.choose(s.revision(),true));
        check(s.begin(true));check(s.finish(true));long previous=s.revision();check(s.begin(true));
        check(!s.choose(previous,true));check(s.finish(true));check(s.choose(s.revision(),true));
        s.restorePending(true);check(s.pending());check(s.finish(true));check(s.choose(s.revision(),true));
        s.restorePending(false);check(!s.finish(true));check(!s.choose(s.revision(),true));
        check(s.begin(true));check(s.finish(true));check(!s.choose(s.revision(),false));check(!s.choose(s.revision(),true));
        System.out.println("PASS "+checks+" voice input policy/session assertions");
    }
}
