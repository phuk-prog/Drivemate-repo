package com.drivemate.app;

import static org.junit.Assert.*;
import org.junit.Test;

public class DriveAnnouncementsTest {
    private static RoadGuidanceSnapshot roads(SpeedChangeAwareness.Change c, RouteRoadsideAwareness.Event e, RouteIntelligence.TrafficSection t) {
        return new RoadGuidanceSnapshot(true, null, new RouteIntelligence.SpeedSection(0, 900, 48), c, e, null, t);
    }

    @Test public void speedChangeSaidOnceAndNotNearATurn() {
        SpeedChangeAwareness state = new SpeedChangeAwareness();
        RoadGuidanceSnapshot r = roads(new SpeedChangeAwareness.Change(900, 64), null, null);
        assertNull(DriveAnnouncements.speedChange(r, 450, 40, false, state));          // turn first
        String said = DriveAnnouncements.speedChange(r, 450, 2000, false, state);
        assertNotNull(said);
        assertTrue(said, said.startsWith("Speed limit increases to 40 in "));
        assertNull(DriveAnnouncements.speedChange(r, 460, 2000, false, state));        // only once
    }

    @Test public void roadsideWarnsForCrossingsNotPlainLights() {
        RouteRoadsideAwareness state = new RouteRoadsideAwareness();
        RoadGuidanceSnapshot zebra = roads(null, new RouteRoadsideAwareness.Event(1, 300, "Mapped zebra crossing"), null);
        assertNotNull(DriveAnnouncements.roadside(zebra, 100, 1000, 10f, false, state));
        assertNull(DriveAnnouncements.roadside(zebra, 110, 1000, 10f, false, state));  // once
        RoadGuidanceSnapshot lights = roads(null, new RouteRoadsideAwareness.Event(2, 300, RouteRoadsideAwareness.TRAFFIC_LIGHTS), null);
        assertNull(DriveAnnouncements.roadside(lights, 100, 1000, 10f, false, state));
        RoadGuidanceSnapshot parked = roads(null, new RouteRoadsideAwareness.Event(3, 300, "Mapped speed camera"), null);
        assertNull(DriveAnnouncements.roadside(parked, 100, 1000, 0f, false, state));   // not while stopped
    }

    @Test public void trafficWithinRangeAndSpeedCheckRateLimited() {
        NavigationSpeechState state = new NavigationSpeechState();
        RoadGuidanceSnapshot jam = roads(null, null, new RouteIntelligence.TrafficSection(400, 900, 120, "ROADWORKS"));
        assertNotNull(DriveAnnouncements.traffic(jam, 0, 2000, 1000, state));         // 400 m: inside 450, said
        assertNull(DriveAnnouncements.traffic(jam, 0, 2000, 2000, state));            // then quiet
        assertNull(DriveAnnouncements.traffic(jam, 0, 200, 1000, new NavigationSpeechState()));   // turn first
        assertNotNull(DriveAnnouncements.speedCheck(true, 1000, 5000, new NavigationSpeechState()));
        assertNull(DriveAnnouncements.speedCheck(true, 100, 5000, new NavigationSpeechState()));
        assertNull(DriveAnnouncements.speedCheck(false, 1000, 5000, new NavigationSpeechState()));
    }

    @Test public void freeDrivingGetsTheSameSingleHeadsUp() {
        String said = DriveAnnouncements.freeDriveChange(48, 64, 400, 7, 0, false);
        assertNotNull(said);
        assertTrue(said, said.startsWith("Speed limit increases to 40 in "));
        assertNull(DriveAnnouncements.freeDriveChange(48, 64, 400, 7, 7, false));   // already said for this point
        assertNull(DriveAnnouncements.freeDriveChange(48, 64, 700, 8, 0, false));   // further than 500 yd
    }
}
