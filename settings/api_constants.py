from datetime import timedelta

ACCESS_TOKEN_LIFETIME = timedelta(minutes=15)
REFRESH_TOKEN_LIFETIME = timedelta(days=1)
ACCESS_HEADER = "X-Access-Token"
REFRESH_HEADER = "X-Refresh-Token"
PAGE_SIZE = 10
CACHE_TIMEOUT = 600
CATEGORIES_KEY = "categories"
TAGS_KEY = "tags"
