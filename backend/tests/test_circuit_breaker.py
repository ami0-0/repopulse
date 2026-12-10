import pytest
from app.services.circuit_breaker import CircuitBreaker, CircuitBreakerOpenError, CircuitState


def test_circuit_breaker_opens_after_threshold():
    cb = CircuitBreaker(failure_threshold=2, recovery_seconds=60)
    cb.before_call()
    cb.record_failure()
    assert cb.state == CircuitState.CLOSED
    cb.before_call()
    cb.record_failure()
    assert cb.state == CircuitState.OPEN
    with pytest.raises(CircuitBreakerOpenError):
        cb.before_call()


def test_circuit_breaker_recovers_after_success():
    cb = CircuitBreaker(failure_threshold=1, recovery_seconds=60)
    cb.before_call()
    cb.record_failure()
    assert cb.state == CircuitState.OPEN
    # force half-open by rewinding opened_at
    cb.opened_at -= 120
    cb.before_call()  # transitions to HALF_OPEN and allows
    assert cb.state == CircuitState.HALF_OPEN
    cb.record_success()
    assert cb.state == CircuitState.CLOSED
    assert cb.failure_count == 0
