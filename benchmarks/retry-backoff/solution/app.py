import time


def retry(
    fn,
    max_attempts=3,
    base_delay=0.1,
    max_delay=2.0,
    sleep=time.sleep,
    retry_on=(Exception,),
):
    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")

    for attempt in range(1, max_attempts + 1):
        try:
            return fn()
        except retry_on:
            if attempt == max_attempts:
                raise
            delay = min(base_delay * (2 ** (attempt - 1)), max_delay)
            sleep(delay)
