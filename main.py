import requests
import base64
import json
import paho.mqtt.client as mqtt
import sys
import time
import threading
import datetime

import vollcanoStatus

mqttClient = mqtt.Client(client_id="CustomFeeder")

def on_connect(client, userdata, flags, rc):
	if rc == 0:
		print('Connected to broker')
		client.subscribe('hass/status')
		mqttClient.publish(f'homeassistant/sensor/CustomFeeder/availability', 'online', retain=True)
	elif rc == 5:
		print('Authentication failed.\n Exiting.')
		sys.exit()
	else:
		print('Connection failed')

def on_message(client, userdata, message):
	print (f'Message received: {message.payload.decode()}'  )
	#if(message.payload.decode() == 'online'):
		#send_config_message(client)


mqttClient.on_connect = on_connect                      #attach function to callback
mqttClient.on_message = on_message
#mqttClient.will_set(f'homeassistant/sensor/vollcano20/availability', 'offline', retain=True)
mqttClient.username_pw_set("***", "****")

mqttClient.connect("*****", 1883)

#send_config_message(mqttClient)

#job = Job(interval=datetime.timedelta(seconds=poll_interval), execute=update_sensors)
#job.start()

vollcanoThread = vollcanoStatus.VollcanoStatus(mqttClient)
vollcanoThread.init()
vollcanoThread.start()


mqttClient.loop_start()


while True:
	try:
		sys.stdout.flush()
		time.sleep(1)
	except Exception as e:
		
		print('Program killed: running cleanup code')
		mqttClient.publish(f'system-sensors/sensor/vollcano20/availability', 'offline', retain=True)
		mqttClient.disconnect()
		mqttClient.loop_stop()
		sys.stdout.flush()
		
		vollcanoThread.stop()
		fitisThread.stop()
		
		break


