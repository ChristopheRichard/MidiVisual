import math
from collections import deque
from statistics import median


class PulseTracker:
    MIN_BPM = 40.0
    MAX_BPM = 200.0
    ONSET_CLUSTER_SECONDS = 0.08
    MIN_BEAT_SECONDS = 60.0 / MAX_BPM
    MAX_BEAT_SECONDS = 60.0 / MIN_BPM
    AUTO_TIMEOUT_SECONDS = 6.0

    def __init__(self, manual_bpm):
        self._intervals = deque(maxlen=5)
        self.reset(manual_bpm)

    def reset(self, manual_bpm):
        self.period = 60.0 / self._clamp_bpm(manual_bpm)
        self.phase = 0.0
        self._last_onset = None
        self._last_valid_onset = None
        self._intervals.clear()

    def note_on(self, timestamp):
        if self._last_onset is None:
            self._last_onset = timestamp
            self.phase = 0.0
            return

        interval = timestamp - self._last_onset
        if interval < self.ONSET_CLUSTER_SECONDS:
            return

        self._last_onset = timestamp
        if interval > self.AUTO_TIMEOUT_SECONDS:
            self._intervals.clear()
            self._last_valid_onset = None
            self.phase = 0.0
            return

        while interval < self.MIN_BEAT_SECONDS:
            interval *= 2.0
        while interval > self.MAX_BEAT_SECONDS:
            interval /= 2.0

        self._intervals.append(interval)
        self._last_valid_onset = timestamp

    def update(self, elapsed, now, manual_bpm):
        manual_period = 60.0 / self._clamp_bpm(manual_bpm)
        auto_active = (
            len(self._intervals) >= 3
            and self._last_valid_onset is not None
            and now - self._last_valid_onset <= self.AUTO_TIMEOUT_SECONDS
        )
        target_period = median(self._intervals) if auto_active else manual_period

        smoothing = 1.0 - math.exp(-max(0.0, elapsed) / 0.6)
        self.period += (target_period - self.period) * smoothing
        self.phase = (self.phase + max(0.0, elapsed) / self.period) % 1.0
        pulse = (1.0 + math.cos(2.0 * math.pi * self.phase)) * 0.5
        return self.phase, pulse, 60.0 / self.period, auto_active

    @classmethod
    def _clamp_bpm(cls, bpm):
        return max(cls.MIN_BPM, min(cls.MAX_BPM, float(bpm)))
