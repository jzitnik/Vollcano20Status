import requests
import base64
import json
import sys
import time
import threading
import datetime
import traceback

class VollcanoStatus(threading.Thread):
	
	def __init__(self, mqttClient, *args, **kwargs):
		threading.Thread.__init__(self)
		self.daemon = False
		self.stopped = threading.Event()
		#self.execute = execute
		self.args = args
		self.kwargs = kwargs
		self.mqttClient = mqttClient
		self.url = "http://192.168.66.31/user/cgi-bin/edition.cgi"
		self.poll_interval = 60
		self.mapped = {
			"501": "heating_temperature", # - teplota TU / 10.0
			"502": "heating_temperature_set", # - nastavena teplota TU/ 10.0
			"559": "fumes_temperature", # - teplota spalin / 10.0
			"531": "fan_percentage", # - procenta ventilatoru
			"874": "fuel_estimating_hours", #- hodin paliva
			"873": "fuel_estimating_percent", # - palivo?? 40960 - 80%
			"880": "feeder_temperature" # - teplota podavace / 10.0
		}


		self.items = {
			"heating_temperature": {
				'name':'Teplota kotle',
				'class': 'temperature',
				'unit': '°C',
				'icon': 'thermometer'
			},
			"heating_temperature_set": {
				'name':'Nastavená teplota kotle',
				'class': 'temperature',
				'unit': '°C',
				'icon': 'thermometer'
			},
			"fumes_temperature": {
				'name':'Teplota spalin',
				'class': 'temperature',
				'unit': '°C',
				'icon': 'thermometer'
			},
			"fan_percentage": {
				'name':'Ventilátor',
				'unit': '%',
				'icon': 'fan'
			},
			"fuel_estimating_hours": {
				'name':'Palivo vystačí',
				'unit': 'Hodin',
				'icon': 'clock'
			},
			"fuel_estimating_percent": {
				'name':'Zbývá paliva',
				'unit': '%',
				'icon': 'fuel'
			},
			"feeder_temperature": {
				'name':'Teplota podavače',
				'class': 'temperature',
				'unit': '°C',
				'icon': 'thermometer'
			},
			
		}
		
	def update_sensors(self):
		print("Update sensors")
		
		data = """gt=501%2C502%2C742%2C654%2C559%2C761%2C652%2C759%2C827%2C790%2C791%2C513%2C515%2C511%2C512%2C531%2C880%2C548%2C826%2C760%2C668%2C581%2C500%2C665%2C664%2C546%2C547%2C903%2C817%2C545%2C505%2C785%2C786%2C1028%2C1029%2C1030%2C873%2C874%2C764%2C808%2C806%2C899%2C1119%2C1089%2C898%2C1093%2C943%2C"""

		auth = "admin:brisingr"
		
		try:
			x = requests.post(self.url, data=data, headers={"User-Agent": "pok", "Authorization": "Basic %s" % base64.b64encode(auth.encode("utf8")).decode("ascii")})
		except Exception as e:
			traceback.print_exc()
			return

		data = {}

		for item in x.content.decode("utf8").split(","):
			try:
				key, value = item.split("_")
			except ValueError as e:
				pass
				#print("Error value", item)
				
			#print("ITEM", key, value)
			
			if key in self.mapped.keys():
				data[self.mapped[key]] = int(value)
				
		#posprocessing
		if "heating_temperature" in data.keys():
			data["heating_temperature"] = data["heating_temperature"] / 10.0

		if "fumes_temperature" in data.keys():
			data["fumes_temperature"] = data["fumes_temperature"] / 10.0
			
		if "feeder_temperature" in data.keys():
			data["feeder_temperature"] = data["feeder_temperature"] / 10.0
			
		if "fuel_estimating_percent" in data.keys():
			data["fuel_estimating_percent"] = data["fuel_estimating_percent"] / 512


		print("DATA", data)
		
		payload_str = json.dumps(data)

		self.mqttClient.publish(
			topic=f'homeassistant/sensor/vollcano20/state',
			payload=payload_str,
			qos=1,
			retain=False,
		)
		print("Data sent")
	
	def init(self):
		devicename = "vollcano20"
		print('Sending config message to host...')
		for item in self.items.keys():
			payload = {
				"device_class": "temperature", #[item]["class"] if "class" in items[item] else "",
				"name": self.items[item]["name"],
				"state_topic":"homeassistant/sensor/vollcano20/state",
				"state_class": "measurement",
				"unit_of_measurement": self.items[item]["unit"],
				"value_template": "{{value_json.%s}}" % item,
				"unique_id":"vollcano20_sensor_%s," % item,
				"availability_topic":"homeassistant/sensor/vollcano20/availability",
				"json_attributes_topic": "homeassistant/sensor/vollcano20/state",
				"device": {
					"identifiers":["vollcano20_sensor"],
					"name":"vollcano20 Sensors",
					"model":"RPI vollcano20",
					"manufacturer":"RPI",
				},
				"icon": "mdi:%s" % self.items[item]["icon"] if "icon" in self.items[item] else ""
			}
			
			print("CONFIG",json.dumps(payload))
			
			
			self.mqttClient.publish(
				topic="homeassistant/sensor/vollcano20/%s/config"  % item,
				payload = json.dumps(payload),
				qos=1,
				retain=True,
			)

		self.mqttClient.publish(f'homeassistant/sensor/vollcano20/availability', 'online', retain=True)
	
	
	def stop(self):
		self.stopped.set()
		self.join()

	def run(self):
		while not self.stopped.wait(10):
			self.update_sensors()
