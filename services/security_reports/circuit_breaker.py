# Service 6 - Security Reports: Sprint II enhancement "Circuit Breaker Pattern"
# Omar Tabsh - 202400798
#
# One breaker protects each upstream service the reports depend on.
#
#   CLOSED     normal: calls go through. Each failure is counted; a success resets the count.
#              After FAILURE_THRESHOLD consecutive failures the breaker OPENS.
#   OPEN       calls fail immediately (no network wait) until RESET_TIMEOUT seconds have passed.
#   HALF_OPEN  after the timeout, exactly one trial call is let through. Success -> CLOSED,
#              failure -> OPEN again for another RESET_TIMEOUT. Other calls meanwhile fail fast.
#
# Only dependency failures count (unreachable, timeout, HTTP 5xx, unusable body). A 4xx answer
# such as 403 reflects the caller, not the health of the upstream, so it never opens the circuit.

import threading
import time

CLOSED = "closed"
OPEN = "open"
HALF_OPEN = "half_open"


class CircuitOpenError(Exception):
    def __init__(self, name, retry_after):
        super().__init__(f"Circuit for {name} is open")
        self.name = name
        self.retry_after = retry_after


class CircuitBreaker:
    def __init__(self, name, failure_threshold=3, reset_timeout=15.0, is_failure=None, clock=time.monotonic):
        if failure_threshold < 1 or reset_timeout <= 0:
            raise ValueError("failure_threshold must be >= 1 and reset_timeout > 0")
        self.name = name
        self.failure_threshold = failure_threshold
        self.reset_timeout = reset_timeout
        self.is_failure = is_failure or (lambda exc: True)
        self._clock = clock
        self._lock = threading.Lock()
        self._state = CLOSED
        self._failures = 0
        self._opened_at = None
        self._trial_running = False
        self.transitions = []          # (state, monotonic time) history for diagnostics

    @property
    def state(self):
        with self._lock:
            self._refresh()
            return self._state

    def _set(self, state):
        self._state = state
        self.transitions.append((state, self._clock()))
        del self.transitions[:-20]

    def _refresh(self):
        if self._state == OPEN and self._clock() - self._opened_at >= self.reset_timeout:
            self._set(HALF_OPEN)
            self._trial_running = False

    def _retry_after(self):
        return max(1, round(self.reset_timeout - (self._clock() - self._opened_at)))

    def call(self, func, *args, **kwargs):
        with self._lock:
            self._refresh()
            if self._state == OPEN:
                raise CircuitOpenError(self.name, self._retry_after())
            if self._state == HALF_OPEN:
                if self._trial_running:
                    raise CircuitOpenError(self.name, 1)
                self._trial_running = True
        try:
            result = func(*args, **kwargs)
        except Exception as exc:
            with self._lock:
                if self.is_failure(exc):
                    self._record_failure()
                elif self._state == HALF_OPEN:   # the trial reached a healthy upstream
                    self._close()
            raise
        with self._lock:
            self._close()
        return result

    def _record_failure(self):
        self._trial_running = False
        self._failures += 1
        if self._state == HALF_OPEN or self._failures >= self.failure_threshold:
            self._opened_at = self._clock()
            if self._state != OPEN:
                self._set(OPEN)

    def _close(self):
        self._failures = 0
        self._trial_running = False
        if self._state != CLOSED:
            self._set(CLOSED)

    def snapshot(self):
        with self._lock:
            self._refresh()
            info = {"state": self._state, "consecutive_failures": self._failures,
                    "failure_threshold": self.failure_threshold, "reset_timeout_seconds": self.reset_timeout}
            if self._state == OPEN:
                info["retry_after_seconds"] = self._retry_after()
            return info
