package com.drivemate.app;
import android.app.*;
import android.content.*;
import android.speech.RecognizerIntent;
import java.util.*;

/** Runs the actual controller with host-only Android UI adapters. No device recognition claimed. */
public final class VoiceSearchControllerTest {
    static int checks;
    static void check(boolean value){checks++;if(!value)throw new AssertionError("check "+checks);}
    static final class Host implements VoiceSearchController.Host{
        boolean allowed=true;String error,query;int searches;
        public boolean canSearch(){return allowed;}
        public void error(String value){error=value;}
        public void search(String value){query=value;searches++;}
    }
    static Intent results(String... texts){return new Intent().putExtra(RecognizerIntent.EXTRA_RESULTS,new ArrayList<>(Arrays.asList(texts)));}
    static void launch(VoiceSearchController controller){controller.start();AlertDialog.latest.positive.onClick(null,0);}
    public static void main(String[] args){
        Activity activity=new Activity();Host host=new Host();VoiceSearchController controller=new VoiceSearchController(activity,host);
        host.allowed=false;controller.start();check(activity.launches==0);check(host.error.contains("End navigation"));
        host.allowed=true;controller.start();check(activity.launches==0);check(AlertDialog.latest.message.contains("may send audio"));
        AlertDialog.latest.positive.onClick(null,0);check(activity.launches==1);check(controller.pending());
        check(Boolean.TRUE.equals(activity.launched.extras.get(RecognizerIntent.EXTRA_PREFER_OFFLINE)));
        check(Integer.valueOf(5).equals(activity.launched.extras.get(RecognizerIntent.EXTRA_MAX_RESULTS)));
        controller.start();check(activity.launches==1);
        controller.result(Activity.RESULT_OK,results("  Stockport station ","stockport station"));
        check(host.searches==0);check(AlertDialog.latest.message.equals("Stockport station"));
        AlertDialog.latest.positive.onClick(null,0);check(host.searches==1);check(host.query.equals("Stockport station"));
        AlertDialog.latest.positive.onClick(null,0);check(host.searches==1);
        controller.result(Activity.RESULT_OK,results("unsolicited"));check(host.searches==1);
        launch(controller);controller.result(Activity.RESULT_OK,results("Manchester road","Manchester airport"));
        check(AlertDialog.latest.items.length==2);check(host.searches==1);
        AlertDialog.latest.selection.onClick(null,1);check(host.query.equals("Manchester airport"));check(host.searches==2);
        launch(controller);controller.result(Activity.RESULT_OK,results("Old phrase"));AlertDialog.Builder old=AlertDialog.latest;
        launch(controller);controller.result(Activity.RESULT_OK,results("New phrase"));
        old.positive.onClick(null,0);check(host.searches==2);AlertDialog.latest.positive.onClick(null,0);check(host.query.equals("New phrase"));
        launch(controller);controller.result(Activity.RESULT_OK,results("Blocked phrase"));host.allowed=false;
        AlertDialog.latest.positive.onClick(null,0);check(host.searches==3);host.allowed=true;
        launch(controller);host.allowed=false;controller.result(Activity.RESULT_OK,results("Blocked result"));check(!controller.pending());check(host.searches==3);host.allowed=true;
        host.error=null;launch(controller);controller.result(Activity.RESULT_CANCELED,null);check(host.error==null);check(!controller.pending());
        launch(controller);controller.result(Activity.RESULT_OK,null);check(host.error.contains("did not return"));
        launch(controller);controller.result(Activity.RESULT_OK,results("","a"));check(host.error.contains("No usable"));
        launch(controller);controller.result(Activity.RESULT_OK,new Intent().putExtra(RecognizerIntent.EXTRA_RESULTS,"bad payload"));check(host.error.contains("could not be read"));
        activity.failure=new ActivityNotFoundException();launch(controller);check(!controller.pending());check(host.error.contains("No speech service"));
        activity.failure=new SecurityException();launch(controller);check(!controller.pending());check(host.error.contains("permissions"));activity.failure=null;
        launch(controller);VoiceSearchController restored=new VoiceSearchController(activity,host);restored.restorePending(controller.pending());
        restored.result(Activity.RESULT_OK,results("Restored result"));AlertDialog.latest.positive.onClick(null,0);check(host.query.equals("Restored result"));
        launch(controller);controller.result(Activity.RESULT_OK,results("Cancel me"));AlertDialog.latest.cancel.onCancel(null);
        AlertDialog.latest.positive.onClick(null,0);check(host.searches==4);
        System.out.println("PASS "+checks+" voice controller assertions using host Android adapters");
    }
}
