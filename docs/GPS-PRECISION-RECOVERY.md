# GPS precision and UI-lifecycle recovery

The private replay found no confirmed silent-mode guidance, and its new dialog-lifecycle test inspected dialog state before the UI-thread destruction work had necessarily completed.

A deterministic host regression reproduced a concrete GPS timing fault: default location age sampled elapsed time in whole milliseconds, multiplied it to nanoseconds, then compared it with the original nanosecond measurement. A newly measured fix within that same millisecond could appear to be from the future and be discarded. This varied with execution speed.

Default live age now samples elapsed-realtime nanoseconds directly. APIs whose caller already supplies whole milliseconds compare both measurement and current time at millisecond precision; they do not invent sub-millisecond precision for the current clock. Truly future measurements remain rejected at the precision available. The host regression fails on the previous code and passes with this fix.

The service-owned DetachedNavigation queue, freshness/watchdog checks, track bearing and route-update gate now also use the shared monotonic timing adapter. An Android regression exercises two actual session-engine results across a synthetic wall-time rollback, in addition to the boundary-age test. No device clock or real journey is changed.

The dialog test waits for idle UI work and reads isShowing on the UI thread, retaining the same dismissal assertion. No guidance, screenshot, startup or release gate is relaxed. Full exact-main checks and private source parity must pass before the 2.3.17 APK can be signed.
