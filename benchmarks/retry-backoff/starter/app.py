import time


def retry(
    fn,
    max_attempts=3,
    base_delay=0.1,
    max_delay=2.0,
    sleep=time.sleep,
    retry_on=(Exception,),
):
    return fn()
