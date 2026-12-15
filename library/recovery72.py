"""Mark only known transient upstream failures for the browser's bounded read retry."""
def mark_retry(response, error):
    if error is not None and error.status == 503:
        response['X-CineStreak-Retry'] = '1'
    return response
