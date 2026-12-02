package com.drivemate.app;

/**
 * How lanes appear on the instruction card, once only. Pure Java so it can be tested.
 *
 * Owner report: a two-lane junction showed the turn arrow, a lane row, "Use the left lane" and a lane board on
 * the map, all saying the same thing. Now a two-lane choice is one line of text (the big turn arrow already
 * shows the direction); three or more lanes show the lane row alone.
 */
final class LaneDisplayPolicy {
    private LaneDisplayPolicy() { }

    /** Lanes from which a lane row (rather than one line of text) is clearer. */
    static final int ROW_FROM_LANES = 3;

    static boolean showLaneRow(RouteIntelligence.LaneSection lanes) {
        return lanes != null && lanes.lanes.size() >= ROW_FROM_LANES;
    }

    static boolean showPromptText(RouteIntelligence.LaneSection lanes, String prompt) {
        return prompt != null && !prompt.isEmpty() && !showLaneRow(lanes);
    }
}
