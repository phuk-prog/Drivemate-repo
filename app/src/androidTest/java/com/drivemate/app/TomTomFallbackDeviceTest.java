package com.drivemate.app;
import android.app.Instrumentation;
import android.content.*;
import android.net.ConnectivityManager;
import android.os.Bundle;
import android.view.accessibility.AccessibilityNodeInfo;
import androidx.test.platform.app.InstrumentationRegistry;
import org.junit.Test;
import static org.junit.Assert.*;
public class TomTomFallbackDeviceTest {
    private static AccessibilityNodeInfo edit(AccessibilityNodeInfo node){
        if("android.widget.EditText".equals(String.valueOf(node.getClassName())))return node;
        for(int i=0;i<node.getChildCount();i++){AccessibilityNodeInfo child=node.getChild(i);if(child!=null){AccessibilityNodeInfo found=edit(child);if(found!=null)return found;}}
        return null;
    }
    private static void click(AccessibilityNodeInfo root,String label){
        for(AccessibilityNodeInfo node:root.findAccessibilityNodeInfosByText(label)){
            if(label.equals(node.getText()==null?null:node.getText().toString())&&node.isClickable()){assertTrue(node.performAction(AccessibilityNodeInfo.ACTION_CLICK));return;}
        }
        fail("Missing button: "+label);
    }
    @Test public void optionalKeyCanBeEnabledAndRemovedOffline()throws Exception{
        Instrumentation ins=InstrumentationRegistry.getInstrumentation();Context app=ins.getTargetContext();
        assertNull(((ConnectivityManager)app.getSystemService(Context.CONNECTIVITY_SERVICE)).getActiveNetwork());
        SharedPreferences prefs=app.getSharedPreferences("drivemate_settings",Context.MODE_PRIVATE);
        prefs.edit().remove("incident_enhancement_key").putBoolean("incident_enhancement_consent",false).commit();
        MainActivity activity=(MainActivity)ins.startActivitySync(new Intent(app,MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
        try{
            java.lang.reflect.Method key=MainActivity.class.getDeclaredMethod("onlineKey");key.setAccessible(true);
            java.lang.reflect.Method dialog=MainActivity.class.getDeclaredMethod("showKeyDialog");dialog.setAccessible(true);
            assertEquals("",key.invoke(activity));
            ins.runOnMainSync(()->{try{dialog.invoke(activity);}catch(Exception failure){throw new RuntimeException(failure);}});
            ins.getUiAutomation().waitForIdle(500,5000);
            AccessibilityNodeInfo root=ins.getUiAutomation().getRootInActiveWindow();assertNotNull(root);
            assertFalse(root.findAccessibilityNodeInfosByText("Optional TomTom fallback and traffic").isEmpty());
            AccessibilityNodeInfo input=edit(root);assertNotNull("No API key entry",input);
            Bundle text=new Bundle();text.putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE,"synthetic-test-key");
            assertTrue(input.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT,text));click(root,"Enable");
            ins.waitForIdleSync();assertTrue(prefs.getBoolean("incident_enhancement_consent",false));assertEquals("synthetic-test-key",key.invoke(activity));
            ins.runOnMainSync(()->{try{dialog.invoke(activity);}catch(Exception failure){throw new RuntimeException(failure);}});
            ins.getUiAutomation().waitForIdle(500,5000);click(ins.getUiAutomation().getRootInActiveWindow(),"Disable");
            ins.waitForIdleSync();assertEquals("",key.invoke(activity));assertFalse(prefs.contains("incident_enhancement_key"));assertFalse(prefs.getBoolean("incident_enhancement_consent",true));
        }finally{prefs.edit().remove("incident_enhancement_key").putBoolean("incident_enhancement_consent",false).commit();ins.runOnMainSync(activity::finish);}
    }
}
