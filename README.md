# Home Assistant Configuration

Konnichiwassup! These are the configuration files behind my personal Home Assistant setup:
a YAML-defined mobile dashboard built from [Origami](https://github.com/hazymorning/origami) parts
on Bubble Card, and the automations, scripts and MQTT entities that run the house.
Hopefully it gives you some ideas for your own configuration.

## Preview

| Overview | Master Bedroom |
| --- | --- |
| ![Overview](preview/overview.png) | ![Master Bedroom](preview/master_bedroom.png) |

## Dashboard

The default dashboard runs in YAML mode straight from the files under
[`dashboards/origami/`](dashboards/origami/), with the Origami theme on every view.

```
ui-lovelace.yaml              entry file (views)
dashboards/origami/views/     home, rooms, one rooms-<room> view per room, pets, cameras, doorbell, people, system
dashboards/origami/cards/     shared cards: menu, greeting, weather, favorites, rooms, climate table, navbar
dashboards/origami/popups/    pop-ups on the home and room views: lights, fans, favorites
bubble_card/modules/          the Origami modules, loaded by Bubble Card Tools
```

The view paths stay fixed, because the room follow automations (Browser Mod) and the notifications
navigate to them.

Frontend plugins used: Bubble Card with Bubble Card Tools, Navbar Card, Origami Weather,
Origami Notifications and Origami Header.

## Integrations & helpers

| File | Purpose |
| --- | --- |
| `configuration.yaml` | Core setup, theme/frontend options, hidden YAML source dashboard |
| `automations.yaml`, `scripts.yaml` | Pet feeding schedule, spoken reminders and greetings, theme switch |
| `mqtt.yaml`, `mqtt_templates/`, `bin/add_faikin_aircon.sh` | Hand-written MQTT climate entities for Faikin (Daikin) aircon controllers |
| `light.yaml` | Light groups (e.g. `light.all_lights`) |
| `rest.yaml`, `rest_command.yaml`, `switch.yaml` | Speedtest sensors, UpSnap wake-on-LAN, PC switches |
| `xiaomi.yaml` | Xiaomi MIoT translations |

Hosts, MAC addresses, URLs and tokens live in `secrets.yaml` (not committed). Names of people,
pets and PCs, phone trackers and Discord ids are replaced with generic placeholders
(`person1`, `Cat1`, `DESKTOP1`, `DISCORD_CHANNEL_ID`, ...) by a git clean/smudge filter, so the
files here differ from the live ones only in those identifiers.

## Credits

- Dashboard built from [Origami](https://github.com/hazymorning/origami) by hazymorning, on [Bubble Card](https://github.com/Clooos/Bubble-Card).
