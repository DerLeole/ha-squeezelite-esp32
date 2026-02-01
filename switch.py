"""Switch platform for Squeezelite-ESP32."""
import httpx
from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.const import CONF_IP_ADDRESS

from .const import DOMAIN

async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the switches."""
    coordinator = hass.data[DOMAIN][entry.entry_id]
    ip = entry.data[CONF_IP_ADDRESS]

    async_add_entities([
        SqueezeliteServiceSwitch(coordinator, ip, "Bluetooth", "BT_Speaker", "--BT_Speaker"),
        SqueezeliteServiceSwitch(coordinator, ip, "CSpot", "cspot", "--cspot"),
    ])

class SqueezeliteServiceSwitch(CoordinatorEntity, SwitchEntity):
    """Representation of a Squeezelite Service Switch."""

    def __init__(self, coordinator, ip, name, json_key, cli_argument):
        super().__init__(coordinator)
        self._ip = ip
        self._json_key = json_key
        self._cli_argument = cli_argument
        self._attr_name = f"Squeezelite {name}"
        self._attr_unique_id = f"{ip}_{json_key}"

    @property
    def is_on(self):
        """Return true if the switch is on."""
        # The coordinator data is the dictionary from 'cfg-syst-services'
        return self.coordinator.data.get(self._json_key, False)

    async def async_turn_on(self, **kwargs):
        """Turn the entity on."""
        await self._send_update(target_state=True)

    async def async_turn_off(self, **kwargs):
        """Turn the entity off."""
        await self._send_update(target_state=False)

    async def _send_update(self, target_state):
        """Build the command string and send to device."""
        
        # 1. Get current state of BOTH switches from coordinator
        # We default to False if key is missing
        current_bt = self.coordinator.data.get("BT_Speaker", False)
        current_cspot = self.coordinator.data.get("cspot", False)
        
        # 2. Update the variable for the switch being toggled
        if self._json_key == "BT_Speaker":
            current_bt = target_state
        elif self._json_key == "cspot":
            current_cspot = target_state

        # 3. Construct the command string
        # Base command
        cmd_parts = ["cfg-syst-services"]
        
        # Append arguments based on the DESIRED final state of both
        if current_bt:
            cmd_parts.append("--BT_Speaker")
        if current_cspot:
            cmd_parts.append("--cspot")
            
        full_command = " ".join(cmd_parts)

        # 4. Send the command and the reboot signal
        payload = {"command": full_command}
        
        async with httpx.AsyncClient() as client:
            try:
                # Update settings
                await client.post(f"http://{self._ip}/commands.json", json=payload, timeout=10)
                # Reboot to apply
                await client.post(f"http://{self._ip}/reboot.json", timeout=5)
            except Exception as e:
                # Log error if needed
                pass

        # 5. Optimistically update the coordinator data so the UI updates immediately
        # (The actual device takes time to reboot, so we fake the local state until next poll)
        self.coordinator.data[self._json_key] = target_state
        self.async_write_ha_state()