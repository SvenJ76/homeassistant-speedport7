"""Constants for the Speedport 7 integration."""

DOMAIN = "speedport7"

CONF_HOST = "host"
CONF_UPDATE_INTERVAL = "update_interval"

DEFAULT_HOST = "speedport.ip"
DEFAULT_UPDATE_INTERVAL = 60
UPDATE_INTERVAL_OPTIONS = [30, 60, 120, 300]

# The router answers each endpoint in 1-3 seconds, so slow-changing data is
# polled less often than the connection status.
MEDIUM_INTERVAL = 300
SLOW_INTERVAL = 900

EP_STATUS = "getRouterStatus"
EP_PPPOE = "getPPPOEInfo"
EP_WAN = "getWanType"
EP_TDG = "getTDGContent"
EP_NETWORK = "getNetworkInfo"
EP_PHONE = "getEUTelephoneInfo"
EP_DEVICE = "getDeviceInfo"
EP_UPGRADE = "getUpgradeStatus"

FAST_ENDPOINTS = (EP_STATUS, EP_PPPOE)
MEDIUM_ENDPOINTS = (EP_WAN, EP_TDG, EP_NETWORK)
SLOW_ENDPOINTS = (EP_DEVICE, EP_PHONE, EP_UPGRADE)
