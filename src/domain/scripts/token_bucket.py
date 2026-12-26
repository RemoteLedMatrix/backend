TOKEN_BUCKET_SCRIPT: str = """
local capacity = tonumber(ARGV[1])
local cost = tonumber(ARGV[2])

local time = redis.call("TIME")
local now = tonumber(time[1]) * 1000 + math.floor(tonumber(time[2]) / 1000)

local data = redis.call("HMGET", KEYS[1], "amount", "used_at")
local amount = tonumber(data[1]) or capacity
local used_at = tonumber(data[2]) or now

amount = math.min(capacity, amount + (now - used_at) / 1000)

local retry_after = 0

if amount >= cost then
  amount = amount - cost
else
  retry_after = cost - amount
end

redis.call("HSET", KEYS[1], "amount", amount, "used_at", now)
redis.call("PEXPIRE", KEYS[1], math.ceil(capacity * 1000))

return tostring(retry_after)
"""
