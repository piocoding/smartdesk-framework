# MQTT topics

| Topic                   | Publisher                    | Retained | Payload example |
|-------------------------|------------------------------|----------|-----------------|
| devices/<id>/meta       | driver                       | yes      | {"type":"sensor","model":"ADS1115","readings":["air_quality","light"],"units":{"air_quality":"ppm","light":"lux"}} |
| devices/<id>/status     | driver / broker (Last Will)  | yes      | "online" or "offline" |
| devices/<id>/telemetry  | sensor driver                | no       | {"metric":"temperature","value":29.4,"unit":"C","ts":"2026-12-25T12:00:00"} |
| devices/<id>/cmd        | control service              | no       | {"action":"on"} |
| devices/<id>/ack        | actuator driver              | no       | {"action":"on","result":"ok"} |
| sim/<id>/set            | you (simulation only)        | no       | {"temperature":32} |