import unittest

from tools.public_driving_instrumentation import DRIVING_SUITE, validated_cases


def outcome(code=0, count=1, terminal="-1"):
    return (f"INSTRUMENTATION_STATUS: class={DRIVING_SUITE}\n"
            "INSTRUMENTATION_STATUS: test=replayActualDrivingChrome\n"
            "INSTRUMENTATION_STATUS_CODE: 1\n"
            f"INSTRUMENTATION_STATUS: class={DRIVING_SUITE}\n"
            "INSTRUMENTATION_STATUS: test=replayActualDrivingChrome\n"
            f"INSTRUMENTATION_STATUS: numtests={count}\n"
            f"INSTRUMENTATION_STATUS_CODE: {code}\n"
            "INSTRUMENTATION_RESULT: stream=\nOK (1 test)\n"
            f"INSTRUMENTATION_CODE: {terminal}\n")


class DrivingInstrumentTest(unittest.TestCase):
    def test_complete_result(self):
        self.assertEqual({(DRIVING_SUITE, "replayActualDrivingChrome"): 1},
                         validated_cases(outcome()))

    def test_incomplete_or_failed_output(self):
        for log in (outcome(code=-3), outcome(count=0), outcome(terminal="0"),
                    outcome().replace("OK (1 test)", "OK (0 tests)"),
                    outcome().replace("INSTRUMENTATION_CODE: -1", ""),
                    outcome() + outcome()):
            with self.subTest(log=log), self.assertRaises(ValueError):
                validated_cases(log)
