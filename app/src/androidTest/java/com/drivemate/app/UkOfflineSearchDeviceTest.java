package com.drivemate.app;
import android.content.Context;
import android.content.Intent;
import android.app.Instrumentation;
import android.view.accessibility.AccessibilityNodeInfo;
import android.net.ConnectivityManager;
import androidx.test.platform.app.InstrumentationRegistry;
import org.junit.Test;
import java.util.List;
import static org.junit.Assert.*;
public class UkOfflineSearchDeviceTest {
    @Test public void fourNationsAreSearchableWithoutNetworkKeyOrGps()throws Exception{
        Instrumentation ins=InstrumentationRegistry.getInstrumentation();
        Context app=ins.getTargetContext();
        assertNull(((ConnectivityManager)app.getSystemService(Context.CONNECTIVITY_SERVICE)).getActiveNetwork());
        MainActivity activity=(MainActivity)ins.startActivitySync(new Intent(app,MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
        try{
            java.lang.reflect.Method key=MainActivity.class.getDeclaredMethod("onlineKey");key.setAccessible(true);
            assertEquals("",key.invoke(activity));
            java.lang.reflect.Method dialog=MainActivity.class.getDeclaredMethod("showKeyDialog");dialog.setAccessible(true);
            ins.runOnMainSync(()->{try{dialog.invoke(activity);}catch(Exception failure){throw new RuntimeException(failure);}});
            ins.getUiAutomation().waitForIdle(500,5000);
            AccessibilityNodeInfo root=ins.getUiAutomation().getRootInActiveWindow();
            assertNotNull("TomTom key dialog did not open",root);
            assertFalse(root.findAccessibilityNodeInfosByText("Optional TomTom fallback and traffic").isEmpty());
        }finally{ins.runOnMainSync(activity::finish);}
        int nation=0;
        double[][] anchors={{51.507,-.128},{55.953,-3.188},{51.481,-3.179},{54.597,-5.93}};
        for(String name:new String[]{"London","Edinburgh","Cardiff","Belfast"}){
            List<TomTomApi.Destination> found=NativeFirst.choose(()->UkOfflineSearch.search(app,name,null),
                ()->{throw new AssertionError("Local UK search attempted network fallback for "+name);});
            assertNotNull(name,found);assertFalse(name,found.isEmpty());
            GeoMath.Point anchor=new GeoMath.Point(anchors[nation][0],anchors[nation][1]);nation++;
            assertTrue("No mapped city near "+name,found.stream().anyMatch(item->GeoMath.distance(anchor,item.point)<40000));
            for(TomTomApi.Destination item:found){assertTrue(item.point.lat>=49&&item.point.lat<=61);assertTrue(item.point.lon>=-9&&item.point.lon<=3);}
        }
        assertTrue(UkOfflineSearch.search(app,"zzzznonexistentaddresszzzz",null).isEmpty());
        // Full postcode normalization includes Northern Ireland and spacing variants.
        assertEquals(UkSearch.normalize("bt11aa"),UkSearch.normalize("BT1 1AA"));
    }
}
