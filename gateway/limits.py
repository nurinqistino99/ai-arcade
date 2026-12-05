import hashlib
import math
import time
import uuid

import redis
from fastapi import HTTPException

import config
import logs
from arcade import setting



def make_client(url):
    """Redis, shared by every worker (developer build and Docker). "memory://" keeps the counters inside this one
    program instead (the player build: one process, no Redis to install; they start again from zero on restart)."""
    if url == "memory://":
        import fakeredis
        return fakeredis.FakeRedis(decode_responses=True)
    return redis.Redis.from_url(url, decode_responses=True)


client = make_client(setting("REDIS_URL"))
clock = time.time
TRUSTED_PROXIES = {address.strip() for address in setting("TRUSTED_PROXIES", "").split(",") if address.strip()}
BUDGET_GONE = "You have used today's model budget. Come back tomorrow."


def too_many(wait, message="Too many requests. Please wait a moment."):
    return HTTPException(429, message, headers={"Retry-After": str(max(1, wait))})


def hidden(who):
    return hashlib.sha256(str(who).encode()).hexdigest()[:32]


def take(rule, who):
    size, window = config.LIMITS[rule]
    key = f"limit:{rule}:{hidden(who)}"
    now = clock()
    member = f"{now}:{uuid.uuid4().hex}"
    pipe = client.pipeline()
    pipe.zremrangebyscore(key, 0, now - window)
    pipe.zadd(key, {member: now})
    pipe.zcard(key)
    pipe.zrange(key, 0, 0, withscores=True)
    pipe.expire(key, window)
    _, _, count, oldest, _ = pipe.execute()
    if count > size:
        client.zrem(key, member)
        logs.log_event("WARNING", "rate_limited", None, limit=rule)  # never `who`: it can hold the email
        raise too_many(math.ceil(oldest[0][1] + window - now))


def take_daily_model_action(player_id):
    now = clock()
    day = time.strftime("%Y-%m-%d", time.gmtime(now))
    key = f"daily:{day}:{player_id}"
    count = client.incr(key)
    if count == 1:
        client.expire(key, 2 * 24 * 3600)
    if count > config.DAILY_MODEL_ACTIONS:
        midnight = (math.floor(now / 86400) + 1) * 86400
        raise too_many(math.ceil(midnight - now), BUDGET_GONE)


def client_ip(request):
    host = request.client.host if request.client else "unknown"
    forwarded = request.headers.get("x-forwarded-for", "")
    if host in TRUSTED_PROXIES and forwarded:
        return forwarded.split(",")[-1].strip()
    return host
