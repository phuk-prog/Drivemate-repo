package com.drivemate.app;
import android.app.Instrumentation;
import android.content.*;
import android.net.ConnectivityManager;
import android.view.View;
import android.view.ViewGroup;
import android.view.inspector.WindowInspector;
import android.widget.EditText;
import android.view.accessibility.AccessibilityNodeInfo;
import androidx.test.platform.app.InstrumentationRegistry;
import org.junit.Test;
import static org.junit.Assert.*;
@android.annotation.TargetApi(29) // This instrumentation gate runs on API 34.
public class TomTomFallbackDeviceTest {
    private static EditText edit(View view){
        if(view instanceof EditText)return (EditText)view;
        if(view instanceof ViewGroup){ViewGroup group=(ViewGroup)view;
            for(int i=0;i<group.getChildCount();i++){EditText found=edit(group.getChildAt(i));if(found!=null)return found;}}
        return null;
    }
    private static View dialogRoot(){
        for(View root:WindowInspector.getGlobalWindowViews())
            if(root.findViewById(android.R.id.button1)!=null&&edit(root)!=null)return root;
        throw new AssertionError("No key-entry dialog window");
    }
    @Test public void optionalKeyCanBeEnabledAndRemovedOffline()throws Exception{
        Instrumentation ins=InstrumentationRegistry.getInstrumentation();Context app=ins.getTargetContext();
        assertNull(((ConnectivityManager)app.getSystemService(Context.CONNECTIVITY_SERVICE)).getActiveNetwork());
        assertEquals("Emulator must grant location permission before opening the key dialog",android.content.pm.PackageManager.PERMISSION_GRANTED,
                app.checkSelfPermission(android.Manifest.permission.ACCESS_FINE_LOCATION));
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
            ins.runOnMainSync(()->{
                View window=dialogRoot();EditText input=edit(window);assertNotNull("No API key entry",input);
                input.setText("synthetic-test-key");
                assertTrue(window.findViewById(android.R.id.button1).performClick());
            });
            ins.waitForIdleSync();assertTrue(prefs.getBoolean("incident_enhancement_consent",false));assertEquals("synthetic-test-key",key.invoke(activity));
            ins.runOnMainSync(()->{try{dialog.invoke(activity);}catch(Exception failure){throw new RuntimeException(failure);}});
            ins.getUiAutomation().waitForIdle(500,5000);
            ins.runOnMainSync(()->assertTrue(dialogRoot().findViewById(android.R.id.button3).performClick()));
            ins.waitForIdleSync();assertEquals("",key.invoke(activity));assertFalse(prefs.contains("incident_enhancement_key"));assertFalse(prefs.getBoolean("incident_enhancement_consent",true));
        }finally{prefs.edit().remove("incident_enhancement_key").putBoolean("incident_enhancement_consent",false).commit();ins.runOnMainSync(activity::finish);}
    }
}
