package com.drivemate.app;
import android.content.Context;
import android.net.ConnectivityManager;
import androidx.test.platform.app.InstrumentationRegistry;
import org.junit.Test;
import java.util.List;
import static org.junit.Assert.*;
public class UkOfflineSearchDeviceTest {
    @Test public void fourNationsAreSearchableWithoutNetworkKeyOrGps()throws Exception{
        Context app=InstrumentationRegistry.getInstrumentation().getTargetContext();
        assertNull(((ConnectivityManager)app.getSystemService(Context.CONNECTIVITY_SERVICE)).getActiveNetwork());
        for(String name:new String[]{"London","Edinburgh","Cardiff","Belfast"}){
            List<TomTomApi.Destination> found=NativeFirst.choose(()->UkOfflineSearch.search(app,name,null),
                ()->{throw new AssertionError("Local UK search attempted network fallback for "+name);});
            assertNotNull(name,found);assertFalse(name,found.isEmpty());
            for(TomTomApi.Destination item:found){assertTrue(item.point.lat>=49&&item.point.lat<=61);assertTrue(item.point.lon>=-9&&item.point.lon<=3);}
        }
        assertTrue(UkOfflineSearch.search(app,"zzzznonexistentaddresszzzz",null).isEmpty());
        // Full postcode normalization includes Northern Ireland and spacing variants.
        assertEquals(UkSearch.normalize("bt11aa"),UkSearch.normalize("BT1 1AA"));
    }
}
