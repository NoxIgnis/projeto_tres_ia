from maspy import *

TEMP_MIN = 18
TEMP_MAX = 28
SOIL_MOISTURE_MIN = 40

INITIAL_ZONES = {
    "Z1": {"temp": 35, "humidity": 60, "soil": 50},
    "Z2": {"temp": 24, "humidity": 55, "soil": 15},
    "Z3": {"temp": 12, "humidity": 50, "soil": 45},
}

ZONE_PENALTY = {"Z1": 2, "Z2": 5, "Z3": 3}


def needed_task(temp: float, soil: float) -> str | None:
    if temp > TEMP_MAX:
        return "cool_zone"
    if temp < TEMP_MIN:
        return "heat_zone"
    if soil < SOIL_MOISTURE_MIN:
        return "irrigate_zone"
    return None


class Greenhouse(Environment):
    def __init__(self, env_name: str = "Estufa"):
        super().__init__(env_name)
        for zone_id, readings in INITIAL_ZONES.items():
            self.create(
                Percept(
                    "zone_status",
                    (zone_id, readings["temp"], readings["humidity"], readings["soil"]),
                    self.my_name,
                    False,
                )
            )
        self.print("Estufa inicializada com condicoes degradadas nas zonas Z1, Z2 e Z3")

    def _get_zone_percept(self, zone: str) -> Percept | None:
        return self.get(Percept("zone_status", (zone, Any, Any, Any)))

    def get_anomalies(self, agt: str) -> list[tuple[str, str]]:
        anomalies = []
        for zone_id in INITIAL_ZONES:
            percept = self._get_zone_percept(zone_id)
            if not percept:
                continue
            zone, temp, _humidity, soil = percept.values
            task_type = needed_task(temp, soil)
            if task_type:
                anomalies.append((zone, task_type))
                self.print(f"Anomalia em {zone}: temp={temp}, solo={soil} -> {task_type}")
        return anomalies

    def cool_zone(self, agt: str, zone: str) -> bool:
        percept = self._get_zone_percept(zone)
        if not percept:
            return False
        zone_id, temp, humidity, soil = percept.values
        new_temp = max(temp - 10, TEMP_MIN)
        self.change(percept, values=(zone_id, new_temp, humidity, soil))
        self.print(f"{agt} resfriou {zone}: {temp}C -> {new_temp}C")
        return True

    def heat_zone(self, agt: str, zone: str) -> bool:
        percept = self._get_zone_percept(zone)
        if not percept:
            return False
        zone_id, temp, humidity, soil = percept.values
        new_temp = min(temp + 10, TEMP_MAX)
        self.change(percept, values=(zone_id, new_temp, humidity, soil))
        self.print(f"{agt} aqueceu {zone}: {temp}C -> {new_temp}C")
        return True

    def irrigate_zone(self, agt: str, zone: str) -> bool:
        percept = self._get_zone_percept(zone)
        if not percept:
            return False
        zone_id, temp, humidity, soil = percept.values
        new_soil = min(soil + 35, 100)
        self.change(percept, values=(zone_id, temp, humidity, new_soil))
        self.print(f"{agt} irrigou {zone}: solo {soil}% -> {new_soil}%")
        return True
