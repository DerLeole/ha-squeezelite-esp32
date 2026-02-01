"""The Squeezelite-ESP32 integration."""
import logging
import httpx
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_IP_ADDRESS
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN, DEFAULT_SCAN_INTERVAL

_LOGGER = logging.getLogger(__name__)

PLATFORMS = ["switch"]

async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Squeezelite ESP32 from a config entry."""

    async def async_update_data():
        """Fetch data from API endpoint."""
        ip = entry.data[CONF_IP_ADDRESS]
        url = f"http://{ip}/commands.json"
        
        async with httpx.AsyncClient() as client:
            try:
                # We use a GET request to read the current config
                response = await client.get(url, timeout=10)
                response.raise_for_status()
                data = response.json()
                
                # Extract specifically the services configuration
                # Path: data -> values -> cfg-syst-services
                services = data.get("values", {}).get("cfg-syst-services", {})
                return services
            except Exception as err:
                raise UpdateFailed(f"Error communicating with API: {err}")

    # Initialize the coordinator
    coordinator = DataUpdateCoordinator(
        hass,
        _LOGGER,
        name="squeezelite_coordinator",
        update_method=async_update_data,
        update_interval=timedelta(seconds=DEFAULT_SCAN_INTERVAL),
    )

    # Fetch initial data so we have state immediately
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    return True

async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id)

    return unload_ok