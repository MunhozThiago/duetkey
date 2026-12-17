import asyncio, sys
from bleak import BleakScanner

async def main():
    found = []
    def cb(dev, adv):
        if 'DualKey' in (dev.name or '') or 'dualkey' in (dev.name or '').lower():
            found.append((dev, adv))
            print(f"FOUND {dev.name!r} addr={dev.address} rssi={adv.rssi}")
            print(f"  service_uuids={adv.service_uuids}")
            print(f"  manufacturer_data={ {k: v.hex() for k,v in (adv.manufacturer_data or {}).items()} }")
            print(f"  service_data={ {k: v.hex() for k,v in (adv.service_data or {}).items()} }")
    scanner = BleakScanner(cb)
    await scanner.start()
    await asyncio.sleep(10)
    await scanner.stop()
    print(f"DualKey advertisements seen: {len(found)}")

asyncio.run(main())
