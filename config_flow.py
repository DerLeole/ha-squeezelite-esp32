"""Config flow for Squeezelite-ESP32 integration."""
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_IP_ADDRESS
from .const import DOMAIN, CONF_RECOVERY_IP

class SqueezeliteConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Squeezelite-ESP32."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        """Handle the initial step."""
        errors = {}
        
        if user_input is not None:
            # unique_id could be the IP, or ideally a serial number if available.
            # For now, we allow one instance per IP.
            await self.async_set_unique_id(user_input[CONF_IP_ADDRESS])
            self._abort_if_unique_id_configured()

            return self.async_create_entry(
                title=f"Squeezelite ({user_input[CONF_IP_ADDRESS]})", 
                data=user_input
            )

        data_schema = vol.Schema({
            vol.Required(CONF_IP_ADDRESS, default=""): str,
            vol.Required(CONF_RECOVERY_IP, default=""): str,
        })

        return self.async_show_form(
            step_id="user", 
            data_schema=data_schema, 
            errors=errors
        )