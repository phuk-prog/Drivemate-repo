# Release replay recovery for 2.3.17

Public-main run 47440460761 built and passed security, but replay failed before the first GPU benchmark capture. Logs show an unfinished-trip prompt taking window focus, followed by a leaked recovery dialog on activity destruction. Prior acceptance stages intentionally save trip state; the render benchmark had cleared map onboarding only, so its idle-map fixture was not isolated from that state.

The benchmark now clears persisted unfinished-trip and in-process recovery state before launching the idle map. Existing focus, rendered-road, screenshot, timing and image-comparison assertions are unchanged. Production trip recovery keeps its normal prompt, but permits one dialog per screen and explicitly dismisses it on destruction. A real Android UI regression checks single-instance ownership and dismissal with the activity.

The first failed public run and skipped signing are not a successful release. Re-run full acceptance on the new exact main, synchronize private production/shared-test identities and update its public-source pin. Signing and certificate gates remain unchanged. Physical phone/road validation remains pending.
