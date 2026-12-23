import redis
import fakeredis

def get_redis_client():
    try:
        client = redis.Redis(host="localhost", port=6379, db=0, decode_responses=True)
        client.ping()
        return client
    except redis.ConnectionError:
        return fakeredis.FakeStrictRedis(decode_responses=True)

cache = get_redis_client()
