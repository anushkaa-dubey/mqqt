package com.demo;

import org.eclipse.paho.client.mqttv3.MqttClient;
import org.eclipse.paho.client.mqttv3.MqttMessage;

import com.fasterxml.jackson.databind.ObjectMapper;

public class MqttPublisher {

    private static final String BROKER = "tcp://localhost:1883";

    private final MqttClient client;
    private final ObjectMapper mapper = new ObjectMapper();

    public MqttPublisher() throws Exception {
        client = new MqttClient(BROKER, MqttClient.generateClientId());
        client.connect();

        System.out.println("Publisher Connected to Mosquitto");
    }

    public void publishDummyData() throws Exception {

        publish("sites/1", "MOD001");
        Thread.sleep(1000);

        publish("sites/1", "MOD002");
        Thread.sleep(1000);

        publish("sites/2", "MOD101");
        Thread.sleep(1000);

        publish("sites/2", "MOD102");
        Thread.sleep(1000);

        publish("sites/3", "MOD201");
        Thread.sleep(1000);

        publish("sites/3", "MOD202");
    }

    private void publish(String topic, String moduleId) throws Exception {

        Payload payload = new Payload(moduleId);
        String json = mapper.writeValueAsString(payload);
        MqttMessage message = new MqttMessage(json.getBytes());

        client.publish(topic, message);

        System.out.println("Published -> Topic : "
                + topic
                + " Payload : "
                + json);
    }

    public void disconnect() throws Exception {
        client.disconnect();
    }
}